"""Saotome 2018, Figures 1 and 2: architecture, domains and the blade.

Crop boxes were read off the published layout; recipes were tuned by putting
the rebuild beside the panel and turning the model until the two agreed, which
is the only way a claim of "the same view" can be made honestly. Each recipe's
`fidelity` says what still differs.

Residue numbers are the paper's own — mouse Piezo1, as deposited in 6B3R.
:mod:`piezo1.ui.panel_setup` converts them for an entry numbered otherwise.
"""

from __future__ import annotations

from .panels import CropBox, Panel, PanelRecipe

__all__ = ["ARCHITECTURE_PANELS"]

PAPER = "saotome2018"

#: Mouse numbering of the three Piezo repeats the paper colours in Fig 1d,
#: from its own Fig 1f schematic.
_REPEAT_A = "repeat_a"
_REPEAT_B = "repeat_b"
_REPEAT_C = "repeat_c"

ARCHITECTURE_PANELS = (
    Panel(
        key=f"{PAPER}.1a", paper=PAPER, figure="1", letter="a",
        label="Figure 1a",
        shows="Side view of the C3 cryo-EM map: modelled density green, "
              "unmodelled density yellow, and the detergent micelle as a "
              "transparent grey shell at a lower threshold, with a ~140 Å "
              "height bar.",
        crop=CropBox(2, 0.060, 0.060, 0.440, 0.250),
        recipe=PanelRecipe(
            view="side", frame="all", margin=1.18, style="surface",
            surface="molecular", surface_sigma=1.00, surface_level=0.30,
            colours="uniform", uniform_rgb=(0.29, 0.68, 0.68),
            background="white", caption="a",
            show=("density", "micelle"),
            marks=(("dimension", "Black", "~140 Å"),),
            labels=()),
        fidelity=(
            "With EMD-7042 open the viewer draws the map; with none it "
            "draws the model's own molecular surface in the teal the paper "
            "paints modelled density, which has the shape of the map but "
            "not its unmodelled lobes or its micelle. The paper's "
            "two-colour split is modelled against unmodelled density, which "
            "the viewer colours by distance to the nearest modelled atom "
            "rather than by the authors' own mask, so the boundary is ours. "
            "The micelle shell is the same map at 0.8 sigma."),
    ),
    Panel(
        key=f"{PAPER}.1b", paper=PAPER, figure="1", letter="b",
        label="Figure 1b",
        shows="The same map from outside the cell: the three-bladed "
              "propeller, ~200 Å across, with one blade ringed in red.",
        crop=CropBox(2, 0.370, 0.060, 0.600, 0.250),
        recipe=PanelRecipe(
            view="extracellular", frame="all", margin=1.15, style="surface",
            surface="molecular", surface_sigma=1.00, surface_level=0.30,
            colours="uniform", uniform_rgb=(0.29, 0.68, 0.68),
            background="white", caption="b",
            show=("density", "micelle"),
            marks=(("ellipse", "Red", ""), ("dimension", "Black", "~200 Å")),
            labels=()),
        fidelity=(
            "The same picture as panel a — map if one is open, the model's "
            "teal surface if not — seen down "
            "the three-fold axis. The red ring marking one propeller blade "
            "is placed on the selection, not traced from the paper."),
    ),
    Panel(
        key=f"{PAPER}.1c", paper=PAPER, figure="1", letter="c",
        label="Figure 1c",
        shows="Surface electrostatics of the core from the side, with dashed "
              "lines for the two membrane boundaries ~30 Å apart and a "
              "±20 k_BT/e colour bar.",
        crop=CropBox(2, 0.590, 0.060, 0.900, 0.250),
        recipe=PanelRecipe(
            view="side", frame="all", margin=1.12, style="surface",
            surface="molecular", surface_sigma=1.00, surface_level=0.30,
            colours="electrostatic",
            background="white", caption="c",
            marks=(("colourbar", "Black", ""),
                   ("dimension", "Black", "~30 Å")),
            labels=()),
        fidelity=(
            "The paper's potential is a Poisson-Boltzmann solution; the "
            "viewer's is a screened Coulomb sum over formal charges, on the "
            "same ±20 k_BT/e scale. Patterns agree where charges are dense "
            "and the two differ most inside clefts, where solvent screening "
            "is what a Poisson-Boltzmann solver is for."),
    ),
    Panel(
        key=f"{PAPER}.1d", paper=PAPER, figure="1", letter="d",
        label="Figure 1d",
        shows="Side view of the core in cartoon with every domain of one "
              "protomer in its own colour, the other two protomers white, "
              "and the membrane boundaries marked Out and In.",
        crop=CropBox(2, 0.060, 0.245, 0.420, 0.430),
        recipe=PanelRecipe(
            view="side", yaw=0.0, frame="all", margin=1.02,
            style="cartoon", preset="paper", colours="paper_domains",
            keep_chains=("A",), background="white", caption="d",
            marks=(("membrane", "Black", ""),),
            labels=()),
        fidelity=(
            "The paper colours one protomer and leaves the other two white; "
            "so does this, on chain A of 6B3R. Which protomer faces the "
            "reader is a free choice in a C3 trimer, so the blade that "
            "points right here need not be the one that points right in the "
            "paper. Domain names are written where the domain is, not on the "
            "paper's leader lines."),
    ),
    Panel(
        key=f"{PAPER}.1e", paper=PAPER, figure="1", letter="e",
        label="Figure 1e",
        shows="The same model from outside the cell with the cap removed, "
              "one protomer's Piezo repeats coloured, and a dotted ring "
              "around the swap between Piezo repeat A and the outer helix.",
        crop=CropBox(2, 0.390, 0.245, 0.600, 0.430),
        recipe=PanelRecipe(
            view="extracellular", frame="all", margin=1.06,
            style="cartoon", preset="paper", colours="paper_domains",
            keep_chains=("A",), hide=("cap",), label_domains=False,
            background="white", caption="e",
            marks=(("ellipse", "Black", ""),
                   ("text", "Black", "Central axis"),
                   ("arrow", "Black", "Domain swapping")),
            labels=()),
        fidelity=(
            "The cap is hidden and no domain is named, as the panel has "
            "it: 1e writes only Central axis and Domain swapping, and the "
            "eleven names that belong on 1d cover the swap they point at. "
            "The dotted ring is "
            "placed on the selected repeats rather than traced from the "
            "paper, and the arrow to the domain swap is ours."),
    ),
    Panel(
        key=f"{PAPER}.1f", paper=PAPER, figure="1", letter="f",
        label="Figure 1f",
        shows="Schematic of the domain order along the chain, with dotted "
              "lines for unresolved regions.",
        crop=CropBox(2, 0.590, 0.245, 0.950, 0.430),
        recipe=None,
        reason=("a drawing of the domain table, not a view of coordinates. "
                "The viewer draws the same information in the topology "
                "window (Ctrl+Shift+T), which is a different picture"),
        needs=("nothing: it is a schematic",),
    ),
    Panel(
        key=f"{PAPER}.2a", paper=PAPER, figure="2", letter="a",
        label="Figure 2a",
        shows="Side view of the blade-class-1 map with each domain segmented "
              "and coloured separately.",
        crop=CropBox(3, 0.055, 0.060, 0.275, 0.225),
        recipe=None,
        reason=("a segmented map of one classification state. This project "
                "holds deposited coordinates and the consensus map, not the "
                "authors' per-domain segmentation of the blade classes"),
        needs=("the blade-class-1 map", "the authors' segmentation masks"),
    ),
    Panel(
        key=f"{PAPER}.2b", paper=PAPER, figure="2", letter="b",
        label="Figure 2b",
        shows="The same map sliced and seen from outside, with the six Piezo "
              "repeats A-F and their membrane-parallel helices labelled.",
        crop=CropBox(3, 0.265, 0.060, 0.505, 0.225),
        recipe=None,
        reason=("the same segmented blade-class map as panel a, sliced along "
                "a plane the authors chose"),
        needs=("the blade-class-1 map", "the authors' segmentation masks"),
    ),
    Panel(
        key=f"{PAPER}.2c", paper=PAPER, figure="2", letter="c",
        label="Figure 2c",
        shows="Schematic of one Piezo repeat: four transmembrane helices and "
              "a cytosolic membrane-parallel helix.",
        crop=CropBox(3, 0.055, 0.225, 0.275, 0.375),
        recipe=None,
        reason=("a schematic of the repeat topology. The topology window "
                "draws the same arrangement from the curated domain table"),
        needs=("nothing: it is a schematic",),
    ),
    Panel(
        key=f"{PAPER}.2d", paper=PAPER, figure="2", letter="d",
        label="Figure 2d",
        shows="Piezo repeats A (yellow), B (cyan) and C (pink) superposed, "
              "showing that the blade is one fold repeated.",
        crop=CropBox(3, 0.265, 0.225, 0.505, 0.375),
        recipe=PanelRecipe(
            view="side", yaw=0.0,
            frame=f"domains:{_REPEAT_A},{_REPEAT_B},{_REPEAT_C}",
            margin=1.12, isolate=1.0, style="cartoon", preset="paper",
            colours="paper_domains", label_domains=False,
            keep_domains=(_REPEAT_A, _REPEAT_B, _REPEAT_C),
            keep_chains=("A",), background="white", caption="d",
            labels=()),
        fidelity=(
            "The paper superposes the three repeats on one another; this "
            "shows them where they sit in the model, in the paper's own "
            "three colours, so the shared fold is read across the blade "
            "rather than from an overlay. A superposition needs a fit this "
            "panel does not make."),
    ),
    Panel(
        key=f"{PAPER}.2e", paper=PAPER, figure="2", letter="e",
        label="Figure 2e",
        shows="Sagittal density slice of the transmembrane region for blade "
              "classes 1 and 2, with the beam's trajectory dotted and the "
              "repeats circled A-F.",
        crop=CropBox(3, 0.055, 0.375, 0.275, 0.525),
        recipe=None,
        reason=("two classification states of one particle set, one of which "
                "was never deposited as coordinates"),
        needs=("the blade-class-1 and class-2 maps",),
    ),
    Panel(
        key=f"{PAPER}.2f", paper=PAPER, figure="2", letter="f",
        label="Figure 2f",
        shows="Beam domains of both blade classes superposed on their maps, "
              "with the conserved A1316-G1319 pivot as spheres.",
        crop=CropBox(3, 0.265, 0.375, 0.505, 0.525),
        recipe=PanelRecipe(
            view="side", frame="residues:1300-1364", margin=1.18,
            isolate=1.0,
            style="cartoon", preset="paper", colours="paper_domains",
            keep_domains=("beam",), keep_chains=("A",),
            label_domains=False,
            sticks=(1316, 1317, 1318, 1319), stick_carbon="their own colour",
            labels=(1316, 1317, 1318, 1319),
            background="white", caption="f",
            marks=(("text", "Black", "Beam pivot"),)),
        fidelity=(
            "One class, not two: the second blade class is a map this "
            "project does not hold, so the panel's comparison cannot be "
            "made. What is shown is the deposited beam with the conserved "
            "A1316-S1317-R1318-G1319 motif at the pivot, which the paper "
            "draws as spheres and this draws as labelled sticks."),
    ),
)
