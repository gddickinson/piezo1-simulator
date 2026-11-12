// Module worker: solves the reduced elastic network off the main thread (anm_engine.reducedAnalysis).
import { reducedAnalysis } from './anm_engine.js';

self.onmessage = ({ data }) => {
  const t0 = performance.now();
  try {
    const r = reducedAnalysis(data.curved, data.flat, data.opts);
    self.postMessage({ ok: true, ms: performance.now() - t0, result: {
      eigenvalues: r.eigenvalues, symmetry: r.symmetry, character: r.character, overlap: r.overlap, cumulative: r.cumulative,
      collectivity: r.collectivity, bestA: r.bestA, nSites: r.nSites, nContacts: r.nContacts, nComponents: r.nComponents,
      zeroModesDropped: r.zeroModesDropped, coords: r.coords, index: r.index, vectors: r.vectors.map(v => Array.from(v)),
      axisRmsd: r.axis.rmsd } });
  } catch (e) {
    self.postMessage({ ok: false, error: e.message });
  }
};
