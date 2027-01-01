"""**Four doors, each opening the thing that answers it.**

The failure this guards against is a welcome screen whose buttons lead to a
page *about* the answer: "I have a list of residues" opening a tutorial on
selections rather than the box where typing 2456 selects residue 2456. So each
door is pressed here on a real window and what it opened is checked — the
tutorial at the right step, the chapter on opening a file, the find box holding
a residue number, the paper figures.

The other thing checked is that the doors are an **offer**: shown once, on the
first run, and never modal. A modal window on first run is a window somebody
has to dismiss before they can look at the thing they opened, and a test suite
that opens the window a hundred times would hang on the first one.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402
from piezo1.ui.start_screen import DOORS  # noqa: E402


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
    yield win
    for controller in ("analysis", "physics", "overlay"):
        cleanup = getattr(getattr(win, controller, None), "cleanup", None)
        if cleanup is not None:
            cleanup()
    app.processEvents()
    win.close()


@pytest.fixture
def doors(window):
    window._show_start_screen()
    screen = window._start_screen
    yield screen
    screen.close()


# ---------------------------------------------------------- the offer

def test_the_doors_are_offered_once_and_then_not_again(window):
    """The setting is the one the tutorial dock used, so an upgrade does not
    send an existing user back to a welcome screen."""
    window.settings.setValue("tutorials/offered", False)
    try:
        assert window._offer_start_screen() is True
        assert window.settings.value("tutorials/offered", type=bool) is True
        assert window._offer_start_screen() is False
    finally:
        window.settings.setValue("tutorials/offered", True)
        if window._start_screen is not None:
            window._start_screen.close()


def test_the_doors_never_block_the_window_behind_them(doors):
    assert not doors.isModal(), (
        "a modal first-run window has to be dismissed before the viewer can "
        "be looked at")


def test_there_are_four_doors_and_each_says_what_it_opens(doors):
    assert len(DOORS) == 4
    assert set(doors.buttons) == {d.key for d in DOORS}
    for door in DOORS:
        button = doors.buttons[door.key]
        assert button.text() == door.title
        assert len(door.promise) > 40, door.key
        assert button.toolTip(), door.key


def test_every_door_names_a_handler_the_window_really_has(window):
    missing = [d.opens for d in DOORS if not hasattr(window, d.opens)]
    assert not missing, missing


# ------------------------------------------------- what each door opens

def test_new_to_piezo1_opens_the_introduction_at_its_first_step(doors, window,
                                                                 app):
    doors.choose(DOORS[0])
    app.processEvents()
    assert window.tour_panel.tutorial.key == "meet"
    assert window.tour_panel.steps.currentRow() == 0
    assert window.rail.current() == "Learn"


def test_i_have_a_structure_opens_the_chapter_on_opening_one(doors, window,
                                                              app):
    doors.choose(DOORS[1])
    app.processEvents()
    panel = window.tour_panel
    assert panel.tutorial.key == "viewer"
    assert panel.tutorial.steps[panel.steps.currentRow()].key == "own"
    assert "Open structure" in panel.try_this.text(), (
        "the chapter does not say how to open a file")


def test_i_have_a_list_of_residues_opens_the_box_that_takes_a_number(
        doors, window, app):
    doors.choose(DOORS[2])
    app.processEvents()
    box = window._find_window
    assert box is not None and box.isVisible()
    assert box.query.text() == "2456"
    kinds = [kind for kind, _thing in box.rows("2456")]
    assert kinds and kinds[0] == "residue", (
        "typing a residue number here must find that residue first")
    box.close()


def test_i_am_reading_a_paper_opens_the_rebuilt_figures(doors, window, app):
    doors.choose(DOORS[3])
    app.processEvents()
    assert window._paper_window is not None
    assert window._paper_window.isVisible()
    window._paper_window.close()


def test_pressing_a_door_closes_the_screen_it_was_on(doors, window, app):
    assert doors.isVisible()
    doors.choose(DOORS[0])
    app.processEvents()
    assert not doors.isVisible()


def test_the_start_screen_is_reachable_again_from_the_menu(window):
    action = window.actions_by_label.get("Where to start…")
    assert action is not None, "the doors cannot be opened a second time"
    assert action.toolTip(), "the entry says nothing about what it does"
    action.trigger()
    assert window._start_screen.isVisible()
    window._start_screen.close()


def test_the_doors_are_one_window_rather_than_a_new_one_each_time(window):
    window._show_start_screen()
    first = window._start_screen
    window._start_screen.close()
    window._show_start_screen()
    assert window._start_screen is first
    window._start_screen.close()
