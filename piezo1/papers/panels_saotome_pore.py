"""Saotome 2018, Figures 3 and 4: the pore and the interdomain contacts.

These are the panels made of side chains. Each lists the residues the panel
draws as sticks and labels, in the paper's own mouse numbering, so the rebuild
names the same atoms rather than the nearest thing to them.

The electrophysiology panels (3g-i) are listed and refused: they are
recordings, and no amount of coordinate work produces a current trace.
"""

from __future__ import annotations

from .panels import CropBox, Panel, PanelRecipe

__all__ = ["PORE_PANELS"]

PAPER = "saotome2018"

#: Fig 3d: the residues lining the conduction pathway, top to bottom.
_PORE_LINING = (2469, 2472, 2473, 2476, 2479, 2480, 2487, 2490,
                2493, 2494, 2536, 2537)
#: Fig 3e, the upper constriction; 3f, the lower one.
_UPPER_CONSTRICTION = (2493, 2494, 2495, 2496)
_LOWER_CONSTRICTION = (1412, 2536, 2537)
#: Fig 4b-e, the contacts each box expands.
_INNER_OUTER_ANCHOR = (2126, 2130, 2133, 2153, 2199, 2474, 2482, 2485, 2486)
_ANCHOR_CTD = (2152, 2156, 2157, 2159, 2166, 2169, 2489, 2495, 2496,
               2501, 2507, 2513, 2514)
_LIPID_POCKET = (1977, 1981, 2035, 2038, 2108, 2109, 2135)
_CTD_LATCH_BEAM = (1351, 1353, 1356, 1359, 1360, 1403, 1411, 1412, 1414,
                   1415, 2146, 2509, 2518, 2520, 2524, 2528, 2531, 2537,
                   2542, 2544)

