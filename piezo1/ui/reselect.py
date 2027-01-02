"""**A row that is already current still answers a click.**

Qt's lists report a *change* of row. After "Clear highlight", a click on a
residue, or an undo, the row of the last choice is still the current one, so
clicking it again changed nothing and the list did nothing: the reader pressed
"Cap" and no cap was marked. :func:`answer_every_click` adds the missing case
and leaves the change signal to do the rest, so a row chosen by keyboard or by
a first click runs its handler once.
"""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtWidgets import QAbstractItemView

__all__ = ["answer_every_click"]


class _AlreadyCurrent(QObject):
    """Remembers which row was current when the mouse went down."""

    def __init__(self, view: QAbstractItemView, slot) -> None:
        super().__init__(view)
        self._view, self._slot, self._row = view, slot, -1
        view.viewport().installEventFilter(self)
        view.clicked.connect(self._clicked)

    def eventFilter(self, _obj, event) -> bool:      # noqa: N802 (Qt naming)
        if event.type() == QEvent.Type.MouseButtonPress:
            self._row = self._view.currentIndex().row()
        return False

    def _clicked(self, index) -> None:
        if index.row() == self._row:
            self._slot()


def answer_every_click(view: QAbstractItemView, slot) -> None:
    """Call ``slot()`` when the row that is already current is clicked."""
    _AlreadyCurrent(view, slot)
