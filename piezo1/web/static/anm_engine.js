// Anisotropic network model in the browser: a JS port of piezo1.physics.anm for a reduced (subsampled) C-alpha model.
// Dense Hessian and a full symmetric eigensolve, so it is meant for a few hundred sites, not the full ~3800-site
// trimer (the full model's modes are computed in Python and shipped precomputed). Node-tested against the Python
// ANM on the same reduced coordinates (anm_engine.test.mjs, fixture from scripts/make_web_fixture.py).
import { symEig, kabsch, applyFit, detectC3Axis, rotationMatrix } from './linalg.js';

// Spring constants, as anm.SPRING_MODELS.
export const SPRINGS = {
  uniform: (d, g) => g,
  inverse_square: (d, g, d0) => g * (d0 / Math.max(d, 1e-6)) ** 2,
  inverse_sixth: (d, g, d0) => g * (d0 / Math.max(d, 1e-6)) ** 6,
};

// coords: array of [x,y,z]. Returns { H: Float64Array(3n*3n), nContacts }.
export function buildHessian(coords, { cutoff = 15, gamma = 1, spring = 'inverse_square', d0 = 7.5 } = {}) {
  const n = coords.length, N = 3 * n, H = new Float64Array(N * N), k = SPRINGS[spring];
  if (!k) throw new Error(`unknown spring model ${spring}`);
  let nContacts = 0;
  const c2 = cutoff * cutoff;
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const dx = coords[j][0] - coords[i][0], dy = coords[j][1] - coords[i][1], dz = coords[j][2] - coords[i][2];
    const r2 = dx * dx + dy * dy + dz * dz;
    if (r2 > c2) continue;   // cKDTree.query_pairs includes r == cutoff
    nContacts++;
    const r = Math.sqrt(r2), u = [dx / r, dy / r, dz / r], g = k(r, gamma, d0);
    for (let a = 0; a < 3; a++) for (let b = 0; b < 3; b++) {
      const v = -g * u[a] * u[b];
      H[(3 * i + a) * N + 3 * j + b] = v; H[(3 * j + a) * N + 3 * i + b] = v;
      H[(3 * i + a) * N + 3 * i + b] -= v; H[(3 * j + a) * N + 3 * j + b] -= v;
    }
  }
  if (!nContacts) throw new Error(`no contacts within ${cutoff} A: cutoff too small`);
  return { H, nContacts };
}

// Connected pieces of the contact network (anm.ANM.n_components), by union-find.
export function nComponents(coords, cutoff) {
  const n = coords.length, parent = Array.from({ length: n }, (_, i) => i), c2 = cutoff * cutoff;
  const find = i => { while (parent[i] !== i) { parent[i] = parent[parent[i]]; i = parent[i]; } return i; };
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const r2 = (coords[j][0] - coords[i][0]) ** 2 + (coords[j][1] - coords[i][1]) ** 2 + (coords[j][2] - coords[i][2]) ** 2;
    if (r2 <= c2) { const a = find(i), b = find(j); if (a !== b) parent[a] = b; }
  }
  return new Set(parent.map((_, i) => find(i))).size;
}

// Lowest non-trivial modes. Drops 6 x (connected components) rigid-body modes, as calc_modes does.
// Returns { eigenvalues, vectors: [Float64Array(3n)], nComponents, zeroModesDropped, rigidEigenvalues }.
export function calcModes(coords, opts = {}, nModes = 20) {
  const n = coords.length, N = 3 * n;
  const { H, nContacts } = buildHessian(coords, opts);
  const comps = nComponents(coords, opts.cutoff ?? 15), zero = 6 * comps;
  if (nModes + zero >= N - 1) throw new Error(`requested ${nModes + zero} modes from a ${N}-dimensional problem`);
  const { values, vectors } = symEig(H, N);
  const eigenvalues = [], vecs = [];
  for (let m = zero; m < zero + nModes; m++) { eigenvalues.push(values[m]); vecs.push(vectors.slice(m * N, (m + 1) * N)); }
  return { eigenvalues, vectors: vecs, nSites: n, nContacts, nComponents: comps, zeroModesDropped: zero,
    rigidEigenvalues: Array.from(values.slice(0, zero)) };
}

