"""What a representation looks like, as data: profiles, dimensions, presets.

Qt-free and GL-free. A :class:`CartoonSpec` says how a ribbon is shaped —
which cross-section, how wide, whether a helix is a ribbon, a coiled tube or
a rod — and an :class:`AtomSpec` says how atoms and bonds are sized. Both are
plain numbers so that a figure can be reproduced by writing them down.

The presets exist because people arrive from other software. A reader who
knows PIEZO1 through PyMOL pictures should be able to make this viewer draw
the molecule the way PyMOL would, and then change one thing at a time; the
same for ChimeraX, Mol* and Molecular Nodes. Each preset's dimensions come
from that program's own documented defaults where it publishes them, cited in
`DEFAULT_SOURCES`; where a program does not publish a number, the value here
is matched by eye against that program's output and says so.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

__all__ = ["CartoonSpec", "AtomSpec", "SurfaceSpec", "RenderPreset", "PRESETS",
           "PRESET_LABELS", "DEFAULT_SOURCES", "preset", "HELIX_MODES",
           "STRAND_MODES", "LOOP_MODES", "XSECTIONS", "SURFACE_KINDS",
           "SURFACE_FINISHES", "SHADING_MODES", "with_overrides"]


#: How a helix may be drawn.
#:
#: ``ribbon`` is the flat helical ribbon of PyMOL and ChimeraX; ``coil`` keeps
#: the raw C-alpha turns, which is what Saotome 2018 and most cryo-EM papers
#: draw; ``rod`` replaces each helix with a straight cylinder on its own axis,
#: the convention for showing which parts cross the membrane; ``tube`` draws it
#: at the loop's own radius, so secondary structure disappears entirely.
HELIX_MODES = (("ribbon", "Flat ribbon"), ("coil", "Coiled tube (paper style)"),
               ("rod", "Rod on the helix axis"), ("tube", "Plain tube"))

#: How a strand may be drawn: a flat arrow (the convention), a flat ribbon
#: with no head, or a plain tube.
STRAND_MODES = (("arrow", "Flat arrow"), ("ribbon", "Flat ribbon, no head"),
                ("tube", "Plain tube"))

#: How everything that is neither helix nor strand is drawn.
LOOP_MODES = (("tube", "Round tube"), ("thin", "Thin thread"))

#: The shape swept along the path. ``oval`` is an ellipse, ``rectangle`` a box
#: with sharp edges — PyMOL draws strands this way and ChimeraX makes it the
#: default for strands — and ``barbell`` a rectangle pinched in the middle,
#: ChimeraX's third option, which reads as two rails rather than a slab.
XSECTIONS = (("oval", "Oval"), ("rectangle", "Rectangle (sharp edges)"),
             ("barbell", "Barbell (pinched middle)"))


#: Which surface. The names are the field's own, as Li & Wei's review of
#: biomolecule visualisation lays them out [Curr Issues Mol Biol 46:1318]:
#: the van der Waals surface is the union of the atomic spheres; the
#: solvent-accessible surface (Lee & Richards) is that union grown by the
#: probe radius; the Gaussian surface (Blinn) smooths the spheres into a
#: density and takes an iso-contour, which is what a cryo-EM map looks like
#: and what makes a 57,000-atom trimer tractable here.
SURFACE_KINDS = (("gaussian", "Gaussian (smoothed, like a map)"),
                 ("vdw", "Van der Waals (union of atoms)"),
                 ("sas", "Solvent-accessible (1.4 A probe)"))

#: How a surface is drawn once it has been computed.
SURFACE_FINISHES = (("solid", "Solid"), ("mesh", "Mesh (wireframe)"),
                    ("dots", "Dots"))

#: How everything is lit. ``standard`` is this viewer's lit shading;
#: ``flat`` drops the specular and the rim and darkens the silhouette, the
#: illustrative look of Goodsell's Illustrate and of PDB-101 figures, which
#: prints well in black and white; ``matte`` keeps the shape cues and drops
#: the highlight, for a figure whose colours must be read as data.
SHADING_MODES = (("standard", "Lit (default)"), ("matte", "Matte, no highlight"),
                 ("flat", "Illustrative (flat with outlines)"))


@dataclass(frozen=True)
class CartoonSpec:
    """The shape of a cartoon, in Angstrom.

    Widths and thicknesses are **half**-dimensions, as the sweep uses them:
    a helix drawn at ``helix_width`` 1.1 is 2.2 Angstrom across. Other
    programs publish full widths, so the presets halve those numbers and say
    so in their note.
    """

    helix: str = "ribbon"
    strand: str = "arrow"
    loop: str = "tube"
    xsection: str = "oval"
    #: Cross-section of a strand, which is rectangular in both PyMOL and
    #: ChimeraX even when helices are oval. ``None`` means "the same as
    #: `xsection`".
    strand_xsection: str | None = "rectangle"
    helix_width: float = 1.30
    helix_thickness: float = 0.28
    strand_width: float = 1.25
    strand_thickness: float = 0.25
    loop_radius: float = 0.35
    #: Half-width of the arrowhead at its base, as a multiple of
    #: `strand_width`.
    arrow_scale: float = 1.9
    #: Residues the arrowhead occupies.
    arrow_residues: int = 2
    #: Radius of a helix drawn as a rod, and of a helix drawn as a coiled
    #: tube. The rod radius is the helix barrel; the coil radius is the
    #: thickness of the thread that traces the turns.
    rod_radius: float = 2.00
    coil_radius: float = 0.50
    #: Thickness of the middle of a barbell, as a fraction of the edge.
    barbell_factor: float = 0.50
    #: How many samples around an oval, and how many spline samples per
    #: residue. Quality against cost; nothing about shape.
    sides: int = 12
    subdivisions: int = 6
    #: How the flat face is turned. ``peptide`` orients it by the carbonyl
    #: oxygen of each residue, which is what makes a helix ribbon lie flat
    #: and a strand's faces agree with its neighbours in a sheet — the way
    #: every other viewer does it. ``transport`` carries an arbitrary frame
    #: along the path, which is what this viewer did before, and is the only
    #: option for a model with no backbone oxygens (a C-alpha-only file).
    orient: str = "peptide"
    #: How much of a helix's coil the swept path keeps, as a fraction of
    #: the real 3.3 A C-alpha radius. The ribbon's face follows the radius,
    #: so this sets how much the ribbon winds: 0.0 collapses the helix onto
    #: its axis and the ribbon twists in place, 1.0 follows the C-alphas and
    #: the ribbon's own width then exceeds the 5.4 A pitch, so consecutive
    #: turns cut through each other. About a third keeps the winding
    #: visible and the surface clean, which is where other viewers sit.
    helix_coil_fraction: float = 0.35
    #: Smoothing passes applied to a helix before the ribbon is swept.
    #: One keeps the coil and takes the jitter out, which is what every
    #: other viewer draws: a ribbon winding round the barrel once per 3.6
    #: residues. Four flattens the helix onto its own axis, which is what
    #: this project drew until the frames were built properly. Zero leaves
    #: the raw trace, as `helix="coil"` does.
    helix_smoothing: int = 2
    #: Putty, the MolMol "sausage" and PyMOL "putty" convention: the tube's
    #: radius carries a per-atom quantity — B-factor, pLDDT, anything the
    #: view is colouring by — so uncertainty is a thickness and not only a
    #: colour. ``False`` keeps every radius the same. The two radii bound the
    #: scaling, in Angstrom.
    putty: bool = False
    putty_min: float = 0.25
    putty_max: float = 1.60

    def strand_section(self) -> str:
        return self.strand_xsection or self.xsection


@dataclass(frozen=True)
class AtomSpec:
    """How atoms and bonds are sized, in Angstrom or as a fraction of vdW."""

    #: Sphere radius as a fraction of the van der Waals radius, for the
    #: spheres style. 1.0 is CPK/space-filling.
    sphere_scale: float = 1.00
    #: Ball radius in ball-and-stick. Negative means "a fraction of the van
    #: der Waals radius" — ChimeraX sizes balls that way, PyMOL does not.
    ball_radius: float = 0.42
    ball_vdw_fraction: float = 0.0
    #: Bond cylinder radius in ball-and-stick, and in the sticks style where
    #: the joints are drawn at the same radius.
    bond_radius: float = 0.20
    stick_radius: float = 0.28
    #: Side-chain sticks in a figure panel are thinner than licorice ones:
    #: a published panel draws eight or ten of them over a cartoon, and at
    #: the licorice radius they fuse into one blob at print size.
    sidechain_radius: float = 0.17
    #: Line width in pixels for the lines style.
    line_width: float = 1.6
    #: Dot size in pixels for the dot-surface styles.
    dot_size: float = 2.0

    def ball_for(self, vdw):
        """Ball radii for these van der Waals radii."""
        if self.ball_vdw_fraction > 0.0:
            return vdw * self.ball_vdw_fraction
        return vdw * 0.0 + self.ball_radius


@dataclass(frozen=True)
class SurfaceSpec:
    """How a molecular surface is computed and drawn."""

    kind: str = "gaussian"
    finish: str = "solid"
    #: Grid spacing in Angstrom. The cost is cubic in this: 1.5 A over the
    #: PIEZO1 trimer is about 4 million voxels, 1.0 A about 13 million.
    grid: float = 1.5
    #: Iso-level of the Gaussian density, in units of the peak of one atom.
    level: float = 0.60
    #: Gaussian width as a multiple of the van der Waals radius.
    sigma_scale: float = 0.55
    #: Probe radius for the solvent-accessible surface, Angstrom. 1.4 is
    #: water, as Lee & Richards defined it.
    probe: float = 1.40
    #: How solid a solid surface is drawn; a surface encloses everything
    #: inside it, so the default lets the model show through.
    opacity: float = 0.85
    #: Dots per square Angstrom for the dot finish.
    dot_density: float = 0.8


@dataclass(frozen=True)
class RenderPreset:
    key: str
    label: str
    #: One sentence saying what this preset is for, shown in the chooser.
    note: str
    cartoon: CartoonSpec
    atoms: AtomSpec


#: Where each emulated program's numbers come from. Quoted in the chooser so
#: that "PyMOL-like" is a claim with a source rather than a resemblance.
DEFAULT_SOURCES = {
    "pymol": ("PyMOL's own defaults: cartoon_oval_length 1.2-1.35 and "
              "cartoon_oval_width 0.25 for helices, cartoon_rect_length 1.5 "
              "and cartoon_rect_width 0.4 for strands, cartoon_helix_radius "
              "2.0 for a helix drawn as a tube (PyMOLWiki settings pages, "
              "read 2026-12-31). Loop radius 0.2 is PyMOL's documented "
              "cartoon_loop_radius default, which the wiki page does not "
              "state; it is matched by eye here."),
    "chimerax": ("ChimeraX's initial cartoon style: width 2.0 A, thickness "
                 "0.4 A, strands rectangular, barbell middle 0.5 of the edge "
                 "(cartoon command documentation, read 2026-12-31). Width "
                 "and thickness there are full dimensions, halved here."),
    "molstar": ("Mol* draws helices and strands at one aspect ratio with a "
                "rounded profile. Mol* publishes no Angstrom defaults; these "
                "are matched by eye against its web viewer."),
    "blender": ("Molecular Nodes' ribbon, which is thicker and rounder than "
                "a journal cartoon because it is lit and shadowed. No "
                "published numbers; matched by eye."),
}


#: The atom sizes a preset keeps unless it says otherwise.
DEFAULT_ATOMS = AtomSpec()


def _preset(key, label, note, cartoon, atoms=None) -> RenderPreset:
    return RenderPreset(key=key, label=label, note=note, cartoon=cartoon,
                        atoms=atoms if atoms is not None else DEFAULT_ATOMS)


PRESETS: dict[str, RenderPreset] = {
    "viewer": _preset(
        "viewer", "This viewer (default)",
        "The shapes this project has always drawn, now oriented by the "
        "carbonyl oxygens.",
        CartoonSpec()),
    "pymol": _preset(
        "pymol", "PyMOL-like",
        "PyMOL's cartoon dimensions: oval helices, rectangular strands, thin "
        "loops.",
        CartoonSpec(xsection="oval", strand_xsection="rectangle",
                    helix_width=0.65, helix_thickness=0.125,
                    strand_width=0.75, strand_thickness=0.20,
                    loop_radius=0.20, rod_radius=2.00, arrow_scale=2.0),
        AtomSpec(sphere_scale=1.0, ball_radius=0.40, bond_radius=0.125,
                 stick_radius=0.125, line_width=1.0)),
    "chimerax": _preset(
        "chimerax", "ChimeraX-like",
        "ChimeraX's initial cartoon: 2.0 A wide, 0.4 A thick, rectangular "
        "strands, and balls sized from the van der Waals radius.",
        CartoonSpec(xsection="oval", strand_xsection="rectangle",
                    helix_width=1.00, helix_thickness=0.20,
                    strand_width=1.00, strand_thickness=0.20,
                    loop_radius=0.20, barbell_factor=0.50, arrow_scale=2.0),
        AtomSpec(sphere_scale=1.0, ball_vdw_fraction=0.30, bond_radius=0.16,
                 stick_radius=0.20)),
    "molstar": _preset(
        "molstar", "Mol*-like",
        "The rounded, even ribbon of the Mol* web viewer: oval throughout, "
        "no sharp edges.",
        CartoonSpec(xsection="oval", strand_xsection="oval",
                    helix_width=1.10, helix_thickness=0.30,
                    strand_width=1.10, strand_thickness=0.30,
                    loop_radius=0.30, arrow_scale=1.8, sides=16)),
    "blender": _preset(
        "blender", "Molecular Nodes-like",
        "Thicker and rounder than a journal cartoon, for a lit render.",
        CartoonSpec(xsection="oval", strand_xsection="oval",
                    helix_width=1.60, helix_thickness=0.55,
                    strand_width=1.50, strand_thickness=0.50,
                    loop_radius=0.55, arrow_scale=1.7, sides=16,
                    subdivisions=8),
        AtomSpec(sphere_scale=1.0, ball_radius=0.60, bond_radius=0.30,
                 stick_radius=0.35)),
    "paper": _preset(
        "paper", "Structure paper (coiled helices, flat arrows)",
        "What Saotome 2018 and most cryo-EM papers draw: the helix turns "
        "left in as a coiled tube, flat arrows for strands, tubes for loops.",
        CartoonSpec(helix="coil", strand="arrow", loop="tube",
                    xsection="oval", strand_xsection="rectangle",
                    coil_radius=0.50, strand_width=1.25,
                    strand_thickness=0.25, loop_radius=0.45,
                    arrow_scale=1.9)),
    "topology": _preset(
        "topology", "Rods and tubes (which parts cross the membrane)",
        "Every helix a rod on its own axis, everything else a tube: the "
        "shape to count transmembrane helices with.",
        CartoonSpec(helix="rod", strand="ribbon", loop="tube",
                    rod_radius=2.00, loop_radius=0.45,
                    strand_width=1.00, strand_thickness=0.25)),
}

#: (key, label) in menu order.
PRESET_LABELS = tuple((key, PRESETS[key].label) for key in
                      ("viewer", "paper", "pymol", "chimerax", "molstar",
                       "blender", "topology"))


def preset(key: str) -> RenderPreset:
    """The named preset, falling back to the viewer's own."""
    return PRESETS.get(key, PRESETS["viewer"])


def with_overrides(spec: CartoonSpec, **kwargs) -> CartoonSpec:
    """A copy of ``spec`` with these fields changed."""
    return replace(spec, **kwargs)
