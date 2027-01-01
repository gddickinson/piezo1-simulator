"""Every printed panel of Wu et al. 2026, a review, in printed order.

Figure 1a is three views of one deposited entry and can be rebuilt. The rest
are drawings, so their rebuilds answer the drawing with the structure it is
about, and say so. Two have no structure to answer with: the inactivated state,
which nobody has solved, and Figure 3, which is a diagram of the body.

Crop boxes are fractions of this journal's page, 595.276 x 790.866 pt.
Residue numbers in recipes are mouse, as everywhere in this catalogue.
"""

from __future__ import annotations

from .panels import CropBox, Panel, PanelRecipe

__all__ = ["WU2026_PANELS"]

PAPER = "wu2026"
ENTRY = "8YEZ"
_ASPECT = 595.276 / 790.866


def _crop(page, x0, y0, x1, y1) -> CropBox:
    return CropBox(page, x0, y0, x1, y1, page_aspect=_ASPECT)


def _structure_view(letter, view, label, crop, extra="") -> Panel:
    """One of Figure 1a's three pictures of 8YEZ."""
    return Panel(
        key=f"{PAPER}.1{letter}", paper=PAPER, figure="1", letter=letter,
        label=f"Figure 1a, {label} view",
        shows=f"Human Piezo1, PDB 8YEZ, in cartoon with one colour per "
              f"subunit: the {label} view.",
        crop=crop,
        recipe=PanelRecipe(
            entry=ENTRY, view=view, frame="all", margin=1.05,
            colours="chain", background="white", caption=""),
        fidelity=(
            "The same coordinates from the same side. The subunit colours "
            "and the turn about the three-fold axis are this viewer's, not "
            "the RCSB picture's." + extra))


WU2026_PANELS = (
    _structure_view(
        "a", "extracellular", "extracellular",
        _crop(3, 0.175, 0.130, 0.360, 0.292),
        " The circle and the ~30 nm bar in the review are drawn by hand."),
    _structure_view("a-side", "side", "side",
                    _crop(3, 0.420, 0.160, 0.590, 0.292)),
    _structure_view("a-inside", "intracellular", "intracellular",
                    _crop(3, 0.670, 0.150, 0.830, 0.292)),
    Panel(
        key=f"{PAPER}.1b", paper=PAPER, figure="1", letter="b",
        label="Figure 1b",
        shows="One subunit's 38 transmembrane helices as a flat topology "
              "diagram, beside the trimer with that subunit in colour.",
        crop=_crop(3, 0.100, 0.305, 0.900, 0.486),
        recipe=PanelRecipe(
            entry=ENTRY, view="side", frame="all", margin=1.05,
            colours="paper_domains", keep_chains=("A",), background="white",
            label_domains=False, caption="b"),
        fidelity=(
            "This answers the small trimer at the left of the panel: one "
            "subunit coloured by domain, the other two grey. The domain "
            "colours are this viewer's. The flat diagram is a drawing of "
            "connectivity; Annotate ▸ Topology diagram draws this project's "
            "own."),
    ),
    Panel(
        key=f"{PAPER}.2", paper=PAPER, figure="2", letter="",
        label="Figure 2, closed state",
        shows="Cartoon of the closed state: curved blades indenting the "
              "membrane, with the cap over the pore.",
        crop=_crop(3, 0.105, 0.610, 0.370, 0.895),
        recipe=PanelRecipe(
            entry="7WLT", view="side", frame="all", margin=1.05,
            colours="chain", background="white"),
        fidelity=(
            "The review's picture is a drawing. This is the curved mouse "
            "structure, 7WLT, that the closed state is known from; the "
            "membrane is not drawn."),
    ),
    Panel(
        key=f"{PAPER}.2-open", paper=PAPER, figure="2", letter="-open",
        label="Figure 2, open state",
        shows="Cartoon of the open state: blades flattened under force and "
              "cations passing through the pore.",
        crop=_crop(3, 0.360, 0.610, 0.635, 0.895),
        recipe=PanelRecipe(
            entry="7WLU", view="side", frame="all", margin=1.05,
            colours="chain", background="white"),
        fidelity=(
            "The review's picture is a drawing. This is the flattened mouse "
            "structure, 7WLU. Its blades are flat as drawn, but its central "
            "axis is still too narrow for ions, so it is not shown "
            "conducting."),
    ),
    Panel(
        key=f"{PAPER}.2-inactivated", paper=PAPER, figure="2",
        letter="-inactivated", label="Figure 2, inactivated state",
        shows="Cartoon of the inactivated state: the cap back over the pore "
              "and no current.",
        crop=_crop(3, 0.630, 0.610, 0.900, 0.895),
        reason="no structure of an inactivated PIEZO1 has been solved, so "
               "there are no coordinates to set beside the drawing",
        needs=("a structure of the inactivated state",),
    ),
    Panel(
        key=f"{PAPER}.3", paper=PAPER, figure="3", letter="",
        label="Figure 3",
        shows="Diagram of the body listing what Piezo1 does in each tissue.",
        crop=_crop(5, 0.100, 0.110, 0.900, 0.517),
        reason="the figure is a diagram of tissues and cell types, and no "
               "structure file holds that",
        needs=("the literature the review cites",),
    ),
    Panel(
        key=f"{PAPER}.4", paper=PAPER, figure="4", letter="",
        label="Figure 4",
        shows="Diagram of the diseases linked to Piezo1, with gain- and "
              "loss-of-function mutations under genetic disease.",
        crop=_crop(9, 0.100, 0.423, 0.900, 0.872),
        recipe=PanelRecipe(
            entry=ENTRY, view="side", frame="sticks", margin=1.9,
            colours="paper_domains", background="white", isolate=14.0,
            sticks=(2482, 2514), labels=(2482, 2514),
            labels_all_chains=True, label_domains=False),
        fidelity=(
            "The review's figure is a diagram. This shows the two mutated "
            "residues its text discusses, R2456 and R2488, on human 8YEZ "
            "with their surroundings; the diseases themselves are not "
            "something a structure can show."),
    ),
)
