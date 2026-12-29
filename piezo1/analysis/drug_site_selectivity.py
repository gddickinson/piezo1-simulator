"""What a compound bound at a candidate site would meet in PIEZO2.

Split from ``drug_sites`` along a real seam: that module answers *what are the
candidates*; this answers *how much of each candidate's lining PIEZO2 kept*.
It is a property of the **lining's conservation**, never a measured property of
any compound: nothing here says a candidate is selective, and a compound that
bound there could still discriminate on residues this does not see.

Every lining position is carried through the global alignment and gated by
:mod:`alignment_windows`, the project's one instrument for "is the alignment in
register here". A position it cannot vouch for is **unreliable** (unread), not
divergent; a lining with too little readable returns ``None``, never a low
number that would read as "selective". The paralogue is never indexed by
residue number (no constant offset relates the two proteins).

**What is calibrated and what is not.** The mapping is calibrated: through the
alignment the inner helix is far more identical to PIEZO2 than the blade is,
and the same residue *numbers* give chance. The pocket-level ordering is **not
established**: over 7WLT's distinct candidate cavities, core-lined (n=5) beat
blade-lined (n=7) by +0.07 identity at exact permutation p = 0.29, recorded as
a null in the tests.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from ..core.numbering_check import reference_entry
from ..core.sequence import mouse_to_human
from ..parameters import PARAMETERS as _P
from .alignment_windows import alignment_windows
from .core_periphery import core_residues, periphery_residues

__all__ = ["LiningMapping", "map_lining", "selectivity_report"]

_PARALOGUE = "human_piezo2"

CAVEAT = (
    "Candidate site: this is the fraction of the lining that PIEZO2 kept "
    "through an alignment, over the positions where the alignment can be "
    "read. It is not a measured property of any compound; a compound could "
    "discriminate on residues this does not see, and the lining itself is "
    "geometric (a detected cavity, not an observed binding site).")


@dataclass(frozen=True)
class LiningMapping:
    """A lining carried into one paralogue; the counts are exhaustive."""

    target: str
    n_lining: int
    n_out_of_range: int      # outside the human sequence
    n_unaligned: int         # aligned to a gap
    n_unreliable: int        # aligned, but the window is not above chance
    n_identical: int
    n_different: int

    @property
    def n_reliable(self) -> int:
        return self.n_identical + self.n_different

    @property
    def readable(self) -> bool:
        return (self.n_lining > 0 and self.n_reliable > 0
                and self.n_reliable / self.n_lining
                >= _P.value("sites.min_scored_fraction"))

    @property
    def identity(self) -> float | None:
        return self.n_identical / self.n_reliable if self.readable else None

    @property
    def fraction_different(self) -> float | None:
        return self.n_different / self.n_reliable if self.readable else None


def map_lining(human_residues: Sequence[int],
               target: str = _PARALOGUE) -> LiningMapping:
    """Carry human-numbered ``human_residues`` into ``target`` through the
    alignment and classify each position. Never by residue number."""
    windows = alignment_windows(target)
    theirs = reference_entry(target)["sequence"]
    ours = reference_entry("human")["sequence"]
    min_z = _P.value("homology.min_z")
    out = unaligned = unreliable = same = differ = 0
    residues = [int(r) for r in human_residues]
    for r in residues:
        if not 1 <= r <= len(ours):
            out += 1
            continue
        mapped, score, _ = windows.at(r)
        if mapped is None:
            unaligned += 1
            continue
        z = (math.inf if windows.null_sd == 0
             else (score - windows.null_mean) / windows.null_sd)
        if z < min_z:
            unreliable += 1
        elif theirs[mapped - 1] == ours[r - 1]:
            same += 1
        else:
            differ += 1
    return LiningMapping(target, len(residues), out, unaligned, unreliable,
                         same, differ)


def _human(residues: Sequence[int], numbering: str) -> tuple[int, ...]:
    if numbering == "human":
        return tuple(int(r) for r in residues)
    if numbering == "mouse":
        return tuple(h for h in (mouse_to_human(int(r)) for r in residues)
                     if h is not None)
    raise ValueError(f"numbering {numbering!r} cannot be read; a candidate "
                     "is mapped only from human or mouse PIEZO1 numbers")


def _region(human: Sequence[int]) -> tuple[str, float, float]:
    """``(label, core fraction, blade fraction)`` over the human lining."""
    if not human:
        return "unknown", 0.0, 0.0
    core, blade = core_residues("human"), periphery_residues("human")
    fc = sum(r in core for r in human) / len(human)
    fb = sum(r in blade for r in human) / len(human)
    need = _P.value("sites.region_majority")
    label = "core" if fc >= need else "blade" if fb >= need else "mixed"
    return label, fc, fb


def selectivity_report(candidates):
    """One row per candidate, in the registry's order, of what PIEZO2 kept of
    its lining. A :class:`drug_sites.Refusal` is returned unchanged. A
    candidate whose numbering is neither human nor mouse raises."""
    if not isinstance(candidates, (list, tuple)):      # a Refusal
        return candidates
    rows = []
    for c in candidates:
        human = _human(c.residues, c.numbering)
        m = map_lining(human)
        region, fc, fb = _region(human)
        rows.append(dict(
            rank=c.rank, pocket_index=c.pocket_index, entry=c.entry,
            same_cavity_as=c.same_cavity_as, n_lining=m.n_lining,
            n_unaligned=m.n_unaligned + m.n_out_of_range,
            n_unreliable=m.n_unreliable, n_identical=m.n_identical,
            n_different=m.n_different, identity=m.identity,
            fraction_different=m.fraction_different, region=region,
            core_fraction=fc, blade_fraction=fb, caveat=CAVEAT))
    return rows
