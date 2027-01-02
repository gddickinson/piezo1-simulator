"""The Labels section of the Annotate panel.

Labels are made from what the reader has already selected, so the path is
click a residue, press Add, type the name — never type coordinates. The
panel owns no labels of its own: it edits the window's
:class:`piezo1.ui.labels.LabelStore`, which is also what the paper
figures write into.
"""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..labels import (DEFAULT_OFFSET, LABEL_STYLES, Label,
                      anchor_for_selection)
from ..theme import tone

__all__ = ["LabelPanel", "DEFAULT_SET"]

#: The set a label joins when the reader has not made another.
DEFAULT_SET = "My labels"

#: How far the offset boxes reach, in pixels. Larger than any window this
#: runs in would put the text off screen with no way back but Reset.
OFFSET_LIMIT = 2000

#: Where a new label starts, as the boxes show it: pixels above the residue.
DEFAULT_UP = int(-DEFAULT_OFFSET[1])


class LabelPanel(QWidget):
    """Add, rename, restyle and hide labels on the loaded structure."""

    labels_changed = pyqtSignal()

    def __init__(self, win, parent=None) -> None:
        super().__init__(parent)
        self._win = win
        self._set = DEFAULT_SET

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        note = QLabel("Three steps: click a residue in the view, press "
                      "<b>Add on selection</b>, then pick the new label in "
                      "the list and type what it should say in the "
                      "<b>Label text</b> box. The label follows that residue "
                      "when you turn the model or load another entry.")
        note.setWordWrap(True)
        tone(note, "muted", "font-size:11px;")
        layout.addWidget(note)

        row = QHBoxLayout()
        self.add_button = QPushButton("Add on selection")
        self.add_button.clicked.connect(self.add_from_selection)
        row.addWidget(self.add_button)

        self.style_combo = QComboBox()
        self.style_combo.addItems(LABEL_STYLES)
        self.style_combo.setToolTip(
            "plain: text on a leader line. boxed: a panel behind it, for a "
            "pale background. arrow: a head on the atom it names.")
        row.addWidget(self.style_combo)
        layout.addLayout(row)

        self.label_list = QListWidget()
        self.label_list.currentRowChanged.connect(self._load_editor)
        # Double-clicking a row is the gesture people try first when they
        # want to rename something in a list, so it takes them to the box
        # that does the renaming instead of doing nothing.
        self.label_list.itemDoubleClicked.connect(
            lambda _item: self.focus_text())
        layout.addWidget(self.label_list, 1)

        # The editor, captioned. An unlabelled line edit under a list was
        # the whole of "how do I write the text?", and a placeholder
        # disappears the moment anything is typed.
        self.text_caption = QLabel("Label text — what this label says on "
                                   "screen:")
        self.text_caption.setWordWrap(True)
        tone(self.text_caption, "muted", "font-size:11px;")
        layout.addWidget(self.text_caption)

        text_row = QHBoxLayout()
        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText(
            "Type the words for the selected label, then press Enter")
        self.text_edit.setToolTip(
            "The text drawn beside the residue. Select a label in the list "
            "above, type here, and press Enter or Set text.")
        self.text_edit.editingFinished.connect(self.apply_text)
        text_row.addWidget(self.text_edit, 1)
        self.apply_button = QPushButton("Set text")
        self.apply_button.setToolTip(
            "Give the selected label the words typed on the left.")
        self.apply_button.clicked.connect(self.apply_text)
        text_row.addWidget(self.apply_button)
        layout.addLayout(text_row)

        # Where the text sits relative to what it names. The same two
        # numbers the drag writes, so a reader can drag it roughly there and
        # then type the last few pixels — or type them all, with no mouse.
        self.place_caption = QLabel(
            "Position — drag the label in the view, or set the pixels here "
            "(right and up from the residue):")
        self.place_caption.setWordWrap(True)
        tone(self.place_caption, "muted", "font-size:11px;")
        layout.addWidget(self.place_caption)

        place_row = QHBoxLayout()
        place_row.addWidget(QLabel("right"))
        self.offset_x = QSpinBox()
        self.offset_x.setRange(-OFFSET_LIMIT, OFFSET_LIMIT)
        self.offset_x.setSuffix(" px")
        self.offset_x.setToolTip(
            "Pixels right of the residue. Negative is left.")
        self.offset_x.valueChanged.connect(self._offset_typed)
        place_row.addWidget(self.offset_x)
        place_row.addWidget(QLabel("up"))
        self.offset_y = QSpinBox()
        self.offset_y.setRange(-OFFSET_LIMIT, OFFSET_LIMIT)
        self.offset_y.setSuffix(" px")
        self.offset_y.setToolTip(
            "Pixels above the residue. Negative is below.")
        self.offset_y.valueChanged.connect(self._offset_typed)
        place_row.addWidget(self.offset_y)
        self.reset_button = QPushButton("Reset")
        self.reset_button.setToolTip(
            f"Back to where a new label starts, {DEFAULT_UP} px above the "
            f"residue.")
        self.reset_button.clicked.connect(self.reset_offset)
        place_row.addWidget(self.reset_button)
        layout.addLayout(place_row)

        buttons = QHBoxLayout()
        self.remove_button = QPushButton("Remove")
        self.remove_button.clicked.connect(self.remove_selected)
        buttons.addWidget(self.remove_button)
        self.clear_button = QPushButton("Clear all")
        self.clear_button.clicked.connect(self.clear_set)
        buttons.addWidget(self.clear_button)
        layout.addLayout(buttons)

        self.visible_check = QCheckBox("Show labels")
        self.visible_check.setChecked(True)
        self.visible_check.toggled.connect(self._on_visible)
        layout.addWidget(self.visible_check)

        self.status = QLabel()
        self.status.setWordWrap(True)
        tone(self.status, "muted", "font-size:11px;")
        layout.addWidget(self.status)

    # ------------------------------------------------------------- the set

    def current_set(self) -> str:
        return self._set

    def _store(self):
        return self._win.label_store

    # -------------------------------------------------------------- adding

    def add_from_selection(self) -> None:
        """One label per selected residue, named after the residue."""
        residues = list(getattr(self._win, "selected_residues", []) or [])
        if not residues:
            self.status.setText(
                "Nothing to label: select one or more residues in the view "
                "first.")
            return
        style = self.style_combo.currentText() or "plain"
        structure = getattr(self._win, "structure", None)
        # The protomer the click landed on, so the label sits on the residue
        # that was selected rather than on the three-fold axis between its
        # three copies. See `anchor_for_selection`.
        chains = getattr(self._win, "selection_chains", None)
        added = 0
        for res in residues:
            added += self._store().add(
                              self._set,
                              Label(self._default_text(res, structure),
                                    anchor_for_selection(res, chains),
                                    style=style))
        repeated = len(residues) - added
        self.status.setText(
            f"Added {added} label{'s' if added != 1 else ''}."
            + (f" {repeated} residue{'s' if repeated != 1 else ''} already "
               f"carried that label." if repeated else "")
            + (" It is named after the residue for now — type its words in "
               "the Label text box below and press Enter." if added else ""))
        self.refresh()
        if added:
            # Land on the label just made, with its text selected, so that
            # typing replaces it. Otherwise the reader has to work out that
            # the box below edits whichever row is current.
            self.label_list.setCurrentRow(self.label_list.count() - 1)
            self.focus_text()

    @staticmethod
    def _default_text(res_seq: int, structure) -> str:
        """The residue's name and number, which is what a reader wants read.

        Falls back to the number alone when the structure cannot say what
        the residue is, rather than inventing a name for it.
        """
        if structure is None:
            return str(res_seq)
        mask = structure.res_seq == res_seq
        if not mask.any():
            return str(res_seq)
        name = str(structure.res_name[mask][0]).strip().title()
        return f"{name} {res_seq}" if name else str(res_seq)

    # ------------------------------------------------------------- editing

    def _labels(self) -> list:
        return self._store().get(self._set).labels

    def _selected(self) -> Label | None:
        row = self.label_list.currentRow()
        labels = self._labels()
        return labels[row] if 0 <= row < len(labels) else None

    def _load_editor(self, _row: int = -1) -> None:
        label = self._selected()
        self.text_edit.setText(label.text if label is not None else "")
        self._show_offset(label)

    # ------------------------------------------------------------ position

    def _show_offset(self, label) -> None:
        """Put a label's offset in the boxes without writing it back.

        Signals are blocked because `setValue` fires `valueChanged`, which
        would place the label at the number just read from it — harmless
        until the label came from a drag, whose two pixels of rounding would
        then be written back as an edit.
        """
        for box in (self.offset_x, self.offset_y):
            box.blockSignals(True)
            box.setEnabled(label is not None)
        if label is not None:
            self.offset_x.setValue(int(round(label.offset[0])))
            # Up is positive in the boxes and negative in pixels, because
            # the reader is placing text on a model, not addressing a raster.
            self.offset_y.setValue(int(round(-label.offset[1])))
        else:
            self.offset_x.setValue(0)
            self.offset_y.setValue(0)
        for box in (self.offset_x, self.offset_y):
            box.blockSignals(False)

    def show_offset_of(self, key: str) -> None:
        """Refresh the boxes if they are showing the label with this key."""
        label = self._selected()
        if label is not None and label.key == key:
            self._show_offset(label)

    def _offset_typed(self) -> None:
        """The boxes were changed by hand: place the selected label there."""
        label = self._selected()
        if label is None:
            return
        self._store().place(label.key, float(self.offset_x.value()),
                            float(-self.offset_y.value()))
        self.status.setText(
            f"\u201c{label.text}\u201d sits {self.offset_x.value()} px right "
            f"and {self.offset_y.value()} px up from the residue.")
        self.labels_changed.emit()

    def reset_offset(self) -> None:
        """Back to where a new label starts."""
        label = self._selected()
        if label is None:
            self.status.setText("No label chosen: pick one in the list above.")
            return
        self._store().place(label.key, *DEFAULT_OFFSET)
        self._show_offset(label)
        self.status.setText(
            f"\u201c{label.text}\u201d is back {DEFAULT_UP} px above its "
            f"residue.")
        self.labels_changed.emit()

    def dragged(self, key: str, dx: float, dy: float) -> None:
        """A label was dragged in the view: move it and follow in the boxes.

        One path for both ways of placing a label. Dragging clears the radial
        reach (see `LabelStore.move`), so a label placed by hand stays where
        it was put instead of being re-aimed from the middle of its set on
        the next frame.
        """
        label = self._store().move(key, dx, dy)
        if label is None:
            return
        self.show_offset_of(key)
        # Redraw, but do not announce the change: `labels_changed` is what
        # records an undo step, and a deep copy of every label set per mouse
        # move would both cost and bury the reader's undo history under one
        # gesture. `drag_finished` announces it once.
        self._win.refresh_labels()

    def drag_finished(self, key: str) -> None:
        """The reader let go: one redraw and one undo step for the gesture."""
        label = self._store().find(key)
        if label is not None:
            self.status.setText(
                f"\u201c{label.text}\u201d moved to "
                f"{int(round(label.offset[0]))} px right and "
                f"{int(round(-label.offset[1]))} px up from its residue.")
        self.labels_changed.emit()

    def focus_text(self) -> None:
        """Put the cursor in the text box, ready to replace what is there."""
        self.text_edit.setFocus()
        self.text_edit.selectAll()

    def apply_text(self) -> None:
        """Give the selected label the typed words.

        Says why nothing happened when nothing does. Typing into the box with
        no label chosen, or with the box emptied, used to return in silence,
        which reads as the panel ignoring the text.
        """
        label = self._selected()
        if label is None:
            self.status.setText(
                "No label chosen: pick one in the list above, then type its "
                "text here." if self._labels() else
                "No labels yet: select a residue in the view and press Add "
                "on selection.")
            return
        text = self.text_edit.text().strip()
        if not text:
            self.status.setText(
                "A label needs some text. The box is empty, so "
                f"\u201c{label.text}\u201d is unchanged — use Remove to take "
                "the label off.")
            self.text_edit.setText(label.text)
            return
        if text == label.text:
            return
        was, label.text = label.text, text
        self.status.setText(f"\u201c{was}\u201d now reads \u201c{text}\u201d.")
        self.refresh()

    def remove_selected(self) -> None:
        label = self._selected()
        if label is None:
            return
        self._store().remove(self._set, label.key)
        self.refresh()

    def clear_set(self) -> None:
        self._store().clear(self._set)
        self.refresh()

    def _on_visible(self, on: bool) -> None:
        self._store().set_visible(self._set, on)
        self.labels_changed.emit()

    # ------------------------------------------------------------ redrawing

    def refresh(self) -> None:
        """Rebuild the list and redraw, keeping the row that was selected."""
        row = self.label_list.currentRow()
        self.label_list.blockSignals(True)
        self.label_list.clear()
        for label in self._labels():
            self.label_list.addItem(f"{label.text}  ({label.style})")
        self.label_list.blockSignals(False)
        if 0 <= row < self.label_list.count():
            self.label_list.setCurrentRow(row)
        self.labels_changed.emit()
