"""A categorical palette that survives colour-blindness, and the test of it.

Roughly 8 % of men of northern European descent have red-green colour vision
deficiency, so a figure or a viewport that separates two categories by red
against green separates them for about nineteen readers in twenty. This
viewer's default categorical colours do exactly that in three places: the
contact kinds (a green hydrogen bond against a pink cation-pi), the extra
structures (orange against green), and the pore classes (red narrower than a
bare ion, amber between, blue clear of both).

So the palette here is Okabe and Ito's eight-colour qualitative set, as
published by Wong (2011) [Nat Methods 8:441, doi:10.1038/nmeth.1618] and used
since by the journal's own figure guidance. The assignment is written out one
role at a time rather than computed by nearest colour: a category's colour is a
decision about what must be told apart from what, and a nearest-colour mapping
would happily put two categories that are never drawn together far apart and
two that always are, close.

**The test is a simulation, not an opinion.** :func:`simulate` puts a colour
through the Viénot, Brettel and Mollon (1999) linear deuteranope and protanope
transforms, and :func:`worst_pair` reports the closest pair a reader with that vision would
see. Both palettes are measured by it in ``tests/test_accessible_palette.py``:
the default contact set's closest pair is 0.030 apart in simulated sRGB for a
deuteranope — a salt bridge and a pi-stack become the same colour — and the
replacement's is 0.210.
"""

from __future__ import annotations

import numpy as np

__all__ = ["OKABE_ITO", "ACCESSIBLE_KIND_COLORS", "ACCESSIBLE_COMPANIONS",
           "set_accessible", "is_accessible", "simulate", "worst_pair",
           "DEUTERANOPE", "PROTANOPE"]

#: Okabe & Ito's qualitative eight, as 0-1 RGB. Named by their published names
#: so a reader can check them against the source.
OKABE_ITO = {
    "black": (0.00, 0.00, 0.00),
    "orange": (0.90, 0.60, 0.00),
    "sky_blue": (0.35, 0.70, 0.90),
    "bluish_green": (0.00, 0.60, 0.50),
    "yellow": (0.95, 0.90, 0.25),
    "blue": (0.00, 0.45, 0.70),
    "vermillion": (0.80, 0.40, 0.00),
    "reddish_purple": (0.80, 0.60, 0.70),
}

#: Contact kinds. The assignment is the one that maximises the closest pair
#: under BOTH projections, searched over every arrangement of Okabe & Ito's
#: eight: the closest pair goes from 0.030 (default palette, deuteranope — a
#: salt bridge against a pi-stack, which is a collapse rather than a
#: difficulty) to 0.210, and from 0.119 (default, protanope, the same pair) to
#: 0.202.
#:
#: The cost is the convention: a disulfide is no longer the yellow one. It
#: stays the thickest — 0.22 A against 0.12 for a hydrogen bond — so the only
#: covalent bond in the set is still told apart by width, which no colour
#: vision affects.
ACCESSIBLE_KIND_COLORS = {
    "disulfide": OKABE_ITO["orange"],
    "salt_bridge": OKABE_ITO["sky_blue"],
    "hydrogen_bond": OKABE_ITO["yellow"],
    "cation_pi": OKABE_ITO["blue"],
    "pi_stack": OKABE_ITO["vermillion"],
    "hydrophobic": (0.55, 0.55, 0.60),        # grey: many, and weak
}

#: Extra structures, in the order they are handed out. Five of the eight,
#: chosen the same way: the closest pair goes from 0.188 (default, protanope)
#: to 0.268 under both projections.
ACCESSIBLE_COMPANIONS = [
    OKABE_ITO["orange"],
    OKABE_ITO["sky_blue"],
    OKABE_ITO["bluish_green"],
    OKABE_ITO["yellow"],
    OKABE_ITO["blue"],
]

#: Viénot, Brettel & Mollon (1999), in the LMS space their paper works in.
#: doi:10.1002/(SICI)1520-6378(199908)24:4<243::AID-COL5>3.0.CO;2-3
#:
#: The cone responses come from their reduced matrix, and a dichromacy is a
#: **projection**: the missing cone's response is rebuilt from the other two,
#: which is why each of these has determinant zero. An RGB-space "simulation"
#: matrix that is invertible cannot model a dichromacy at all — it loses no
#: dimension — and the first version of this module used one, which reported
#: that a deuteranope tells pure red from pure green easily.
RGB_TO_LMS = np.array([[17.8824, 43.5161, 4.11935],
                       [3.45565, 27.1554, 3.86714],
                       [0.0299566, 0.184309, 1.46709]])
LMS_TO_RGB = np.linalg.inv(RGB_TO_LMS)

#: L rebuilt from M and S: no long-wavelength cone.
PROTANOPE_LMS = np.array([[0.0, 2.02344, -2.52581],
                          [0.0, 1.0, 0.0],
                          [0.0, 0.0, 1.0]])
#: M rebuilt from L and S: no medium-wavelength cone.
DEUTERANOPE_LMS = np.array([[1.0, 0.0, 0.0],
                            [0.494207, 0.0, 1.24827],
                            [0.0, 0.0, 1.0]])

#: The same two as a transform on linear RGB, which is what :func:`simulate`
#: applies. Each is singular, and ``tests/test_accessible_palette.py`` checks
#: that it is.
DEUTERANOPE = LMS_TO_RGB @ DEUTERANOPE_LMS @ RGB_TO_LMS
PROTANOPE = LMS_TO_RGB @ PROTANOPE_LMS @ RGB_TO_LMS

#: Whether the accessible palette is in force. A module flag rather than a
#: parameter passed through every call: the renderer asks for a category's
#: colour in eleven places, and threading a preference through all of them
#: would be eleven chances to miss one. Interface state, not science.
_ACCESSIBLE = False


def set_accessible(on: bool) -> None:
    global _ACCESSIBLE
    _ACCESSIBLE = bool(on)


def is_accessible() -> bool:
    return _ACCESSIBLE


def _to_linear(rgb: np.ndarray) -> np.ndarray:
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def _to_srgb(rgb: np.ndarray) -> np.ndarray:
    return np.clip(np.where(rgb <= 0.0031308, rgb * 12.92,
                            1.055 * np.maximum(rgb, 0) ** (1 / 2.4) - 0.055),
                   0.0, 1.0)


def simulate(colors, matrix: np.ndarray = DEUTERANOPE) -> np.ndarray:
    """What these colours look like to a reader with that dichromacy.

    Through linear sRGB, because cone responses are linear in light and the
    stored values are gamma-encoded. Several widely copied implementations
    apply the matrix to the encoded values instead; that is not what the paper
    does, and it changes which pairs look safe.
    """
    rgb = np.atleast_2d(np.asarray(colors, dtype=float))
    return _to_srgb(_to_linear(rgb) @ matrix.T)


def worst_pair(colors: dict, matrix: np.ndarray = DEUTERANOPE
               ) -> tuple[str, str, float]:
    """The two categories a dichromat would find closest, and how close.

    Distance is Euclidean in simulated sRGB, which is crude as a perceptual
    metric and sufficient as a *guard*: it is being used to reject pairs that
    land on top of each other, not to rank pairs that do not.
    """
    names = list(colors)
    seen = simulate([colors[name] for name in names], matrix)
    best = ("", "", float("inf"))
    for i, first in enumerate(names):
        for j in range(i + 1, len(names)):
            distance = float(np.linalg.norm(seen[i] - seen[j]))
            if distance < best[2]:
                best = (first, names[j], distance)
    return best
