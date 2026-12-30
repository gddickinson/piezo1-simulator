"""The Claude panel: both routes offered, and nothing sent unseen.

Driven with a stub backend, so the suite never runs Claude Code and never
reaches the network. What is checked is what a user would be harmed by: a
route offered as ready when it is not, a key stored when they did not ask for
it, a question sent before they pressed the button, or a failure that reaches
them as a silent empty bubble.
"""

from __future__ import annotations

import pytest

from piezo1.assistant import Availability, Backend, Reply
from piezo1.assistant.api import KEY_ENV
from piezo1.assistant.briefing import ViewerState
from piezo1.assistant.cli import EXECUTABLE_ENV

FAKE_KEY = "sk-ant-test-0000000000000000000000000000000000beef"


class StubBackend(Backend):
    """A route that answers instantly and records what it was given."""

    key = "cli"
    label = "Stub"
    summary = "a" * 100
    sees_repository = True

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.reply = Reply(text="the gate is M2493", backend="cli")

    def availability(self) -> Availability:
        return Availability(True, "ready for the test")

    def send(self, question: str, briefing: str) -> Reply:
        self.calls.append((question, briefing))
        return self.reply


@pytest.fixture
def window(qt_app, monkeypatch, tmp_path):
    """The panel, with the CLI route stubbed and no key anywhere."""
    monkeypatch.delenv(KEY_ENV, raising=False)
    monkeypatch.setenv(EXECUTABLE_ENV, str(tmp_path / "no-claude-here"))
    from piezo1.ui.assistant_window import AssistantWindow

    win = AssistantWindow(state_provider=lambda: ViewerState(
        structure="6B3R", style="cartoon", tutorials=("meet — Meet PIEZO1",)))
    stub = StubBackend()
    win.backends["cli"] = stub
    win.route_buttons["cli"].setChecked(True)
    win._route_changed()
    return win, stub


# ------------------------------------------------------------- the chooser

def test_both_routes_are_offered_with_what_each_one_is(window):
    win, _ = window
    assert set(win.route_buttons) == {"cli", "api"}
    for key, button in win.route_buttons.items():
        assert len(button.toolTip()) > 80, f"{key} is offered without saying what it is"


def test_the_key_row_appears_only_for_the_route_that_needs_a_key(window):
    win, _ = window
    assert not win.key_row.isVisibleTo(win)
    win.route_buttons["api"].setChecked(True)
    assert win.key_row.isVisibleTo(win)


def test_a_route_that_cannot_run_says_why_and_disables_asking(window):
    win, _ = window
    win.route_buttons["api"].setChecked(True)
    assert not win.ask_button.isEnabled()
    assert KEY_ENV in win.availability.text()


def test_a_pasted_key_enables_asking_without_being_shown_back(window):
    win, _ = window
    win.route_buttons["api"].setChecked(True)
    win.key_edit.setText(FAKE_KEY)
    assert win.ask_button.isEnabled()
    assert FAKE_KEY not in win.availability.text()
    assert FAKE_KEY[-4:] in win.availability.text()


def test_the_key_is_not_stored_unless_the_user_asks_for_it(window):
    win, _ = window
    win.route_buttons["api"].setChecked(True)
    win.key_edit.setText(FAKE_KEY)
    assert not win.settings.value("assistant/api_key", "")
    win.remember.setChecked(True)
    assert win.settings.value("assistant/api_key", "") == FAKE_KEY
    win.remember.setChecked(False)
    assert not win.settings.value("assistant/api_key", "")


def test_the_repository_route_offers_the_questions_only_it_can_answer(window):
    win, _ = window
    offered = [win.starters.itemData(i) for i in range(win.starters.count())]
    assert any("Add a tutorial" in (q or "") for q in offered)
    win.route_buttons["api"].setChecked(True)
    offered = [win.starters.itemData(i) for i in range(win.starters.count())]
    assert not any("Add a tutorial" in (q or "") for q in offered)


# -------------------------------------------------------------- the asking

def test_nothing_is_sent_until_the_button_is_pressed(window):
    win, stub = window
    win.question.setPlainText("where is the gate?")
    assert stub.calls == []
    win._show_briefing()
    assert stub.calls == [], "showing the briefing must not send it"
    assert "6B3R" in win.transcript.toPlainText()


def test_an_empty_question_is_refused_rather_than_sent(window):
    win, stub = window
    win._ask()
    assert stub.calls == [] and "Type a question" in win.status.text()


def test_the_question_goes_with_the_state_on_screen_and_comes_back(window):
    win, stub = window
    win.question.setPlainText("where is the gate?")
    win._ask()
    win._worker.wait(5000)
    qt_process_events()
    assert len(stub.calls) == 1
    question, briefing = stub.calls[0]
    assert question == "where is the gate?"
    assert "6B3R" in briefing and "cartoon" in briefing
    assert "the gate is M2493" in win.transcript.toPlainText()
    assert win.question.toPlainText() == ""


def test_a_failure_is_shown_rather_than_an_empty_answer(window):
    win, stub = window
    stub.reply = Reply(error="`claude` exited 3: not logged in", backend="cli")
    win.question.setPlainText("hello")
    win._ask()
    win._worker.wait(5000)
    qt_process_events()
    assert "not logged in" in win.transcript.toPlainText()
    assert "not logged in" in win.status.text()
    assert win.ask_button.isEnabled(), "a failure must not lock the panel"


def test_the_briefing_is_read_at_the_moment_of_asking(window):
    """A user loads another structure, then types. The briefing must follow."""
    win, stub = window
    state = ViewerState(structure="7WLT")
    win._state_provider = lambda: state
    win.question.setPlainText("and now?")
    win._ask()
    win._worker.wait(5000)
    qt_process_events()
    assert "7WLT" in stub.calls[0][1]


def qt_process_events() -> None:
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is not None:
        app.processEvents()