// C3 character <u, S u>/<u, u> per mode and its A/E label (ANM.label_symmetry). Sites must be ordered protomer by
// protomer with identical ordering inside each block.
export function labelSymmetry(coords, modes, { nProtomers = 3, tolerance = 0.1 } = {}) {
  const n = coords.length, per = n / nProtomers;
  if (!Number.isInteger(per)) throw new Error('site count is not divisible by the protomer count');
  const chains = Array.from({ length: nProtomers }, (_, p) => coords.slice(p * per, (p + 1) * per));
  const axis = detectC3Axis(chains), R = rotationMatrix(axis.direction, 2 * Math.PI / nProtomers);
  const character = modes.vectors.map(u => {
    let num = 0, den = 0;
    for (let p = 0; p < nProtomers; p++) {
      const dst = ((p + 1) % nProtomers) * per;
      for (let i = 0; i < per; i++) {
        const s = 3 * (p * per + i), t = 3 * (dst + i);
        for (let a = 0; a < 3; a++) {
          const su = R[a][0] * u[s] + R[a][1] * u[s + 1] + R[a][2] * u[s + 2];
          num += u[t + a] * su;
        }
      }
    }
    for (let i = 0; i < u.length; i++) den += u[i] * u[i];
    return num / den;
  });
  return { character, symmetry: character.map(c => (Math.abs(c - 1) < tolerance ? 'A' : 'E')), axis };
}

// |cosine| overlap of each mode with a displacement (flat array 3n), and its running root-sum-square.
export function overlaps(modes, displacement) {
  let dn = 0;
  for (const x of displacement) dn += x * x;
  dn = Math.sqrt(dn);
  const o = modes.vectors.map(v => {
    let dot = 0, vn = 0;
    for (let i = 0; i < v.length; i++) { dot += v[i] * displacement[i]; vn += v[i] * v[i]; }
    return dn ? Math.abs(dot) / (Math.sqrt(vn) * dn) : 0;
  });
  let acc = 0;
  return { overlap: o, cumulative: o.map(x => Math.sqrt(acc += x * x)) };
}

// Bruschweiler collectivity of one mode vector (ModeSet.collectivity).
export function collectivity(v) {
  const n = v.length / 3, a = new Float64Array(n);
  let tot = 0;
  for (let i = 0; i < n; i++) { a[i] = v[3 * i] ** 2 + v[3 * i + 1] ** 2 + v[3 * i + 2] ** 2; tot += a[i]; }
  let h = 0;
  for (let i = 0; i < n; i++) { const p = a[i] / tot; if (p > 0) h -= p * Math.log(p); }
  return Math.exp(h) / n;
}

// Observed displacement: superpose the flat structure onto the curved one (Kabsch), as the gating-overlap claim does.
export function observedDisplacement(curved, flat) {
  const fit = kabsch(flat, curved), fitted = applyFit(flat, fit), d = new Float64Array(3 * curved.length);
  for (let i = 0; i < curved.length; i++) for (let a = 0; a < 3; a++) d[3 * i + a] = fitted[i][a] - curved[i][a];
  return d;
}

// Every stride-th site of each protomer block, keeping the three blocks aligned (same residues in each).
export function subsample(points, nProtomers, stride) {
  const per = points.length / nProtomers, keep = [];
  for (let i = 0; i < per; i += stride) keep.push(i);
  const out = [];
  for (let p = 0; p < nProtomers; p++) for (const i of keep) out.push(points[p * per + i]);
  return { points: out, index: keep };
}

// One call for the page: reduced model, modes, symmetry labels and overlap with the observed transition.
export function reducedAnalysis(curved, flat, { stride = 12, cutoff = 25, spring = 'inverse_square', d0 = 7.5,
  gamma = 1, nModes = 20, tolerance = 0.1 } = {}) {
  const c = subsample(curved, 3, stride), f = subsample(flat, 3, stride);
  const modes = calcModes(c.points, { cutoff, gamma, spring, d0 }, nModes);
  const sym = labelSymmetry(c.points, modes, { tolerance });
  const disp = observedDisplacement(c.points, f.points);
  const ov = overlaps(modes, disp);
  let best = -1;
  sym.symmetry.forEach((s, i) => { if (s === 'A' && (best < 0 || ov.overlap[i] > ov.overlap[best])) best = i; });
  return { ...modes, ...sym, ...ov, coords: c.points, index: c.index, displacement: disp, bestA: best,
    collectivity: modes.vectors.map(collectivity) };
}
