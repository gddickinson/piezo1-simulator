"""Cavity detection across the four deposited gating states.

Each entry is loaded, put in its canonical frame (``structure.frame``, so the
four are comparable and the cytosolic side is -z in all of them), run through
``find_pockets`` and scored by ``druggability.rank_pockets``. Two things travel
with every state, because the sweep is worthless without them:

* **coverage** -- how many residues the protomers model -- and
  **has_side_chains**, *measured from the atom names present* and not read from
  the registry. A cavity can appear in a state merely because less is resolved
  there, and 11ZC (backbone only) is the clear case.
* **the detector's own order** (``Pocket.index``) beside the score's. The score
  does not beat the detector's volume-times-burial order on the benchmark
  (``druggability.KNOWN_LIMITATIONS``), so the detector's rank is the shape
  baseline and the score is reported beside it, never in place of it. Rank 1
  is not a site.

This is **not** the pre-registered F1715 test. That test is defined by
``docs/PREREGISTRATION_SITES.md`` at registry defaults on a matched residue set
and lives in ``f1715_procedure``. The sweep here runs at the benchmark-chosen
settings the plan names (``druggability.chosen_detection_settings``, read from
a stored file that **raises** when absent or stale; the scan is never run
implicitly), so its F1715 numbers are a sensitivity of the same question to the
detector's settings and decide nothing.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Sequence

import numpy as np

from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from ..structure.frame import standardise
from ..structure.protomers import well_resolved_chains
from .druggability import (DruggabilityScore, chosen_detection_settings,
                           rank_pockets)
from .f1715_coverage import BACKBONE
from .f1715_procedure import load_entry
from .pockets import Pocket, find_pockets

__all__ = ["STATES", "STATE_LABELS", "StateSurvey", "survey_states",
           "pockets_contacting", "measured_coverage"]

#: curved, intermediate, intermediate-open, flattened (mouse entries, all in
#: mouse numbering -- a residue number is asked through ``locate_residue``).
STATES: tuple[str, ...] = ("7WLT", "8IXN", "8IXO", "7WLU")
STATE_LABELS = {"7WLT": "curved", "8IXN": "intermediate",
                "8IXO": "intermediate-open", "7WLU": "flattened"}


@dataclass
class StateSurvey:
    entry: str
    state: str
    scores: list[DruggabilityScore]
    pockets: list[Pocket]             # the detector's order (Pocket.index = rank)
    coverage: int                     # protein residues with a C-alpha, protomers
    has_side_chains: bool             # measured from atom names
    side_chain_fraction: float
    settings: dict = field(default_factory=dict)

    def score_rank(self, pocket_index: int) -> int | None:
        """1-based position of a pocket in the *score's* order, or None if the
        scorer refused it. Compare with ``pocket_index`` (the detector's rank)."""
        for r, s in enumerate(self.scores, start=1):
            if s.pocket_index == pocket_index:
                return r
        return None


def measured_coverage(s: Structure) -> tuple[int, float]:
    """(residues with a C-alpha in the protomer chains, fraction of non-glycine
    residues with any side-chain heavy atom). Both read off the atoms."""
    chains = well_resolved_chains(s)
    prot = s.mask_protein() & ~s.hetero & np.isin(s.chain, chains)
    n_ca = int((prot & s.mask_ca()).sum())
    keys = list(zip(s.chain[prot].tolist(), s.res_seq[prot].tolist()))
    names = s.res_name[prot]
    side = ~np.isin(s.atom_name[prot], list(BACKBONE))
    have: dict = {}
    gly: set = set()
    for k, nm, sc in zip(keys, names.tolist(), side.tolist()):
        have[k] = have.get(k, False) or sc
        if nm == "GLY":
            gly.add(k)
    pool = [k for k in have if k not in gly]
    frac = (sum(have[k] for k in pool) / len(pool)) if pool else 0.0
    return n_ca, float(frac)


def survey_states(entries: Sequence[str] = STATES,
                  settings: Mapping[str, float] | None = None
                  ) -> list[StateSurvey]:
    """Detect and score every entry in ``entries``, canonically framed.

    ``settings`` overrides the stored benchmark-chosen ones; with none given
    they are read (``RuntimeError`` if absent or stale -- see
    ``druggability.precompute_chosen_settings``, which is never called here).
    A *different* condition also raises ``RuntimeError``: the stored scan ran
    and **no setting recovers the benchmark** (``chosen_detection_settings()``
    returns ``None``). There are then no benchmark-chosen settings to run at,
    and falling back to registry defaults would present a default run as the
    sweep; pass ``settings`` explicitly to run at settings you name.
    """
    if settings:
        chosen = dict(settings)
    else:
        stored = chosen_detection_settings()
        if stored is None:
            raise RuntimeError(
                "the stored detection scan found no setting that recovers the "
                "benchmark, so there are no benchmark-chosen settings to "
                "survey at; pass settings explicitly")
        chosen = stored
    cap = int(_P.value("calibration.max_pockets_reported"))
    floor = _P.value("sites.min_side_chain_fraction")
    out = []
    for entry in entries:
        s, _ = standardise(load_entry(entry))
        n_ca, frac = measured_coverage(s)
        pockets = find_pockets(s, **{"max_pockets": cap, **chosen})
        out.append(StateSurvey(
            entry=entry, state=STATE_LABELS.get(entry, entry),
            scores=rank_pockets(pockets, s, chosen), pockets=pockets,
            coverage=n_ca, has_side_chains=frac >= floor,
            side_chain_fraction=frac, settings=chosen))
    return out


def pockets_contacting(survey: StateSurvey, residues: Sequence[int]
                       ) -> list[DruggabilityScore]:
    """Scored pockets whose lining includes any of ``residues`` -- numbers in
    **this entry's own numbering** (``f1715_coverage.locate_residue``), at the
    residue level: any chain. The per-protomer, atom-level contact of the
    pre-registration is ``f1715_procedure.pocket_contacts``."""
    want = {int(r) for r in residues}
    hit = {p.index for p in survey.pockets if want & set(p.residues)}
    return [s for s in survey.scores if s.pocket_index in hit]
