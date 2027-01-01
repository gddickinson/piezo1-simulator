"""Asking Claude from inside the viewer, by either of two routes.

Contents:

- ``base`` — what a backend is: :class:`Reply`, :class:`Availability`,
  :class:`Backend`, the model list and the timeout.
- ``briefing`` — :class:`ViewerState` and :func:`build_briefing`, the text the
  panel shows before it sends anything, plus the system prompt and the starter
  questions.
- ``cli`` — :class:`CliBackend`, the ``claude`` executable in this repository.
- ``api`` — :class:`ApiBackend`, ``api.anthropic.com`` with the user's key.

Both routes are built and offered; the user chooses, and the panel stores the
choice. :func:`backends` returns one fresh instance of each, in the order the
chooser shows them.
"""

from __future__ import annotations

from .api import ApiBackend
from .base import (
    DEFAULT_MODEL,
    MODELS,
    TIMEOUT_S,
    Availability,
    Backend,
    Reply,
)
from .briefing import (
    CLI_STARTERS,
    STARTERS,
    SYSTEM_PROMPT,
    ViewerState,
    build_briefing,
    earlier_turns,
)
from .cli import CliBackend

__all__ = [
    "ApiBackend", "Availability", "Backend", "CliBackend", "CLI_STARTERS",
    "DEFAULT_MODEL", "MODELS", "Reply", "STARTERS", "SYSTEM_PROMPT",
    "TIMEOUT_S", "ViewerState", "backends", "build_briefing",
    "earlier_turns",
]


def backends() -> tuple[Backend, ...]:
    """One fresh instance of each route, in chooser order."""
    return (CliBackend(), ApiBackend())
