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

from copy import copy

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...papers.reader import MAX_CHARS, PaperReadError, build_question, paper_from_reply
from ..theme import tone

__all__ = ["PaperDropPanel", "WARNING"]

WARNING = (
    "<b>This sends the paper's text to Claude</b>, by whichever route you "
    "chose in Ask Claude — Anthropic's API over HTTPS with your own key, "
    "or the "
    "<code>claude</code> command, which runs an agent on this machine with "
    "this project as its working directory. Either way it is an upload of "
    "someone else's copyrighted work, so it is your decision for each "
    "paper.<br><br>"
    "<b>Do not drop unpublished or confidential material here</b> — a "
    "manuscript under review, a grant application, or a collaborator's "
    "draft. Dropping one sends it.")

#: How much of the extracted text to show. Enough to see what it is.
PREVIEW_CHARS = 4000


class _Read(QThread):
    """The one slow step — the backend — off the UI thread.

    The API timeout is 180 s. Run in the slot, the whole viewer is
    frozen for that long: no repaint, no cancel, a beachball. The
    repository already solved this for Ask Claude; this is the same
    shape.
    """

    answered = pyqtSignal(object)

    def __init__(self, backend, question: str, parent=None):
        super().__init__(parent)
        self._backend = backend
        self._question = question

    def run(self) -> None:          # pragma: no cover - timing-dependent
        try:
            reply = self._backend.send(self._question, "")
        except Exception as exc:    # noqa: BLE001 - must not crash the UI
            class _Failed:
                ok = False
                text = ""
                error = f"{type(exc).__name__}: {exc}"
            reply = _Failed()
        self.answered.emit(reply)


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
        self._keys: list[str] = []
        self._worker = None
        self.setAcceptDrops(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        intro = QLabel(
            "Drop a PDF here, or use Open. Claude lists the paper's "
            "structural figures — which PDB entry each is built from and "
            "which residues it calls out — and keeps that list here. "
            "Every entry is machine-read: a PDB entry this application "
            "does not hold, a residue that is not in it, or a DOI that is "
            "not well formed is dropped rather than guessed at, and a DOI "
            "that survives is stored as read, not as verified. Setting "
            "the viewer up from one of these is not built yet; for that, "
            "use Read a figure in 3-D on the catalogued papers.")
        intro.setWordWrap(True)
        tone(intro, "muted", "font-size:11px;")
        layout.addWidget(intro)

        self.warning_label = QLabel(WARNING)
        self.warning_label.setWordWrap(True)
        tone(self.warning_label, "warn", "font-size:11px;", box="caution")
        layout.addWidget(self.warning_label)

        self.route_label = QLabel()
        self.route_label.setWordWrap(True)
        tone(self.route_label, "muted", "font-size:11px;")
        layout.addWidget(self.route_label)
        self._show_route()

        self.open_button = QPushButton("Open a PDF\u2026")
        self.open_button.clicked.connect(self.choose_file)
        layout.addWidget(self.open_button)

        layout.addWidget(self._caption("What would be sent"))
        self.text_preview = QPlainTextEdit()
        self.text_preview.setReadOnly(True)
        self.text_preview.setPlaceholderText("Nothing loaded yet.")
        layout.addWidget(self.text_preview, 1)

        self.consent_check = QCheckBox("Send this paper's text to Claude")
        self.consent_check.toggled.connect(self._update_send)
        layout.addWidget(self.consent_check)

        self.send_button = QPushButton("Read it with Claude")
        self.send_button.setEnabled(False)
        self.send_button.clicked.connect(self.send)
        layout.addWidget(self.send_button)

        self.status = QLabel()
        self.status.setWordWrap(True)
        tone(self.status, "muted", "font-size:11px;")
        layout.addWidget(self.status)

        self.dropped_label = QLabel()
        self.dropped_label.setWordWrap(True)
        tone(self.dropped_label, "warn", "font-size:11px;")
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
        tone(label, "muted", "font-size:11px;")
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
        sent = min(len(text), MAX_CHARS)
        shown = text[:PREVIEW_CHARS]
        if len(text) > PREVIEW_CHARS:
            shown += (f"\n\n… and {sent - PREVIEW_CHARS:,} more characters "
                      f"that would be sent.")
        if len(text) > MAX_CHARS:
            shown += (f"\n\nThe last {len(text) - MAX_CHARS:,} characters "
                      f"would be cut: only the first {MAX_CHARS:,} are "
                      f"sent, so anything past that point — often the "
                      f"back-matter figure legends — is not catalogued.")
        self.text_preview.setPlainText(shown)
        self.status.setText(
            f"{len(text):,} characters read from this PDF; {sent:,} would "
            f"be sent. Nothing has been sent yet.")
        self._show_route()
        self._update_send()

    def _show_route(self) -> None:
        """Name the route the text would actually take."""
        try:
            backend = self._backend_for()
        except Exception:
            backend = None
        name = getattr(backend, "label", None) or getattr(
            backend, "key", None) or "not chosen yet"
        self.route_label.setText(f"Route: {name} (set in Ask Claude).")
        # The tick must name what it actually agrees to: agreeing to
        # "Anthropic's API" while the text goes to a local agent is
        # consent to the wrong thing.
        if hasattr(self, "consent_check"):
            self.consent_check.setText(
                f"Send this paper's text via {name}")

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
        # A paper is somebody else's text. It is never put in front of an
        # agent holding permission to edit this project.
        backend = copy(backend)
        backend.allow_edits = False
        self.send_button.setEnabled(False)
        self.status.setText("Sent. Waiting for Claude\u2026")
        self._worker = _Read(backend, build_question(self._text), self)
        self._worker.answered.connect(self._on_reply)
        self._worker.start()

    def wait_for_reply(self, seconds: float = 180.0) -> bool:
        """Block until the running read finishes. For tests and scripts."""
        worker = self._worker
        if worker is None:
            return True
        finished = worker.wait(int(seconds * 1000))
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is not None:
            app.processEvents()
        return bool(finished)

    def _on_reply(self, reply) -> None:
        """Back on the UI thread: verify, store, and say what was lost."""
        self._worker = None
        self._update_send()
        try:
            paper = paper_from_reply(reply, self._text, self._path,
                                     self._known_ids(), self._structure_for)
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
        """Rebuild the list, keeping each row's own key beside it.

        The keys are held here rather than looked up by row number at
        deletion time: ``papers()`` skips a corrupt file and ``keys()``
        does not, so indexing one by the other's row deletes a paper the
        reader did not choose, irreversibly.
        """
        self.library_list.clear()
        self._keys = []
        for key, paper in self.library.entries():
            self._keys.append(key)
            self.library_list.addItem(
                f"{paper.title} — {len(paper.figures)} figures "
                f"(machine-read)")

    def forget_selected(self) -> None:
        row = self.library_list.currentRow()
        if 0 <= row < len(self._keys):
            self.library.remove(self._keys[row])
            self.refresh_library()
