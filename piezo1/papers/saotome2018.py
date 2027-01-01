"""Saotome et al. 2018, figure by figure, with the coordinates in front of you.

*Structure of the mechanically activated ion channel Piezo1*, Nature
554:481-486, PDB 6B3R, EMD-7042. The first atomic model of the Piezo1 core:
three copies of residues 577-2546 of mouse Piezo1, at 3.8 Å, with the distal
blades too flexible to build.

Twelve figures are catalogued. The ones made of coordinates are rebuilt here
and their numbers recomputed; the ones made of micrographs, class averages,
FSC curves or patch-clamp traces are listed with what they would need, because
a catalogue that quietly skipped them would let a reader think the paper had
been covered.
"""

from __future__ import annotations

from ..render.viewpoints import axis_view
from . import saotome2018_measures as M
from .base import Paper, PaperFigure, Scene

__all__ = ["SAOTOME2018"]

ENTRY = "6B3R"
EM_ONLY = ("the electron density map and the particle images; this project "
           "holds deposited coordinates and computes from them")

FIGURES = (
    PaperFigure(
        key="1de", panel="saotome2018.1d", label="Figure 1d,e", status="recreated",
        title="The core is three copies of one 1,502-residue chain",
        shows="Side and top views of the Piezo1 core in cartoon, one colour "
              "per domain, with the cap removed in the top view to show the "
              "swap between Piezo repeat A and the outer helix.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    orientation=axis_view("side", distance=520.0),
                    fidelity=(
                        "The paper names this view: panel d is the side "
                        "view, so the camera looks across the membrane "
                        "plane with the extracellular side up, computed "
                        "from the canonical frame rather than matched by "
                        "eye. Panel e is the same model seen down the "
                        "axis, with the cap removed; this viewer shows "
                        "the cap. Colour and zoom are the viewer's."),
                    try_this="Turn it over and find the three-bladed "
                             "propeller the paper's title picture shows."),
        measure=M.architecture,
        body="""
<p>This is the figure the whole paper rests on: a propeller of three identical
blades around a central pore, built from a map at 3.8 Å.</p>
<p>The viewer colours by the same domain scheme the paper introduced — blade,
beam, anchor, cap, outer helix, inner helix, CTD — so every later figure can
be read against it.</p>"""),
    PaperFigure(
        key="1c", label="Figure 1c", status="analogue",
        title="The hydrophobic belt is a bent stripe, not a flat band",
        shows="Surface electrostatics of the core, with the bent hydrophobic "
              "stripe marking the transmembrane region and dotted lines for "
              "the two membrane boundaries.",
        scene=Scene(structure=ENTRY, style="spheres",
                    color_by="hydrophobicity",
                    show=("micelle",),
                    try_this="Turn the model side-on: the greasy belt curves, "
                             "which is the paper's whole point."),
        measure=M.hydrophobic_belt,
        body="""
<p>The paper's surface is coloured by electrostatic potential on a solvent
surface. The viewer colours <b>atoms</b> by Kyte–Doolittle hydropathy, which
is a different quantity: it answers "is this residue greasy", not "what is
the potential here".</p>
<p>The conclusion it supports is the same one, and it is the reason Piezo1
curves the membrane rather than sitting in it flat.</p>"""),
    PaperFigure(
        key="1f", label="Figure 1f", status="analogue",
        title="The domain order along the chain, as a diagram",
        shows="Schematic of the core's domain arrangement, with dotted lines "
              "for the regions the maps did not resolve.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    try_this="Press Ctrl+Shift+T for this project's topology "
                             "diagram, which draws the same thing from the "
                             "curated domain table."),
        measure=M.architecture,
        body="""
<p>A schematic is a drawing, not a measurement, so this cannot be
"reproduced" — but the same information is held here as a table of domain
boundaries, and the topology window draws it.</p>
<p>Where the paper's dotted lines are, this project's model has gaps, and the
Completeness selector decides whether AlphaFold fills them.</p>"""),
    PaperFigure(
        key="2d", panel="saotome2018.2d", label="Figure 2d", status="recreated",
        title="The blade is one four-helix unit, repeated",
        shows="Models of Piezo repeats A, B and C superposed, showing that "
              "the blade is built from one recurring fold.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    highlight_group="THU9", zoom=True, isolate=16.0,
                    try_this="Open [[Annotate ▸ Domains]] and "
                             "click THU7, THU8 and THU9 in turn."),
        measure=M.repeats,
        body="""
<p>Nine Piezo repeats make the blade, each four transmembrane helices plus a
membrane-parallel helix below them. The paper shows the three nearest the
pore superposed.</p>"""),
    PaperFigure(
        key="2abef", label="Figure 2a,b,e,f", status="not_recreatable",
        title="Two blade classes and the beam's pivot",
        shows="Segmented maps of two blade conformational classes, a sagittal "
              "density slice, and the beam domains of both classes superposed.",
        reason="two classification states of one particle set. One model was "
               "deposited; the second class exists as a map, and this project "
               "computes from coordinates",
        needs=("the blade-class maps", "the particle stack")),
    PaperFigure(
        key="2c", label="Figure 2c", status="analogue",
        title="One Piezo repeat: four transmembrane helices and a lever",
        shows="Schematic of the Piezo repeat topology.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    highlight_group="THU8", zoom=True, isolate=18.0,
                    try_this="Ctrl+Shift+T opens the topology diagram, where "
                             "each 4-TM unit can be boxed on its own."),
        measure=M.repeats,
        body="""
<p>The repeat is the unit of the whole protein: four membrane-crossing
helices, then a helix lying along the inner leaflet.</p>
<p>The viewer isolates one so the arrangement is visible without the other
eight in front of it.</p>"""),
    PaperFigure(
        key="3ab", panel="saotome2018.3a", label="Figure 3a,b", status="recreated",
        title="Ions reach the pore sideways, under the cap",
        shows="Cartoon of the channel with the pore surface and arrows for "
              "the lateral entryways beneath the cap.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    run="pore", show=("pore_surface",),
                    orientation=axis_view("side", distance=520.0),
                    fidelity=(
                        "The paper does not name the view. Its subject is "
                        "the lateral entryways beneath the cap, which can "
                        "only be seen across the membrane plane, so the "
                        "camera looks from the side with the "
                        "extracellular face up, computed from the "
                        "canonical frame. The angle is this project's "
                        "reading of the panel, not a measured match."),
                    try_this="Turn the model side-on and look for the gaps "
                             "between the cap and the membrane."),
        measure=M.pore_profile,
        body="""
<p>The pore does not open to the outside along the axis: the cap sits over
it, and the paper's arrows point at openings in the side.</p>
<p>The cyan surface is the pore this project measures, computed on these
coordinates.</p>"""),
    PaperFigure(
        key="3c", label="Figure 3c", status="recreated",
        title="The radius profile has two minima, not one",
        shows="Van der Waals radius of the pore against distance along the "
              "pore axis.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    run="pore", show=("pore_surface",),
                    try_this="Open [[Measure ▸ Pore profile]] to see the profile as "
                             "a plot, with the bottleneck marked."),
        measure=M.pore_profile,
        body="""
<p>This is the panel a reader checks first, and the one most easily
reproduced: a radius against a height, computed from the atoms.</p>"""),
    PaperFigure(
        key="3d", panel="saotome2018.3d", label="Figure 3d", status="recreated",
        title="The residues lining the path, and the plug that is not in the file",
        shows="Expanded view of the pore with its lining residues labelled, "
              "and the unassigned 'cytosolic plug' density below them.",
        scene=Scene(structure=ENTRY, style="sticks", color_by="element",
                    highlight_group="Pore-lining", zoom=True, isolate=14.0,
                    orientation=axis_view("side", distance=None),
                    fidelity=(
                        "The paper does not name the view. It stacks the "
                        "lining residues along the path and puts the "
                        "unassigned plug density below them, which is a "
                        "view across the membrane plane, so the camera "
                        "looks from the side with the extracellular face "
                        "up. The angle is this project's reading of the "
                        "panel, not a measured match; the plug is not in "
                        "the deposited file and so is not on screen."),
                    try_this="Switch Style to Cartoon: every one of these "
                             "side chains disappears."),
        measure=M.pore_lining,
        body="""
<p>The lining is what an ion touches. The paper labels each residue and shows
a lump of density below the gate that could not be assigned to any
sequence.</p>
<p>That lump is the honest limit of the figure: it is in the map and not in
the model, so nothing here can draw it.</p>"""),
    PaperFigure(
        key="3e", panel="saotome2018.3e", label="Figure 3e", status="recreated",
        title="M2493 and F2494 close the path to 4.3 Å",
        shows="Top-down view of the constriction formed by M2493 and F2494.",
        scene=Scene(structure=ENTRY, style="sticks", color_by="element",
                    highlight=(2493, 2494), zoom=True, isolate=12.0,
                    orientation=axis_view("extracellular", distance=None),
                    fidelity=(
                        "The paper names this view: top-down, so the "
                        "camera looks down the three-fold axis from the "
                        "extracellular side, computed from the canonical "
                        "frame. How far in it is cropped is the viewer's "
                        "choice, not the paper's."),
                    pairs=(("A/2494:CZ", "C/2494:CZ"),),
                    try_this="Look straight down the axis: the three "
                             "phenylalanines meet like an iris."),
        measure=M.inner_gate,
        published={"mutants": ("M2493A", "F2494A")},
        body="""
<p>Here is the gate itself, as side chains. The paper mutated both to alanine
and watched inactivation slow — structure first, then the experiment that
tests it.</p>"""),
    PaperFigure(
        key="3f", panel="saotome2018.3f", label="Figure 3f", status="recreated",
        title="A second constriction at P2536 and E2537, below the gate",
        shows="Top-down view of the cytosolic constriction formed by P2536 "
              "and E2537.",
        scene=Scene(structure=ENTRY, style="sticks", color_by="element",
                    highlight=(2536, 2537), zoom=True, isolate=12.0,
                    orientation=axis_view("extracellular", distance=None),
                    fidelity=(
                        "The paper names this view: top-down, so the "
                        "camera looks down the three-fold axis from the "
                        "extracellular side, computed from the canonical "
                        "frame. The constriction itself is cytosolic; "
                        "top-down is where it is seen from, not where it "
                        "sits."),
                    pairs=(("A/2537:OE1", "C/2537:OE1"),),
                    try_this="Follow the path down from the gate: an ion has "
                             "to pass both of these."),
        measure=M.cytosolic_gate,
        body="""
<p>A channel with two constrictions can be shut at either. This one is made
by a proline and a glutamate at the cytosolic mouth.</p>"""),
    PaperFigure(
        key="3ghi", label="Figure 3g-i", status="not_recreatable",
        title="Poking and stretch recordings of M2493A and F2494A",
        shows="Whole-cell indentation and stretch-activated currents for "
              "wild type and the two alanine mutants, with inactivation time "
              "constants.",
        reason="patch-clamp electrophysiology. This project holds no "
               "recordings and its gating model is fitted to published rates, "
               "so producing a trace would be reporting its own input",
        needs=("whole-cell patch clamp", "a cell")),
    PaperFigure(
        key="4bc", panel="saotome2018.4b", label="Figure 4b,c", status="recreated",
        title="The anchor holds the inner helix at 4.8 Å, across subunits",
        shows="Interdomain contacts of the anchor domain with the inner helix "
              "and the CTD, including E2133 and R2482.",
        scene=Scene(structure=ENTRY, style="sticks", color_by="element",
                    highlight=(2133, 2482), zoom=True, isolate=12.0,
                    pairs=(("A/2133:OE1", "C/2482:NH1"),),
                    try_this="Click each residue: the status bar names the "
                             "subunit, and they are not the same one."),
        measure=M.anchor_contact,
        published={"interaction": "electrostatic, E2133-R2482"},
        body="""
<p>This is the paper's mechanical hypothesis in one contact: the anchor, out
in the blade, grips the helix that lines the pore. Pull the blade and the
gate feels it.</p>
<p>Mutations at E2133 change single-channel conductance and selectivity in
earlier work, which is why the contact is worth a figure.</p>"""),
    PaperFigure(
        key="4d", panel="saotome2018.4d", label="Figure 4d and Extended Data Figure 6e,f",
        status="analogue",
        title="A lipid pocket between repeats B and C, with no lipid in the file",
        shows="A strong density peak read as a lipid head group, sandwiched "
              "between Piezo repeats B and C, with the side chains around it.",
        scene=Scene(structure=ENTRY, style="sticks", color_by="element",
                    highlight_group="THU8", zoom=True, isolate=14.0,
                    try_this="Load 7WLT instead: that entry has lipids built "
                             "into the model, so their contacts are "
                             "measurable."),
        measure=M.lipid_pocket,
        body="""
<p>The paper sees something in the density between two repeats and reads it
as a lipid head group. The pocket is in the coordinates; the lipid is
not.</p>
<p>This is the clearest case in the paper of a claim that lives in the map
rather than in the model, and the viewer says so rather than drawing a lipid
nobody deposited.</p>"""),
    PaperFigure(
        key="5a", label="Figure 5a", status="recreated",
        title="Gain-of-function mutations are scattered, not clustered at the gate",
        shows="The core with the C-alpha positions of human Piezo1 and Piezo2 "
              "gain-of-function disease mutants as red spheres.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    # The measure counts these and says they are marked in
                    # gold, so the step has to mark them: without this the
                    # sentence described a picture that was not drawn.
                    highlight=M.gain_of_function_positions(),
                    try_this="Open [[Annotate ▸ Variants]] and filter to "
                             "GoF: each one carries the paper it came "
                             "from."),
        measure=M.disease_map,
        body="""
<p>If the gate were the whole machine, the disease mutations would sit at the
gate. They do not.</p>
<p>Their spread through blade, beam and CTD is the structural argument that
gating is distributed over the whole propeller.</p>"""),
    PaperFigure(
        key="5bcd", label="Figure 5b-d", status="analogue",
        title="The gating schematic, as a model you can turn",
        shows="Schematic diagrams of the structural elements that make Piezo1 "
              "tension-gated, with arrows for the blade's lateral flexibility.",
        scene=Scene(structure="7WLT", style="cartoon", color_by="domain",
                    run="dome", show=("dome_surface",),
                    try_this="Run the Meet PIEZO1 tutorial's flattening step "
                             "to see the arrows as an actual movement."),
        measure=M.gating_schematic,
        body="""
<p>The paper's last figure is a drawing of a mechanism. Five years later the
flattened and intermediate states were solved, so the arrows can be replaced
by two measured structures.</p>
<p>The dome fitted here is on 7WLT, a later entry, because 6B3R's blades stop
before the curvature can be measured.</p>"""),
    PaperFigure(
        key="dock", label="Added here", status="explanatory",
        title="What docking into the lipid pocket would be worth",
        shows="Not a panel of the paper: the pocket as a docking target, with "
              "this project's calibration verdict on what a score there means.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    run="pockets", show=("pockets",),
                    try_this="[[Tags & ligands ▸ Candidate drug sites]] lists the "
                             "cavities this project scored, each with its "
                             "own caveats."),
        measure=M.docking_attempt,
        body="""
<p>A reader who has just seen a lipid pocket asks the next question: could a
drug go there? The viewer answers in two parts, and keeps them apart.</p>
<p>The pipeline is demonstrably correct, and the target is uncalibrated —
which together mean a score here ranks poses and settles nothing.</p>"""),
    PaperFigure(
        key="ed1", label="Extended Data Figure 1", status="not_recreatable",
        title="Purification, micrographs and 2D classes",
        shows="Gel filtration, SDS-PAGE, a micrograph of vitrified particles "
              "and representative 2D class averages.",
        reason="wet-lab purification and raw electron micrographs",
        needs=("the protein", "the microscope")),
    PaperFigure(
        key="ed2", label="Extended Data Figure 2", status="not_recreatable",
        title="Classification, local resolution and FSC",
        shows="The processing flow chart, local resolution maps, angular "
              "distributions and FSC curves of the C3 refinement.",
        reason=EM_ONLY, needs=("the half-maps", "the particle stack")),
    PaperFigure(
        key="ed3", label="Extended Data Figure 3", status="not_recreatable",
        title="Asymmetry and blade-focused refinement",
        shows="Maps refined without symmetry, superposed after a 120° "
              "rotation, and the blade-focused classification.",
        reason=EM_ONLY, needs=("the unsymmetrised maps",)),
    PaperFigure(
        key="ed4", label="Extended Data Figure 4", status="not_recreatable",
        title="How the model fits the density",
        shows="Selected regions of the model with the electron density "
              "superposed as mesh.",
        reason="the density map. The model is here; the evidence for it is "
               "the map, and this project does not read maps",
        needs=("EMD-7042",)),
    PaperFigure(
        key="ed5", label="Extended Data Figure 5", status="not_recreatable",
        title="Comparison with the earlier mouse Piezo1 map",
        shows="This map against EMD-6343, including a 15° rotation of the cap "
              "and the two blade classes.",
        reason="a map-to-map comparison between two EM reconstructions",
        needs=("EMD-7042", "EMD-6343")),
    PaperFigure(
        key="ed6abcd", label="Extended Data Figure 6a-d", status="recreated",
        title="Each repeat carries an amphipathic helix along the leaflet",
        shows="The amphipathic helices of repeats A, B and C, with residues "
              "coloured by type.",
        scene=Scene(structure=ENTRY, style="sticks",
                    color_by="hydrophobicity", highlight_group="THU9",
                    zoom=True, isolate=14.0,
                    try_this="Turn the view so the membrane is horizontal: "
                             "the greasy face points up into the leaflet."),
        measure=M.amphipathic,
        body="""
<p>A helix lying in the inner leaflet with one greasy face and one polar face
is how a repeat grips the membrane.</p>
<p>Hydropathy colouring makes the two faces visible without any annotation
being trusted.</p>"""),
    PaperFigure(
        key="ed7", label="Extended Data Figure 7", status="not_recreatable",
        title="Expression and function of the pore mutants",
        shows="Surface expression and currents of M2493A/F2494A and other "
              "mutants.",
        reason="patch-clamp electrophysiology and cell-surface biotinylation",
        needs=("whole-cell patch clamp", "a cell line")),
)

SAOTOME2018 = Paper(
    key="saotome2018",
    title="Structure of the mechanically activated ion channel Piezo1",
    authors="Saotome K, Murthy SE, Kefauver JM, Whitwam T, Patapoutian A, "
            "Ward AB",
    journal="Nature 554:481-486",
    year=2018,
    doi="10.1038/nature25453",
    pmid="29261642",
    entries=(ENTRY,),
    numbering="mouse",
    note="The first atomic model of the Piezo1 core. Read it here for the "
         "architecture, the pore and the anchor contact; its maps, classes "
         "and recordings stay in the paper. A correction was published "
         "(Nature 2022;607(7919):E10, doi:10.1038/s41586-022-04976-8).",
    figures=FIGURES,
)
