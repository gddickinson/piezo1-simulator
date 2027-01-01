"""Asking the reader which numbering an unplaceable file is in.

Separate from :mod:`piezo1.ui.opened_record`, which measures, because this one
puts a window on screen and that one must stay importable without a Qt
application — the measurement is also what the command line and the tests use.

The dialog is shown only when the measurement *fails*: the file's residue names
agree with no committed reference above the registered floor, or they agree
with one only after a splice shift. Every confident file is read as what it
measures as, with no question asked.

What the dialog refuses to do is pick a default for the reader. The buttons are
the two numberings this project holds curated annotation in, and "do not
annotate" — which is the choice that cannot be wrong, and so is the one the
Escape key and a closed window both mean.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox

__all__ = ["ask_numbering", "question_text"]


def question_text(structure, identity) -> str:
    """What the reader is told before being asked, with the measurement."""
    scored = ", ".join(
        f"{name} {identity.scores.get(name, 0.0):.3f}"
        for name in sorted(identity.scores, key=identity.scores.get,
                           reverse=True)[:4])
    lead = (f"<b>{structure.name}</b> cannot be placed by residue number. "
            f"Its residue names agree best with <b>{identity.reference}</b> at "
            f"{identity.identity:.3f} over {identity.n_scored} residues, and "
            f"the next reference reaches {identity.runner_up_identity:.3f} — "
            f"a margin too small to read annotation by.")
    if identity.splice is not None:
        lead = (f"<b>{structure.name}</b> is numbered in a splice isoform's "
                f"own coordinates: {identity.splice.summary()}. Annotation "
                f"applied by canonical residue number is wrong past the "
                f"splice site.")
    return (f"{lead}<p>Scores: {scored}."
            f"<p>Domains, functional residues and variants are placed by "
            f"residue number, so the wrong choice here annotates the wrong "
            f"positions and nothing on screen would contradict it. "
            f"<b>Do not annotate</b> draws the structure and leaves every "
            f"annotation off.")


def ask_numbering(window, structure, identity) -> str:
    """Which numbering to read this file in: ``"human"``, ``"mouse"``, ``"none"``.

    ``"none"`` whenever the reader declines or dismisses the window, because
    declining to annotate is the only answer that cannot put a domain in the
    wrong place.
    """
    box = QMessageBox(window)
    box.setWindowTitle("Which numbering is this file in?")
    box.setIcon(QMessageBox.Icon.Question)
    box.setTextFormat(Qt.TextFormat.RichText)
    box.setText(question_text(structure, identity))
    human = box.addButton("Read as human PIEZO1",
                          QMessageBox.ButtonRole.AcceptRole)
    mouse = box.addButton("Read as mouse PIEZO1",
                          QMessageBox.ButtonRole.AcceptRole)
    none = box.addButton("Do not annotate", QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(none)
    box.setEscapeButton(none)
    box.exec()
    clicked = box.clickedButton()
    if clicked is human:
        return "human"
    if clicked is mouse:
        return "mouse"
    return "none"
