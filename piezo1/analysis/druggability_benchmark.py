"""Does the druggability score put a known binding site near the top?

The analytic cases in ``druggability_cases`` separate on enclosure *whatever
the scorer is*, so passing them says little about a real protein. This module
is the check that can say something: run the scorer on the deposited complexes
Task 3a calibrated the detector against (none a PIEZO), find the pocket that
holds the bound ligand -- the one overlapping its atoms most, exactly as
``pocket_calibration.calibrate_detector`` does -- and report where the score
ranks it among all the pockets of that entry.

The ligand is HETATM and ``find_pockets`` never sees it, and the scorer reads
only the pocket's spheres and the protein's atoms, so the ligand is the
unseen answer. Three numbers per entry make the rank interpretable:
``rank`` (by score), ``detector_rank`` (the detector's own volume-times-burial
order, which already puts the site at 1-2) and ``expected_random_rank`` (half
the pockets), because a rank of 4 among 5 pockets and among 40 are not the
same finding. A scorer that ranks no better than the detector's own order has
added nothing.
"""

from __future__ import annotations

from typing import Mapping, Sequence

import numpy as np

from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from .druggability import druggability_score, rank_pockets
from .pocket_calibration import (BENCHMARK, _ligand_atoms, _load,
                                 ligand_overlap)
from .pockets import find_pockets

__all__ = ["site_rank", "benchmark_ranking"]


def site_rank(entry: str, ligand: str, settings: Mapping[str, float],
              structure: Structure | None = None) -> dict:
    """Where the score ranks the pocket holding ``ligand`` at ``settings``."""
    structure = structure if structure is not None else _load(entry)
    xyz, _ = _ligand_atoms(structure, ligand)
    pockets = find_pockets(structure, **{"max_pockets": int(_P.value(
        "calibration.max_pockets_reported")), **dict(settings)})
    overlaps = np.array([ligand_overlap(p, xyz) for p in pockets])
    site = pockets[int(np.argmax(overlaps))]
    ranked = rank_pockets(pockets, structure, settings)
    order = [s.pocket_index for s in ranked]
    mine = ranked[order.index(site.index)]
    return {"entry": entry, "ligand": ligand, "n_pockets": len(pockets),
            "n_scored": len(ranked), "site_overlap": float(overlaps.max()),
            "rank": order.index(site.index) + 1,
            "detector_rank": int(site.index),
            "expected_random_rank": (len(ranked) + 1) / 2.0,
            "site_score": mine.score, "site_enclosure": mine.enclosure,
            "site_hydrophobic": mine.hydrophobic_fraction,
            "best_score": ranked[0].score,
            "median_score": float(np.median([s.score for s in ranked])),
            "settings": dict(settings)}


def benchmark_ranking(settings: Mapping[str, float],
                      benchmark: Sequence[tuple[str, str]] | None = None
                      ) -> dict[str, dict]:
    """:func:`site_rank` over every benchmark complex."""
    benchmark = BENCHMARK if benchmark is None else benchmark
    return {entry: site_rank(entry, lig, settings) for entry, lig in benchmark}
