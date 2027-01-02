"""Text anchored in the structure, for tutorials, figures and talks.

A label pinned to screen coordinates is wrong as soon as the reader turns
the model, and a label pinned to raw coordinates is wrong as soon as they
load a different entry. These anchor to a residue — optionally to one
atom of it — so the label follows its side chain through a rotation and
through a change of structure, and is dropped quietly when the new
structure has no such residue.

Qt-free on purpose: the records and the resolving are testable without a
QApplication, and :mod:`piezo1.ui.gl_widget` does the painting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import NamedTuple
from uuid import uuid4

import numpy as np

__all__ = ["LABEL_STYLES", "DrawnLabel", "Label", "LabelSet", "LabelStore",
           "PointAnchor", "ResidueAnchor", "anchor_for_selection", "resolve"]

#: How a label is drawn. ``plain`` is text on a leader line; ``boxed`` adds a
#: panel behind it for a pale background; ``arrow`` points at the anchor.
LABEL_STYLES = ("plain", "boxed", "arrow")

#: Default screen offset of the text from its anchor, in pixels. Up and to
#: the right of the atom, so the atom itself stays visible.
DEFAULT_OFFSET = (0.0, -28.0)


@dataclass(frozen=True)
class ResidueAnchor:
    """A residue, or one atom of it, wherever it is in the loaded entry.

    An empty ``chain`` means every chain holding that residue number, which
    for a homotrimer is one label at the mean of the three rather than three
    labels stacked on each other.
    """

    res_seq: int
    chain: str = ""
    atom: str = ""


@dataclass(frozen=True)
class PointAnchor:
    """A fixed point in world space, for a label on no particular residue."""

    xyz: tuple[float, float, float]


@dataclass
class Label:
    """One piece of text and where it points."""

    text: str
    anchor: ResidueAnchor | PointAnchor
    offset: tuple[float, float] = DEFAULT_OFFSET
    style: str = "plain"
    colour: tuple[int, int, int] = (235, 240, 248)
    #: Point size of the text. A figure rebuilt beside a printed panel
    #: needs it larger than the screen default, because the published
    #: panel sets its residue names at about a fifth of the panel height.
    size: int = 12
    #: Push the text this many pixels out from the middle of the labelled
    #: set, along the direction the anchor lies in *now*. 0 uses `offset`.
    #: A fixed offset is a direction frozen at the moment the label was
    #: made: turn the model and the text that sat clear of it swings
    #: across it, its leader crossing everything between.
    radial: float = 0.0
    key: str = ""

    def __post_init__(self) -> None:
        if self.style not in LABEL_STYLES:
            raise ValueError(
                f"unknown label style {self.style!r}; "
                f"expected one of {', '.join(LABEL_STYLES)}")
        if not self.key:
            self.key = uuid4().hex[:8]


@dataclass
class LabelSet:
    """Labels that are shown and hidden together."""

    name: str
    labels: list[Label] = field(default_factory=list)
    visible: bool = True


class DrawnLabel(NamedTuple):
    """A label resolved against a structure, ready for the painter."""

    xyz: np.ndarray
    text: str
    colour: tuple[int, int, int]
    offset: tuple[float, float]
    style: str
    #: Point size, carried from the stored label so a figure's larger
    #: text survives the trip to the painter.
    size: int = 12
    #: Pixels to push the text out from the middle of the drawn set,
    #: recomputed every frame. 0 uses `offset`.
    radial: float = 0.0
    #: The stored label this was drawn from. Carried so that a label the
    #: reader drags on screen can be found again in the store: the painter
    #: knows where the text landed and nothing else does.
    key: str = ""


def anchor_for_selection(res_seq: int, chains=()) -> ResidueAnchor:
    """Where a label made from the current selection should anchor.

    A click selects one copy of a residue and records the protomer it landed
    on; an annotation selects the residue number on every protomer and records
    none. Both arrive as `selected_residues`, so a label built from the number
    alone anchored at the mean of the three copies — which sits on the
    three-fold axis, not on the blade that was clicked. For Phe1961 of 7WLT
    that mean is 61.1 Å from each copy and 6.6 Å from the C-alpha of Phe2480,
    so the label read as naming a residue nobody had selected.

    One named protomer therefore anchors to that protomer. No chain, or more
    than one, keeps the mean: that is a selection by residue number, where one
    label for the trimer is what is wanted rather than three stacked copies.
    """
    chains = tuple(chains or ())
    return ResidueAnchor(int(res_seq),
                         chain=str(chains[0]) if len(chains) == 1 else "")


def resolve(anchor, structure) -> np.ndarray | None:
    """Where this anchor is in this structure, or ``None`` if it is not.

    Returning ``None`` rather than raising is what lets a label set survive
    a change of entry: the labels that still mean something are drawn and
    the rest are left out.
    """
    if isinstance(anchor, PointAnchor):
        return np.asarray(anchor.xyz, dtype=float)
    mask = structure.res_seq == anchor.res_seq
    if anchor.chain:
        mask = mask & (structure.chain == anchor.chain)
    if anchor.atom:
        mask = mask & (structure.atom_name == anchor.atom)
    if not mask.any():
        return None
    return structure.xyz[mask].mean(axis=0)


class LabelStore:
    """The label sets of one viewer, in the order they were made."""

    def __init__(self) -> None:
        self._sets: dict[str, LabelSet] = {}

    def add(self, set_name: str, label: Label) -> bool:
        """Add a label. False when this anchor already carries the same text.

        Pressing "Label the selection" twice used to stack a second copy of
        each label exactly on the first, which draws as thickened text that
        no single Remove clears.
        """
        group = self._sets.setdefault(set_name, LabelSet(set_name))
        if any(x.text == label.text and x.anchor == label.anchor
               for x in group.labels):
            return False
        group.labels.append(label)
        return True

    def find(self, key: str):
        """The label with this key, in whichever set holds it, or None."""
        for group in self._sets.values():
            for label in group.labels:
                if label.key == key:
                    return label
        return None

    def move(self, key: str, dx: float, dy: float):
        """Shift a label by a pixel delta and return it, or None.

        What dragging a label on screen calls. A label placed by hand stops
        being a radial one: `radial` recomputes the direction from the middle
        of the labelled set every frame, so leaving it set would put the text
        back where the reader had just moved it from.
        """
        label = self.find(key)
        if label is None:
            return None
        label.offset = (float(label.offset[0]) + float(dx),
                        float(label.offset[1]) + float(dy))
        label.radial = 0.0
        return label

    def place(self, key: str, x: float, y: float):
        """Put a label at this exact pixel offset and return it, or None.

        What the spin boxes call. Same rule about `radial` as `move`, so that
        typing a number and dragging to it leave the label in one state.
        """
        label = self.find(key)
        if label is None:
            return None
        label.offset = (float(x), float(y))
        label.radial = 0.0
        return label

    def sets(self) -> list[LabelSet]:
        return list(self._sets.values())

    def names(self) -> list[str]:
        return list(self._sets)

    def get(self, name: str) -> LabelSet:
        """The set by name, made empty if it does not exist yet."""
        return self._sets.setdefault(name, LabelSet(name))

    def remove(self, set_name: str, key: str) -> None:
        group = self._sets.get(set_name)
        if group is not None:
            group.labels = [x for x in group.labels if x.key != key]

    def set_visible(self, name: str, on: bool) -> None:
        group = self._sets.get(name)
        if group is not None:
            group.visible = bool(on)

    def clear(self, name: str = "") -> None:
        """Empty one set, or every set when no name is given."""
        if name:
            group = self._sets.get(name)
            if group is not None:
                group.labels = []
            return
        self._sets.clear()

    def drawn(self, structure) -> list[DrawnLabel]:
        """Every visible label that resolves against this structure."""
        out: list[DrawnLabel] = []
        if structure is None:
            return out
        for group in self._sets.values():
            if not group.visible:
                continue
            for label in group.labels:
                xyz = resolve(label.anchor, structure)
                if xyz is None:
                    continue
                out.append(DrawnLabel(xyz, label.text, label.colour,
                                      label.offset, label.style,
                                      getattr(label, "size", 12),
                                      getattr(label, "radial", 0.0),
                                      label.key))
        return out
