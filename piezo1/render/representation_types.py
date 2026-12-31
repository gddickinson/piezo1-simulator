"""The names of the representations: styles, colour schemes, their labels.

Qt-free and GL-free, and imported by both :mod:`piezo1.render.representations`
(which draws them) and :mod:`piezo1.render.color_scheme` (which colours them),
so neither has to import the other.
"""

from __future__ import annotations

from enum import Enum

__all__ = ["Style", "ColorBy", "STYLE_LABELS", "LIGAND_STYLES",
           "RIBBON_STYLES", "LINE_STYLES", "ATOM_STYLES", "BALL_RADIUS",
           "BOND_RADIUS", "STICK_RADIUS"]


#: Ball radius in ball-and-stick, Angstrom. Roughly a quarter of a carbon's
#: van der Waals radius, the usual convention.
BALL_RADIUS = 0.42
#: Bond cylinder radius in ball-and-stick, Angstrom.
BOND_RADIUS = 0.20
#: Radius for the sticks-only style, used for both the bonds and the joint
#: spheres at each atom so the two are indistinguishable.
STICK_RADIUS = 0.28


class Style(str, Enum):
    CARTOON = "cartoon"
    #: A tube that follows the C-alpha trace without smoothing the
    #: helices onto their axis, so each turn stays visible. This is how
    #: Saotome 2018 and most structure papers draw a cartoon; the
    #: flattened ribbon of CARTOON is the other convention, not the only
    #: one.
    COIL = "coil"
    TUBE = "tube"
    BACKBONE = "backbone"
    SPHERES = "spheres"
    BALLS = "balls"
    STICKS = "sticks"
    BALL_AND_STICK = "ball_and_stick"
    SURFACE_POINTS = "surface_points"
    #: Bonds as plain lines, PyMOL's "lines" and the oldest representation
    #: there is. Nothing is lit and nothing is ray-cast, so a whole trimer
    #: stays interactive where sticks would not.
    LINES = "lines"
    #: The C-alpha trace as line segments: the chain's path and nothing else.
    TRACE_LINES = "trace_lines"
    #: A tube whose radius carries a per-atom quantity — the MolMol
    #: "sausage" and PyMOL "putty" convention, where a thicker chain is a
    #: less certain position.
    PUTTY = "putty"
    #: A molecular surface, drawn solid, as a wireframe or as dots. Which
    #: surface and which finish are in `SurfaceSpec`, not here, because the
    #: three finishes are one computation seen three ways.
    SURFACE = "surface"


#: Every whole-model style with its menu label, in menu order. Here
#: rather than in the panel so the list has one home: the panel builds
#: its combo from this, and a style added to the enum without a label is
#: caught by a test instead of silently missing from the menu.
STYLE_LABELS = (
    (Style.CARTOON, "Cartoon (ribbons and arrows)"),
    (Style.COIL, "Coiled helices (paper style)"),
    (Style.TUBE, "Tube"),
    (Style.BACKBONE, "Backbone trace"),
    (Style.SPHERES, "Spheres (van der Waals)"),
    (Style.BALLS, "Balls"),
    (Style.STICKS, "Sticks"),
    (Style.BALL_AND_STICK, "Ball and stick"),
    (Style.LINES, "Lines (wireframe)"),
    (Style.TRACE_LINES, "C-alpha trace (lines)"),
    (Style.PUTTY, "Putty / sausage (thickness = uncertainty)"),
    (Style.SURFACE, "Molecular surface"),
)

#: Styles drawn from the chain trace rather than from atoms.
RIBBON_STYLES = frozenset({Style.CARTOON, Style.COIL, Style.TUBE,
                           Style.BACKBONE, Style.PUTTY})

#: Styles drawn as line segments rather than as solid geometry.
LINE_STYLES = frozenset({Style.LINES, Style.TRACE_LINES})

#: Styles built from the atom positions.
ATOM_STYLES = frozenset({Style.SPHERES, Style.BALLS, Style.STICKS,
                         Style.BALL_AND_STICK, Style.SURFACE_POINTS})

#: How resolved ligands and lipids may be drawn. A list of (key, label) rather
#: than a second Enum: these are variations on where `_build_ligands` puts its
#: radii, not styles of the whole model, and a key that fell out of this list
#: falls back to spheres rather than raising mid-frame.
LIGAND_STYLES = [
    ("spheres", "Spheres (van der Waals)"),
    ("balls", "Balls"),
    ("ball_and_stick", "Ball and stick"),
]


class ColorBy(str, Enum):
    DOMAIN = "domain"
    CHAIN = "chain"
    SECONDARY = "secondary"
    BFACTOR = "bfactor"
    PLDDT = "plddt"
    #: Measured or predicted, from the recorded seams and gaps. Separate from
    #: PLDDT because it answers a different question: pLDDT grades how sure
    #: AlphaFold is, and this says which atoms are AlphaFold's at all.
    PROVENANCE = "provenance"
    ELEMENT = "element"
    #: Amino-acid identity: hue by side-chain class, shade by which member.
    #: Separate from HYDROPHOBICITY, which grades one property on a ramp —
    #: this says which residue, so a glycine hinge or a charged cluster can be
    #: picked out by name rather than by score.
    RESIDUE = "residue"
    UNIFORM = "uniform"
    VALUE = "value"
    #: Kyte-Doolittle hydropathy on a *fixed* -4.5..+4.5 scale, for the same
    #: reason POTENTIAL is fixed: an auto-ranged hydropathy map cannot be
    #: compared with another structure or with a published panel.
    HYDROPHOBICITY = "hydrophobicity"
    #: Electrostatic potential, on a *fixed* diverging scale. Separate from
    #: VALUE because VALUE auto-ranges, and an auto-ranged potential map paints
    #: an almost-neutral surface as violently charged.
    POTENTIAL = "potential"
    #: Evolutionary constraint, on a *fixed* 0-1 scale. Separate from VALUE for
    #: the same reason POTENTIAL is — VALUE auto-ranges, and an auto-ranged
    #: constraint map cannot be compared between two entries that resolve
    #: different amounts of blade.
    CONSTRAINT = "constraint"


