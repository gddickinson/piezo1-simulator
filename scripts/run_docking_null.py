#!/usr/bin/env python
"""Does docking rank the registry's candidate cavities above arbitrary ones?

The one question that decides whether docking earns a place beside the shape
score and the mechanics. Both of those failed their controls — the shape score
put the Yoda1 pocket at rank 86 of 566, and three of four mechanical statistics
failed the distance control — so the registry is ordered by the detector's own
output and nothing is combined. A third scorer is worth having only if it
separates what those two could not.

The comparison is **size-matched**, and that is not a nicety. A docking score
falls as the search box grows, because a bigger box holds more ways to place a
ligand; the box here is derived from the cavity's own alpha-sphere extent, so an
unmatched comparison between large candidate cavities and small arbitrary ones
would return a clean separation that is entirely about volume. Each candidate is
read against cavities matched on sphere count, and the box volume is reported
beside every score so the matching can be checked rather than trusted.

What the result cannot be, whichever way it comes out: evidence that a cavity
binds anything. No PIEZO structure resolves a bound modulator, so there is no
observed pose anywhere in this protein to check a docked one against — see
`docking_calibration.target_is_calibrated`. The setup is calibrated (0.37 Å
redocking benzamidine into trypsin); the target is not.

Usage:
    python scripts/run_docking_null.py [--entry 7WLT] [--ligand Yoda1]
                                       [--top 10] [--out <json>]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from piezo1.analysis.docking import (Unavailable, box_for_pocket, dock,
                                     ligand_sdf, prepare_ligand,
                                     prepare_receptor, toolchain,
                                     toolchain_available)
from piezo1.analysis.docking_calibration import target_is_calibrated
from piezo1.analysis.druggability import chosen_detection_settings
from piezo1.analysis.pockets import find_pockets
from piezo1.config import STRUCTURE_DIR
from piezo1.core.structure import Structure
from piezo1.parameters import PARAMETERS as _P
from piezo1.structure.frame import standardise


def _volume(pocket) -> float:
    return float(np.prod(box_for_pocket(pocket).size))


def matched(pockets, chosen, n_draw, rng, key=_volume):
    """Cavities matched to the candidates on ``key``, drawn without replacement.

    **Matched on box volume, not on sphere count.** The first version of this
    matched sphere count, and it did not work: the candidates' boxes came out
    45% larger than the nulls' (36,028 against 24,797 A^3), box volume predicts
    affinity here at rho = -0.41, and the groups barely overlapped on it — so
    the separation it reported at p = 0.000 was not something a rank-space
    partial could be trusted to remove. Volume is what a docking score actually
    responds to, so volume is what the null holds fixed.

    Each draw takes the unused pocket nearest the target value, so the pool is
    never exhausted silently: if fewer than ``n_draw`` come back, the pool
    really was that small, and the caller prints the count.
    """
    taken = {p.index for p in chosen}
    pool = [p for p in pockets if p.index not in taken]
    values = np.array([key(p) for p in pool], dtype=float)
    targets = rng.choice([key(p) for p in chosen], size=n_draw)
    out: list = []
    used: set = set()
    for want in targets:
        order = np.argsort(np.abs(values - want))
        for position in order:
            index = pool[int(position)].index
            if index not in used:
                used.add(index)
                out.append(pool[int(position)])
                break
        else:                                   # pragma: no cover — pool empty
            break
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", default="7WLT")
    parser.add_argument("--ligand", default="Yoda1")
    parser.add_argument("--top", type=int, default=10)
    parser.add_argument("--out", default=None)
    # Not a registered parameter: only this script reads it, and a number in
    # the parameters dialog that no package code resolves is worse than an
    # honest default here -- it would carry a unit and a citation, an override
    # on it would be recorded, and reports would fly the non-default banner
    # while nothing moved. `test_no_registered_parameter_is_read_by_nothing`
    # is the guard that caught exactly that.
    parser.add_argument("--n-null", type=int, default=30,
                        help="size-matched comparison cavities per run; 30 "
                             "keeps the null's spread small enough to see a "
                             "real separation while staying affordable, since "
                             "each cavity is a full Vina run")
    args = parser.parse_args()

    refusal = toolchain_available()
    if refusal is not None:
        print("REFUSED:", refusal.reason)
        return 1
    print("toolchain:", ", ".join(f"{k} {v}" for k, v in
                                  sorted(toolchain().items())))

    calibrated, why = target_is_calibrated()
    print(f"target calibrated: {calibrated}\n  {why}\n")

    path = STRUCTURE_DIR / f"{args.entry}.cif"
    if not path.exists():
        print(f"REFUSED: {path} is absent; run `python -m piezo1.io.fetch`")
        return 1
    structure, _frame = standardise(Structure.from_file(path))
    print(f"{args.entry}: {structure.n_atoms} atoms, canonically framed")

    settings = chosen_detection_settings()
    print("detection settings (benchmark-chosen):",
          {k: v for k, v in settings.items() if not k.startswith("det_")})
    # The cap matters and is easy to miss: `find_pockets` defaults to 30, and
    # the registry's rows come from `site_survey`, which raises it to
    # `calibration.max_pockets_reported`. Run at the default and the null has
    # 20 cavities to draw from instead of ~550, which is how the first attempt
    # here came to report a volume-matched comparison that had matched nothing.
    cap = int(_P.value("calibration.max_pockets_reported"))
    started = time.time()
    pockets = find_pockets(structure, **{"max_pockets": cap, **settings})
    print(f"{len(pockets)} pockets in {time.time() - started:.0f} s")

    # The registry's basis IS the detector's own order -- `RANKING_BASIS` --
    # because the shape score lost to it on all four benchmark entries. Taking
    # the top rows by that order is taking the registry's own candidates.
    candidates = list(pockets[:args.top])
    rng = np.random.default_rng(int(_P.value("docking.seed")))
    nulls = matched(pockets, candidates, args.n_null, rng)
    print(f"{len(candidates)} candidates, {len(nulls)} volume-matched nulls")
    print("  candidate box volumes: "
          f"{np.median([_volume(p) for p in candidates]):.0f} A^3 median")
    print("  null box volumes     : "
          f"{np.median([_volume(p) for p in nulls]):.0f} A^3 median")

    sdf = ligand_sdf(args.ligand)
    if isinstance(sdf, Unavailable):
        print("REFUSED:", sdf.reason)
        return 1
    work = Path("data") / "docking" / f"{args.entry}_{args.ligand}"
    work.mkdir(parents=True, exist_ok=True)
    ligand = prepare_ligand(sdf, work / "ligand.pdbqt")
    if isinstance(ligand, Unavailable):
        print("REFUSED:", ligand.reason)
        return 1
    print(f"ligand: {sdf.name}")

    # The receptor is prepared once. Only the box moves between runs, so a
    # per-cavity preparation would add minutes per cavity and change nothing.
    receptor = prepare_receptor(structure, work, box_for_pocket(candidates[0]))
    if isinstance(receptor, Unavailable):
        print("REFUSED:", receptor.reason)
        return 1
    print(f"receptor: {receptor.name}\n")

    rows = []
    for group, group_pockets in (("candidate", candidates), ("null", nulls)):
        for pocket in group_pockets:
            box = box_for_pocket(pocket)
            volume = float(np.prod(box.size))
            started = time.time()
            run = dock(receptor, ligand, box)
            if isinstance(run, Unavailable):
                print(f"  {group} pocket {pocket.index}: REFUSED "
                      f"{run.reason[:80]}")
                rows.append(dict(group=group, pocket=int(pocket.index),
                                 n_spheres=int(pocket.n_spheres),
                                 box_volume_A3=volume, affinity=None,
                                 refusal=run.reason))
                continue
            rows.append(dict(group=group, pocket=int(pocket.index),
                             n_spheres=int(pocket.n_spheres),
                             box_volume_A3=volume, affinity=run.best,
                             refusal=None))
            print(f"  {group:9s} pocket {pocket.index:4d}  "
                  f"{pocket.n_spheres:4d} spheres  box {volume:9.0f} A^3  "
                  f"{run.best:7.2f} kcal/mol  ({time.time() - started:.0f} s)")

    scored = {g: np.array([r["affinity"] for r in rows
                           if r["group"] == g and r["affinity"] is not None])
              for g in ("candidate", "null")}
    summary: dict = {"entry": args.entry, "ligand": args.ligand,
                     "target_calibrated": calibrated,
                     "why_not_calibrated": why, "rows": rows}
    print()
    for group, values in scored.items():
        if len(values):
            print(f"{group:9s} n={len(values):3d}  best {values.min():.2f}  "
                  f"median {np.median(values):.2f}  "
                  f"mean {values.mean():.2f} +- {values.std(ddof=1):.2f}")
            summary[group] = dict(n=int(len(values)), best=float(values.min()),
                                  median=float(np.median(values)),
                                  mean=float(values.mean()),
                                  sd=float(values.std(ddof=1)))

    if len(scored["candidate"]) and len(scored["null"]):
        # Exact one-sided permutation test on the mean difference. More
        # negative is better, so the hypothesis is candidate < null.
        # `validation.permutation_test` is the project's own, with the
        # (r+1)/(n+1) convention and a calibration against exhaustive
        # enumeration. A second implementation here could disagree with it.
        from piezo1.analysis.validation import permutation_test

        result = permutation_test(scored["candidate"], scored["null"],
                                  alternative="less",
                                  seed=int(_P.value("docking.seed")))
        print(f"\ncandidate - null = {result.observed:+.2f} kcal/mol, "
              f"one-sided permutation p = {result.p_value:.3f}")
        summary["difference"] = float(result.observed)
        summary["p_one_sided"] = float(result.p_value)
        # Box volume is the confound the matching exists to remove: report
        # whether it survived, rather than asserting that it did.
        va = np.array([r["box_volume_A3"] for r in rows
                       if r["group"] == "candidate" and r["affinity"]])
        vb = np.array([r["box_volume_A3"] for r in rows
                       if r["group"] == "null" and r["affinity"]])
        print(f"box volume: candidate median {np.median(va):.0f} A^3, "
              f"null median {np.median(vb):.0f} A^3")
        summary["box_volume_median"] = [float(np.median(va)),
                                        float(np.median(vb))]

    out = Path(args.out) if args.out else work / "null.json"
    out.write_text(json.dumps(summary, indent=2))
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
