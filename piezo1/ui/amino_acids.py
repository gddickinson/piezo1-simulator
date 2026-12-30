"""The twenty amino acids, their codes, class, hydropathy and colour.

A reference chart for a reader who meets "L1342P" or a gold-painted residue
and wants to know what it is. Everything measurable here is *derived from the
tables the rest of the viewer already uses* — `AA3TO1` for the codes,
`KYTE_DOOLITTLE` for the hydropathy, `RESIDUE_CLASSES` and `RESIDUE_COLORS`
for the class and the colour on screen — so the chart cannot tell the reader
one thing while the model shows another. Only the full names and the one-line
notes are written here, and neither is a measurement.

Qt-free: the dialog that draws it lives in `amino_acid_dialog`.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["AminoAcid", "AMINO_ACIDS", "rows", "CLASS_ORDER", "CLASS_NOTES"]


@dataclass(frozen=True)
class AminoAcid:
    one: str
    three: str
    name: str
    klass: str
    hydropathy: float
    colour: tuple[float, float, float]
    note: str


#: Classes in the order a reader meets them, hydrophobic first because that
#: is the division the membrane makes.
CLASS_ORDER = ("hydrophobic", "polar", "acidic", "basic", "special")

CLASS_NOTES = {
    "hydrophobic": "Apolar side chains. These line the membrane-facing "
                   "surface and pack the core.",
    "polar": "Uncharged but polar. They hydrogen-bond, and sit happily at "
             "the water interface.",
    "acidic": "Negatively charged at pH 7. In a pore they attract cations.",
    "basic": "Positively charged at pH 7. They attract anions and bind "
             "phosphates.",
    "special": "Neither class fits: their backbones behave unlike the rest.",
}

#: Full name and what the side chain does. Nomenclature and structural
#: description, not measured values — the numbers all come from the tables.
_NAMES_AND_NOTES = {
    "ALA": ("Alanine", "The smallest side chain after glycine: a single "
                       "methyl group. Common in helices."),
    "ARG": ("Arginine", "A long chain ending in a guanidinium group that "
                        "stays charged across the whole physiological range."),
    "ASN": ("Asparagine", "An amide; the usual attachment point for "
                          "N-linked glycans."),
    "ASP": ("Aspartate", "A short carboxylate. Lines cation pathways and "
                         "coordinates metals."),
    "CYS": ("Cysteine", "A thiol. Two of them can form a disulfide bond, "
                        "and it is the usual target of a labelling reagent."),
    "GLN": ("Glutamine", "Asparagine with one more carbon; an amide that "
                         "hydrogen-bonds without carrying charge."),
    "GLU": ("Glutamate", "A longer carboxylate than aspartate, reaching "
                         "further into a pore or a binding site."),
    "GLY": ("Glycine", "No side chain at all, so the backbone is far more "
                       "flexible: a hinge, and allowed where others are not."),
    "HIS": ("Histidine", "An imidazole that gains or loses a proton near "
                         "physiological pH, so its charge depends on where "
                         "it sits."),
    "ILE": ("Isoleucine", "A branched, strongly apolar side chain; branching "
                          "at the first carbon restricts the backbone."),
    "LEU": ("Leucine", "Branched and apolar, and the most common residue in "
                       "membrane-spanning helices."),
    "LYS": ("Lysine", "A long chain ending in an amine; the usual target of "
                      "an amine-reactive label."),
    "MET": ("Methionine", "A flexible thioether, and the residue every "
                          "protein starts with."),
    "PHE": ("Phenylalanine", "A plain aromatic ring; stacks against other "
                             "rings and packs the core."),
    "PRO": ("Proline", "Its side chain loops back to the backbone, which "
                       "rigidifies that point and kinks a helix."),
    "SER": ("Serine", "A small hydroxyl: a hydrogen bond donor, and a common "
                      "phosphorylation site."),
    "THR": ("Threonine", "A branched hydroxyl; like serine but bulkier, and "
                         "also phosphorylated."),
    "TRP": ("Tryptophan", "The largest side chain, an indole that sits by "
                          "preference at the membrane interface."),
    "TYR": ("Tyrosine", "An aromatic ring with a hydroxyl, so it both stacks "
                        "and hydrogen-bonds."),
    "VAL": ("Valine", "Branched and apolar, one carbon smaller than "
                      "isoleucine."),
}


def _build() -> tuple[AminoAcid, ...]:
    from ..analysis.hydropathy import KYTE_DOOLITTLE
    from ..core.structure import AA3TO1
    from ..render.colormaps import RESIDUE_CLASSES, RESIDUE_COLORS

    of_class = {three: klass for klass, members in RESIDUE_CLASSES.items()
                for three in members}
    out = []
    for three, (name, note) in sorted(_NAMES_AND_NOTES.items()):
        one = AA3TO1[three]
        out.append(AminoAcid(
            one=one, three=three, name=name, klass=of_class[three],
            hydropathy=float(KYTE_DOOLITTLE[one]),
            colour=tuple(RESIDUE_COLORS[three]), note=note))
    return tuple(out)


AMINO_ACIDS: tuple[AminoAcid, ...] = _build()


def rows() -> tuple[AminoAcid, ...]:
    """The twenty, grouped by class so like is compared with like."""
    return tuple(sorted(
        AMINO_ACIDS, key=lambda a: (CLASS_ORDER.index(a.klass), a.one)))
