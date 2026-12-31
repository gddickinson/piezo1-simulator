"""The conventions a structure paper's figures are drawn in.

Saotome 2018 (Nature 554:481, PDB 6B3R) states that its figures were made
in PyMOL and UCSF Chimera, and every panel uses the same four conventions:

1. **One thing is coloured and the rest is ghost white.** Figure 1d colours
   one protomer by domain and leaves the other two white; Figures 3d and 4b–e
   colour two or three domains and ghost everything else. The ghost is not
   decoration — it is what makes a named helix findable in 31,000 atoms.
2. **Side chains, not atoms.** A handful of residues are drawn as sticks with
   their carbons in the domain's colour and their oxygens red and nitrogens
   blue, over a cartoon that shows no atoms at all.
3. **Every stick carries its name**, as one letter and a number: F2494, not
   "Phe 2494" and not "residue 2494".
4. **White background, black text.**

This module is the Qt-free half: the colours, the ghosting, the stick
colouring and the label text. :mod:`piezo1.render.view_figure` draws them and
:mod:`piezo1.ui.figure_controller` wires them to the window.

**Where the numbers come from.** The residue ranges are this project's own
curated `domains.json`, in whichever numbering the loaded entry uses — not
the paper's, except for the three Piezo repeats and the latch, which
`domains.json` does not carry and whose ranges are stated in the paper's own
Figure 1f (mouse numbering, converted like every other range). The colours
are read from the published panels: they are a match to a printed figure,
not a specification anybody published.
"""

from __future__ import annotations

import numpy as np

from ..core.structure import AA3TO1

__all__ = ["GHOST", "PAPER_BACKGROUND", "PAPER_INK", "STICK_ELEMENTS",
           "SAOTOME_COLOURS", "SAOTOME_EXTRA_RANGES", "SAOTOME_NAMES", "SAOTOME_SOURCE",
           "ghosted", "residue_label", "sidechain_mask", "stick_colors",
           "domain_label_colour"]


#: The pale grey everything unnamed is drawn in. Light enough to read as
#: "context" against white, dark enough to keep its silhouette in print.
GHOST = (0.86, 0.87, 0.89)

#: The figure background and the colour text is drawn in on it.
PAPER_BACKGROUND = (1.0, 1.0, 1.0)
PAPER_INK = (0, 0, 0)

#: Stick heteroatom colours, the PyMOL default the paper uses: oxygen red,
#: nitrogen blue, sulphur yellow, phosphorus orange. Carbon is absent
#: because carbon is what carries the domain's colour.
STICK_ELEMENTS = {
    "O": (0.90, 0.11, 0.11),
    "N": (0.14, 0.26, 0.85),
    "S": (0.95, 0.78, 0.18),
    "P": (0.95, 0.55, 0.16),
    "SE": (0.98, 0.48, 0.10),
}

#: Domain colours read off Saotome 2018's Figures 1d, 3a and 4a. The keys
#: are this project's own domain ids.
SAOTOME_COLOURS = {
    "inner_helix": (0.23, 0.29, 0.63),      # blue
    "outer_helix": (0.91, 0.15, 0.16),      # red
    "anchor": (0.13, 0.63, 0.29),           # green
    "beam": (0.10, 0.70, 0.70),             # teal
    "coiled_coil": (0.10, 0.70, 0.70),
    "latch": (0.96, 0.55, 0.12),            # orange
    "ctd": (0.55, 0.18, 0.62),              # purple
    "pore_extension": (0.55, 0.18, 0.62),
    "hairpin": (0.55, 0.18, 0.62),
    "cap": (0.93, 0.93, 0.95),              # white
    "clasp": (0.55, 0.35, 0.17),            # brown
    "repeat_a": (0.91, 0.88, 0.13),         # yellow
    "repeat_b": (0.66, 0.86, 0.80),         # pale mint
    "repeat_c": (0.94, 0.43, 0.70),         # pink
}

