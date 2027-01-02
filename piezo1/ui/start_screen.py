"""**Four doors**, because a first-time reader arrives holding one of four things.

Until this existed the viewer's whole answer to "what do I do with this" was to
open the tutorials panel once, on the first run, and leave a reader to choose
between nine tutorials by title. That serves the reader who came to learn
PIEZO1 and nobody else: somebody holding a structure of their own, a list of
residues from a collaborator, or a paper they are trying to follow each has a
different first question, and each was left to find the answer by reading a
menu.

So the first run offers four doors, each opening the thing that answers it
rather than a page about it:

- **I am new to PIEZO1** — the Meet PIEZO1 tutorial, at its first step.
- **I have a structure** — the chapter on opening your own file, with the
  file-open dialog one press away.
- **I have a list of residues** — *Find anything*, where a residue number
  selects that residue on the model.
- **I am reading a paper** — the paper walk-throughs, each figure rebuilt from
  deposited coordinates and marked with how close the rebuild is.

**Not modal.** The doors are an offer, not a question that has to be answered
before the application will work, and a modal window on first run is a window
somebody has to dismiss before they can look at the thing they opened.
"""

from __future__ import annotations

from dataclasses import dataclass

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from .markers import render_html
from .theme import ink, size_text, tone

__all__ = ["DOORS", "Door", "StartScreen"]


@dataclass(frozen=True)
class Door:
    """One way in: what the reader is holding, and what answers it."""

    key: str
    title: str
    #: What pressing it does, in the reader's terms.
    promise: str
    #: The window method it calls, by name, so the doors stay data.
    opens: str


DOORS: tuple[Door, ...] = (
    Door("new", "I am new to PIEZO1",
         "Nine steps: what it looks like, how force opens it, and what this "
         "viewer cannot tell you. No background needed.",
         "_door_new_to_piezo1"),
    Door("structure", "I have a structure",
         "How an opened file is read — its numbering measured from the file "
         "itself — and the chapter that walks you through opening one.",
         "_door_my_structure"),
    Door("residues", "I have a list of residues",
         "Type a residue number to select it on the model, with its domain, "
         "any curated site and any variant reported there.",
         "_door_my_residues"),
    Door("paper", "I am reading a paper",
         "A catalogued paper's figures rebuilt from its own deposited "
         "coordinates, each marked with how close the rebuild is.",
         "_door_reading_a_paper"),
)


class StartScreen(QDialog):
    """The four doors, as four buttons that each say what they open."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self.setWindowTitle("PIEZO1 Simulator — where to start")
        self.setModal(False)
        self.resize(560, 420)
        self._window = window
        self.buttons: dict[str, QPushButton] = {}

        layout = QVBoxLayout(self)
        heading = QLabel("What are you holding?")
        tone(heading, "strong", "font-size:16px;")
        layout.addWidget(heading)
        intro = QLabel(render_html(
            "Each of these opens the thing that answers it. Nothing here is "
            "a setting: [[Learn ▸ Where to start]] brings the doors back, "
            "and Ctrl+F finds any control by name at any time."))
        intro.setWordWrap(True)
        tone(intro, "muted")
        layout.addWidget(intro)

        for door in DOORS:
            layout.addLayout(self._door_row(door))
        layout.addStretch(1)

        row = QHBoxLayout()
        row.addStretch(1)
        later = QPushButton("I will find my own way")
        later.setToolTip(render_html(
            "Close this. [[Learn ▸ Where to start]] brings it back."))
        later.clicked.connect(self.reject)
        row.addWidget(later)
        layout.addLayout(row)

    def _door_row(self, door: Door) -> QVBoxLayout:
        box = QVBoxLayout()
        box.setSpacing(1)
        button = QPushButton(door.title)
        button.setToolTip(render_html(door.promise))
        button.setMinimumHeight(34)
        button.clicked.connect(lambda _=False, d=door: self.choose(d))
        box.addWidget(button)
        promise = QLabel(door.promise)
        promise.setWordWrap(True)
        size_text(promise, f"color:{ink('muted')}; font-size:11px;")
        promise.setAlignment(Qt.AlignmentFlag.AlignTop)
        box.addWidget(promise)
        self.buttons[door.key] = button
        return box

    def choose(self, door: Door) -> str:
        """Open what this door opens, and close. Returns what it called."""
        self.accept()
        handler = getattr(self._window, door.opens, None)
        if handler is None:                       # pragma: no cover - wiring
            self._window._set_status(
                f"{door.title}: this build has no {door.opens}")
            return ""
        handler()
        return door.opens