PORE_PANELS = (
    Panel(
        key=f"{PAPER}.3a", paper=PAPER, figure="3", letter="a",
        label="Figure 3a",
        shows="Cartoon of the channel from the side, inner helix blue and "
              "CTD purple against a white model, with the pore surface down "
              "the axis and arrows for the three entryways.",
        crop=CropBox(4, 0.190, 0.062, 0.355, 0.165),
        recipe=PanelRecipe(
            view="side", frame="all", margin=0.78, style="cartoon",
            preset="paper", colours="paper_domains",
            keep_domains=("inner_helix", "ctd"), keep_chains=(),
            surface="pore", background="white", caption="a",
            marks=(("arrow", "Black", ""), ("text", "Grey", "Cap")),
            labels=()),
        fidelity=(
            "Inner helix and CTD keep their colour on all three protomers, "
            "as the panel has them; everything else is ghosted rather than "
            "drawn in the paper's lighter grey. The pore surface is this "
            "project's own radius profile, not the authors' HOLE run, and "
            "the green spheres standing for ions are not drawn."),
    ),
    Panel(
        key=f"{PAPER}.3b", paper=PAPER, figure="3", letter="b",
        label="Figure 3b",
        shows="Surface of the transmembrane region around the central axis, "
              "with the upper crevice, the seal and the lower fenestration "
              "labelled.",
        crop=CropBox(4, 0.190, 0.160, 0.355, 0.262),
        recipe=PanelRecipe(
            view="side", frame="residues:2450-2546", margin=1.05,
            isolate=18.0,
            style="surface", surface="molecular",
            surface_sigma=1.00, surface_level=0.30,
            colours="paper_domains", label_domains=False,
            keep_domains=("inner_helix", "ctd"),
            show=("pore",),
            background="white", caption="b",
            marks=(("text", "Black", "Upper crevice"),
                   ("text", "Black", "Seal"),
                   ("text", "Black", "Lower fenestration")),
            labels=()),
        fidelity=(
            "A molecular surface of the whole model, framed on the pore-"
            "lining residues as the panel is; the paper's surface is cut "
            "away at the front, which this does not do, so the openings are "
            "seen from outside rather than in section."),
    ),
    Panel(
        key=f"{PAPER}.3c", paper=PAPER, figure="3", letter="c",
        label="Figure 3c",
        shows="Van der Waals pore radius against distance along the axis.",
        crop=CropBox(4, 0.345, 0.062, 0.495, 0.262),
        recipe=None,
        reason=("a plot, not a view. The viewer computes the same profile "
                "and draws it in the pore panel's own chart, where the "
                "radius can be read against the residue that sets it"),
        needs=("nothing: use Structure, Ion conduction pathway",),
    ),
    Panel(
        key=f"{PAPER}.3d", paper=PAPER, figure="3", letter="d",
        label="Figure 3d",
        shows="Expanded view of the pore with the twelve lining residues as "
              "yellow sticks, each labelled, the inner helix blue and the "
              "CTD purple, and the cytosolic plug density as yellow mesh.",
        crop=CropBox(4, 0.490, 0.062, 0.660, 0.262),
        recipe=PanelRecipe(
            view="side", frame=f"residues:{_PORE_LINING[0]}-2537",
            margin=1.05, isolate=16.0, style="cartoon", preset="paper",
            colours="paper_domains",
            keep_domains=("inner_helix", "ctd"),
            surface="pore", sticks=_PORE_LINING, stick_carbon="yellow",
            labels=_PORE_LINING, background="white", caption="d",
            marks=(("text", "Black", "Cytosolic plug"),)),
        fidelity=(
            "The same twelve residues the panel names, as sticks with the "
            "paper's yellow carbons and labelled in its format. The "
            "cytosolic plug is unmodelled density: it appears only with the "
            "map loaded, and is drawn as a surface rather than as mesh."),
    ),
    Panel(
        key=f"{PAPER}.3e", paper=PAPER, figure="3", letter="e",
        label="Figure 3e",
        shows="Top-down view of the upper constriction: M2493 and F2494 "
              "forming the hydrophobic barrier, with E2495 and E2496 above.",
        crop=CropBox(4, 0.655, 0.062, 0.800, 0.165),
        recipe=PanelRecipe(
            view="extracellular",
            frame=f"residues:{_UPPER_CONSTRICTION[0]}-"
                  f"{_UPPER_CONSTRICTION[-1]}",
            margin=1.30, isolate=9.0, style="cartoon", preset="paper",
            colours="paper_domains", keep_domains=("ctd",),
            label_domains=False, sticks=_UPPER_CONSTRICTION, stick_carbon="yellow",
            labels=_UPPER_CONSTRICTION, background="white", caption="e",
            labels_all_chains=True),
        fidelity=(
            "Down the three-fold axis from outside, the view the panel "
            "takes, with all three copies of each residue drawn as the "
            "panel draws them. The paper labels one copy of each; so does "
            "this, to keep the picture readable."),
    ),
    Panel(
        key=f"{PAPER}.3f", paper=PAPER, figure="3", letter="f",
        label="Figure 3f",
        shows="Top-down view of the lower constriction: P2536 and E2537, "
              "with Y1412 of the latch within hydrogen-bonding distance.",
        crop=CropBox(4, 0.655, 0.160, 0.800, 0.262),
        recipe=PanelRecipe(
            entry="6BPZ", view="extracellular", frame="sticks", margin=1.25,
            isolate=10.0,
            style="cartoon", preset="paper", colours="paper_domains",
            keep_domains=("ctd", "latch"), label_domains=False,
            sticks=_LOWER_CONSTRICTION, stick_carbon="yellow",
            labels=_LOWER_CONSTRICTION, background="white", caption="f",
            labels_all_chains=True),
        fidelity=(
            "All three residues, down the axis as the panel has them, on "
            "6BPZ rather than 6B3R: the trimer models nothing between "
            "residues 1400 and 1420 in any of its three chains, so Y1412 "
            "could not be drawn from it at all. 6BPZ is this paper's other "
            "deposit and models 1403 to 1415, Y1412 among them."),
    ),
    Panel(
        key=f"{PAPER}.3ghi", paper=PAPER, figure="3", letter="g-i",
        label="Figure 3g-i",
        shows="Mechanically activated currents from wild-type, M2493A and "
              "F2494A channels, with inactivation time constants and steady "
              "state currents.",
        crop=CropBox(4, 0.190, 0.265, 0.800, 0.410),
        recipe=None,
        reason=("patch-clamp recordings from cells. No arrangement of "
                "coordinates produces a current trace"),
        needs=("the recordings", "Piezo1-knockout HEK293T cells"),
    ),
    Panel(
        key=f"{PAPER}.4a", paper=PAPER, figure="4", letter="a",
        label="Figure 4a",
        shows="One protomer's core in full domain colour, with four coloured "
              "boxes marking the regions expanded in b-e.",
        crop=CropBox(4, 0.190, 0.605, 0.390, 0.762),
        recipe=PanelRecipe(
            view="side",
            frame="domains:inner_helix,outer_helix,ctd,anchor,latch",
            margin=1.45, isolate=12.0, hide=("cap",),
            style="cartoon", preset="paper", colours="paper_domains",
            keep_chains=("A",), background="white", caption="a",
            marks=(("box", "Red", ""), ("box", "Purple", ""),
                   ("box", "Blue", ""), ("box", "Green", "")),
            labels=()),
        fidelity=(
            "The four boxes are placed on the selections that panels b-e "
            "expand, in the panel's own four colours; where exactly each "
            "box falls therefore follows our residue lists rather than the "
            "paper's rectangles. The red mesh for the putative lipid is "
            "density this project does not hold."),
    ),
    Panel(
        key=f"{PAPER}.4b", paper=PAPER, figure="4", letter="b",
        label="Figure 4b",
        shows="Contacts between the inner helix, the outer helix and the "
              "anchor: nine side chains as sticks coloured by their domain.",
        crop=CropBox(4, 0.385, 0.605, 0.595, 0.762),
        recipe=PanelRecipe(
            view="side", frame="sticks", margin=1.25,
            isolate=8.0, whole_helices=True,
            style="cartoon", preset="paper", colours="paper_domains",
            keep_domains=(),
            name_domains=("inner_helix", "outer_helix", "anchor"),
            sticks=_INNER_OUTER_ANCHOR, stick_carbon="their own colour",
            labels=_INNER_OUTER_ANCHOR, background="white", caption="b",
            border="Red"),
        fidelity=(
            "Sticks take their carbons from the domain they belong to, as "
            "the panel colours them, with oxygens red, nitrogens blue and "
            "sulfurs yellow. The cartoon behind them is ghosted grey rather "
            "than the paper's mid grey, and the red border is the colour of "
            "this panel's box in Figure 4a. Two names differ from the "
            "print. The panel labels L2474, while both of this paper's "
            "entries have valine at 2474 and leucine at 2475, so the "
            "viewer writes V2474: the label is read off the coordinates, "
            "never off the figure. And R2482, F2485 and S2486 are drawn "
            "in the CTD's purple where the panel draws them in the inner "
            "helix's blue — they sit past residue 2478, where this "
            "project's domain table ends the last transmembrane helix and "
            "the paper's colouring runs on to about 2490."),
    ),
    Panel(
        key=f"{PAPER}.4c", paper=PAPER, figure="4", letter="c",
        label="Figure 4c",
        shows="Contacts between the anchor and the CTD: thirteen side "
              "chains, with the anchor green and the CTD purple.",
        crop=CropBox(4, 0.590, 0.605, 0.800, 0.762),
        recipe=PanelRecipe(
            view="intracellular", frame="sticks", margin=1.30,
            isolate=9.0,
            style="cartoon", preset="paper", colours="paper_domains",
            keep_domains=(),
            name_domains=("anchor", "ctd"),
            sticks=_ANCHOR_CTD, stick_carbon="their own colour",
            labels=_ANCHOR_CTD, background="white", caption="c",
            border="Blue"),
        fidelity=(
            "Same residues, same per-domain stick colours. The panel's view "
            "is from the cytosol onto the anchor-CTD interface; the roll "
            "about that axis is ours, so the picture may be turned relative "
            "to the paper's."),
    ),
    Panel(
        key=f"{PAPER}.4d", paper=PAPER, figure="4", letter="d",
        label="Figure 4d",
        shows="The putative lipid pocket between the anchor and Piezo "
              "repeat A, with seven side chains and the unassigned density "
              "that fills it.",
        crop=CropBox(4, 0.190, 0.762, 0.390, 0.918),
        recipe=PanelRecipe(
            view="side", frame="sticks", margin=2.20,
            isolate=13.0,
            style="cartoon", preset="paper", colours="paper_domains",
            keep_domains=(),
            name_domains=("anchor", "repeat_a"),
            sticks=_LIPID_POCKET, stick_carbon="their own colour",
            labels=_LIPID_POCKET, background="white", caption="d",
            density_radius=12.0, border="Purple"),
        fidelity=(
            "The pocket's residues, in the anchor's green and repeat A's "
            "yellow, with the magenta mesh the panel makes its point with: "
            "a 12 Angstrom box of density around them, drawn the moment a "
            "map is open and left out with a note when none is. The map is "
            "the one thing this project cannot supply — EMD-7042 is the "
            "authors' deposit and is opened with Structure ▸ Open a density "
            "map… — and the contour is the reader's sigma, not the "
            "authors', who do not state theirs for this panel."),
    ),
    Panel(
        key=f"{PAPER}.4e", paper=PAPER, figure="4", letter="e",
        label="Figure 4e",
        shows="Two views, 180 degrees apart, of the CTD-latch-beam "
              "interface and its twenty side chains.",
        crop=CropBox(4, 0.385, 0.762, 0.800, 0.918),
        recipe=PanelRecipe(
            entry="6BPZ", view="side", frame="sticks", margin=1.30,
            isolate=11.0,
            style="cartoon", preset="paper", colours="paper_domains",
            keep_domains=(),
            name_domains=("ctd", "latch", "beam"),
            sticks=_CTD_LATCH_BEAM, stick_carbon="their own colour",
            labels=_CTD_LATCH_BEAM, background="white", caption="e",
            border="Green",
            marks=(("rotation", "Black", "180°"),)),
        fidelity=(
            "One view at a time: the panel prints both halves of a 180 "
            "degree turn side by side, and the rotation mark says which "
            "turn gives the other. All twenty side chains are drawn, on "
            "6BPZ: 6B3R models none of 1403, 1411, 1412, 1414 and 1415, "
            "five of the twenty, and 6BPZ models all five."),
    ),
)
