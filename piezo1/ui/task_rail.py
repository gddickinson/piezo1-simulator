"""**The rail**: six named buttons, one panel at a time.

What this replaces: eight docks, five of them tabified onto each other, so four
were invisible at any moment and the only route to them was a nine-pixel tab
strip along a panel's bottom edge.

It is a toolbar and not a dock, deliberately. A dock can be closed, and a closed
rail would leave the user exactly where they started with no way back — the
feature that is meant to make everything findable must not itself be losable.
So it is fixed to the right edge, not movable, not floatable, not closable.

``select`` raises on a name it does not know rather than guessing. A rail that
silently did nothing for a typo'd group would be the same class of defect as a
tutorial naming a tab that does not exist.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import QToolBar

from .feature_map import GROUPS, features_in

__all__ = ["TaskRail", "RAIL_ICON_SIZE"]

#: Interface geometry, not a scientific parameter.
RAIL_ICON_SIZE = 18


class TaskRail(QToolBar):
    """One button per task group, exactly one of them checked."""

    group_selected = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__("Tasks", parent)
        self.setObjectName("task_rail")
        self.setMovable(False)
        self.setFloatable(False)
        self.setAllowedAreas(Qt.ToolBarArea.RightToolBarArea)
        self.setToolButtonStyle(
            Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.setIconSize(self.iconSize().scaled(
            RAIL_ICON_SIZE, RAIL_ICON_SIZE, Qt.AspectRatioMode.KeepAspectRatio))

        self._actions: dict[str, QAction] = {}
        self._exclusive = QActionGroup(self)
        self._exclusive.setExclusive(True)

        for group in GROUPS:
            # Qt reads a single & as a mnemonic marker and drops it, which
            # drew "Tags  ligands"; doubling it puts one on the screen.
            action = QAction(group.replace("&", "&&"), self)
            action.setCheckable(True)
            action.setToolTip(self._tooltip(group))
            action.setStatusTip(f"{group}: {self._what(group)}")
            action.triggered.connect(
                lambda _=False, key=group: self.select(key))
            self._exclusive.addAction(action)
            self.addAction(action)
            self._actions[group] = action

        self._current = ""

    def action_for(self, group: str) -> QAction:
        """The rail's button for a task group, by the group's own name."""
        return self._actions[group]

    # ------------------------------------------------------------ tooltips

    @staticmethod
    def _what(group: str) -> str:
        labels = [f.label for f in features_in(group)]
        head = ", ".join(labels[:3])
        return f"{head}…" if len(labels) > 3 else head

    def _tooltip(self, group: str) -> str:
        return (f"<b>{group}</b><br>{self._what(group)}<br><br>"
                f"{len(features_in(group))} things this group can do")

    # ------------------------------------------------------------ choosing

    def select(self, group: str) -> None:
        """Show one group's panel. Raises ``KeyError`` for an unknown name."""
        action = self._actions[group]          # KeyError: not guessed at
        if not action.isChecked():
            action.setChecked(True)
        self._current = group
        self.group_selected.emit(group)

    def current(self) -> str:
        return self._current
