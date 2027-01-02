"""Joining two entries that number the same residue differently.

Residue number is the join key every residue-keyed comparison in this project
uses, and it is only valid inside one numbering system. Mouse Piezo1 against
human PIEZO1 numbers the same position differently, so joining them on the
deposited numbers pairs residues that are not the same residue: on 7WLT against
8YEZ, chain A, that join pairs 1,109 C-alphas of which **189 (17.0 %) are even
the same amino acid**, and fits them at 21.32 Å. Until now the only honest
answer available in the viewer was to refuse, leaving shape alone
(:mod:`piezo1.structure.align`) as the way to overlay such a pair.

This module supplies the other answer: **pair the residues through a real
global alignment of the two reference sequences, and join on that.** The same
7WLT-8YEZ pair then gives 1,162 C-alphas, 1,067 of them (91.8 %) the same amino
acid, fitted at 4.14 Å.

Three things keep it honest.

**The alignment is not ours and not new.** It is
:func:`piezo1.core.sequence.numbering_map_for`, the one way into a numbering map
in this project: the committed human↔mouse cache for that pair, and
:meth:`piezo1.core.sequence.NumberingMap.from_sequences` over the committed
reference sequences for every other. The core fit's ``correspondence()`` asks
the same function, so there is one alignment and one place for it to be wrong.

**Which protein and which numbering each entry is in is measured, not read off
a registry field.** :func:`piezo1.core.numbering_check.identify_numbering`
scores the deposited residues against every committed reference; a pair where
either entry is not confidently in a canonical numbering is refused, because a
splice isoform numbered in its own coordinates would otherwise be mapped as if
it were the canonical sequence.

**The agreement is reported, not assumed.** An alignment always returns an
answer. The fraction of paired positions that are the same amino acid is the
reader's check on whether the answer means anything: it runs near the global
sequence identity when the map is right, and collapses when it is not.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..core.numbering_check import identify_numbering
from ..core.structure import AA3TO1, Structure
from ..parameters import PARAMETERS as _P

__all__ = ["AlignedJoin", "JoinRefusal", "aligned_join"]


@dataclass(frozen=True)
class JoinRefusal:
    """Why these two entries cannot be joined on an alignment."""

    reason: str

    def __bool__(self) -> bool:
        return False


@dataclass(frozen=True)
class AlignedJoin:
    """Paired residue numbers for two entries, and how much they agree."""

    target_numbering: str
    mobile_numbering: str
    target_chain: str
    mobile_chain: str
    #: ``(target residue, mobile residue)``, ascending by target residue.
    pairs: tuple[tuple[int, int], ...]
    #: How many pairs are the same amino acid in both entries.
    same_residue: int
    #: Identity of the whole-sequence alignment the map came from.
    map_identity: float
    #: Aligned length and gap count of that alignment.
    aligned_length: int
    gaps: int
    #: How many pairs carry different numbers in the two files, and the range
    #: of target-minus-mobile over the pairs.
    renumbered: int
    offset_range: tuple[int, int]

    def __bool__(self) -> bool:
        return True

    @property
    def n_pairs(self) -> int:
        return len(self.pairs)

    @property
    def agreement(self) -> float:
        """Fraction of paired positions that are the same amino acid."""
        return self.same_residue / self.n_pairs if self.pairs else 0.0

    @property
    def cross_numbering(self) -> bool:
        return self.target_numbering != self.mobile_numbering

    def target_residues(self) -> list[int]:
        return [t for t, _ in self.pairs]

    def mobile_residues(self) -> list[int]:
        return [m for _, m in self.pairs]

    def summary(self) -> str:
        if not self.cross_numbering:
            return (f"both entries are {self.target_numbering}: "
                    f"{self.n_pairs} C-alphas joined on the deposited numbers")
        return (f"{self.mobile_numbering} to {self.target_numbering} by global "
                f"alignment ({self.map_identity:.3f} identity over "
                f"{self.aligned_length} positions, {self.gaps} gaps): "
                f"{self.n_pairs} C-alphas paired, {self.same_residue} of them "
                f"({100 * self.agreement:.1f} %) the same amino acid, "
                f"{self.renumbered} of them numbered differently in the two "
                f"files (offsets {self.offset_range[0]} to "
                f"{self.offset_range[1]})")


def _chain_table(structure: Structure, chain: str):
    """``{residue number: (xyz, one-letter code)}`` for one chain's C-alphas."""
    mask = structure.mask_ca() & (structure.chain == chain)
    return {int(r): (xyz, AA3TO1.get(str(name), "X"))
            for r, xyz, name in zip(structure.res_seq[mask],
                                    structure.xyz[mask],
                                    structure.res_name[mask])}


