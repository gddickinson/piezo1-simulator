"""What a Claude backend is, and what the viewer is allowed to assume of one.

Two routes reach Claude from inside the viewer, and they are different
products rather than two spellings of one:

- the **command line** route runs the ``claude`` executable the user already
  has, in this repository, so it can read the code and write a new tutorial;
- the **key** route posts to ``api.anthropic.com`` with a key the user pastes
  in, so it works for anybody who downloads the repository, costs them per
  call, and sees only the text the viewer sends.

Both are offered, the user picks. This module holds the contract they share
and nothing else: no Qt, no network, no subprocess, so the panel's logic can
be tested without either route being installed.

Each backend reports its own availability rather than being probed from
outside, because the reasons differ — one is "the executable is not on PATH",
the other is "no key has been entered" — and the panel shows that sentence to
the user verbatim.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

__all__ = [
    "Availability",
    "Backend",
    "Reply",
    "MODELS",
    "DEFAULT_MODEL",
    "TIMEOUT_S",
]

#: Models the key route offers, most capable first. The label is what the
#: chooser shows; the note is the only honest thing to say about cost here,
#: which is that it is the user's and this project does not know the price.
MODELS: tuple[tuple[str, str], ...] = (
    ("claude-opus-5-6", "Opus 5.6 — most capable, most expensive per call"),
    ("claude-sonnet-5-6", "Sonnet 5.6 — a good deal cheaper, nearly as good"),
    ("claude-haiku-5-5", "Haiku 5.5 — cheapest, for short questions"),
)
DEFAULT_MODEL = MODELS[0][0]

#: Seconds before either route is given up on. A structural question with the
#: repository in scope can take a while; a hung subprocess must not take the
#: viewer with it.
TIMEOUT_S = 180


@dataclass(frozen=True)
class Availability:
    """Whether a backend can be used, and the sentence the panel shows."""

    ready: bool
    detail: str


@dataclass(frozen=True)
class Reply:
    """One answer, or one failure. Never both."""

    text: str = ""
    error: str = ""
    backend: str = ""
    model: str = ""
    #: True when the answer stopped at the length limit. Shown, because half an
    #: answer reads exactly like a whole one.
    truncated: bool = False

    @property
    def ok(self) -> bool:
        return not self.error

    def __post_init__(self) -> None:
        if self.text and self.error:
            raise ValueError("a reply is an answer or a failure, not both")


class Backend(ABC):
    """One route to Claude.

    Subclasses are constructed cheaply and asked for ``availability()`` every
    time the panel is shown, so a user who installs the CLI or pastes a key
    does not have to restart the viewer.
    """

    #: Stable identifier, stored in the user's settings.
    key: str = ""
    #: What the chooser shows.
    label: str = ""
    #: One line under the chooser: what this route is.
    summary: str = ""
    #: True if the route needs an API key from the user.
    needs_key: bool = False
    #: True if Claude can read — and change — the files of this project.
    sees_repository: bool = False
    #: True once the user has said this route may edit the project's files.
    #: Off unless asked for, and meaningless on a route that cannot see them.
    allow_edits: bool = False

    @abstractmethod
    def availability(self) -> Availability:
        """Can this route be used right now, and if not, why not."""

    @abstractmethod
    def send(self, question: str, briefing: str) -> Reply:
        """Ask one question. Blocking: the panel calls this off the UI thread.

        ``briefing`` is the text describing what is on screen, built by
        :mod:`piezo1.assistant.briefing`. Implementations must not invent
        extra context: what the user is shown as "what will be sent" is what
        goes, or the promise the panel makes is false.
        """
