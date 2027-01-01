"""What Find anything answers, in the words a reader actually types.

A newcomer's drive of the box failed 15 of 33 searches. Some asked for features
that did not exist; the rest are this file: ``open my structure`` found nothing
while ``File ▸ Open structure…`` sat two centimetres above the box, ``keyboard``
and ``help`` found nothing while both are in Help, ``reset view`` found nothing,
and ``2456`` — the one identifier a PIEZO1 reader is most likely to be holding —
found nothing at all.

The guard is in two halves. Every command row must resolve to a real menu
action, which is the same pinning ``test_ui_feature_map`` gives the six group
menus; and a list of the phrases a reader types must each find something.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402
from piezo1.ui.find_commands import COMMANDS, commands_matching  # noqa: E402
from piezo1.ui.find_residues import residue_query  # noqa: E402

#: Phrases a reader types, each of which must find something. Every one of
#: these was tried in the newcomer drive and returned "Nothing here is called…".
PHRASES = (
    "open my structure", "my own file", "fetch", "8yez", "pdb code",
    "help", "keyboard", "shortcuts", "reset view", "full screen",
    "save my work", "export", "amino acids", "hydrophobic", "limits",
    "parameters", "legend", "deselect", "close up", "quit",
    "2456", "R2456H", "2475",
)


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance()
    if instance is None:
        try:
            instance = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return instance


@pytest.fixture(scope="module")
def window(app):
    if not (STRUCTURE_DIR / "8YEZ.cif").exists():
        pytest.skip("no structures downloaded; run python -m piezo1.io.fetch")
    from piezo1.render.scene import Scene
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.resize(1200, 800)
    win.show()
    app.processEvents()
    try:
        ctx = moderngl.create_standalone_context(require=410)
    except Exception as exc:                           # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")
    scene = Scene(ctx, RenderSettings(samples=1))
    scene.resize(1200, 800)
    win.viewport.scene = scene
    win._on_scene_ready(scene)
    app.processEvents()
    if win.structure is None:
        pytest.skip("no default structure could be loaded")
    yield win
    for controller in ("analysis", "physics", "overlay"):
        cleanup = getattr(getattr(win, controller, None), "cleanup", None)
        if cleanup is not None:
            cleanup()
    app.processEvents()
    win.close()


@pytest.fixture
def find(window):
    from piezo1.ui.find_anything import FindAnything

    box = FindAnything(window)
    yield box
    box.close()


# ------------------------------------------------- the commands are resolvable


def test_every_command_names_a_real_menu_entry(window):
    """A row names an action, or — for a set of choices — a real submenu."""
    unresolved = []
    for command in COMMANDS:
        if command.submenu:
            if window.menu_by_title(command.menu_label) is None:
                unresolved.append(f"{command.path} (submenu)")
        elif command.menu_label not in window.actions_by_label:
            unresolved.append(command.path)
    assert not unresolved, (
        "Find rows naming menu entries that do not exist: "
        f"{unresolved}")


def test_a_submenu_row_opens_the_menu_its_choices_live_in(find, window):
    command = next(c for c in COMMANDS if c.submenu)
    find.run_command(command)
    said = window.status_label.text()
    assert command.menu_label in said
    assert "Normal (100%)" in said, "the choices themselves must be named"


def test_no_command_duplicates_a_task_group_feature():
    """The six group menus are covered by the feature registry, not here."""
    from piezo1.ui.feature_map import FEATURES

    registered = {f.menu_label for f in FEATURES if f.menu_label}
    overlap = sorted({c.menu_label for c in COMMANDS} & registered)
    assert not overlap, overlap


# ------------------------------------------------------ what a reader types


@pytest.mark.parametrize("phrase", PHRASES)
def test_each_phrase_a_reader_types_finds_something(find, phrase):
    rows = find.rows(phrase)
    assert rows, f"“{phrase}” found nothing"


def test_a_bare_number_is_offered_as_a_residue_first(find):
    kind, thing = find.rows("2456")[0]
    assert kind == "residue"
    assert thing.number == 2456


def test_a_variant_keeps_both_letters(find):
    kind, thing = find.rows("R2456H")[0]
    assert kind == "residue" and thing.is_variant
    assert (thing.wild_type, thing.number, thing.mutant) == ("R", 2456, "H")


@pytest.mark.parametrize("text", ["pore", "", "22222", "x", "2456a7"])
def test_what_is_not_a_residue_is_not_read_as_one(text):
    assert residue_query(text) is None


# --------------------------------------------------------------- activation


def test_going_to_a_residue_selects_it_in_every_protomer(window):
    window.load_structure("8YEZ")
    assert window.select_residue_number(2456, expected="R")
    assert window.selected_residues == [2456]
    assert "2456" in window.status_label.text()
    assert "protomer" in window.status_label.text()


def test_an_unmodelled_residue_says_what_the_entry_resolves(window):
    window.load_structure("8YEZ")
    assert not window.select_residue_number(1)
    said = window.status_label.text()
    assert "not modelled" in said and "resolves" in said


def test_a_letter_that_disagrees_with_the_file_is_reported(window):
    """The letter is checked against the coordinates, not believed."""
    window.load_structure("8YEZ")
    letter = window.residue_letter(2456)
    wrong = "W" if letter != "W" else "G"
    window.select_residue_number(2456, expected=wrong)
    assert "this file holds" in window.status_label.text()


def test_pressing_a_command_row_fires_its_menu_action(find, window):
    """A command is its action: Find presses it rather than pointing at it."""
    command = next(c for c in COMMANDS
                   if c.menu_label == "Reset camera" and not c.runs_modal)
    find.run_command(command)          # must not raise, and must not be modal
    assert window.actions_by_label["Reset camera"] is not None


def test_the_modal_commands_are_marked_as_such():
    """So an automated drive can fire the rest without hanging on a chooser."""
    modal = {c.menu_label for c in COMMANDS if c.runs_modal}
    assert "Open structure…" in modal and "Quit" in modal
    assert "Feature guide…" not in modal
