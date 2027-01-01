"""The key route: post the question to ``api.anthropic.com`` directly.

This is the route for anybody who downloads this repository without Claude
Code: paste an API key, choose a model, ask. It can see nothing but the
briefing and the question — no files, no edits — and each call is billed to
the key's owner.

Written on ``urllib`` rather than the ``anthropic`` SDK deliberately: the
viewer's install must not grow a dependency for a panel most users will never
open, and the request is four headers and a JSON body.

The key itself is handled in one place, :class:`ApiBackend`, and the panel
decides where it comes from (typed, stored, or the ``ANTHROPIC_API_KEY``
environment variable). It is never written to a log, a session file or an
error message: a failure quotes the API's own message and nothing else.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .base import DEFAULT_MODEL, TIMEOUT_S, Availability, Backend, Reply
from .briefing import SYSTEM_PROMPT

__all__ = ["ApiBackend", "KEY_ENV", "API_URL", "API_VERSION", "MAX_TOKENS"]

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
KEY_ENV = "ANTHROPIC_API_KEY"
#: The ceiling on one answer **and the thinking before it**: on Opus 5.6 and
#: Sonnet 5.6 thinking cannot be turned off and is counted here, so the 4,000
#: this used to be could be spent before the answer was finished.
MAX_TOKENS = 16000


class ApiBackend(Backend):
    """One question, one HTTPS request, one answer."""

    key = "api"
    label = "Anthropic API with my own key"
    summary = ("Sends the question and the text below to api.anthropic.com "
               "with a key you paste in. Works without Claude Code installed, "
               "costs you per call, and can only see what this panel shows "
               "you it is sending — it cannot read or change the project's "
               "files.")
    needs_key = True
    sees_repository = False

    def __init__(self, api_key: str = "", model: str = DEFAULT_MODEL,
                 timeout_s: int = TIMEOUT_S,
                 opener=urllib.request.urlopen) -> None:
        self.api_key = api_key
        self.model = model
        self.timeout_s = timeout_s
        #: Injected so the tests exercise the request without a network.
        self._opener = opener

    # -------------------------------------------------------------- the key

    @property
    def effective_key(self) -> str:
        """The pasted key, else the environment's, else nothing."""
        return (self.api_key or os.environ.get(KEY_ENV, "")).strip()

    def availability(self) -> Availability:
        key = self.effective_key
        if not key:
            return Availability(False, (
                "No API key. Paste one from console.anthropic.com, or set the "
                f"{KEY_ENV} environment variable before starting the viewer. "
                "Calls are billed to that key."))
        if not key.startswith("sk-"):
            return Availability(False, (
                "That does not look like an Anthropic API key — they begin "
                "with `sk-`. Nothing has been sent."))
        where = "the environment" if not self.api_key else "this panel"
        return Availability(True, (
            f"Key from {where}, {_masked(key)}. Each question is one billed "
            f"call to {self.model}, up to {MAX_TOKENS:,} tokens of thinking and "
            "answer."))

    # ------------------------------------------------------------ the call

    def _request(self, question: str, briefing: str) -> urllib.request.Request:
        """The exact request, built where a test can read it back."""
        body = {
            "model": self.model,
            "max_tokens": MAX_TOKENS,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user",
                          "content": f"{briefing}\n\n# The question\n\n"
                                     f"{question}\n"}],
        }
        return urllib.request.Request(
            API_URL, data=json.dumps(body).encode(), method="POST",
            headers={"content-type": "application/json",
                     "anthropic-version": API_VERSION,
                     "x-api-key": self.effective_key})

    def send(self, question: str, briefing: str) -> Reply:
        if not self.availability().ready:
            return Reply(error=self.availability().detail, backend=self.key)
        try:
            with self._opener(self._request(question, briefing),
                              timeout=self.timeout_s) as response:
                payload = json.loads(response.read().decode())
        except urllib.error.HTTPError as exc:
            return Reply(error=_http_message(exc), backend=self.key,
                         model=self.model)
        except urllib.error.URLError as exc:
            return Reply(error=f"Could not reach api.anthropic.com: "
                               f"{exc.reason}", backend=self.key,
                         model=self.model)
        except (TimeoutError, OSError) as exc:
            return Reply(error=f"The call failed: {exc}", backend=self.key,
                         model=self.model)
        except json.JSONDecodeError:
            return Reply(error="The API's answer was not JSON.",
                         backend=self.key, model=self.model)
        text = "".join(block.get("text", "")
                       for block in payload.get("content", [])
                       if block.get("type") == "text").strip()
        stop = payload.get("stop_reason") or "no reason given"
        if stop == "refusal":
            # HTTP 200 with whatever was written before it stopped, which is
            # not an answer and must not be shown as one.
            return Reply(error="Claude declined to answer this question.",
                         backend=self.key, model=self.model)
        if not text:
            return Reply(error=f"The API returned no text ({stop}).",
                         backend=self.key, model=self.model)
        return Reply(text=text, backend=self.key, model=self.model,
                     truncated=stop == "max_tokens")


def _masked(key: str) -> str:
    """Enough of the key to recognise it, never enough to use it."""
    return f"ending {key[-4:]}" if len(key) > 8 else "a short key"


def _http_message(exc: urllib.error.HTTPError) -> str:
    """The API's own message, which says what is wrong better than we can."""
    try:
        detail = json.loads(exc.read().decode()).get("error", {}).get(
            "message", "")
    except Exception:  # noqa: BLE001 - any unreadable body falls back below
        detail = ""
    if exc.code == 401:
        detail = detail or "the key was rejected"
    if exc.code == 429:
        detail = detail or "rate limited; wait and ask again"
    return f"The API refused the call (HTTP {exc.code}): " \
           f"{detail or exc.reason}"
