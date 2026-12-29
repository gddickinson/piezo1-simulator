#!/usr/bin/env python
"""Regenerate the wedge statistic's distance dependence on the 7WLT survey.

The pocket-site tasks control three statistics for distance to the gate
(`site_distance_control`). The fourth, `stiffening_overlap_shift` (the wedge),
is not a per-residue column and has no controlled form, so instead its
dependence on distance is *measured*: Spearman of the wedge with each pocket's
mean lining `distance_to_gate`, and the same with lining size partialled out.

Recorded result (Fix round 1, task 6): over 150 pockets, rho = -0.444
(bootstrap 95% CI -0.566 to -0.293); -0.462 (-0.575 to -0.324) with lining size
partialled out. This script regenerates it. Not in the test suite: ~9 minutes.

Sampling scheme
    pockets = survey_states(["7WLT"])[0].pockets  (566 on the recorded run),
    in survey order; `--n` of them chosen EVENLY SPACED by index,
    ``np.unique(np.linspace(0, len(pockets) - 1, n).astype(int))`` -- no
    randomness, so the same survey gives the same pockets. Default n = 150.
Bootstrap
    2000 resamples of pockets with replacement, `np.random.default_rng(0)`,
    percentile 95% interval (2.5, 97.5). `--seed` / `--resamples` override.
Runtime
    ~3.4 s per pocket on an M1 Max: 150 pockets = ~516 s. Use a small `--n`
    (e.g. 12, ~1 min) for a smoke test; its interval is meaningless.
Caveat on the interval
    The bootstrap resamples pockets as if independent. They are not: pockets
    share lining residues, so the interval is somewhat OPTIMISTIC (too narrow).
    The sign and rough magnitude held from n = 30 (not estimable) to n = 150.
Not shown
    A rho of -0.44 means the wedge cannot be called distance-free; it does not
    show the wedge is purely proximity (most of its variance is unexplained).

Usage::

    python scripts/wedge_distance_dependence.py [--n 150] [--seed 0]
                                                [--resamples 2000] [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from piezo1.analysis import site_mechanics as SM  # noqa: E402
from piezo1.analysis.features import _protomer_blocks  # noqa: E402
from piezo1.analysis.site_distance_control import distance_partial  # noqa: E402
from piezo1.analysis.site_survey import load_entry, survey_states  # noqa: E402
from piezo1.parameters import PARAMETERS as _P  # noqa: E402
from piezo1.physics.anm import ANM  # noqa: E402
from piezo1.structure.frame import standardise  # noqa: E402

ENTRY = "7WLT"
#: Below this many finite pockets the output says it is a smoke run. A
#: presentation threshold only: no number is computed from it, so it is not a
#: registered parameter (registering it would suggest it affects a result).
SMOKE_RUN_BELOW = 30


def _interval(values) -> list[float]:
    return [float(np.nanpercentile(values, 2.5)),
            float(np.nanpercentile(values, 97.5))]


def smoke_note(n_finite: int) -> str:
    """The warning printed above a small-sample estimate, or an empty string."""
    if n_finite >= SMOKE_RUN_BELOW:
        return ""
    return (f"  SMOKE RUN, NOT A MEASUREMENT: {n_finite} finite pockets (below "
            f"{SMOKE_RUN_BELOW}); do not quote the values below.")


def measure(n: int, seed: int, resamples: int) -> dict:
    s, _ = standardise(load_entry(ENTRY))
    blocks, _ = _protomer_blocks(s)
    anm = ANM.from_trimer(blocks).build()
    modes = anm.calc_modes(n_modes=int(_P.value("sites.n_modes_mechanics")))
    anm.label_symmetry(modes)
    table = SM.mechanics_table(s)
    pockets = survey_states([ENTRY])[0].pockets
    idx = np.unique(np.linspace(0, len(pockets) - 1, n).astype(int))
    scale = float(_P.value("sites.spring_scale_occupied"))

    wedge, dist, size = [], [], []
    t0 = time.time()
    for j, i in enumerate(idx):
        agg, k = SM._aggregate(table, pockets[i].residues)
        wedge.append(SM._wedge(s, modes, pockets[i].residues, scale))
        dist.append(agg["distance_to_gate"])
        size.append(k)
        if j % 10 == 0:
            print(f"  pocket {j}/{len(idx)}  {time.time() - t0:.0f} s", flush=True)
    w, d, k = (np.array(x) for x in (wedge, dist, size))
    ok = np.isfinite(w) & np.isfinite(d)
    w, d, k = w[ok], d[ok], k[ok]
    m = len(w)

    rng = np.random.default_rng(seed)
    raw_b, par_b = [], []
    for _ in range(resamples):
        b = rng.integers(0, m, m)
        raw_b.append(spearmanr(w[b], d[b])[0])
        par_b.append(distance_partial(w[b], d[b], k[b]))
    return dict(entry=ENTRY, n_survey=len(pockets), n_sampled=len(idx),
                n_finite=int(m), seed=seed, resamples=resamples,
                seconds=round(time.time() - t0),
                raw=float(spearmanr(w, d)[0]), raw_ci=_interval(raw_b),
                partial_size=float(distance_partial(w, d, k)),
                partial_ci=_interval(par_b),
                wedge_vs_size=float(spearmanr(w, k)[0]),
                distance_vs_size=float(spearmanr(d, k)[0]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--resamples", type=int, default=2000)
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args()
    print(f"Wedge vs distance_to_gate on {ENTRY}: {a.n} pockets evenly spaced "
          f"by index over the survey, bootstrap seed {a.seed}, "
          f"{a.resamples} resamples, expect ~3.4 s per pocket.")
    r = measure(a.n, a.seed, a.resamples)
    print(f"\n{r['n_finite']} finite of {r['n_sampled']} sampled "
          f"(survey {r['n_survey']}), {r['seconds']} s")
    if note := smoke_note(r["n_finite"]):
        print(note)
    print(f"  Spearman(wedge, mean lining distance)       = {r['raw']:+.3f}  "
          f"95% CI [{r['raw_ci'][0]:+.3f}, {r['raw_ci'][1]:+.3f}]")
    print(f"  ... with lining size partialled out         = {r['partial_size']:+.3f}  "
          f"95% CI [{r['partial_ci'][0]:+.3f}, {r['partial_ci'][1]:+.3f}]")
    print(f"  wedge vs size {r['wedge_vs_size']:+.3f}; distance vs size "
          f"{r['distance_vs_size']:+.3f}")
    print("  CAVEAT: the bootstrap treats pockets as independent; they share "
          "lining residues, so these intervals are somewhat optimistic.")
    print("  This shows the wedge cannot be called distance-free; it does not "
          "show it is purely proximity.")
    if a.json:
        a.json.write_text(json.dumps(r, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
