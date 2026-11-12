// Membrane-dome geometry and two-state gating in the browser: JS ports of
//   piezo1.structure.geometry  (fit_sphere, radial_profile, measure_dome)
//   piezo1.physics.dome_idealised (IdealisedDome, flattening_series)  - Guo & MacKinnon 2017, Figure 7
//   piezo1.physics.dome        (open_probability, half_activation_tension)
// Node-tested against the Python on the committed coordinates (dome_engine.test.mjs). Units follow the Python:
// Angstrom for measured coordinates, nm and k_BT for the idealised dome, mN/m for tension at the boundary.
import { lstsq, quantile, detectC3Axis } from './linalg.js';

// config.KB * config.T_ROOM, and membrane.KT_PER_NM2_IN_MNM = KT / 1e-18 * 1e3 (1 k_BT/nm^2 in mN/m).
export const KB = 1.380649e-23, T_ROOM = 298.15, KT_PER_NM2_IN_MNM = KB * T_ROOM / 1e-18 * 1e3;
export const mnmToKtPerNm2 = t => t / KT_PER_NM2_IN_MNM;
export const ktPerNm2ToMnm = t => t * KT_PER_NM2_IN_MNM;

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const norm = a => Math.sqrt(dot(a, a));

// Algebraic sphere fit |x|^2 = 2 x.c + (r^2 - |c|^2), refitted `iterations` times, optionally trimming the worst
// `trim` fraction of points on each refit. Returns { center, radius, rmse, nPoints }.
export function fitSphere(points, iterations = 3, trim = 0) {
  if (points.length < 4) throw new Error('need at least four points to fit a sphere');
  let keep = points.map(() => true), center = [0, 0, 0], radius = 0;
  for (let it = 0; it < Math.max(1, iterations); it++) {
    const p = points.filter((_, i) => keep[i]);
    const sol = lstsq(p.map(q => [2 * q[0], 2 * q[1], 2 * q[2], 1]), p.map(q => dot(q, q)));
    center = sol.slice(0, 3);
    radius = Math.sqrt(Math.max(sol[3] + dot(center, center), 0));
    const resid = points.map(q => Math.abs(norm(sub(q, center)) - radius));
    if (trim > 0) { const cut = quantile(resid, 1 - trim); keep = resid.map(r => r <= cut); }
    else keep = points.map(() => true);
  }
  const kept = points.filter((_, i) => keep[i]);
  const rmse = Math.sqrt(kept.reduce((s, q) => s + (norm(sub(q, center)) - radius) ** 2, 0) / kept.length);
  return { center, radius, rmse, nPoints: kept.length };
}

export const project = (axis, p) => dot(sub(p, axis.point), axis.direction);
export function radial(axis, p) {
  const d = sub(p, axis.point), t = dot(d, axis.direction);
  return norm([d[0] - t * axis.direction[0], d[1] - t * axis.direction[1], d[2] - t * axis.direction[2]]);
}

// Mean axial height in concentric annuli (geometry.radial_profile). Bins with no points have z = NaN.
export function radialProfile(xyz, axis, nBins = 40, rMax = null) {
  const r = xyz.map(p => radial(axis, p)), z = xyz.map(p => project(axis, p));
  if (rMax == null) rMax = quantile(r, 0.995);
  const edges = Array.from({ length: nBins + 1 }, (_, i) => rMax * i / nBins);
  const count = new Array(nBins).fill(0), zs = new Array(nBins).fill(0), z2 = new Array(nBins).fill(0);
  for (let i = 0; i < r.length; i++) {
    if (r[i] > rMax) continue;
    // np.digitize(r, edges) - 1, clipped: the index of the last edge <= r.
    let k = 0;
    while (k + 1 < edges.length && edges[k + 1] <= r[i]) k++;
    k = Math.min(Math.max(k, 0), nBins - 1);
    count[k]++; zs[k] += z[i]; z2[k] += z[i] * z[i];
  }
  const zmean = count.map((c, k) => (c > 0 ? zs[k] / c : NaN));
  const zstd = count.map((c, k) => (c > 1 ? Math.sqrt(Math.max(z2[k] / c - zmean[k] ** 2, 0)) : 0));
  return { r: edges.slice(0, -1).map((e, k) => 0.5 * (e + edges[k + 1])), z: zmean, zStd: zstd, count };
}

