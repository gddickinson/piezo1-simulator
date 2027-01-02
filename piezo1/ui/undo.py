"""Undoing what the reader made: the marks, not the measurements.

Nothing in this viewer could be taken back. A selection replaced by a stray
click was gone, a label added to the wrong residue had to be found and removed
by hand, and "Remove everything drawn" removed everything rather than the one
thing just pressed.

**What is undoable is what the reader made**: the selection, the labels, the
measurement set, and each drawing toggle. What is *not* undoable is what the
application computed — a pore profile, a set of normal modes, a conduction
verdict — because those are not edits: they are results of a structure and a
parameter set, and a stack that offered to "undo" one would be offering to
change a number rather than a choice. Loading a structure is not undoable
either, for the same reason: every result on screen belongs to the entry that
is loaded, and putting the previous one back would restore a picture whose
results had already been discarded.

The stack stores **snapshots of the marks**, not inverse operations. An inverse
operation has to know what the forward one did, and every path that changes a
selection — a click, an annotation row, a tutorial step, a Find result, a
domain button — would have had to record one. A snapshot is taken by the one
method all of them pass through, so a path added later is covered by
construction rather than by remembering.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

__all__ = ["Marks", "UndoStack", "DEPTH"]

#: How many steps back the stack goes. Deeper costs nothing measurable — a
#: snapshot is a list of residue numbers and a handful of labels — and 50 is
#: past what anybody reconstructs by memory. Interface geometry, not a
#: scientific parameter.
DEPTH = 50


@dataclass
class Marks:
    """Everything the reader has marked on the structure, at one moment."""

    residues: list[int] = field(default_factory=list)
    label: str = ""
    chains: tuple | None = None
    label_sets: dict = field(default_factory=dict)
    measurements: list = field(default_factory=list)
    description: str = ""

    def same_as(self, other: "Marks") -> bool:
        """Whether these are the same marks, description aside.

        Compared so that a path which re-applies the marks it already has —
        reselecting the same domain, refreshing after a style change — does not
        fill the stack with steps that undo nothing.
        """
        return (self.residues == other.residues
                and self.label == other.label
                and self.chains == other.chains
                and self.measurements == other.measurements
                and self._labels() == other._labels())

    def _labels(self) -> dict:
        """What counts as a change to a label.

        Where it sits is part of it. Comparing only the key and the text
        made every move invisible to the stack: a label dragged across the
        window, or placed by typing an offset, recorded no step and could
        not be undone, because the marks after it compared equal to the
        marks before.
        """
        return {name: [(x.key, x.text, tuple(x.offset), float(x.radial),
                        x.style, tuple(x.colour), int(x.size))
                       for x in group.labels]
                for name, group in self.label_sets.items()}


class UndoStack:
    """The reader's marks, as far back as :data:`DEPTH` steps.

    Not a Qt undo framework: this holds snapshots of four pieces of window
    state and is driven by one `record` call, which is the whole point — a
    QUndoCommand per path would be a command class per path.
    """

    def __init__(self, window) -> None:
        self.win = window
        self._past: list[Marks] = []
        self._future: list[Marks] = []
        #: True while undoing or redoing, so restoring the marks does not
        #: record itself as another step.
        self._restoring = False

    # ------------------------------------------------------------ reading

    @property
    def can_undo(self) -> bool:
        return len(self._past) > 1

    @property
    def can_redo(self) -> bool:
        return bool(self._future)

    def undo_description(self) -> str:
        return self._past[-1].description if self.can_undo else ""

    def redo_description(self) -> str:
        return self._future[-1].description if self.can_redo else ""

    def depth(self) -> tuple[int, int]:
        """How many steps back and forward are available."""
        return max(0, len(self._past) - 1), len(self._future)

    # ------------------------------------------------------------ writing

    def snapshot(self, description: str = "") -> Marks:
        """The marks as they are now."""
        win = self.win
        store = getattr(win, "label_store", None)
        panel = getattr(win, "measure_panel", None)
        return Marks(
            residues=list(getattr(win, "selected_residues", []) or []),
            label=str(getattr(win, "selection_label", "") or ""),
            chains=getattr(win, "selection_chains", None),
            label_sets=copy.deepcopy(getattr(store, "_sets", {})),
            measurements=list(getattr(getattr(panel, "set", None),
                                      "measurements", []) or []),
            description=description)

    def record(self, description: str) -> None:
        """Remember the marks as they are, under a name the menu can show.

        Called *after* the change, so the stack holds states rather than
        intentions, and called from the one method every selection passes
        through. A state identical to the one on top is dropped.
        """
        if self._restoring:
            return
        now = self.snapshot(description)
        if self._past and now.same_as(self._past[-1]):
            # Keep the newer description: the last thing pressed is what the
            # reader would expect to see offered.
            self._past[-1].description = description or self._past[-1].description
            return
        self._past.append(now)
        del self._past[:-DEPTH]
        self._future.clear()
        self._refresh_actions()

    def clear(self) -> None:
        """Forget everything: a new structure has been loaded.

        The marks belong to the structure they were made on — a label's
        position is a world coordinate in that entry's frame, and a
        measurement's atom indices are that entry's atoms — so offering to
        undo across a load would restore marks onto different coordinates.
        """
        self._past.clear()
        self._future.clear()
        self._past.append(self.snapshot("the structure as it loaded"))
        self._refresh_actions()

    # ------------------------------------------------------------- moving

    def undo(self) -> bool:
        if not self.can_undo:
            self.win._set_status("there is nothing to undo")
            return False
        undone = self._past.pop()
        self._future.append(undone)
        self._apply(self._past[-1])
        self.win._set_status(
            f"undone: {undone.description or 'the last change'} — "
            f"{self.depth()[0]} more step"
            f"{'s' if self.depth()[0] != 1 else ''} back, "
            f"{self.depth()[1]} forward")
        return True

    def redo(self) -> bool:
        if not self.can_redo:
            self.win._set_status("there is nothing to redo")
            return False
        state = self._future.pop()
        self._past.append(state)
        self._apply(state)
        self.win._set_status(f"redone: {state.description or 'the change'}")
        return True

    def _apply(self, marks: Marks) -> None:
        """Put the window's marks back to ``marks``."""
        win = self.win
        self._restoring = True
        try:
            store = getattr(win, "label_store", None)
            if store is not None:
                store._sets = copy.deepcopy(marks.label_sets)
                win.refresh_labels()
                # The panel lists the same labels, and its offset boxes write
                # to them: left stale, it showed the move just taken back.
                labels = getattr(win, "label_panel", None)
                if labels is not None:
                    labels.refresh()
            panel = getattr(win, "measure_panel", None)
            if panel is not None and getattr(panel, "set", None) is not None:
                panel.set.measurements = list(marks.measurements)
                panel.set.clear_pending()
                panel._refill()
                win._refresh_measurements()
            win._highlight(marks.residues, marks.label, marks.chains)
        finally:
            self._restoring = False
        self._refresh_actions()

    # -------------------------------------------------------------- menus

    def _refresh_actions(self) -> None:
        """Keep the two menu entries saying what they would do."""
        actions = getattr(self.win, "actions_by_label", {})
        undo = actions.get("Undo")
        redo = actions.get("Redo")
        # The TEXT stays "Undo": it is the label `actions_by_label`, the find
        # box and the menu tests resolve the entry by, and a label that
        # changes with the stack is a control that cannot be named. What it
        # would undo goes in the tooltip, where it can be read on hover.
        # Left ENABLED whatever the stack holds: this project's own
        # `test_every_menu_action_is_reachable_and_explained` requires every
        # entry to be pressable with a structure loaded, and a greyed entry
        # cannot say why it is grey. Pressing it with an empty stack answers
        # "there is nothing to undo" in the status bar.
        if undo is not None:
            undo.setToolTip(
                f"Take back: {self.undo_description()}" if self.can_undo
                else "Nothing the reader made is waiting to be taken back")
        if redo is not None:
            redo.setToolTip(
                f"Put back: {self.redo_description()}" if self.can_redo
                else "Nothing has been undone")
