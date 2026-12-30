"""The pop-up that shows what the sequence's colours mean."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QLabel, QScrollArea, QVBoxLayout,
                             QWidget)

from .sequence_key import key_entries, mode_note

__all__ = ["SequenceKeyDialog"]


class SequenceKeyDialog(QDialog):
    """A swatch and a meaning per colour, for the mode on screen.

    Not modal: a reader checks the key *while* reading the sequence, so it
    stays open beside the window and follows the colour mode as it changes.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("What the colours mean")
        self.setWindowFlag(Qt.WindowType.Tool, True)
        self.resize(360, 420)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setStyleSheet("color:#aeb6c3; font-size:11px;")
        outer.addWidget(self.note)

        area = QScrollArea()
        area.setWidgetResizable(True)
        self._body = QWidget()
        self._layout = QVBoxLayout(self._body)
        self._layout.setContentsMargins(0, 4, 0, 4)
        self._layout.setSpacing(4)
        area.setWidget(self._body)
        outer.addWidget(area, 1)

        self._rows: list[QLabel] = []

    def show_mode(self, mode: str, *, numbering: str = "human",
                  annotations=None) -> None:
        """Rebuild for one colouring mode."""
        for row in self._rows:
            row.setParent(None)
        self._rows = []
        self.note.setText(mode_note(mode))
        entries = key_entries(mode, numbering=numbering,
                              annotations=annotations)
        if not entries:
            label = QLabel("This scheme draws every residue the same.")
            label.setStyleSheet("color:#c3cad8; font-size:11px;")
            self._layout.addWidget(label)
            self._rows.append(label)
        for entry in entries:
            # bgcolor on the cell, not a sized <div>: Qt's rich text ignores
            # width and height on a div, which drew every swatch as a sliver.
            label = QLabel(
                f'<table cellspacing="0" cellpadding="0"><tr>'
                f'<td bgcolor="{entry.colour}">&nbsp;&nbsp;&nbsp;&nbsp;</td>'
                f'<td>&nbsp;&nbsp;</td>'
                f'<td><b>{entry.label}</b>'
                + (f'<br><span style="color:#8a919e;">{entry.detail}</span>'
                   if entry.detail else "")
                + '</td></tr></table>')
            label.setTextFormat(Qt.TextFormat.RichText)
            label.setStyleSheet("color:#c3cad8; font-size:11px;")
            self._layout.addWidget(label)
            self._rows.append(label)
        self._layout.addStretch(1)
        self._fit()

    def _fit(self) -> None:
        """Size to the content, up to a height that still fits beside the
        sequence: four chemistry classes should not open a half-empty panel,
        and twenty-one domains should scroll rather than fill the screen."""
        wanted = self._body.sizeHint().height() + self.note.sizeHint().height()
        self.resize(self.width(), max(140, min(wanted + 40, 520)))

    def body_text(self) -> str:
        """Everything the dialog says, for tests and for a quick read."""
        return " ".join([self.note.text()]
                        + [row.text() for row in self._rows])
