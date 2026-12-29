"""What a deposited entry models at one residue -- read from coordinates only.

The F1715 pre-registration (``docs/PREREGISTRATION_SITES.md`` §1, §5.3) hangs
two things on the *atom list* of a residue and not on anything a detector
returns: the evaluability of a protomer (every shell residue must keep a side
chain) and the ``confounded`` tag on a supported verdict (the flattened entry
must model residue 1715's complete side chain in the protomers the verdict
rests on). Both are measurements of the deposited file, so they live here, in
a module that imports no detector and cannot be steered by a detection result.

Residue numbers are asked for in **human** numbering and located in the entry
through ``piezo1_numbering`` and ``core.sequence``; an entry whose numbering
cannot be read is **refused**, never read as human.
"""
from __future__ import annotations

import numpy as np

from ..core.numbering_check import piezo1_numbering
from ..core.sequence import human_to_mouse
from ..core.structure import Structure

__all__ = ["BACKBONE", "SIDE_CHAIN_ATOMS", "NumberingRefused", "locate_residue",
           "residue_atoms", "side_chain_complete", "has_side_chain",
           "side_chain_centroid", "confound_tag", "CONFOUNDED"]

BACKBONE = ("N", "CA", "C", "O", "OXT")
CONFOUNDED = "confounded"

#: Heavy side-chain atoms of each standard residue (IUPAC names). Chemistry,
#: not a tunable: the 'complete' side chain a modelled residue is held to.
SIDE_CHAIN_ATOMS: dict[str, tuple[str, ...]] = {
    "ALA": ("CB",), "ARG": ("CB", "CG", "CD", "NE", "CZ", "NH1", "NH2"),
    "ASN": ("CB", "CG", "OD1", "ND2"), "ASP": ("CB", "CG", "OD1", "OD2"),
    "CYS": ("CB", "SG"), "GLN": ("CB", "CG", "CD", "OE1", "NE2"),
    "GLU": ("CB", "CG", "CD", "OE1", "OE2"), "GLY": (),
    "HIS": ("CB", "CG", "ND1", "CD2", "CE1", "NE2"),
    "ILE": ("CB", "CG1", "CG2", "CD1"), "LEU": ("CB", "CG", "CD1", "CD2"),
    "LYS": ("CB", "CG", "CD", "CE", "NZ"), "MET": ("CB", "CG", "SD", "CE"),
    "PHE": ("CB", "CG", "CD1", "CD2", "CE1", "CE2", "CZ"),
    "PRO": ("CB", "CG", "CD"), "SER": ("CB", "OG"),
    "THR": ("CB", "OG1", "CG2"),
    "TRP": ("CB", "CG", "CD1", "CD2", "NE1", "CE2", "CE3", "CZ2", "CZ3", "CH2"),
    "TYR": ("CB", "CG", "CD1", "CD2", "CE1", "CE2", "CZ", "OH"),
    "VAL": ("CB", "CG1", "CG2"),
}


class NumberingRefused(ValueError):
    """The entry's numbering cannot be read, so a residue cannot be located."""


def locate_residue(structure: Structure, human_residue: int,
                   expect_name: str | None = None) -> int:
    """The number of human residue ``human_residue`` *in this entry's own
    numbering*, through ``core.sequence`` and never an offset.

    ``expect_name`` (three-letter) is checked against every protomer copy: a
    number that does not carry the amino acid the document names is in the
    wrong numbering or the wrong entry.
    """
    numbering = piezo1_numbering(structure)
    if numbering is None:
        raise NumberingRefused(
            f"{structure.name}: numbering cannot be read (paralogue, other "
            "species or splice-shifted); refusing rather than assuming human")
    number = human_residue if numbering == "human" else human_to_mouse(human_residue)
    if number is None:
        raise NumberingRefused(f"human {human_residue} has no {numbering} equivalent")
    if expect_name is not None:
        prot = structure.mask_protein() & ~structure.hetero & (structure.res_seq == number)
        names = set(structure.res_name[prot].tolist())
        if names != {expect_name}:
            raise NumberingRefused(
                f"{structure.name}: {numbering} {number} is {sorted(names)}, "
                f"not {expect_name}")
    return int(number)


def _mask(structure: Structure, chain: str, resnum: int) -> np.ndarray:
    return ((structure.chain == chain) & (structure.res_seq == resnum)
            & ~structure.hetero)


def residue_atoms(structure: Structure, chain: str, resnum: int) -> tuple[str, ...]:
    """Atom names modelled for one residue of one chain (empty = not modelled)."""
    return tuple(structure.atom_name[_mask(structure, chain, resnum)].tolist())


def _name(structure: Structure, chain: str, resnum: int) -> str | None:
    m = _mask(structure, chain, resnum)
    return str(structure.res_name[m][0]) if m.any() else None


def side_chain_complete(structure: Structure, chain: str, resnum: int) -> bool:
    """Is every heavy side-chain atom of this residue modelled?

    False when the residue is not modelled at all. Glycine has no side chain,
    so it is complete if modelled. An unknown residue name raises: a guess
    about what 'complete' means would be a silent answer.
    """
    name = _name(structure, chain, resnum)
    if name is None:
        return False
    if name not in SIDE_CHAIN_ATOMS:
        raise KeyError(f"no side-chain atom list for residue {name!r}")
    have = set(residue_atoms(structure, chain, resnum))
    return set(SIDE_CHAIN_ATOMS[name]) <= have


def has_side_chain(structure: Structure, chain: str, resnum: int) -> bool:
    """At least one side-chain heavy atom modelled (glycine exempt: True if
    modelled). The weaker test of §1.1 step 3, which CB alone satisfies."""
    name = _name(structure, chain, resnum)
    if name is None:
        return False
    if name == "GLY":
        return True
    return any(a not in BACKBONE for a in residue_atoms(structure, chain, resnum))


def side_chain_centroid(structure: Structure, chain: str, resnum: int
                        ) -> np.ndarray | None:
    """§1.1's definition: unweighted mean of every *modelled* heavy atom whose
    name is not N, CA, C or O. ``None`` when the residue has none (a glycine or
    an unmodelled residue), so a caller cannot use a missing centroid."""
    m = _mask(structure, chain, resnum) & ~np.isin(structure.atom_name,
                                                  list(BACKBONE))
    if not m.any():
        return None
    return structure.xyz[m].astype(np.float64).mean(axis=0)


def confound_tag(flattened: Structure, human_residue: int,
                 chains: list[str], expect_name: str | None = None) -> str | None:
    """``"confounded"`` when the flattened entry does not model residue
    ``human_residue``'s complete side chain in **any** of ``chains`` -- the
    protomers the verdict rests on -- else ``None``.

    Read from coordinates at the point the tag is applied (§5.3): not a
    constant, not a statement about 7WLU, and not a detection output. An
    empty ``chains`` raises, because a verdict resting on no protomer cannot
    be asked whether its protomers are complete.
    """
    if not chains:
        raise ValueError("no protomers named: the tag is about the protomers "
                         "the verdict rests on")
    number = locate_residue(flattened, human_residue, expect_name)
    complete = [side_chain_complete(flattened, ch, number) for ch in chains]
    return None if all(complete) else CONFOUNDED
