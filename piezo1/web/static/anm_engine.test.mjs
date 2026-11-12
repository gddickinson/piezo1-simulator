// node anm_engine.test.mjs: the reduced elastic network in JS against physics.anm on the same coordinates.
// Compared: eigenvalues, A/E labels, characters (to 0.02), A-mode overlaps and the total cumulative overlap. Per-mode
// numbers inside a near-degenerate E pair depend on the solver's choice of basis, so they are not compared.
import { reducedAnalysis } from './anm_engine.js';
import { fixture, loadJSON, points, close, equal, done } from './test_util.mjs';

const fx = fixture(), m = loadJSON('structures/7WLT_modes.json');
const curved = points(m.curved_xyz), flat = points(m.flat_fitted_xyz);
for (const c of fx.anm) {
  const tag = `stride ${c.stride} ${c.spring}`;
  const r = reducedAnalysis(curved, flat, { stride: c.stride, cutoff: c.cutoff, spring: c.spring,
    d0: fx.parameters['anm.d0'], tolerance: fx.parameters['anm.symmetry_tolerance'], nModes: c.eigenvalues.length });
  equal(`${tag} sites`, r.nSites, c.n_sites);
  equal(`${tag} components`, r.nComponents, c.n_components);
  c.eigenvalues.forEach((v, i) => close(`${tag} eigenvalue ${i}`, r.eigenvalues[i], v, 1e-6, 1e-12));
  equal(`${tag} labels`, r.symmetry, c.symmetry);
  c.character.forEach((v, i) => close(`${tag} character ${i}`, r.character[i], v, 0, 0.02));
  c.symmetry.forEach((s, i) => { if (s === 'A') close(`${tag} A overlap ${i}`, r.overlap[i], c.overlap[i], 1e-5, 1e-7); });
  close(`${tag} total overlap`, r.cumulative.at(-1), c.cumulative_overlap.at(-1), 1e-6);
  equal(`${tag} best A mode`, r.bestA, c.best_A);
}
done('anm_engine');
