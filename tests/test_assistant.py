"""The two Claude routes, without a network, a key or Claude Code installed.

What matters here is not that a request can be built — it is that nothing
leaves the machine that the panel has not shown the user, that a key never
appears in a message, and that each route refuses with a sentence saying what
to do about it rather than with an exception.
"""

from __future__ import annotations

import json
import urllib.error

import pytest

from piezo1.assistant import (
    MODELS,
    SYSTEM_PROMPT,
    ApiBackend,
    CliBackend,
    Reply,
    ViewerState,
    backends,
    build_briefing,
    earlier_turns,
)
from piezo1.assistant.api import API_URL, API_VERSION, KEY_ENV, MAX_TOKENS
from piezo1.assistant.cli import EXECUTABLE_ENV, find_executable, project_root

FAKE_KEY = "sk-ant-test-0000000000000000000000000000000000beef"


# ------------------------------------------------------------- both routes

def test_both_routes_are_offered_and_differ():
    """The whole point of the feature: the user picks between two products."""
    routes = backends()
    assert [b.key for b in routes] == ["cli", "api"]
    assert routes[0].sees_repository and not routes[0].needs_key
    assert routes[1].needs_key and not routes[1].sees_repository
    for backend in routes:
        assert len(backend.summary) > 80, (
            f"{backend.key} does not say what it is; the chooser shows this")


def test_a_reply_is_an_answer_or_a_failure():
    assert Reply(text="hello").ok
    assert not Reply(error="no").ok
    with pytest.raises(ValueError):
        Reply(text="hello", error="no")


# ---------------------------------------------------------------- briefing

def test_the_briefing_says_when_nothing_is_loaded():
    text = build_briefing(ViewerState())
    assert "No structure is loaded" in text


def test_the_briefing_carries_the_state_and_nothing_else():
    state = ViewerState(structure="6B3R", structure_title="mouse PIEZO1",
                        resolution="3.7 Å", numbering="mouse",
                        style="cartoon", selection="E2133",
                        tutorials=("meet — Meet PIEZO1",),
                        papers=("saotome2018 — Saotome 2018",))
    text = build_briefing(state)
    for expected in ("6B3R", "mouse PIEZO1", "3.7 Å", "cartoon", "E2133",
                     "meet — Meet PIEZO1", "saotome2018 — Saotome 2018"):
        assert expected in text
    assert "sk-" not in text


# -------------------------------------------------------- the command line

def test_the_cli_route_says_what_to_install_when_it_is_missing(monkeypatch):
    monkeypatch.setenv(EXECUTABLE_ENV, "/nonexistent/claude")
    state = CliBackend().availability()
    assert not state.ready
    assert "claude-code" in state.detail or "Claude Code" in state.detail
    assert EXECUTABLE_ENV in state.detail


def test_the_cli_route_runs_in_this_repository(monkeypatch, tmp_path):
    """The reason to choose it: Claude sees the project, not a copy of it."""
    assert project_root() is not None, "this checkout has no pyproject.toml"
    fake = tmp_path / "claude"
    fake.write_text("#!/bin/sh\nexit 0\n")
    fake.chmod(0o755)
    monkeypatch.setenv(EXECUTABLE_ENV, str(fake))
    assert find_executable() == str(fake)
    state = CliBackend().availability()
    assert state.ready and str(project_root()) in state.detail


def test_the_cli_route_passes_the_question_and_reports_what_came_back(
        monkeypatch, tmp_path):
    script = tmp_path / "claude"
    script.write_text("#!/bin/sh\nprintf 'args: %s' \"$*\"; cat\n")
    script.chmod(0o755)
    monkeypatch.setenv(EXECUTABLE_ENV, str(script))
    reply = CliBackend().send("where is the gate?", "# briefing\n- 6B3R\n")
    assert reply.ok
    args, _, prompt = reply.text.partition("# briefing")
    assert "where is the gate?" in prompt and "6B3R" in prompt
    assert "where is the gate?" not in args, "readable in the process list"
    assert SYSTEM_PROMPT[:40] in args


def test_the_cli_route_may_edit_only_once_it_is_allowed_to():
    """Non-interactively every unapproved edit is refused, so a route that
    promised edits and passed no permission could not make one."""
    backend = CliBackend()
    assert "acceptEdits" not in backend.command("claude")
    backend.allow_edits = True
    assert backend.command("claude")[-2:] == ["--permission-mode",
                                              "acceptEdits"]


def test_a_follow_up_carries_the_last_few_turns():
    assert earlier_turns([]) == ""
    turns = [(f"question {i}", f"answer {i}") for i in range(9)]
    text = earlier_turns(turns)
    assert "question 8" in text and "answer 3" in text
    assert "question 2" not in text, "the briefing would grow without limit"
    assert len(earlier_turns([("q", "x" * 50_000)])) < 7_000


@pytest.mark.parametrize("stop, ok, truncated", [
    ("end_turn", True, False), ("max_tokens", True, True),
    ("refusal", False, False)])
