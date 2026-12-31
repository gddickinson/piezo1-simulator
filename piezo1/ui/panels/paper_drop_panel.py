"""Drop a paper in, see what would be sent, then decide.

Two things are true before anything leaves this machine: the reader can
see the text that would go, and they have ticked a box for *this* paper
saying they want it sent. Agreement is per paper, never once for the
session — the next thing dropped here might be a manuscript under
review.

The panel says so in as many words, because this is the obvious place to
drop a confidential draft and the consequence of doing so cannot be
undone.
"""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QListWidget,
                             QPlainTextEdit, QPushButton, QVBoxLayout,
                             QWidget)

from ...papers.reader import PaperReadError, read_paper

__all__ = ["PaperDropPanel", "WARNING"]

WARNING = (
    "<b>This sends the paper's text to Anthropic's API</b> using your own "
    "key. It is an upload of someone else's copyrighted work to a third "
    "party, so it is your decision for each paper.<br><br>"
    "<b>Do not drop unpublished or confidential material here</b> — a "
    "manuscript under review, a grant application, or a collaborator's "
    "draft. Dropping one sends it.")

#: How much of the extracted text to show. Enough to see what it is.
PREVIEW_CHARS = 4000


class PaperDropPanel(QWidget):
    """Read a dropped paper into the machine-read library."""

    paper_added = pyqtSignal(str)

    def __init__(self, library, backend_for, known_ids, structure_for,
                 parent=None) -> None:
        super().__init__(parent)
        self.library = library
        self._backend_for = backend_for
        self._known_ids = known_ids
        self._structure_for = structure_for
        self._path = ""
        self._text = ""
        self.setAcceptDrops(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        intro = QLabel(
            "Drop a PDF here, or use Open. Claude reads its structural "
            "figures into a library you can walk through in 3-D. Every "
            "entry is marked as machine-read: a PDB entry this application "
            "does not hold, a residue that is not in it, or a DOI that is "
            "not well formed is dropped rather than guessed at.")
        intro.setWordWrap(True)
        intro.setStyleSheet("color:#9aa3b2; font-size:11px;")
        layout.addWidget(intro)

        self.warning_label = QLabel(WARNING)
        self.warning_label.setWordWrap(True)
        self.warning_label.setStyleSheet(
            "color:#f0d8a0; font-size:11px; border:1px solid #5a4a28;"
            "padding:6px; border-radius:4px;")
        layout.addWidget(self.warning_label)

        self.open_button = QPushButton("Open a PDF\u2026")
        self.open_button.clicked.connect(self.choose_file)
        layout.addWidget(self.open_button)

        layout.addWidget(self._caption("What would be sent"))
        self.text_preview = QPlainTextEdit()
        self.text_preview.setReadOnly(True)
        self.text_preview.setPlaceholderText("Nothing loaded yet.")
        layout.addWidget(self.text_preview, 1)

        self.consent_check = QCheckBox(
            "Send this paper's text to Anthropic's API")
        self.consent_check.toggled.connect(self._update_send)
        layout.addWidget(self.consent_check)

        self.send_button = QPushButton("Read it with Claude")
        self.send_button.setEnabled(False)
        self.send_button.clicked.connect(self.send)
        layout.addWidget(self.send_button)

        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color:#8a919e; font-size:11px;")
        layout.addWidget(self.status)

        self.dropped_label = QLabel()
        self.dropped_label.setWordWrap(True)
        self.dropped_label.setStyleSheet("color:#e0a860; font-size:11px;")
        layout.addWidget(self.dropped_label)

        layout.addWidget(self._caption("Library"))
        self.library_list = QListWidget()
        layout.addWidget(self.library_list, 1)

        row = QHBoxLayout()
        self.forget_button = QPushButton("Forget selected")
        self.forget_button.clicked.connect(self.forget_selected)
        row.addWidget(self.forget_button)
        layout.addLayout(row)

        self.refresh_library()

    @staticmethod
    def _caption(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet("color:#9aa3b2; font-size:11px;")
        return label

    # ---------------------------------------------------------- taking a file

    def dragEnterEvent(self, event) -> None:           # pragma: no cover
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:                # pragma: no cover
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path:
                self.accept_path(path)
                break

    def choose_file(self) -> None:                     # pragma: no cover
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(
            self, "Open a paper", "", "PDF (*.pdf)")
        if path:
            self.accept_path(path)

    def accept_path(self, path: str) -> None:
        """Extract the text and show it. Nothing is sent by this."""
        from ...papers.reader import extract_text

        # Consent is per paper: a new one starts untrusted.
        self.consent_check.setChecked(False)
        self.dropped_label.clear()
        self._path = ""
        self._text = ""
        try:
            text = extract_text(path)
        except PaperReadError as exc:
            self.text_preview.clear()
            self.status.setText(str(exc))
            self._update_send()
            return
        self._path = path
        self._text = text
        shown = text[:PREVIEW_CHARS]
        if len(text) > PREVIEW_CHARS:
            shown += f"\n\n… and {len(text) - PREVIEW_CHARS:,} more " \
                     f"characters, all of which would be sent."
        self.text_preview.setPlainText(shown)
        self.status.setText(
            f"{len(text):,} characters read from this PDF. Nothing has been "
            f"sent.")
        self._update_send()

    def _update_send(self, *_args) -> None:
        self.send_button.setEnabled(
            bool(self._path) and self.consent_check.isChecked())

    # ------------------------------------------------------------- sending

    def send(self) -> None:
        """Read the loaded paper, if the reader has agreed to send it."""
        if not self._path or not self.consent_check.isChecked():
            self.status.setText(
                "Tick the box to send this paper's text before reading it.")
            return
        backend = self._backend_for()
        if backend is None:
            self.status.setText(
                "No Claude backend is set up. Open Ask Claude first and "
                "choose one.")
            return
        try:
            paper = read_paper(self._path, backend, self._known_ids(),
                               self._structure_for)
        except PaperReadError as exc:
            self.status.setText(str(exc))
            return
        self.library.add(paper)
        self.refresh_library()
        self.status.setText(
            f"Read \u201c{paper.title}\u201d: {len(paper.figures)} figure"
            f"{'' if len(paper.figures) == 1 else 's'} kept.")
        if paper.dropped:
            self.dropped_label.setText(
                "Dropped as unverifiable: " + "  ".join(paper.dropped))
        self.paper_added.emit(paper.title)

    # ------------------------------------------------------------- library

    def refresh_library(self) -> None:
        self.library_list.clear()
        for paper in self.library.papers():
            self.library_list.addItem(
                f"{paper.title} — {len(paper.figures)} figures "
                f"(machine-read)")

    def forget_selected(self) -> None:
        row = self.library_list.currentRow()
        keys = self.library.keys()
        if 0 <= row < len(keys):
            self.library.remove(keys[row])
            self.refresh_library()
