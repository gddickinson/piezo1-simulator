"""The glossary window: every term, its one sentence, and a Show me.

Not modal, for the same reason the guide is not: a reader looks a word up
*while* driving the viewer, and the whole point of Show me is that the model
behind this window changes when it is pressed.

The sentences and the shows are data in :mod:`piezo1.glossary`; this window
lists them and presses them. The source line under each sentence is shown on
purpose — a definition with a number in it has to say where the number came
from, like everything else in this application.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
)

from ..glossary import TERMS, term_by_word
from .glossary_show import show_term
from .theme import ink, tone

__all__ = ["GlossaryWindow"]


class GlossaryWindow(QDialog):
    """A filterable list of terms, with the sentence and the Show me button."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self.setWindowTitle("PIEZO1 Simulator — Glossary")
        self.resize(620, 560)
        self.setModal(False)
        self._window = window

        layout = QVBoxLayout(self)
        self.query = QLineEdit()
        self.query.setPlaceholderText(
            f"Filter {len(TERMS)} terms — gate, pLDDT, wetting…")
        self.query.textChanged.connect(self._refill)
        layout.addWidget(self.query)

        self.terms = QListWidget()
        self.terms.currentRowChanged.connect(self._on_row)
        layout.addWidget(self.terms, 2)

        self.sentence = QLabel("")
        self.sentence.setWordWrap(True)
        self.sentence.setTextFormat(Qt.TextFormat.RichText)
        self.sentence.setMinimumHeight(90)
        self.sentence.setAlignment(Qt.AlignmentFlag.AlignTop)
        tone(self.sentence, "body", box="note")
        layout.addWidget(self.sentence, 1)

        row = QHBoxLayout()
        self.show_button = QPushButton("Show me")
        self.show_button.setToolTip(
            "Mark the term on the model, draw it, recolour by it, or take "
            "you to the control that measures it — whichever this term has.")
        self.show_button.clicked.connect(self.show_current)
        row.addWidget(self.show_button)
        row.addStretch(1)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        row.addWidget(close)
        layout.addLayout(row)

        self._refill("")

    # ------------------------------------------------------------ listing

    def _refill(self, text: str = "") -> None:
        needle = str(text).strip().lower()
        self.terms.clear()
        for term in TERMS:
            if needle and needle not in (term.word + " " + term.plain).lower():
                continue
            item = QListWidgetItem(term.word)
            item.setToolTip(term.plain)
            item.setData(Qt.ItemDataRole.UserRole, term.word)
            self.terms.addItem(item)
        if self.terms.count():
            self.terms.setCurrentRow(0)
        else:
            self.sentence.setText(f"No term here is called “{text.strip()}”.")

    def current_term(self):
        item = self.terms.currentItem()
        if item is None:
            return None
        return term_by_word(str(item.data(Qt.ItemDataRole.UserRole)))

    def _on_row(self, _row: int) -> None:
        term = self.current_term()
        if term is None:
            return
        self.sentence.setText(
            f"<b>{term.word}</b> — {term.plain}"
            f"<br><span style='color:{ink('muted')}'>Source: {term.source}. "
            f"Show me: {term.kind} {term.target}.</span>")

    # ------------------------------------------------------------ showing

    def show_current(self) -> str:
        """Press this term's Show me. Returns the sentence it reported."""
        term = self.current_term()
        if term is None:
            return ""
        said = show_term(self._window, term)
        if said:
            self._window._set_status(said)
        return said

    def select(self, word: str) -> bool:
        """Put the cursor on one term, for a hover that asked to see it."""
        for row in range(self.terms.count()):
            if self.terms.item(row).text() == word:
                self.terms.setCurrentRow(row)
                return True
        return False