// geometry.measure_dome: blocks = three equivalent coordinate sets (for the axis), surface = mid-membrane points.
// Lengths in Angstrom and areas in Angstrom^2, as the Python.
export function measureDome(blocks, surface, { nBins = 40, trim = 0.15 } = {}) {
  let axis = detectC3Axis(blocks);
  const sphere = fitSphere(surface, 4, trim);
  const centroid = [0, 1, 2].map(a => surface.reduce((s, p) => s + p[a], 0) / surface.length);
  if (dot(sub(centroid, sphere.center), axis.direction) < 0) axis = { ...axis, direction: axis.direction.map(v => -v) };
  const apex = sphere.center.map((c, a) => c + axis.direction[a] * sphere.radius);
  axis = { ...axis, point: apex };
  const prof = radialProfile(surface, axis, nBins);
  const rv = [], zv = [];
  prof.count.forEach((c, k) => { if (c > 0 && Number.isFinite(prof.z[k])) { rv.push(prof.r[k]); zv.push(prof.z[k]); } });
  const footprint = rv.length ? Math.max(...rv) : 0;
  const depth = zv.length ? Math.max(...zv) - Math.min(...zv) : 0;
  let area = 0;
  for (let k = 1; k < rv.length; k++) area += 2 * Math.PI * 0.5 * (rv[k] + rv[k - 1]) * Math.hypot(rv[k] - rv[k - 1], zv[k] - zv[k - 1]);
  const projected = Math.PI * footprint ** 2;
  return { axis, sphere, profile: prof, radiusOfCurvature: sphere.radius, domeDepth: depth, footprintRadius: footprint,
    domeArea: area, projectedArea: projected, excessArea: area - projected, nPoints: surface.length };
}

// physics.dome_idealised.IdealisedDome as a plain object (nm, k_BT). radius R, centreHeight c above the plane.
export function idealisedDome(radius, centreHeight, thickness, kappa) {
  if (radius <= 0) throw new Error('dome radius must be positive');
  if (!(centreHeight >= 0 && centreHeight < radius)) throw new Error(`centre height ${centreHeight} nm must lie in [0, ${radius})`);
  const rim = Math.sqrt(radius ** 2 - centreHeight ** 2), depth = radius - centreHeight;
  const area = 2 * Math.PI * radius * depth, projected = Math.PI * rim ** 2;
  const slope = centreHeight <= 0 ? Infinity : rim / centreHeight;
  return {
    radius_nm: radius, center_height_nm: centreHeight, thickness_nm: thickness, rim_radius_nm: rim,
    opening_diameter_nm: 2 * rim, depth_nm: depth,
    polar_angle_deg: Math.acos(Math.min(1, Math.max(-1, centreHeight / radius))) * 180 / Math.PI,
    dome_area_nm2: area, projected_area_nm2: projected, delta_area_nm2: area - projected,
    contact_slope: slope, contact_angle_deg: Math.atan(slope) * 180 / Math.PI,
    bending_energy_kT: 2 * kappa * area / radius ** 2, kappa_kT: kappa,
    leaflet_radii_nm: [radius - thickness / 2, radius + thickness / 2],
  };
}

// dome_idealised.flattening_series: constant mid-plane area, polar angle from the closed value down to 1 degree.
export function flatteningSeries(dome, n = 60) {
  const area = dome.dome_area_nm2, closed = dome.polar_angle_deg * Math.PI / 180, end = Math.PI / 180;
  const out = [];
  for (let i = 0; i < n; i++) {
    const theta = n === 1 ? closed : closed + (end - closed) * i / (n - 1);
    const omc = Math.max(1 - Math.cos(theta), 1e-12);
    const R = Math.sqrt(area / (2 * Math.PI * omc)), rim = R * Math.sin(theta), projected = Math.PI * rim ** 2;
    const bending = 2 * dome.kappa_kT * area / R ** 2;
    out.push({ polar_angle_deg: theta * 180 / Math.PI, radius_nm: R, rim_radius_nm: rim, depth_nm: R * omc,
      projected_area_nm2: projected, delta_projected_nm2: projected - dome.projected_area_nm2,
      bending_energy_kT: bending, delta_bending_kT: bending - dome.bending_energy_kT });
  }
  return out;
}

// FlatteningPoint.free_energy: dG = dG_prot + dG_bend - gamma * dA_proj (tension in k_BT/nm^2).
export const flatteningFreeEnergy = (pt, tensionKtNm2, dGprot) => dGprot + pt.delta_bending_kT - tensionKtNm2 * pt.delta_projected_nm2;

// physics.dome two-state model. Tension in mN/m at the boundary, as DomeModel.open_probability.
export function gatingEnergy(tensionMNm, deltaArea, deltaG0) { return deltaG0 - mnmToKtPerNm2(tensionMNm) * deltaArea; }
export function openProbability(tensionMNm, deltaArea, deltaG0) {
  const dg = Math.min(500, Math.max(-500, gatingEnergy(tensionMNm, deltaArea, deltaG0)));
  return 1 / (1 + Math.exp(dg));
}
export function halfActivationMNm(deltaArea, deltaG0) { return deltaArea <= 0 ? Infinity : ktPerNm2ToMnm(deltaG0 / deltaArea); }
