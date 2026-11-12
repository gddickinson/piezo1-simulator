// node dome_engine.test.mjs: the JS dome geometry and gating against the Python (tests/fixtures/web_engine_fixture.json).
import { measureDome, fitSphere, idealisedDome, flatteningSeries, openProbability, gatingEnergy, halfActivationMNm } from './dome_engine.js';
import { fixture, loadJSON, points, close, equal, done } from './test_util.mjs';

const fx = fixture(), P = fx.parameters;
for (const c of fx.dome) {
  const d = loadJSON(`structures/${c.pdb}.json`);
  const blocks = d.xyz.map(points);
  const surf = d.tm_points.filter(t => !c.keep || c.keep.includes(t.helix)).map(t => t.xyz);
  const g = measureDome(blocks, surf, { nBins: P['geometry.radial_bins'], trim: P['geometry.sphere_trim'] });
  const tag = `${c.pdb}${c.keep ? ' (TM25-38)' : ''}`;
  close(`${tag} radius`, g.radiusOfCurvature, c.radius_A);
  close(`${tag} depth`, g.domeDepth, c.depth_A);
  close(`${tag} footprint`, g.footprintRadius, c.footprint_A);
  close(`${tag} area`, g.domeArea, c.area_A2);
  close(`${tag} projected`, g.projectedArea, c.projected_A2);
  close(`${tag} rmse`, g.sphere.rmse, c.rmse_A);
  equal(`${tag} points kept`, g.sphere.nPoints, c.n_used);
  g.axis.direction.forEach((v, i) => close(`${tag} axis ${i}`, v, c.axis_direction[i], 1e-6, 1e-7));
  if (c.plain_fit) {
    const s = fitSphere(d.tm_points.map(t => t.xyz));
    close(`${c.pdb} plain sphere radius`, s.radius, c.plain_fit.radius_A);
    s.center.forEach((v, i) => close(`${c.pdb} plain centre ${i}`, v, c.plain_fit.center[i], 1e-6, 1e-6));
  }
}
// Guo & MacKinnon 2017 idealised dome and its flattening series
const want = fx.idealised.dome;
const dome = idealisedDome(want.radius_nm, want.center_height_nm, want.thickness_nm, want.kappa_kT);
for (const k of Object.keys(want)) close(`idealised ${k}`, dome[k], want[k]);
dome.leaflet_radii_nm.forEach((v, i) => close(`leaflet ${i}`, v, fx.idealised.leaflet_radii[i]));
const series = flatteningSeries(dome);
equal('series length', series.length, fx.idealised.series_n);
for (const [i, pt] of Object.entries(fx.idealised.series)) for (const k of Object.keys(pt)) close(`series[${i}].${k}`, series[+i][k], pt[k]);
// two-state gating at the registry defaults
const t = fx.two_state;
t.tensions.forEach((T, i) => {
  close(`P_open(${T})`, openProbability(T, t.delta_area, t.delta_g0), t.p_open[i]);
  close(`dG(${T})`, gatingEnergy(T, t.delta_area, t.delta_g0), t.gating_energy[i]);
});
close('T50', halfActivationMNm(t.delta_area, t.delta_g0), t.t50_mnm);
done('dome_engine');
