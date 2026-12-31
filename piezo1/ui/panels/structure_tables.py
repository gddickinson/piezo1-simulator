"""The tables the structure panel is built from, and nothing that draws.

Separated when the panel passed the project's 500-line limit. These are
data — which filters exist, which styles and colour schemes the renderer
offers, what a colour mode means — and the panel is the widget that shows
them.
"""

from __future__ import annotations

from ...render.representations import LIGAND_STYLES, ColorBy
from ...render.representations import STYLE_LABELS as _STYLE_LABELS
from ...structure.full_length import DISPLAY_MODES as FILL_MODES

__all__ = ["FILTERS", "STYLE_LABELS", "COLOR_LABELS", "COLOR_NOTES",
           "FILL_MODES", "LIGAND_STYLES"]

#: The catalogue is 21 entries and one combo of 21 is a list to scroll, not a
#: choice to make. Each filter is a *field of the record*, and its options are
#: read from the data rather than written here — a new state or a second PIEZO2
#: entry appears in the box without anyone remembering to add it.
#:
#: ``protein`` is first because it is the one that changes what you are looking
#: at rather than which view of it: PIEZO2 is a different molecule, and it was
#: reachable only by knowing that 6KG7 is the one mouse entry that is not
#: PIEZO1.
FILTERS = (
    ("protein", "Protein", "PIEZO1 or the PIEZO2 paralogue (6KG7). Measured\n"
                           "from each file's own residue names, not curated."),
    ("species", "Species", "Which numbering the deposited residue numbers use.\n"
                           "The human↔mouse offset is not constant."),
    ("state", "State", "Curved, flattened, intermediate — or a fragment of\n"
                       "the molecule rather than the whole trimer."),
    ("gating", "Gating", "What the pore is doing. Every deposited human entry\n"
                         "is closed; 11ZC is the only possibly-open one."),
)

#: (label, Style) in menu order, from the Qt-free table that owns it, so
#: a style cannot exist in the renderer and be missing from this menu.
STYLE_LABELS = [(label, style) for style, label in _STYLE_LABELS]

#: What a mode's colours mean, where the colours alone do not say. Shown on
#: the entry itself: twenty residue colours need a key, and the five classes
#: are that key.
COLOR_NOTES = {
    "Residue type": (
        "Amino-acid identity. Hue gives the side-chain class — orange "
        "hydrophobic, green polar, red acidic, blue basic, purple glycine "
        "and proline — and the shade says which member of the class. "
        "Selenomethionine takes methionine's colour; anything that is not an "
        "amino acid is grey."),
}

COLOR_LABELS = [
    ("Domain", ColorBy.DOMAIN),
    ("Chain / protomer", ColorBy.CHAIN),
    ("Secondary structure", ColorBy.SECONDARY),
    ("B-factor", ColorBy.BFACTOR),
    ("AlphaFold pLDDT", ColorBy.PLDDT),
    ("Measured or predicted", ColorBy.PROVENANCE),
    ("Hydrophobicity (Kyte-Doolittle)", ColorBy.HYDROPHOBICITY),
    ("Residue type", ColorBy.RESIDUE),
    ("Element", ColorBy.ELEMENT),
    ("Computed value", ColorBy.VALUE),
    ("Uniform", ColorBy.UNIFORM),
]


