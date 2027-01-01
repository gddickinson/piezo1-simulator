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

import ast
import re
from pathlib import Path

from piezo1.tutorials import TUTORIALS
from piezo1.ui.markers import unresolved

PROSE_FILES = ("tutorials_basics.py", "tutorials_sites.py",
               "tutorials_uses.py", "tutorials_paper.py", "tour.py")

#: A direction in bare words, in the interface sense. Each pattern names
#: something a user is told to operate, not a figure panel.
#: Names of panels and menus the redesign removed. A direction naming one of
#: these sends the reader somewhere that does not exist.
GONE = r"Model|Annotation|Physics|Analysis|Overlay|Sites|View|Help"

BARE_DIRECTIONS = (
    re.compile(rf"\b(?:the\s+)?(?:{GONE}|Measure|Structure)\s+panel\b"),
    re.compile(r"\btab on the right\b"),
    # Every arrow the prose uses: Unicode, HTML entity and ASCII.
    re.compile(rf"\b(?:{GONE})\s*(?:→|->|&rarr;|>)\s*[A-Z]"),
    # A bare menu or panel name with no arrow at all: "in Physics, press…",
    # "under the Analysis menu". These were the commonest survivors, because
    # the arrow patterns above never see them.
    re.compile(rf"\b(?:in|under|from|return to|back to)\s+(?:the\s+)?"
               rf"(?:{GONE})\b(?!\s*▸)"),
    re.compile(rf"\b(?:{GONE})\s+menu\b"),
)


def _strip_markup(text: str) -> str:
    """HTML is markup to Qt and invisible to a regex.

    "the <b>Model</b> panel" reads to the user exactly like "the Model panel",
    so the guard has to see it that way too.
    """
    without_tags = re.sub(r"<[^>]+>", "", text)
    return without_tags.replace("&rarr;", "→").replace("&nbsp;", " ")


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


# ----------------------------------------------- directions outside tutorials

#: Modules whose own subject is the map, so naming a path in them is the point.
EXEMPT_MODULES = {"markers.py", "feature_map.py", "menu_index.py"}


def _user_strings(path: Path):
    """Every string literal in a module that is not a docstring.

    A docstring explains the code to whoever reads it next and no user ever
    sees it; a tooltip, a status message or a step's prose is read by the
    person using the viewer. Only the second kind can send somebody to a
    control that is not there, so only the second kind is checked. The
    docstrings are kept accurate by review, not by this.
    """
    tree = ast.parse(path.read_text())
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)):
            first = node.body[0] if node.body else None
            if (isinstance(first, ast.Expr)
                    and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str)):
                docstrings.add(id(first.value))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                and id(node) not in docstrings):
            yield node.lineno, node.value


def test_no_tooltip_or_status_message_names_a_panel_or_menu_in_bare_words():
    """The Sequence-tab defect, arriving through a tooltip instead of a step."""
    stale = []
    for path in sorted(Path("piezo1").rglob("*.py")):
        if path.name in EXEMPT_MODULES:
            continue
        for number, text in _user_strings(path):
            text = _strip_markup(text)
            for pattern in BARE_DIRECTIONS:
                match = pattern.search(text)
                if match:
                    stale.append(f"{path}:{number}: {match.group()!r}")
                    break
    assert not stale, (
        f"{len(stale)} user-facing directions this guard cannot check; write "
        f"them as [[Group ▸ Control]] markers: {stale[:12]}")


def test_every_surface_that_carries_a_marker_renders_it():
    """A marker the reader can see is worse than the bare direction it replaced.

    Rendering lives at the surface, not at the source, so each new surface has
    to opt in. These are the ones that carry markers today; a module that
    starts showing marker-bearing text and does not render it fails here.
    """
    import re

    renderers = {
        "piezo1/ui/help_dialog.py": "the feature guide (F1)",
        "piezo1/ui/paper_window.py": "Read a paper in 3-D",
        "piezo1/ui/tour_panel.py": "the tutorial panel",
        "piezo1/ui/step_check.py": "a step's check-yourself question",
        "piezo1/ui/start_screen.py": "the four doors on first run",
        "piezo1/ui/main_window.py": "the status bar",
        "piezo1/ui/menus.py": "menu tooltips and status tips",
        "piezo1/ui/topology_window.py": "the topology caption",
        "piezo1/ui/session_controller.py": "the session message box",
        "piezo1/ui/tabular_analyses.py": "the result dialog's caveat",
        "piezo1/ui/panels/analysis_panel.py": "the analysis panel's tooltips",
        "piezo1/assistant/briefing.py": "what is sent to Claude",
    }
    import importlib

    missing = []
    for path, surface in renderers.items():
        source = (Path(__file__).resolve().parents[1] / path).read_text()
        if not re.search(r"render_(html|text)\s*\(", source):
            missing.append(f"{path} ({surface}): never calls a renderer")
            continue
        # Calling it is not enough: the name has to resolve at module scope,
        # or the call raises NameError the first time a user reaches that
        # surface — which importing the module does not reveal.
        module = importlib.import_module(
            path.replace("/", ".").removesuffix(".py"))
        if not any(hasattr(module, name)
                   for name in ("render_text", "render_html")):
            missing.append(f"{path} ({surface}): renderer not imported")
    assert not missing, f"surfaces that show markers unrendered: {missing}"
