"""Idealised 3-D geometry for the twenty amino acids, Qt-free.

Reads `piezo1/resources/amino_acid_geometry.json`, which
`scripts/build_amino_acid_geometry.py` bakes from the PDB Chemical
Component Dictionary. These are the CCD's ideal coordinates for a free
amino acid, hydrogens included — not coordinates measured in any PIEZO1
entry, where a side chain is placed by refinement and no hydrogen is
modelled at all. The pop-up chart teaches what the residue *is*, so the
textbook molecule is the right one to draw.
"""

from __future__ import annotations

import functools
import json
import math
from dataclasses import dataclass

from ..config import RESOURCE_DIR
from ..core.structure import AA3TO1

__all__ = ["Atom", "Bond", "AminoAcidModel", "load_geometry", "geometry_for",
           "has_geometry", "provenance"]

_FILE = "amino_acid_geometry.json"


@dataclass(frozen=True)
class Atom:
    """One atom of the idealised residue."""

    name: str                      # the CCD atom_id, e.g. "CB", "OXT"
    element: str                   # "C", "N", "O", "S", "H"
    xyz: tuple[float, float, float]


@dataclass(frozen=True)
class Bond:
    """One bond, as indices into the model's atom list."""

    a: int
    b: int
    order: str                     # "sing", "doub", "trip"
    aromatic: bool

    @property
    def double(self) -> bool:
        """Whether to draw this bond as a double line."""
        return self.order == "doub" and not self.aromatic


@dataclass(frozen=True)
class AminoAcidModel:
    """One amino acid's atoms and bonds, centred on its heavy atoms."""

    code: str
    atoms: tuple[Atom, ...]
    bonds: tuple[Bond, ...]

    def heavy(self) -> tuple[Atom, ...]:
        return tuple(a for a in self.atoms if a.element != "H")

    def bond_length(self, bond: Bond) -> float:
        p, q = self.atoms[bond.a].xyz, self.atoms[bond.b].xyz
        return math.dist(p, q)

    def radius(self) -> float:
        """Distance from the centre to the furthest atom, for framing."""
        if not self.atoms:
            return 1.0
        return max(math.dist(a.xyz, (0.0, 0.0, 0.0)) for a in self.atoms)


@functools.lru_cache(maxsize=1)
def _payload() -> dict:
    path = RESOURCE_DIR / _FILE
    if not path.exists():                       # pragma: no cover - packaging
        raise FileNotFoundError(
            f"{path} is missing; rebuild it with "
            f"scripts/build_amino_acid_geometry.py")
    return json.loads(path.read_text())


def provenance() -> dict:
    """Where the coordinates came from, for anything that displays them."""
    return dict(_payload()["provenance"])


@functools.lru_cache(maxsize=1)
def load_geometry() -> dict[str, AminoAcidModel]:
    """Every residue, by three-letter code, centred on its heavy atoms."""
    out: dict[str, AminoAcidModel] = {}
    for code, entry in _payload()["residues"].items():
        atoms = [Atom(a["name"], a["element"], tuple(a["xyz"]))
                 for a in entry["atoms"]]
        # Centre on the heavy atoms: hydrogens would drag the centre
        # towards whichever end of the residue carries more of them.
        anchor = [a for a in atoms if a.element != "H"] or atoms
        cx, cy, cz = (sum(a.xyz[i] for a in anchor) / len(anchor)
                      for i in range(3))
        atoms = [Atom(a.name, a.element,
                      (a.xyz[0] - cx, a.xyz[1] - cy, a.xyz[2] - cz))
                 for a in atoms]
        bonds = [Bond(b["a"], b["b"], b["order"], bool(b["aromatic"]))
                 for b in entry["bonds"]]
        out[code] = AminoAcidModel(code, tuple(atoms), tuple(bonds))
    return out


@functools.lru_cache(maxsize=1)
def _one_to_three() -> dict[str, str]:
    """AA3TO1 inverted, so the one-letter codes come from one table."""
    return {one: three for three, one in AA3TO1.items()
            if three in load_geometry()}


def _normalise(code: str) -> str:
    code = (code or "").strip().upper()
    if len(code) == 1:
        return _one_to_three().get(code, code)
    return code


def has_geometry(code: str) -> bool:
    """Whether a one- or three-letter code names a residue we can draw."""
    return _normalise(code) in load_geometry()


def geometry_for(code: str) -> AminoAcidModel:
    """The model for a one- or three-letter code.

    Raises KeyError for anything else rather than returning a stand-in: a
    silently wrong molecule in a teaching chart is worse than no molecule.
    """
    key = _normalise(code)
    models = load_geometry()
    if key not in models:
        raise KeyError(f"no idealised geometry for {code!r}")
    return models[key]
