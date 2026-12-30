"""**Shipped prose cannot name a control that does not exist.**

The defect this guards against shipped for two rounds: a tutorial step told the
reader to "open the Sequence tab on the right", and there was no Sequence tab
and nothing on the right — the sequence viewer is a window of its own. Every
suite passed, because no test could tell a stale direction from a sentence
about sequences.

So directions are written as markers, and checked here. Two directions of
check: every marker resolves to a registered feature, and no shipped string
gives a direction in bare words that this guard could not see.

The word "panel" is not banned: this project also uses it for a *published
figure's* panel, which is what most of `tutorials_paper.py` is about. What is
banned is the interface sense — "the Measure panel", "the tab on the right" —
and the arrow paths of the menus that were regrouped.
"""

from __future__ import annotations

import re
from pathlib import Path

from piezo1.tutorials import TUTORIALS
from piezo1.ui.markers import unresolved

PROSE_FILES = ("tutorials_basics.py", "tutorials_sites.py",
               "tutorials_uses.py", "tutorials_paper.py", "tour.py")

#: A direction in bare words, in the interface sense. Each pattern names
#: something a user is told to operate, not a figure panel.
BARE_DIRECTIONS = (
    re.compile(r"\b(?:the\s+)?(Model|Annotation|Physics|Analysis|Measure|"
               r"Overlay|Sites|Structure)\s+panel\b"),
    re.compile(r"\btab on the right\b"),
    re.compile(r"\b(?:View|Analysis|Physics|Annotation)\s*(?:→|>)\s*[A-Z]"),
)


def _steps():
    for tutorial in TUTORIALS:
        for step in tutorial.steps:
            yield tutorial.key, step


def test_every_marker_in_shipped_prose_resolves():
    for tutorial_key, step in _steps():
        for field in (step.body, step.try_this, step.image_caption):
            bad = unresolved(field)
            assert not bad, f"{tutorial_key}/{step.key} names {bad}"


def test_no_shipped_prose_gives_a_direction_in_bare_words():
    stale = []
    for name in PROSE_FILES:
        source = Path("piezo1", name).read_text()
        for line in source.splitlines():
            if line.lstrip().startswith("#"):
                continue
            for pattern in BARE_DIRECTIONS:
                match = pattern.search(line)
                if match:
                    stale.append(f"{name}: {match.group()!r}")
    assert not stale, (
        "prose gives directions this guard cannot check; write them as "
        f"[[Group ▸ Control]] markers instead: {stale}")


def test_the_sequence_step_points_at_a_control_that_exists():
    """The sentence that started the redesign."""
    step = next(s for _, s in _steps() if s.key == "sequence")
    assert "[[Annotate ▸ Sequences]]" in step.try_this
    assert not unresolved(step.try_this)
    assert "tab on the right" not in step.try_this


def test_a_local_pack_naming_an_unknown_control_is_reported_not_refused():
    """Review Focus 2: pack prose is user data; it must survive, with a note."""
    from piezo1.tour import TourStep
    step = TourStep(key="x", title="x", body="Open [[Measure ▸ No such thing]]")
    assert unresolved(step.body) == ("Measure ▸ No such thing",)
