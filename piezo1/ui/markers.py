"""**How instructional prose names a control**, checkably.

A sentence like "open the Sequence tab on the right" cannot be tested: no
checker can tell a direction to a control from an ordinary sentence about
sequences, so a direction could go stale for two rounds without a single suite
noticing — which is exactly what happened. Prose here names a control through a
marker instead::

    Drag across [[Annotate ▸ Sequences]] to select a stretch.

The reader sees the control's name in bold; a test resolves the path against
:mod:`piezo1.ui.feature_map` and fails the build if nothing answers to it.
Rename a control and the suite breaks, rather than the user.

**Rendering never consults the registry.** Only :func:`unresolved` does. The
lab writes its own tutorial packs in a git-ignored folder, as the viewer
encourages — that prose is user data, no test can see it, and a marker naming a
control this build lacks must still read as prose. So an unknown path renders
exactly like a known one, the pack still loads, and the panel reports the
problem on the line it already keeps for pack problems.

Qt-free: the quick tier tests it, and the same prose is rendered to both
rich text (panels, tooltips) and plain text (the status bar, Markdown).
"""

from __future__ import annotations

import re

from .feature_map import feature_by_path

__all__ = ["markers_in", "render_html", "render_text", "unresolved",
           "MARKER"]

#: ``[[Group ▸ Label]]``. Non-greedy so two markers in one sentence stay two.
MARKER = re.compile(r"\[\[(.+?)\]\]")


def markers_in(text: str) -> tuple[str, ...]:
    """Every control path the prose names, in the order it names them."""
    return tuple(match.group(1) for match in MARKER.finditer(text))


def render_html(text: str) -> str:
    """The prose with each marker as the control's name in bold."""
    return MARKER.sub(lambda m: f"<b>{m.group(1)}</b>", text)


def render_text(text: str) -> str:
    """The prose with each marker as the control's name, for plain-text use."""
    return MARKER.sub(lambda m: m.group(1), text)


def unresolved(text: str) -> tuple[str, ...]:
    """The paths this prose names that no feature answers to.

    The only function here that reads the registry, and the one the prose guard
    and the tutorial panel's problem line are built on.
    """
    return tuple(path for path in markers_in(text)
                 if feature_by_path(path) is None)
