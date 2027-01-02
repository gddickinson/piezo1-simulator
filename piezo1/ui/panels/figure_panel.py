"""The Figure section: build a published panel out of what is selected.

Every control here acts on the current selection, because that is how a
figure is actually made — find the thing, then say what it is. The panel
holds no state of its own beyond the colour and the text about to be used;
the annotations live in the window's `FigureAnnotations`, and the labels in
its `LabelStore`, so a session saves them with everything else.
"""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..figure_annotations import ANNOTATION_LABELS
from ..theme import follow, tone

__all__ = ["FigurePanel", "NOTE_COLOURS"]

#: The colours a figure's own marks are drawn in. Black first: a published
#: panel's bars, boxes and text are black unless they are matching
#: something, and the matching case is why the rest are here.
NOTE_COLOURS = (
    ("Black", (0, 0, 0)),
    ("Red", (214, 39, 40)),
    ("Blue", (31, 78, 160)),
    ("Green", (33, 160, 74)),
    ("Orange", (245, 140, 31)),
    ("Purple", (140, 46, 158)),
    ("Teal", (26, 179, 179)),
    ("Yellow", (232, 224, 33)),
    ("White", (255, 255, 255)),
)


class FigurePanel(QWidget):
    """Ghosting, sticks, labels and annotations, from the selection."""

    ghost_requested = pyqtSignal()
    ghost_cleared = pyqtSignal()
    sticks_requested = pyqtSignal(object)        # carbon colour or None
    sticks_cleared = pyqtSignal()
    labels_requested = pyqtSignal()
    note_requested = pyqtSignal(str, object, str)   # kind, colour, text
    notes_cleared = pyqtSignal()
    paper_colours_requested = pyqtSignal(bool)
    membrane_labels_requested = pyqtSignal()
    domain_label_requested = pyqtSignal(str)
    figure_mode_requested = pyqtSignal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        note = QLabel(
            "A published panel is one thing coloured, everything else pale, "
            "a few side chains as sticks and every stick named. These build "
            "that from whatever is selected. Nothing here changes a measured "
            "value.")
        note.setWordWrap(True)
        tone(note, "muted", "font-size:11px;")
        follow(note)
        layout.addWidget(note)

        mode = QHBoxLayout()
        self.mode_button = QPushButton("Figure mode (white page)")
        self.mode_button.setToolTip(
            "White background, coiled helices and flat arrows, outlined "
            "shading and black labels: what a journal prints.")
        self.mode_button.clicked.connect(
            lambda: self.figure_mode_requested.emit(True))
        mode.addWidget(self.mode_button)
        self.screen_button = QPushButton("Back to screen")
        self.screen_button.clicked.connect(
            lambda: self.figure_mode_requested.emit(False))
        mode.addWidget(self.screen_button)
        layout.addLayout(mode)

        # ------------------------------------------------- the emphasis
        box = QGroupBox("The selection")
        inner = QVBoxLayout(box)
        row = QHBoxLayout()
        self.ghost_button = QPushButton("Colour it, ghost the rest")
        self.ghost_button.setToolTip(
            "Everything outside the selection goes pale grey. The move "
            "every panel of a structure paper makes, and the only reason a "
            "named helix is findable in 31,000 atoms.")
        self.ghost_button.clicked.connect(self.ghost_requested.emit)
        row.addWidget(self.ghost_button)
        self.unghost_button = QPushButton("Undo ghost")
        self.unghost_button.clicked.connect(self.ghost_cleared.emit)
        row.addWidget(self.unghost_button)
        inner.addLayout(row)

        row = QHBoxLayout()
        self.sticks_button = QPushButton("Side chains as sticks")
        self.sticks_button.setToolTip(
            "Sticks for the selected residues over whatever else is drawn, "
            "with oxygens red and nitrogens blue. Carbons keep the colour "
            "they already have unless the yellow box is ticked.")
        self.sticks_button.clicked.connect(
            lambda: self.sticks_requested.emit(self._stick_colour()))
        row.addWidget(self.sticks_button)
        self.stick_combo = QComboBox()
        self.stick_combo.addItem("their own colour", None)
        for label, rgb in NOTE_COLOURS:
            self.stick_combo.addItem(label.lower() + " carbons",
                                     tuple(c / 255.0 for c in rgb))
        self.stick_combo.setCurrentIndex(0)
        row.addWidget(self.stick_combo)
        inner.addLayout(row)

        row = QHBoxLayout()
        self.unstick_button = QPushButton("Remove sticks")
        self.unstick_button.clicked.connect(self.sticks_cleared.emit)
        row.addWidget(self.unstick_button)
        self.label_button = QPushButton("Name them (F2494)")
        self.label_button.setToolTip(
            "One label per selected residue in the paper's own format: one "
            "letter and the number.")
        self.label_button.clicked.connect(self.labels_requested.emit)
        row.addWidget(self.label_button)
        inner.addLayout(row)
        layout.addWidget(box)

        # ----------------------------------------------- the annotations
        box = QGroupBox("Marks on the figure")
        inner = QVBoxLayout(box)
        row = QHBoxLayout()
        self.kind_combo = QComboBox()
        for key, label in ANNOTATION_LABELS:
            self.kind_combo.addItem(label, key)
        row.addWidget(self.kind_combo, 1)
        self.colour_combo = QComboBox()
        for label, rgb in NOTE_COLOURS:
            self.colour_combo.addItem(label, rgb)
        row.addWidget(self.colour_combo)
        inner.addLayout(row)

        row = QHBoxLayout()
        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText("Text, e.g. ~140 Å or Beam")
        row.addWidget(self.text_edit, 1)
        self.add_button = QPushButton("Add")
        self.add_button.clicked.connect(self._emit_note)
        row.addWidget(self.add_button)
        inner.addLayout(row)

        self.note_list = QListWidget()
        self.note_list.setToolTip(
            "Everything drawn over the model. They are anchored to the "
            "atoms they were made from, so turning the model keeps each "
            "mark on the same residues.")
        inner.addWidget(self.note_list)

        row = QHBoxLayout()
        self.clear_button = QPushButton("Clear marks")
        self.clear_button.clicked.connect(self.notes_cleared.emit)
        row.addWidget(self.clear_button)
        self.paper_button = QPushButton("Paper domain colours")
        self.paper_button.setToolTip(
            "Colour the named domains as the published panels colour them. "
            "The ranges are this project's own; the colours are matched to "
            "the printed figure.")
        self.paper_button.clicked.connect(
            lambda: self.paper_colours_requested.emit(True))
        row.addWidget(self.paper_button)
        inner.addLayout(row)

        self.membrane_button = QPushButton("Out / In on the bilayer")
        self.membrane_button.setToolTip(
            "The two words against the fitted leaflets, the way a membrane "
            "protein's panels mark which side is which.")
        self.membrane_button.clicked.connect(
            self.membrane_labels_requested.emit)
        inner.addWidget(self.membrane_button)
        row = QHBoxLayout()
        self.domain_combo = QComboBox()
        for key in ("inner_helix", "outer_helix", "anchor", "beam", "cap",
                    "ctd", "latch", "repeat_a", "repeat_b", "repeat_c"):
            self.domain_combo.addItem(key.replace("_", " ").title(), key)
        row.addWidget(self.domain_combo, 1)
        self.domain_button = QPushButton("Name it")
        self.domain_button.setToolTip(
            "Write that domain's name on it, in the domain's own colour.")
        self.domain_button.clicked.connect(
            lambda: self.domain_label_requested.emit(
                self.domain_combo.currentData()))
        row.addWidget(self.domain_button)
        inner.addLayout(row)
        layout.addWidget(box)

        self.status = QLabel("no annotations")
        self.status.setWordWrap(True)
        tone(self.status, "muted", "font-size:11px;")
        follow(self.status)
        layout.addWidget(self.status)

    # ----------------------------------------------------------- helpers

    def _stick_colour(self):
        return self.stick_combo.currentData()

    def _emit_note(self) -> None:
        self.note_requested.emit(self.kind_combo.currentData(),
                                 self.colour_combo.currentData(),
                                 self.text_edit.text().strip())

    def show_notes(self, notes) -> None:
        """List what is drawn, newest last, and say how many there are."""
        self.note_list.clear()
        for item in notes.all():
            text = getattr(item, "text", "") or item.label or ""
            self.note_list.addItem(f"{item.kind}: {text}" if text
                                   else item.kind)
        self.status.setText(notes.describe())
