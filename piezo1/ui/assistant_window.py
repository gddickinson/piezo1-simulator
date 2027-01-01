"""Ask Claude from inside the viewer, by whichever route the user has.

Both routes are offered side by side and the panel is explicit about what
each one is, because the difference matters to the person using it: the
command-line route can change this project's files, the key route costs money
per question. Neither is a default chosen for them — the chooser remembers the
last one and says what it does.

The answer is fetched on a worker thread (:class:`_Ask`), so a question that
takes two minutes does not freeze the model on screen. Nothing is sent until
**Ask Claude** is pressed, and **What will be sent** shows the whole briefing
first.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QTextCursor, QTextDocument, QTextDocumentFragment
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..assistant import (
    CLI_STARTERS,
    MODELS,
    STARTERS,
    SYSTEM_PROMPT,
    Reply,
    ViewerState,
    backends,
    build_briefing,
    earlier_turns,
)
from .menus import make_settings
from .theme import ink, tone

__all__ = ["AssistantWindow"]

_SETTING_BACKEND = "assistant/backend"
_SETTING_MODEL = "assistant/model"
_SETTING_KEY = "assistant/api_key"
_SETTING_REMEMBER = "assistant/remember_key"


class _Ask(QThread):
    """One question, off the UI thread."""

    answered = pyqtSignal(object)

    def __init__(self, backend, question: str, briefing: str, parent=None):
        super().__init__(parent)
        self._backend = backend
        self._question = question
        self._briefing = briefing

    def run(self) -> None:  # pragma: no cover - exercised through the window
        try:
            reply = self._backend.send(self._question, self._briefing)
        except Exception as exc:  # noqa: BLE001 - a backend must not crash the UI
            reply = Reply(error=f"{type(exc).__name__}: {exc}",
                          backend=getattr(self._backend, "key", ""))
        self.answered.emit(reply)


class AssistantWindow(QMainWindow):
    """The chooser, the question box and the transcript."""

    def __init__(self, parent=None, state_provider=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Ask Claude")
        self.resize(900, 720)
        self._state_provider = state_provider or ViewerState
        self.backends = {b.key: b for b in backends()}
        self._worker: _Ask | None = None
        self._asked = ""
        self._asked_with_edits = False
        #: Questions answered so far, sent back with the next one.
        self.turns: list[tuple[str, str]] = []
        self.settings = make_settings()

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self._build_routes())
        layout.addWidget(self._build_key_row())

        self.transcript = QTextBrowser()
        self.transcript.setOpenExternalLinks(True)
        self.question = QPlainTextEdit()
        self.question.setPlaceholderText(
            "Ask about PIEZO1, about what is on screen, or about this viewer.")
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.transcript)
        split.addWidget(self.question)
        split.setSizes([420, 160])
        layout.addWidget(split, 1)

        layout.addLayout(self._build_actions())
        self.status = QLabel("")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.setCentralWidget(central)

        self._restore()
        self._route_changed()

    # --------------------------------------------------------- construction

    def _build_routes(self) -> QGroupBox:
        box = QGroupBox("Which Claude")
        layout = QVBoxLayout(box)
        self.route_buttons: dict[str, QRadioButton] = {}
        for key, backend in self.backends.items():
            button = QRadioButton(backend.label)
            button.setToolTip(backend.summary)
            button.toggled.connect(lambda on, _k=key: on and self._route_changed())
            summary = QLabel(backend.summary)
            summary.setWordWrap(True)
            tone(summary, "muted", "margin-left:18px;")
            layout.addWidget(button)
            layout.addWidget(summary)
            self.route_buttons[key] = button
        self.availability = QLabel("")
        self.availability.setWordWrap(True)
        layout.addWidget(self.availability)
        self.edits = QCheckBox("Let it change this project's files")
        self.edits.setToolTip(
            "Off, Claude Code can read this project but every edit is "
            "refused. On, it edits files here without asking first. Not "
            "remembered: it is off each time the viewer starts.")
        self.edits.toggled.connect(self._edits_changed)
        layout.addWidget(self.edits)
        return box

    def _build_key_row(self) -> QWidget:
        self.key_row = QWidget()
        layout = QHBoxLayout(self.key_row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("API key"))
        self.key_edit = QLineEdit()
        self.key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.key_edit.setPlaceholderText("sk-…")
        self.key_edit.textChanged.connect(self._key_changed)
        layout.addWidget(self.key_edit, 1)
        self.remember = QCheckBox("Remember on this machine")
        self.remember.setToolTip(
            "Stores the key in this viewer's settings file in plain text. "
            "Leave it off and the key lives only until you close the viewer.")
        self.remember.toggled.connect(lambda _: self._key_changed())
        layout.addWidget(self.remember)
        layout.addWidget(QLabel("Model"))
        self.model_box = QComboBox()
        for model_id, label in MODELS:
            self.model_box.addItem(label, model_id)
        self.model_box.currentIndexChanged.connect(lambda _: self._model_changed())
        layout.addWidget(self.model_box)
        return self.key_row

    def _build_actions(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self.starters = QComboBox()
        self.starters.addItem("Starter questions…", "")
        self.starters.currentIndexChanged.connect(self._use_starter)
        row.addWidget(self.starters, 1)
        self.new_button = QPushButton("&New conversation")
        self.new_button.setToolTip(
            "Clear the transcript, and stop sending the earlier questions "
            "and answers with the next one.")
        self.new_button.clicked.connect(self._new_conversation)
        row.addWidget(self.new_button)
        self.show_button = QPushButton("&What will be sent")
        self.show_button.clicked.connect(self._show_briefing)
        row.addWidget(self.show_button)
        self.ask_button = QPushButton("&Ask Claude")
        self.ask_button.setDefault(True)
        self.ask_button.clicked.connect(self._ask)
        row.addWidget(self.ask_button)
        return row

    # -------------------------------------------------------------- choices

    @property
    def backend(self):
        for key, button in self.route_buttons.items():
            if button.isChecked():
                return self.backends[key]
        return next(iter(self.backends.values()))

    def _restore(self) -> None:
        chosen = str(self.settings.value(_SETTING_BACKEND, "cli"))
        button = self.route_buttons.get(chosen) or next(
            iter(self.route_buttons.values()))
        button.setChecked(True)
        model = str(self.settings.value(_SETTING_MODEL, MODELS[0][0]))
        index = self.model_box.findData(model)
        self.model_box.setCurrentIndex(max(index, 0))
        # The key before the tick: ticking the box stores whatever the field
        # holds, which was nothing, and erased the key it was about to read.
        if self.settings.value(_SETTING_REMEMBER, False, type=bool):
            key = str(self.settings.value(_SETTING_KEY, "") or "")
            self.remember.blockSignals(True)
            self.remember.setChecked(True)
            self.remember.blockSignals(False)
            self.key_edit.setText(key)

    def _route_changed(self) -> None:
        backend = self.backend
        self.settings.setValue(_SETTING_BACKEND, backend.key)
        self.key_row.setVisible(backend.needs_key)
        self.edits.setVisible(backend.sees_repository)
        state = backend.availability()
        prefix = "" if state.ready else "⚠ "
        self.availability.setText(prefix + state.detail)
        tone(self.availability, "good" if state.ready else "warn")
        self.ask_button.setEnabled(state.ready and not self.busy)
        self._fill_starters(backend)

    def _fill_starters(self, backend) -> None:
        self.starters.blockSignals(True)
        self.starters.clear()
        self.starters.addItem("Starter questions…", "")
        questions = STARTERS + (CLI_STARTERS if backend.sees_repository else ())
        for question in questions:
            short = question if len(question) < 70 else question[:67] + "…"
            self.starters.addItem(short, question)
        self.starters.blockSignals(False)

    @property
    def busy(self) -> bool:
        return self._worker is not None and self._worker.isRunning()

    @property
    def may_be_editing(self) -> bool:
        """A question is running on a route allowed to change files."""
        return self.busy and self._asked_with_edits

    def _edits_changed(self, on: bool) -> None:
        self.backends["cli"].allow_edits = on
        self._route_changed()

    def _new_conversation(self) -> None:
        if self.busy:
            self.status.setText("Still waiting on the last question.")
            return
        self.turns.clear()
        self.transcript.clear()
        self.status.setText("")

    def _use_starter(self, _index: int) -> None:
        question = self.starters.currentData()
        if question:
            self.question.setPlainText(question)
        # Back to the heading, or the same starter cannot be chosen twice.
        self.starters.blockSignals(True)
        self.starters.setCurrentIndex(0)
        self.starters.blockSignals(False)

    def _key_changed(self) -> None:
        key = self.key_edit.text().strip()
        self.backends["api"].api_key = key
        remember = self.remember.isChecked()
        self.settings.setValue(_SETTING_REMEMBER, remember)
        if remember:
            self.settings.setValue(_SETTING_KEY, key)
        else:
            self.settings.remove(_SETTING_KEY)
        if self.backend.needs_key:
            self._route_changed()

    def _model_changed(self) -> None:
        model = self.model_box.currentData()
        self.backends["api"].model = model
        self.settings.setValue(_SETTING_MODEL, model)
        if self.backend.needs_key:
            self._route_changed()

    # --------------------------------------------------------------- asking

    def briefing(self) -> str:
        """The context block, built fresh from what is on screen now."""
        return build_briefing(self._state_provider()) + earlier_turns(
            self.turns)

    def _show_briefing(self) -> None:
        backend = self.backend
        where = ("your own `claude` command, which will also read this "
                 "project's files" if backend.sees_repository
                 else f"api.anthropic.com, as one billed call to "
                      f"{backend.model}")
        self.transcript.append(
            f"<p style='color:{ink('muted')}'><b>What will be sent</b> to {where}, "
            f"with your question:</p><pre>{_escape(self.briefing())}</pre>"
            f"<p style='color:{ink('muted')}'>and these standing instructions:"
            f"</p><pre style='white-space:pre-wrap'>"
            f"{_escape(SYSTEM_PROMPT)}</pre>")

    def _ask(self) -> None:
        question = self.question.toPlainText().strip()
        if not question:
            self.status.setText("Type a question first.")
            return
        if self.busy:
            self.status.setText("Still waiting on the last question.")
            return
        backend = self.backend
        self.transcript.append(
            f"<p><b style='color:{ink('link')}'>You</b></p><p>{_escape(question)}</p>")
        self.status.setText(f"Asking {backend.label}…")
        self.ask_button.setEnabled(False)
        self._asked = question
        self._asked_with_edits = backend.sees_repository and backend.allow_edits
        self._worker = _Ask(backend, question, self.briefing(), self)
        self._worker.answered.connect(self._answered)
        self._worker.start()

    def _answered(self, reply) -> None:
        if reply.ok:
            self.transcript.append(
                f"<p><b style='color:{ink('good')}'>Claude</b></p>")
            self._append_markdown(reply.text)
            self.turns.append((self._asked, reply.text))
            self.status.setText(
                "The answer stopped at the length limit, so it is incomplete."
                if reply.truncated else "")
            # Only the question just answered: the next one may already be
            # half typed.
            if self.question.toPlainText().strip() == self._asked:
                self.question.clear()
        else:
            self.transcript.append(
                f"<p style='color:{ink('bad')}'><b>No answer:</b> "
                f"{_escape(reply.error)}</p>")
            self.status.setText(reply.error)
        self.ask_button.setEnabled(self.backend.availability().ready)

    def _append_markdown(self, text: str) -> None:
        """Claude answers in Markdown. Raw HTML in it stays text."""
        answer = QTextDocument()
        answer.setDefaultFont(self.transcript.font())
        answer.setMarkdown(
            text, QTextDocument.MarkdownFeature.MarkdownDialectGitHub
            | QTextDocument.MarkdownFeature.MarkdownNoHTML)
        cursor = self.transcript.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertBlock()
        cursor.insertFragment(QTextDocumentFragment(answer))
        self.transcript.setTextCursor(cursor)
        self.transcript.ensureCursorVisible()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt's name
        """A question in flight is waited for, not abandoned mid-write.

        The command-line route may be editing files in this project; killing
        it at an arbitrary moment is how a half-written module happens.
        """
        if self.busy:
            self.status.setText(
                "Waiting for the answer before closing — the command-line "
                "route may be part-way through editing a file.")
            while self.busy:
                # In slices, so the window still repaints and the reader can
                # see why it has not closed.
                self._worker.wait(100)
                QApplication.processEvents()
        super().closeEvent(event)


def _escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))