#: The words the paper's own panels write beside each domain. Shorter than
#: this project's curated names on purpose: Figure 1d writes "Cap", not
#: "Cap / C-terminal extracellular domain (CED)", and a rebuilt panel that
#: renames what it points at is a panel the reader has to translate. The
#: eleven here are the eleven Figure 1d labels; a domain absent from this
#: table is coloured but not named, as the paper leaves it.
SAOTOME_NAMES = {
    "inner_helix": "Inner helix",
    "outer_helix": "Outer helix",
    "anchor": "Anchor",
    "beam": "Beam",
    "latch": "Latch",
    "ctd": "CTD",
    "cap": "Cap",
    "clasp": "Clasp",
    "repeat_a": "Piezo repeat A",
    "repeat_b": "Piezo repeat B",
    "repeat_c": "Piezo repeat C",
}

#: Ranges the project's `domains.json` does not carry, stated in the paper's
#: own Figure 1f. Mouse numbering, as the paper's structure is mouse Piezo1.
SAOTOME_EXTRA_RANGES = {
    "repeat_a": (1957, 2105),
    "repeat_b": (1657, 1807),
    "repeat_c": (1137, 1299),
    "latch": (1403, 1417),
}

SAOTOME_SOURCE = (
    "Colours matched to Saotome et al. 2018 (Nature 554:481, PMID 29261642) "
    "Figures 1d, 3a and 4a; ranges from this project's curated domains.json "
    "except the three Piezo repeats and the latch, which that paper's "
    "Figure 1f states in mouse numbering"
)


def ghosted(colors: np.ndarray, keep: np.ndarray,
            ghost: tuple = GHOST) -> np.ndarray:
    """Pale grey everywhere `keep` is False, the given colours elsewhere.

    The one operation every panel of this paper performs, and the reason a
    figure of a 2,500-residue protein can be about four residues.
    """
    out = np.array(colors, dtype=np.float32, copy=True)
    keep = np.asarray(keep, dtype=bool)
    out[~keep] = np.asarray(ghost, dtype=np.float32)
    return out


def residue_label(res_name, res_seq: int) -> str:
    """The paper's own label format: one letter and the number, `F2494`.

    An unknown residue keeps its three-letter name rather than becoming X,
    because `X2494` says less than `MSE2494` and claims more.
    """
    name = str(res_name).strip().upper()
    one = AA3TO1.get(name)
    if one is None or one == "X":
        return f"{name.title()}{int(res_seq)}" if name else str(int(res_seq))
    return f"{one}{int(res_seq)}"


def sidechain_mask(structure, residues, chains=None,
                   with_ca: bool = True) -> np.ndarray:
    """Atoms of those residues that a stick panel draws.

    Side chain plus the alpha carbon, which is where the stick meets the
    ribbon; the rest of the backbone is already drawn as cartoon and a stick
    through it reads as a second copy of the chain.
    """
    res = np.asarray(sorted({int(r) for r in (residues or [])}), dtype=np.int64)
    if res.size == 0:
        return np.zeros(structure.n_atoms, dtype=bool)
    mask = np.isin(structure.res_seq, res) & ~structure.hetero
    if chains:
        mask &= np.isin(structure.chain, list(chains))
    backbone = np.isin(structure.atom_name, ("N", "C", "O", "OXT"))
    if not with_ca:
        backbone |= structure.atom_name == "CA"
    return mask & ~backbone


def stick_colors(structure, carbon: tuple, base: np.ndarray | None = None
                 ) -> np.ndarray:
    """Carbon in the given colour, heteroatoms by element, as PyMOL draws it.

    `base` supplies the colour of anything this does not name, so a caller
    that already has per-atom colours keeps them.
    """
    n = structure.n_atoms
    out = (np.tile(np.asarray(carbon, dtype=np.float32), (n, 1))
           if base is None else np.array(base, dtype=np.float32, copy=True))
    element = np.asarray(structure.element)
    if base is not None:
        out[element == "C"] = np.asarray(carbon, dtype=np.float32)
    for symbol, rgb in STICK_ELEMENTS.items():
        where = element == symbol
        if where.any():
            out[where] = np.asarray(rgb, dtype=np.float32)
    return out


def domain_label_colour(domain_id: str) -> tuple:
    """The colour a domain's own name is written in, as the paper writes it.

    The cap is the exception: it is drawn white and labelled in black, since
    white text on a white page is not a label.
    """
    rgb = SAOTOME_COLOURS.get(domain_id, (0.0, 0.0, 0.0))
    if sum(rgb) > 2.4:
        return (0.25, 0.25, 0.28)
    return rgb
