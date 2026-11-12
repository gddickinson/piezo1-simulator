// Dome page, part 1: measure the membrane dome from the shipped transmembrane surface points, live in the browser
// (dome_engine.measureDome, a port of structure.geometry.measure_dome checked against it in node). Parts 2 and 3
// (Guo & MacKinnon's idealised dome, two-state gating) live in dome_physics.js.
import { route, app, api, esc, $, $$, slider } from './core.js';
import { measureDome, radial, project } from './dome_engine.js';
import { loadStructure } from './model.js';
import { plot } from './plot.js';
import { renderPhysics } from './dome_physics.js';

const ENTRIES = { '7WLT': 'mouse, curved in a bilayer', '7WLU': 'mouse, flattened', '8YEZ': 'human, closed' };
const pts = flat => { const o = []; for (let i = 0; i < flat.length; i += 3) o.push([flat[i], flat[i + 1], flat[i + 2]]); return o; };

route('dome', async (args, query) => {
  const id = ENTRIES[query.id] ? query.id : '7WLT';
  const [d, ep, cl] = await Promise.all([loadStructure(id), api('/engine_parameters'), api('/claims')]);
  const P = ep.parameters, claim = cl.claims.find(c => c.key === 'dome.radius_7wlt');
  const helices = [...new Set(d.tm_points.map(t => t.helix))].sort((a, b) => a - b);
  app().innerHTML = `
  <p class="kicker">Membrane dome · computed in your browser</p>
  <h1>The dome, measured from coordinates</h1>
  <p class="lead">One point per transmembrane helix per protomer traces the mid-membrane surface. A sphere fitted to those
  points gives the dome's radius of curvature; binning them by distance from the three-fold axis gives its depth, footprint
  and area. This is <code>structure.geometry.measure_dome</code>, ported to JavaScript and checked against the Python on these
  coordinates to 1 part in 10<sup>6</sup>.</p>
  <div class="row">
    <div><label>Entry</label><div class="seg" id="ent">${Object.entries(ENTRIES).map(([k, v]) => `<button data-id="${k}" class="${k === id ? 'on' : ''}" title="${esc(v)}">${k}</button>`).join('')}</div></div>
    <div id="trimhost"></div>
  </div>
  <label>Helices used (TM index, UniProt ${esc(d.numbering)} numbering; a helix contributes where it is resolved)</label>
  <div class="chk" id="hel">${helices.map(h => `<label><input type="checkbox" value="${h}" checked>TM${h}</label>`).join('')}</div>
  <p class="small"><button class="alt" id="all">All</button><button class="alt" id="prox">TM25–38 only</button>
    <span class="mute">Coverage-matching like this is how the project compares entries that resolve different amounts of blade.</span></p>
  <div class="two">
    <div><canvas class="plot" id="sec" aria-label="Cross-section of the surface points and the fitted sphere"></canvas>
      <p class="small mute">Each point plotted at its distance from the three-fold axis (r) and its height along it from the dome apex (z).
      The curve is the fitted sphere's section through its centre; the line is the binned radial profile.</p></div>
    <div class="panel" id="res"></div>
  </div>
  <div class="callout a small">For 7WLT the project records <b>${claim ? claim.expected + ' ' + esc(claim.unit) : 'n/a'}</b>
  against a published ${claim ? esc(claim.published) : ''}. That number carries model uncertainty the fit cannot see:
  the project measures a bootstrap interval of about ±0.9 nm, but an oblate spheroid fitted instead of a sphere fits better and
  gives 14.99 nm (docs/CONCLUSION.md, §6). On the flattened 7WLU a sphere fit saturates rather than measuring
  curvature, which the project reports rather than adjusts.</div>
  <div id="physics"></div>`;

  $$('#ent button').forEach(b => { b.onclick = () => { location.hash = `#/dome?id=${b.dataset.id}`; }; });
  const blocks = d.xyz.map(pts);
  let trim = P['geometry.sphere_trim'].value;
  slider($('#trimhost'), { id: 'trim', label: 'Sphere-fit trim (fraction of worst points ignored)', min: 0, max: 0.4, step: 0.01, value: trim,
    fmt: v => v.toFixed(2) }, v => { trim = v; run(); });
  $('#hel').addEventListener('change', run);
  $('#all').onclick = () => { $$('#hel input').forEach(i => { i.checked = true; }); run(); };
  $('#prox').onclick = () => { $$('#hel input').forEach(i => { i.checked = +i.value >= 25; }); run(); };

  function run() {
    const keep = new Set($$('#hel input').filter(i => i.checked).map(i => +i.value));
    const surf = d.tm_points.filter(t => keep.has(t.helix)).map(t => t.xyz);
    if (surf.length < 4) { $('#res').innerHTML = '<p class="err">Need at least four surface points to fit a sphere.</p>'; return; }
    const g = measureDome(blocks, surf, { nBins: P['geometry.radial_bins'].value, trim });
    const isDefault = keep.size === helices.length && Math.abs(trim - P['geometry.sphere_trim'].value) < 1e-9;
    const py = d.dome_python;
    $('#res').innerHTML = `<h3>${esc(id)} · ${surf.length} points</h3><dl class="kv">
      <dt>Radius of curvature</dt><dd class="num">${(g.radiusOfCurvature / 10).toFixed(2)} nm</dd>
      <dt>Dome depth</dt><dd class="num">${(g.domeDepth / 10).toFixed(2)} nm</dd>
      <dt>Footprint radius</dt><dd class="num">${(g.footprintRadius / 10).toFixed(2)} nm</dd>
      <dt>Curved area</dt><dd class="num">${(g.domeArea / 100).toFixed(0)} nm²</dd>
      <dt>Projected area</dt><dd class="num">${(g.projectedArea / 100).toFixed(0)} nm²</dd>
      <dt>Excess area</dt><dd class="num">${(g.excessArea / 100).toFixed(0)} nm²</dd>
      <dt>Sphere-fit RMSE</dt><dd class="num">${g.sphere.rmse.toFixed(2)} Å <span class="mute small">(${g.sphere.nPoints} points kept)</span></dd>
      <dt>C3 axis fit</dt><dd class="num">${g.axis.rmsd.toFixed(2)} Å, ${g.axis.angleDeg.toFixed(1)}°</dd></dl>
      <p class="small ${isDefault ? 'ok' : 'mute'}">${isDefault
        ? `At the registry defaults. Python's measure_dome on the same points: ${py.radius_nm.toFixed(3)} nm.`
        : 'Not at the registry defaults: this is a sensitivity, not a measurement the project records.'}</p>`;
    section(g, surf);
  }
  function section(g, surf) {
    const r = surf.map(p => radial(g.axis, p) / 10), z = surf.map(p => project(g.axis, p) / 10);
    const cR = radial(g.axis, g.sphere.center) / 10, cZ = project(g.axis, g.sphere.center) / 10, R = g.sphere.radius / 10;
    const ang = Array.from({ length: 181 }, (_, i) => -Math.PI / 2 + Math.PI * i / 180);
    const prof = g.profile, vr = [], vz = [];
    prof.count.forEach((c, k) => { if (c > 0) { vr.push(prof.r[k] / 10); vz.push(prof.z[k] / 10); } });
    const zmin = Math.min(...z, 0) - 1;
    plot($('#sec'), {
      series: [
        { x: ang.map(a => cR + R * Math.cos(a)), y: ang.map(a => cZ + R * Math.sin(a)).map(v => (v < zmin ? NaN : v)), color: '#b18cff', label: `sphere, R = ${R.toFixed(2)} nm`, width: 1.5 },
        { x: vr, y: vz, color: '#ffb547', label: 'radial profile', width: 2 },
        { x: r, y: z, color: '#38e8ff', points: true, r: 3, label: 'TM surface points' },
      ],
      xlabel: 'distance from three-fold axis r (nm)', ylabel: 'height from apex z (nm)', xlim: [0, Math.max(...r) + 1.5], ylim: [zmin, 1], equal: true,
    });
  }
  run();
  renderPhysics($('#physics'), ep);
});
