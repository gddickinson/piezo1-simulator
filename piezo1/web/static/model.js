// Loading the shipped C-alpha models and turning them into viewer buffers. Shared by the structure, modes and
// variants pages. Coordinates are Angstrom in the project's canonical frame (C3 axis on +z, cytosol at -z).
import { onLeave } from './core.js';
import { hexToRgb, lift, rainbow } from './gl_viewer.js';

const cache = new Map();
export function loadStructure(id) {
  if (!cache.has(id)) cache.set(id, fetch(`static/structures/${id}.json`).then(r => { if (!r.ok) throw new Error(`${r.status} ${id}`); return r.json(); }));
  return cache.get(id);
}
export const loadModes = () => loadStructure('7WLT_modes');

export const PROTOMER_RGB = [[0.22, 0.91, 1.0], [0.69, 0.55, 1.0], [1.0, 0.71, 0.28]];

// Flat Float32Array of every protomer's beads in order (protomer 0 residues, then 1, then 2).
export function positions(d) {
  const out = new Float32Array(d.xyz.reduce((s, b) => s + b.length, 0));
  let o = 0;
  for (const b of d.xyz) { out.set(b, o); o += b.length; }
  return out;
}

// Backbone bonds between consecutive residue numbers only: a gap in the deposited model is left open.
export function bonds(d) {
  const n = d.residues.length, out = [];
  for (let p = 0; p < d.xyz.length; p++) for (let i = 1; i < n; i++)
    if (d.residues[i] === d.residues[i - 1] + 1) out.push(p * n + i - 1, p * n + i);
  return new Uint32Array(out);
}

export function colours(d, mode) {
  const n = d.residues.length, P = d.xyz.length, c = new Float32Array(3 * n * P);
  const doms = d.domains.map(x => lift(hexToRgb(x.color), 0.45));
  for (let p = 0; p < P; p++) for (let i = 0; i < n; i++) {
    let rgb;
    if (mode === 'protomer') rgb = PROTOMER_RGB[p % 3];
    else if (mode === 'sequence') rgb = rainbow(i / Math.max(1, n - 1));
    else { const k = d.domain_index[i]; rgb = k >= 0 ? doms[k] : [0.45, 0.47, 0.52]; }
    c.set(rgb, 3 * (p * n + i));
  }
  return c;
}

export function uniformSizes(count, size = 5.2) { return new Float32Array(count).fill(size); }

export function domainLegend(d) {
  const used = new Set(d.domain_index);
  return d.domains.map((x, k) => ({ name: x.name, rgb: lift(hexToRgb(x.color), 0.45), used: used.has(k), source: x.source,
    range: `${x.start}-${x.end}` })).filter(x => x.used);
}
export const css = rgb => `rgb(${rgb.map(v => Math.round(v * 255)).join(',')})`;

// Decode a mode vector shipped as base64 int8 (peak site displacement = 127).
export function decodeMode(b64) {
  const bin = atob(b64), out = new Float32Array(bin.length);
  for (let i = 0; i < bin.length; i++) { const v = bin.charCodeAt(i); out[i] = (v > 127 ? v - 256 : v) / 127; }
  return out;
}

export function citeLine(d) {
  const bits = [d.title, d.journal, d.year].filter(Boolean).join(', ');
  const doi = d.doi ? ` doi:${d.doi}` : '', pm = d.pmid ? ` PMID ${d.pmid}` : '';
  return `PDB ${d.id}${bits ? ': ' + bits : ''}${doi}${pm}`;
}

// core.onLeave keeps one function per page; a page with a viewer, an animation and a worker needs all three
// stopped. Every call re-registers the shared runner, so call it after animate() (which registers its own stop).
let bag = null;
export function onLeaveAll(fn) {
  if (!bag) bag = [];
  bag.push(fn);
  const mine = bag;
  onLeave(() => { for (const f of mine) { try { f(); } catch (e) { console.warn(e); } } if (bag === mine) bag = null; });
}
