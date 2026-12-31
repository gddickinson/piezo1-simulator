"""The text and marks a published panel carries, placed on the rebuild.

Split from :mod:`piezo1.ui.panel_setup` because these are a different kind of
decision: where the camera goes is geometry, where a word goes is editorial.
Two rules keep that honest.

**Only marks that are anchored to something are placed.** A residue label
goes on its residue, a domain name on the mean position of that domain's
atoms, Out and In on the fitted bilayer, the panel letter in the corner the
journal sets it in. The paper's free-hand marks — a dotted ring drawn around
a region by eye, an arrow to a feature no atom defines — are left to the
reader, and each panel's fidelity note says so. Tracing them from the printed
figure would make the rebuild agree with the paper by copying it rather than
by computing it, which is the one result this project must not manufacture.

**Nothing is drawn twice.** Labels go into the figure label set and the marks
into the window's figure-note list, so taking a panel down takes exactly its
own marks away and leaves the reader's alone.
"""

from __future__ import annotations


from ..render.figure_style import PAPER_INK, residue_label
from .figure_annotations import ColourBar, RotationNote, ScreenText
from .labels import Label, ResidueAnchor
from .panels_colours import rgb255

__all__ = ["place_marks", "PANEL_LABEL_SET", "ANCHORED_KINDS",
           "FREEHAND_KINDS"]

#: Where a panel's residue labels live, so they can be cleared on their own.
PANEL_LABEL_SET = "Figure labels"

#: Point size for a panel's residue names. The published panels set them at
#: roughly a twentieth of the panel height, which at the sizes this window
#: shows is nearer 16 points than the 12 the screen uses.
LABEL_SIZE = 16

#: How far out to the side a residue name is set, in pixels.
LABEL_REACH = 86.0

#: Marks this module can place from the coordinates.
ANCHORED_KINDS = ("membrane", "colourbar", "rotation", "domains")
#: Marks the paper draws by hand. Named here so the compare window can say
#: which of a panel's marks are missing rather than leaving the reader to
#: notice.
FREEHAND_KINDS = ("ellipse", "arrow", "box", "text", "dimension")


def place_marks(win, panel, recipe) -> int:
    """Put the panel's anchored marks on the model. Returns how many."""
    notes = win.figure_notes()
    placed = 0

    if recipe.caption:
        notes.add(ScreenText(colour=PAPER_INK, text=str(recipe.caption),
                             corner="top-left", size=20, bold=True))
        placed += 1

    placed += _domain_names(win, recipe, notes)
    placed += _residue_labels(win, recipe)

    kinds = {kind for kind, _colour, _text in recipe.marks}
    if "membrane" in kinds:
        win._membrane_labels()
        placed += 2
    if "colourbar" in kinds:
        notes.add(ColourBar(colour=PAPER_INK, lo=-20.0, hi=20.0,
                            units="k_BT/e", ramp="potential"))
        placed += 1
    for kind, colour, text in recipe.marks:
        if kind == "rotation":
            notes.add(RotationNote(colour=rgb255(colour),
                                   text=text or "180°"))
            placed += 1

    win.refresh_figure()
    return placed


def _domain_names(win, recipe, notes) -> int:
    """Each coloured domain named where it is, in its own colour.

    Figure 1d and Figure 4a both do this and nothing else for their labels:
    the domain's name, in the domain's colour, beside the domain. Only the
    domains the recipe keeps in colour are named — naming a ghosted domain
    would point at grey.
    """
    from ..render.figure_style import SAOTOME_COLOURS
    from .panel_geometry import domain_text_notes

    names = recipe.name_domains or recipe.keep_domains
    if not names and recipe.colours == "paper_domains" \
            and not recipe.sticks:
        names = tuple(SAOTOME_COLOURS)
    if not names:
        return 0
    camera = getattr(getattr(win.viewport, "scene", None), "camera", None)
    added = domain_text_notes(win, names, camera=camera)
    for note in added:
        notes.add(note)
    return len(added)


def _residue_labels(win, recipe) -> int:
    """`F2494`, on the residue, in the paper's own format."""
    from .panel_geometry import _convert, screen_direction

    if not recipe.labels:
        return 0
    store = win.label_store
    store.clear(PANEL_LABEL_SET)
    structure = win.structure
    camera = getattr(getattr(win.viewport, "scene", None), "camera", None)
    centre = structure.xyz.mean(axis=0)
    added = 0
    for mouse in recipe.labels:
        residue = _convert(win, int(mouse))
        if residue is None:
            continue
        mask = structure.res_seq == int(residue)
        if not mask.any():
            continue
        text = residue_label(structure.res_name[mask][0], int(residue))
        # Out to the side the residue is on, as the panels set them: twelve
        # pore-lining residues stacked up one axis otherwise print as one
        # column of names down the middle of the pore they label.
        offset = (0.0, -18.0)
        if camera is not None:
            here = structure.xyz[mask].mean(axis=0)
            dx, _dy = screen_direction(camera, here, centre)
            offset = (LABEL_REACH if dx >= 0 else -LABEL_REACH, 0.0)
        added += store.add(PANEL_LABEL_SET,
                           Label(text, ResidueAnchor(int(residue)),
                                 colour=PAPER_INK, offset=offset,
                                 size=LABEL_SIZE))
    win.refresh_labels()
    return added


def missing_marks(recipe) -> tuple[str, ...]:
    """The panel's hand-drawn marks, which the rebuild does not place."""
    return tuple(sorted({kind for kind, _c, _t in recipe.marks
                         if kind in FREEHAND_KINDS}))


def unplaced_note(recipe) -> str:
    """One sentence naming what the reader must add by hand, or empty."""
    kinds = missing_marks(recipe)
    if not kinds:
        return ""
    words = {"ellipse": "a dotted ring", "arrow": "an arrow",
             "box": "a box", "text": "free text",
             "dimension": "a size bar"}
    named = [words.get(k, k) for k in kinds]
    return ("The panel also carries " + ", ".join(named) +
            ", drawn by hand in the paper: add them from Annotate, Figure, "
            "where each is anchored to the atoms you select.")