def _numbering_of(structure: Structure, label: str):
    """The entry's reference sequence, or a refusal naming what is wrong."""
    result = identify_numbering(structure)
    if result is None:
        return None, JoinRefusal(
            f"{label} could not be scored against any reference sequence, so "
            f"there is nothing to align its numbering to")
    if not getattr(result, "confident", False):
        detail = (result.splice.summary() if getattr(result, "splice", None)
                  else result.summary())
        return None, JoinRefusal(
            f"{label} is not in a canonical numbering — {detail} — so mapping "
            f"it through the canonical alignment would move every residue to "
            f"the wrong place")
    name = (getattr(result, "numbering", None)
            or getattr(result, "reference", None))
    if not name:
        return None, JoinRefusal(
            f"{label} was scored confidently but names no reference sequence, "
            f"so there is nothing to align its numbering to")
    return name, None


def aligned_join(target: Structure, mobile: Structure,
                 target_chain: str | None = None,
                 mobile_chain: str | None = None,
                 target_label: str = "the reference",
                 mobile_label: str = "the second entry"):
    """Pair two entries' C-alphas through an alignment of their references.

    Returns an :class:`AlignedJoin`, or a :class:`JoinRefusal` when either
    entry's numbering cannot be established or too few positions pair to fit
    anything. One chain of each, because a trimer aligned against a trimer
    returns one correspondence spanning three copies and reads as a
    protein-wide fit.
    """
    # `is not None`, not truthiness: a refusal is deliberately falsy so that
    # callers can write `if not join`, which makes `if refusal` silently skip
    # every refusal there is.
    target_numbering, refusal = _numbering_of(target, target_label)
    if refusal is not None:
        return refusal
    mobile_numbering, refusal = _numbering_of(mobile, mobile_label)
    if refusal is not None:
        return refusal

    t_chain = str(target_chain if target_chain is not None else target.chains[0])
    m_chain = str(mobile_chain if mobile_chain is not None else mobile.chains[0])
    t_table = _chain_table(target, t_chain)
    m_table = _chain_table(mobile, m_chain)

    if target_numbering == mobile_numbering:
        numbering = None
    else:
        from ..core.sequence import numbering_map_for
        numbering = numbering_map_for(mobile_numbering, target_numbering)

    pairs, same = [], 0
    for mob in sorted(m_table):
        # `convert` rather than `to_b`: the committed human↔mouse map is held
        # in one direction whichever way round it is asked for, and only the
        # map knows which of its two species the residue belongs to.
        tgt = mob if numbering is None else numbering.convert(
            mob, mobile_numbering)
        if tgt is None or tgt not in t_table:
            continue
        pairs.append((int(tgt), int(mob)))
        if t_table[int(tgt)][1] == m_table[mob][1]:
            same += 1
    pairs.sort()

    floor = int(_P.value("aligned_join.minimum_pairs"))
    if len(pairs) < floor:
        return JoinRefusal(
            f"only {len(pairs)} positions pair {mobile_numbering} with "
            f"{target_numbering} in what these two entries resolve, below the "
            f"{floor} a superposition needs")

    offsets = [t - m for t, m in pairs]
    identity = 1.0 if numbering is None else float(numbering.identity)
    aligned_length = 0 if numbering is None else int(numbering.aligned_length)
    gaps = 0 if numbering is None else int(numbering.gaps)
    return AlignedJoin(
        target_numbering=target_numbering, mobile_numbering=mobile_numbering,
        target_chain=t_chain, mobile_chain=m_chain,
        pairs=tuple(pairs), same_residue=same,
        map_identity=identity, aligned_length=aligned_length, gaps=gaps,
        renumbered=sum(1 for t, m in pairs if t != m),
        offset_range=(min(offsets), max(offsets)))


def paired_coordinates(target: Structure, mobile: Structure,
                       join: AlignedJoin) -> tuple[np.ndarray, np.ndarray]:
    """``(target C-alphas, mobile C-alphas)`` in the join's pair order."""
    t_table = _chain_table(target, join.target_chain)
    m_table = _chain_table(mobile, join.mobile_chain)
    return (np.array([t_table[t][0] for t, _ in join.pairs], dtype=float),
            np.array([m_table[m][0] for _, m in join.pairs], dtype=float))