def test_an_api_answer_that_stopped_early_says_so(stop, ok, truncated):
    payload = {"content": [{"type": "thinking", "thinking": ""},
                           {"type": "text", "text": "the gate"}],
               "stop_reason": stop}
    reply = ApiBackend(api_key=FAKE_KEY, opener=_fake_opener(payload)).send(
        "where?", "")
    assert (reply.ok, reply.truncated) == (ok, truncated)


def test_the_cli_route_reports_a_failure_rather_than_raising(monkeypatch,
                                                             tmp_path):
    script = tmp_path / "claude"
    script.write_text("#!/bin/sh\necho 'not logged in' >&2\nexit 3\n")
    script.chmod(0o755)
    monkeypatch.setenv(EXECUTABLE_ENV, str(script))
    reply = CliBackend().send("hello", "")
    assert not reply.ok and "exited 3" in reply.error
    assert "not logged in" in reply.error


def test_the_cli_route_gives_up_rather_than_hanging(monkeypatch, tmp_path):
    script = tmp_path / "claude"
    script.write_text("#!/bin/sh\nsleep 5\n")
    script.chmod(0o755)
    monkeypatch.setenv(EXECUTABLE_ENV, str(script))
    reply = CliBackend(timeout_s=1).send("hello", "")
    assert not reply.ok and "within 1 s" in reply.error


# ---------------------------------------------------------------- the key

def test_the_key_route_refuses_without_a_key(monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)
    state = ApiBackend().availability()
    assert not state.ready and KEY_ENV in state.detail


def test_the_key_route_rejects_something_that_is_not_a_key(monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)
    state = ApiBackend(api_key="my password").availability()
    assert not state.ready and "Nothing has been sent" in state.detail


def test_the_key_route_never_shows_the_key_back(monkeypatch):
    monkeypatch.delenv(KEY_ENV, raising=False)
    state = ApiBackend(api_key=FAKE_KEY).availability()
    assert state.ready
    assert FAKE_KEY not in state.detail and FAKE_KEY[:12] not in state.detail
    assert FAKE_KEY[-4:] in state.detail


def test_the_key_route_takes_the_key_from_the_environment(monkeypatch):
    monkeypatch.setenv(KEY_ENV, FAKE_KEY)
    assert ApiBackend().availability().ready


def test_the_request_is_the_briefing_the_question_and_nothing_more():
    request = ApiBackend(api_key=FAKE_KEY)._request("why?", "# briefing\n")
    assert request.full_url == API_URL and request.get_method() == "POST"
    assert request.headers["X-api-key"] == FAKE_KEY
    assert request.headers["Anthropic-version"] == API_VERSION
    body = json.loads(request.data.decode())
    assert body["model"] == MODELS[0][0] and body["max_tokens"] == MAX_TOKENS
    assert "PIEZO1" in body["system"]
    assert len(body["messages"]) == 1
    content = body["messages"][0]["content"]
    assert content.count("# briefing") == 1 and "why?" in content
    assert "piezo1-simulator" not in content.lower(), (
        "the request must carry no path or identity the panel did not show")


def test_the_key_route_reads_the_text_blocks_back():
    payload = {"content": [{"type": "text", "text": "the gate is M2493"},
                           {"type": "thinking", "thinking": "hidden"}]}
    backend = ApiBackend(api_key=FAKE_KEY, opener=_fake_opener(payload))
    reply = backend.send("where?", "")
    assert reply.ok and reply.text == "the gate is M2493"
    assert "hidden" not in reply.text


def test_the_key_route_quotes_the_apis_own_refusal():
    def opener(_request, timeout=None):
        raise urllib.error.HTTPError(
            API_URL, 401, "Unauthorized", {},
            _Body(json.dumps({"error": {"message": "invalid x-api-key"}})))

    reply = ApiBackend(api_key=FAKE_KEY, opener=opener).send("hi", "")
    assert not reply.ok
    assert "401" in reply.error and "invalid x-api-key" in reply.error
    assert FAKE_KEY not in reply.error


def test_the_key_route_reports_a_dead_network_plainly():
    def opener(_request, timeout=None):
        raise urllib.error.URLError("nodename nor servname provided")

    reply = ApiBackend(api_key=FAKE_KEY, opener=opener).send("hi", "")
    assert not reply.ok and "api.anthropic.com" in reply.error


def test_an_empty_answer_is_a_failure_not_an_empty_bubble():
    payload = {"content": [], "stop_reason": "max_tokens"}
    reply = ApiBackend(api_key=FAKE_KEY,
                       opener=_fake_opener(payload)).send("hi", "")
    assert not reply.ok and "max_tokens" in reply.error


# ------------------------------------------------------------------ helpers

class _Body:
    """The minimum of a file object that `HTTPError` and the code need."""

    def __init__(self, text: str) -> None:
        self._text = text.encode()

    def read(self) -> bytes:
        return self._text

    def close(self) -> None:
        """`HTTPError` treats its body as a file and closes it on collection."""


class _Response(_Body):
    def __enter__(self):
        return self

    def __exit__(self, *_exc) -> bool:
        return False


def _fake_opener(payload: dict):
    def opener(_request, timeout=None):
        return _Response(json.dumps(payload))
    return opener
