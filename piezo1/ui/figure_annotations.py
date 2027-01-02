"""Annotations a published panel carries, anchored in the structure.

A figure is not only a rendering. Saotome 2018's Figure 1 carries a "~140 Å"
bar with end caps, two dashed curves where the membrane was, a red dotted
ellipse around one blade and a colour bar reading ±20 k_BT/e; Figure 4a
carries four coloured boxes naming the panels that expand them. None of
those is drawable by a renderer, and all of them are part of what makes the
picture a figure rather than a screenshot.

Everything here is anchored to **world coordinates** — a residue's position,
or a point in the model's own frame — so it turns with the model instead of
sliding off whatever it names. The two exceptions say so in their names:
`ColourBar` and `ScreenText` sit in a corner of the viewport, because a
legend that rotates with the protein is a legend nobody can read.

Qt-free: :mod:`piezo1.ui.figure_overlay` paints these, and the painting is
the only part that needs a window.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

import numpy as np

__all__ = ["Annotation", "ArrowNote", "BoxNote", "ColourBar", "CurveNote",
           "Dimension", "EllipseNote", "FigureAnnotations", "RotationNote",
           "ScreenText", "TextNote", "CORNERS", "bounds_of"]

#: Where a corner-anchored annotation sits.
CORNERS = ("top-left", "top-right", "bottom-left", "bottom-right")


@dataclass
class Annotation:
    """What every annotation has: a colour, a name and a key."""

    colour: tuple = (0, 0, 0)
    label: str = ""
    key: str = ""
    width: float = 1.6

    def __post_init__(self) -> None:
        if not self.key:
            self.key = uuid4().hex[:8]

    @property
    def kind(self) -> str:
        return type(self).__name__


@dataclass
class Dimension(Annotation):
    """A measured bar with end caps and its size written beside it.

    The paper's "~140 Å" and "~200 Å". The text is the caller's, not a
    measurement this makes: a dimension drawn between two points the reader
    chose says how far apart those points are, and `measured()` gives that
    number so the two cannot disagree.
    """

    a: tuple = (0.0, 0.0, 0.0)
    b: tuple = (0.0, 0.0, 0.0)
    text: str = ""
    caps: bool = True

    def measured(self) -> float:
        return float(np.linalg.norm(np.asarray(self.b) - np.asarray(self.a)))

    def default_text(self) -> str:
        return f"{self.measured():.0f} \u00c5"


@dataclass
class CurveNote(Annotation):
    """A dashed line through world points: a membrane boundary, a trajectory."""

    points: tuple = ()
    dashed: bool = True


@dataclass
class ArrowNote(Annotation):
    """An arrow from one world point to another, head at `b`."""

    a: tuple = (0.0, 0.0, 0.0)
    b: tuple = (0.0, 0.0, 0.0)
    text: str = ""
    dashed: bool = False


@dataclass
class BoxNote(Annotation):
    """A rectangle around the projection of some world points.

    Figure 4a's four coloured boxes, each matching the border of the panel
    that expands it. Anchored to the atoms it encloses, so turning the model
    keeps the box around the same residues instead of the same pixels.
    """

    points: tuple = ()
    padding: float = 10.0
    dashed: bool = False


@dataclass
class EllipseNote(BoxNote):
    """The same anchoring, drawn as an ellipse: Figure 1b's dotted blade."""

    dashed: bool = True


@dataclass
class TextNote(Annotation):
    """Text at a world point, with an optional leader line to it.

    Domain names in the paper are written in the domain's own colour with a
    thin leader; free captions have no leader at all.
    """

    xyz: tuple = (0.0, 0.0, 0.0)
    text: str = ""
    offset: tuple = (0.0, -26.0)
    leader: bool = True
    size: int = 12
    bold: bool = False
    #: Push the text this many pixels out from the middle of the notes
    #: drawn with it, along the direction this one lies in *now*. 0 uses
    #: `offset`, which is a direction frozen when the note was made.
    radial: float = 0.0


@dataclass
class ScreenText(Annotation):
    """A caption pinned to a corner: the panel letter, a title, a note."""

    text: str = ""
    corner: str = "top-left"
    size: int = 14
    bold: bool = True
    margin: tuple = (16.0, 16.0)


@dataclass
class RotationNote(Annotation):
    """The "180°" curved arrow between two views of the same thing."""

    text: str = "180\u00b0"
    corner: str = "top-right"
    size: int = 12
    radius: float = 16.0
    margin: tuple = (26.0, 30.0)


@dataclass
class ColourBar(Annotation):
    """A legend for a colour scale, with the numbers at its ends.

    Figure 1c's electrostatic bar is this: red to white to blue, −20 to +20,
    and the units stated. A colour ramp without its numbers is a decoration.
    """

    lo: float = -20.0
    hi: float = 20.0
    units: str = "k_BT/e"
    ramp: str = "potential"
    corner: str = "bottom-right"
    size: int = 11
    length: float = 180.0
    thickness: float = 12.0
    margin: tuple = (18.0, 18.0)


def bounds_of(points) -> tuple:
    """Min and max corners of some world points, for anchoring a box."""
    arr = np.asarray(points, dtype=float).reshape(-1, 3)
    return tuple(arr.min(axis=0)), tuple(arr.max(axis=0))


class FigureAnnotations:
    """The annotations of one viewport, in the order they were added."""

    def __init__(self) -> None:
        self._items: list[Annotation] = []
        self.visible = True

    def add(self, note: Annotation) -> Annotation:
        self._items.append(note)
        return note

    def items(self) -> list[Annotation]:
        return list(self._items) if self.visible else []

    def all(self) -> list[Annotation]:
        """Every annotation, visible or not — for the panel's list."""
        return list(self._items)

    def remove(self, key: str) -> bool:
        before = len(self._items)
        self._items = [x for x in self._items if x.key != key]
        return len(self._items) != before

    def clear(self) -> None:
        self._items = []

    def describe(self) -> str:
        if not self._items:
            return "no annotations"
        kinds: dict[str, int] = {}
        for item in self._items:
            kinds[item.kind] = kinds.get(item.kind, 0) + 1
        return ", ".join(
            f"{n} {KIND_NAMES.get(k, k)}{'s' if n > 1 else ''}"
            for k, n in sorted(kinds.items()))


#: What each mark is called to the reader, by its class name.
KIND_NAMES = {
    "Dimension": "size bar", "CurveNote": "dashed curve",
    "ArrowNote": "arrow", "BoxNote": "box", "EllipseNote": "ellipse",
    "TextNote": "text", "ScreenText": "caption",
    "RotationNote": "rotation mark", "ColourBar": "colour bar"}


#: Used by the panel and the tests: every annotation class that can be made
#: from the interface, with the words the menu offers them under.
ANNOTATION_LABELS = (
    ("dimension", "Size bar between two selections"),
    ("curve", "Dashed curve through the selection"),
    ("arrow", "Arrow between two selections"),
    ("box", "Box around the selection"),
    ("ellipse", "Dotted ellipse around the selection"),
    ("text", "Text on the selection"),
    ("caption", "Caption in a corner"),
    ("rotation", "Rotation mark"),
    ("colourbar", "Colour bar for the current colouring"),
)

CLASSES = {
    "dimension": Dimension,
    "curve": CurveNote,
    "arrow": ArrowNote,
    "box": BoxNote,
    "ellipse": EllipseNote,
    "text": TextNote,
    "caption": ScreenText,
    "rotation": RotationNote,
    "colourbar": ColourBar,
}
