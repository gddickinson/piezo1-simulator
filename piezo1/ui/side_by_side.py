"""Two structures in two viewports, turning together, with what they differ by.

The superposed overlay in the Compare panel answers "how different are these
two" by drawing one through the other. That is the right picture for a 3 Å
change and the wrong one for a whole blade: two models in one frame occlude
each other, and a reader cannot see what either looks like on its own. Two
panes showing the same camera answer the other half of the question — what each
one *is* — while the table below answers the first half in numbers.

**Which is which is written on the panes.** Each header names the entry and the
numbering it is read in, because the entire per-residue half of the table is in
one of those two numbering systems and a reader who does not know which is
reading the wrong protein's positions. The header is above the picture rather
than in the table for the same reason the table's banner is above its tabs.

**The right pane is the superposed copy**, not the deposited coordinates. The
panes share a camera pivot, so both must be in the shared canonical frame; the
fit that puts them there is the overlay controller's own, and the status line
names the mode it used.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout,
                             QLabel, QPushButton, QSplitter, QVBoxLayout,
                             QWidget)

from ..config import RenderSettings
from .gl_widget import ViewportWidget
from .panels.overlay_panel import SUPERPOSITION_MODES
from .side_by_side_table import DifferenceView
from .theme import tone

__all__ = ["SideBySideWindow", "PANE_KEYS"]

#: The two panes, in reading order. Used as keys everywhere so "left" and
#: "right" mean the same thing in the window, the controller and the table.
PANE_KEYS = ("left", "right")

# Interface geometry: the window opens at a size two 3-D panes and a table fit
# into. Exempt from the registered-parameter rule — no measurement depends on
# a pixel count.
_WINDOW_SIZE = (1280, 900)


class SideBySideWindow(QDialog):
    """Two linked viewports and the difference table between them."""

    compare_requested = pyqtSignal(str, str)      # pdb, superposition mode
    link_toggled = pyqtSignal(bool)
    closing = pyqtSignal()

    def __init__(self, parent=None, settings: RenderSettings | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Two structures side by side")
        self.setModal(False)
        self.resize(*_WINDOW_SIZE)

        layout = QVBoxLayout(self)
        layout.addLayout(self._controls())

        self.viewports: dict[str, ViewportWidget] = {}
        self.headers: dict[str, QLabel] = {}
        panes = QSplitter(Qt.Orientation.Horizontal)
        for key in PANE_KEYS:
            panes.addWidget(self._pane(key, settings))
        panes.setSizes([640, 640])

        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(panes)
        self.table_view = DifferenceView()
        split.addWidget(self.table_view)
        split.setSizes([540, 360])
        layout.addWidget(split, 1)

        self.status = QLabel("choose a second entry and press Compare")
        self.status.setWordWrap(True)
        tone(self.status, "muted")
        layout.addWidget(self.status)

    # ------------------------------------------------------------ building

    def _controls(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.addWidget(QLabel("Compare with"))
        self.structure_combo = QComboBox()
        self.structure_combo.setToolTip(
            "The entry drawn in the right-hand pane, superposed onto the "
            "left-hand one.\nIts own numbering is shown in that pane's header: "
            "two entries in\ndifferent numbering are joined through this "
            "project's curated\nalignment, never by an offset.")
        row.addWidget(self.structure_combo, 1)

        self.mode_combo = QComboBox()
        for label, key in SUPERPOSITION_MODES:
            self.mode_combo.addItem(label, key)
        self.mode_combo.setToolTip(
            "The same four superpositions the Superpose a structure panel "
            "offers, run by the same code.\nFIT BY SHAPE ALONE is the one that "
            "uses no residue numbers, and the only one\nthat is honest across "
            "two entries numbered differently.")
        row.addWidget(self.mode_combo, 1)

        self.compare_button = QPushButton("Compare")
        self.compare_button.setToolTip(
            "Superpose the chosen entry on the loaded one and build the "
            "difference table.")
        self.compare_button.clicked.connect(
            lambda: self.compare_requested.emit(
                self.structure_combo.currentData() or "",
                self.mode_combo.currentData()))
        row.addWidget(self.compare_button)

        self.link_check = QCheckBox("Turn both together")
        self.link_check.setChecked(True)
        self.link_check.setToolTip(
            "Copy the camera from whichever pane you move into the other — "
            "rotation, pan and zoom.\nWith it off the two panes are two "
            "different projections and a few degrees of parallax\nreads as a "
            "conformational change.")
        self.link_check.toggled.connect(self.link_toggled.emit)
        row.addWidget(self.link_check)
        return row

    def _pane(self, key: str, settings: RenderSettings | None) -> QWidget:
        holder = QWidget()
        box = QVBoxLayout(holder)
        box.setContentsMargins(0, 0, 0, 0)
        header = QLabel(f"{key.upper()} — nothing loaded")
        header.setWordWrap(True)
        tone(header, "strong", "font-weight:bold; padding:2px 4px;")
        box.addWidget(header)
        viewport = ViewportWidget(settings or RenderSettings())
        box.addWidget(viewport, 1)
        self.headers[key] = header
        self.viewports[key] = viewport
        return holder

    # ------------------------------------------------------------- filling

    def set_choices(self, records, exclude: str = "") -> None:
        self.structure_combo.clear()
        for record in records:
            if record.pdb == exclude:
                continue
            self.structure_combo.addItem(
                f"{record.pdb} — {record.state}", record.pdb)

    def set_header(self, key: str, entry: str, species: str,
                   detail: str = "") -> None:
        """Name one pane's entry and the numbering it is read in."""
        label = self.headers.get(key)
        if label is None:
            return
        side = "LEFT" if key == "left" else "RIGHT"
        text = f"{side} — {entry or 'nothing loaded'}"
        if entry:
            text += f", {species} numbering"
        if detail:
            text += f" · {detail}"
        label.setText(text)

    def set_status(self, text: str) -> None:
        self.status.setText(text)

    def panes(self) -> list:
        """The two viewports, left first, for the camera link."""
        return [self.viewports[key] for key in PANE_KEYS]

    def closeEvent(self, event) -> None:       # noqa: N802 (Qt naming)
        self.closing.emit()
        super().closeEvent(event)
