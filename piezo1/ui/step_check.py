"""**The check-yourself question under a tutorial step**, and its verdict.

A step that carries a :class:`piezo1.learn_checks.Check` gets this strip below
its prose: the question, a way to answer it, and one sentence saying whether
the answer was right *and why it is the answer*. The why is shown either way —
a reader who guessed right has learnt nothing until they are told what they
guessed.

The widget holds no knowledge of what a correct answer is. It reads the live
state through :func:`piezo1.ui.learn_state.read_state` and hands it to the
check, which is Qt-free and marked in the quick tier. The one thing it does
own is *since when*: "has the camera moved" is meaningless without a baseline,
so the camera pose is recorded when the step arrives.

**Show me the control** is here rather than in the prose because a name in bold
is not a location. It calls the same :func:`piezo1.ui.reveal.reveal_path` that
*Find anything* uses, so the reader lands where they would have landed by
searching for it.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .markers import markers_in, render_html
from .theme import tone

__all__ = ["StepCheck"]


class StepCheck(QWidget):
    """Question, answer box, Check button and the verdict sentence."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        #: The window whose state answers the question. Set by the panel
        #: builder once the window exists; without it the widget still draws
        #: and says that it cannot read anything.
        self.window = None
        self.check = None
        self._pose: tuple = ()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        self.question = QLabel("")
        self.question.setWordWrap(True)
        self.question.setTextFormat(Qt.TextFormat.RichText)
        tone(self.question, "body", box="try")
        layout.addWidget(self.question)

        row = QHBoxLayout()
        self.answer = QLineEdit()
        self.answer.setPlaceholderText("the number you read, e.g. 1.02")
        self.answer.returnPressed.connect(self.mark)
        row.addWidget(self.answer, 1)
        self.button = QPushButton("Check my answer")
        self.button.clicked.connect(self.mark)
        row.addWidget(self.button)
        self.show_me = QPushButton("Show me the control")
        self.show_me.clicked.connect(self.reveal_control)
        row.addWidget(self.show_me)
        layout.addLayout(row)

        self.verdict = QLabel("")
        self.verdict.setWordWrap(True)
        self.verdict.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(self.verdict)
        self.hide()

    # ----------------------------------------------------------- the step

    def set_step(self, step) -> None:
        """Show this step's question, or nothing when it has none."""
        self.check = getattr(step, "check", None)
        self.verdict.setText("")
        self.answer.clear()
        if self.check is None:
            self.hide()
            return
        self.question.setText(
            f"<b>Check yourself:</b> {render_html(self.check.ask)}")
        self.answer.setVisible(self.check.kind == "read")
        self.show_me.setVisible(bool(self.check.where))
        self.show_me.setToolTip(
            f"Select the group this control is in and open its section: "
            f"{render_html(self.check.where)}" if self.check.where else "")
        self.baseline()
        self.show()

    def baseline(self, _step=None) -> None:
        """Record the camera as the step leaves it, so "moved" means by hand.

        Taken again after the tour controller has applied the step, because
        applying one loads a structure and reframes the camera: baselined
        before that, every reader would be told they had turned the model
        when the tutorial had turned it for them.
        """
        self._pose = self._state().get("camera_pose", ())

    # --------------------------------------------------------- the answer

    def _state(self) -> dict:
        if self.window is None:
            return {}
        from .learn_state import read_state
        return read_state(self.window)

    def mark(self) -> None:
        """Read the live state, mark the answer, and say why."""
        if self.check is None:
            return
        if self.window is None:
            self._say(False, "There is no viewer to read an answer from.")
            return
        state = self._state()
        # Moved *since this step arrived*, which only this widget knows.
        state["camera_moved"] = bool(state.get("camera_pose")
                                     and state["camera_pose"] != self._pose)
        verdict = self.check.verdict(state, self.answer.text())
        self._say(verdict.ok, verdict.why)

    def _say(self, ok: bool, why: str) -> None:
        mark = "✓" if ok else "✗"
        tone(self.verdict, "good" if ok else "warn",
             box="note" if ok else "caution")
        self.verdict.setText(f"<b>{mark}</b> {render_html(why)}")
        window = self.window
        if window is not None:
            window._set_status(f"check: {why}")

    def reveal_control(self) -> None:
        """Take the reader to the control the question is about."""
        if self.check is None or self.window is None:
            return
        from .reveal import reveal_path
        paths = markers_in(self.check.where) or (self.check.where,)
        said = reveal_path(self.window, paths[0])
        if said:
            self.window._set_status(said)
