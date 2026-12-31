"""Which colour each atom takes, by scheme.

Split from :mod:`piezo1.render.representations` at the 500-line limit along
the seam that file already had: everything here answers "what colour", and
nothing here knows what shape anything is drawn as. The functions take a
view rather than being methods on one, because the tests — and the overlay
controllers — pass objects that merely look like a view.
"""

from __future__ import annotations

import numpy as np

from . import colormaps
from .representation_types import ColorBy

__all__ = ["SS_COLORS", "HETEROATOMS", "paint_heteroatoms", "scheme_colors"]


SS_COLORS = np.array([
    [0.55, 0.58, 0.66],   # coil
    [0.94, 0.42, 0.42],   # helix
    [0.98, 0.82, 0.35],   # strand
], dtype=np.float32)


#: Atoms that take their element colour when the toggle is on. Carbon is
#: deliberately absent: it is what carries the scheme.
HETEROATOMS = ("O", "N", "S", "P")


def paint_heteroatoms(view, colors: np.ndarray) -> np.ndarray:
    """Give O, N, S and P their element colours, leaving carbon alone."""
    element = np.asarray(view.structure.element)
    out = np.array(colors, dtype=np.float32, copy=True)
    table = view.structure.element_colors()
    for symbol in HETEROATOMS:
        where = element == symbol
        if where.any():
            out[where] = table[where]
    return out


def scheme_colors(view) -> np.ndarray:
    st = view.structure
    if view.color_by is ColorBy.DOMAIN:
        return colormaps.domain_colors(st, view._palette)
    if view.color_by is ColorBy.CHAIN:
        return colormaps.chain_colors(st)
    if view.color_by is ColorBy.BFACTOR:
        return colormaps.bfactor_colors(st)
    if view.color_by is ColorBy.PLDDT:
        return colormaps.plddt_colors(st)
    if view.color_by is ColorBy.PROVENANCE:
        return colormaps.provenance_colors(st)
    if view.color_by is ColorBy.HYDROPHOBICITY:
        return colormaps.hydrophobicity_colors(st)
    if view.color_by is ColorBy.ELEMENT:
        return st.element_colors()
    if view.color_by is ColorBy.RESIDUE:
        return colormaps.residue_colors(st)
    if view.color_by is ColorBy.POTENTIAL and view.values is not None:
        return colormaps.potential_colors(view.values)
    if view.color_by is ColorBy.CONSTRAINT and view.values is not None:
        return colormaps.constraint_colors(view.values)
    if view.color_by is ColorBy.VALUE and view.values is not None:
        return colormaps.value_colors(view.values)
    if view.color_by is ColorBy.SECONDARY:
        out = np.tile(SS_COLORS[0], (st.n_atoms, 1))
        for tr in view.traces:
            out[tr.indices] = SS_COLORS[tr.ss]
        return out
    return colormaps.uniform_color(st, view.uniform_color)
