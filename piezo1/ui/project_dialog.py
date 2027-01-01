"""What a project file is about to contain, in two named halves.

A hand-over file is the one artefact whose reader is not the person who made
it. The receiving reader has to be able to tell, without opening the JSON,
which numbers this application measured and which sentences the sender wrote —
and the sender has to be able to see it before they send it. So saving a
project goes through this dialog rather than straight to a file chooser: the
left half lists the measured records with the structure each was computed on,
the right half lists the reader's own views, notes and file references, and the
title and notes boxes are the only things in the window the reader can type
into.

The same split is written into the file under ``what_is_what``
(:data:`piezo1.io.project_file.WHAT_IS_WHAT`), so the statement survives the
hand-over even if this dialog is never seen again.
"""

from __future__ import annotations

from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
                             QLineEdit, QListWidget, QPlainTextEdit,
                             QVBoxLayout)

from .theme import tone

__all__ = ["ProjectSummaryDialog"]


class ProjectSummaryDialog(QDialog):
    """Confirm what goes into a project file, and name it."""

    def __init__(self, project, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Save project")
        self.setModal(True)
        self.resize(820, 560)
        self.project = project

        layout = QVBoxLayout(self)
        heading = QLabel(
            "A project file is a session plus everything a colleague would "
            "need to read it. The two halves below are kept apart in the file "
            "as well as here.")
        heading.setWordWrap(True)
        tone(heading, "body")
        layout.addWidget(heading)

        self.title_edit = QLineEdit(project.title)
        self.title_edit.setToolTip("What this project is called.")
        layout.addWidget(QLabel("Title"))
        layout.addWidget(self.title_edit)

        columns = QHBoxLayout()
        columns.addLayout(self._column(
            "Measured by this application",
            "Frozen records: the value, the structure it was measured on, and "
            "whether the parameter registry was at its documented defaults. "
            "Opening the project shows them; it never recomputes them and "
            "never applies them to the model.",
            [m.summary() for m in project.measurements]
            or ["nothing measured yet"], "measurements"))
        columns.addLayout(self._column(
            "Yours",
            "Saved views with the captions you wrote, your notes, and "
            "references to your own files. This application never writes into "
            "any of them and never computes from them.",
            self._reader_rows(project) or ["nothing of your own yet"],
            "reader"))
        layout.addLayout(columns, 1)

        layout.addWidget(QLabel("Notes (yours)"))
        self.notes_edit = QPlainTextEdit(
            "\n".join(n.text for n in project.notes))
        self.notes_edit.setPlaceholderText(
            "Anything the person you hand this to should read first.")
        self.notes_edit.setToolTip(
            "Your own prose. Saved verbatim under the project's notes, never "
            "as a measurement.")
        layout.addWidget(self.notes_edit)

        warning = project.provenance_warning()
        if warning:
            note = QLabel(warning)
            note.setWordWrap(True)
            tone(note, "warn", "font-weight:bold;")
            layout.addWidget(note)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _column(self, title: str, explanation: str, rows: list[str],
                key: str) -> QVBoxLayout:
        box = QVBoxLayout()
        label = QLabel(title)
        tone(label, "strong", "font-weight:bold;")
        box.addWidget(label)
        why = QLabel(explanation)
        why.setWordWrap(True)
        tone(why, "muted", "font-size:11px;")
        box.addWidget(why)
        listing = QListWidget()
        listing.addItems(rows)
        setattr(self, f"{key}_list", listing)
        box.addWidget(listing, 1)
        return box

    @staticmethod
    def _reader_rows(project) -> list[str]:
        rows = [f"view {i + 1}: {v.describe()}"
                for i, v in enumerate(project.storyboard.views)]
        rows += [f"note: {n.text[:70]}" for n in project.notes if n.text]
        rows += [f"file: {f.path}" for f in project.files]
        return rows

    def apply(self) -> None:
        """Write the reader's title and notes back onto the project."""
        from ..io.project_file import ReaderNote

        self.project.title = self.title_edit.text().strip() or "Untitled project"
        text = self.notes_edit.toPlainText().strip()
        self.project.notes = [ReaderNote(text=text, about="project")] if text else []
