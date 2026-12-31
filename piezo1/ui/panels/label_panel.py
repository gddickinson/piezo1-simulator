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
    QVBoxLayout,
    QWidget,
)

from ..labels import LABEL_STYLES, Label, ResidueAnchor
from ..theme import tone

__all__ = ["LabelPanel", "DEFAULT_SET"]

#: The set a label joins when the reader has not made another.
DEFAULT_SET = "My labels"


class LabelPanel(QWidget):
    """Add, rename, restyle and hide labels on the loaded structure."""

    labels_changed = pyqtSignal()

    def __init__(self, win, parent=None) -> None:
        super().__init__(parent)
        self._win = win
        self._set = DEFAULT_SET

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        note = QLabel("Select a residue in the view, then Add. The label "
                      "follows that residue when you turn the model or "
                      "load another entry.")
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
        layout.addWidget(self.label_list, 1)

        self.text_edit = QLineEdit()
        self.text_edit.setPlaceholderText("What this points at")
        self.text_edit.editingFinished.connect(self.apply_text)
        layout.addWidget(self.text_edit)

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
        added = 0
        for res in residues:
            added += self._store().add(
                              self._set,
                              Label(self._default_text(res, structure),
                                    ResidueAnchor(int(res)), style=style))
        repeated = len(residues) - added
        self.status.setText(
            f"Added {added} label{'s' if added != 1 else ''}."
            + (f" {repeated} residue{'s' if repeated != 1 else ''} already "
               f"carried that label." if repeated else ""))
        self.refresh()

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

    def apply_text(self) -> None:
        label = self._selected()
        if label is None:
            return
        text = self.text_edit.text().strip()
        if not text or text == label.text:
            return
        label.text = text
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
