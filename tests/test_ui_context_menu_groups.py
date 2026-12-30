"""The right-click menu, grouped, and the selection styling it now carries."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from piezo1.ui.menu_index import plain, walk_menu                 # noqa: E402


@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    yield win
    win.close()


def _menu(win, index=-1):
    from piezo1.ui.context_menu import build_context_menu
    return build_context_menu(win, index)


def _top(menu):
    return [plain(a.text()) for a in menu.actions()
            if not a.isSeparator() and a.isEnabled()]


def _submenu(menu, title):
    for action in menu.actions():
        if action.menu() and plain(action.text()) == title:
            return action.menu()
    return None


def test_the_menu_is_grouped_rather_than_one_long_list(window):
    """Twelve entries in a flat list is a list to read; four named groups is
    a menu to use."""
    menu = _menu(window)
    titles = [plain(a.text()) for a in menu.actions() if a.menu()]
    for expected in ("Selection", "Whole model", "View"):
        assert expected in titles, f"no {expected} submenu: {titles}"


def test_the_selection_submenu_can_restyle_what_is_selected(window):
    from piezo1.ui.residue_paint import STYLES

    window.selected_residues, window.selection_label = [2483], "gate"
    selection = _submenu(_menu(window), "Selection")
    assert selection is not None
    drawn = _submenu(selection, "Drawn as")
    assert drawn is not None, "no way to change how the selection is drawn"
    labels = [plain(a.text()) for a in drawn.actions()]
    for spec in STYLES.values():
        assert spec.label in labels, f"{spec.label} is missing"


def test_choosing_a_style_there_changes_the_selection(window):
    window.selected_residues, window.selection_label = [2483], "gate"
    drawn = _submenu(_submenu(_menu(window), "Selection"), "Drawn as")
    for action in drawn.actions():
        if plain(action.text()) == "Sticks":
            action.trigger()
    assert window.selection_groups.current_style == "sticks"


def test_the_selection_submenu_can_keep_the_selection_as_a_group(window):
    window.selected_residues, window.selection_label = [2483], "gate"
    selection = _submenu(_menu(window), "Selection")
    names = [plain(a.text()) for a in selection.actions()]
    assert any("Keep" in n for n in names), names
    for action in selection.actions():
        if "Keep" in plain(action.text()):
            action.trigger()
    assert "gate" in window.selection_groups.groups


def test_the_selection_entries_are_off_when_nothing_is_selected(window):
    window.selected_residues = []
    selection = _submenu(_menu(window), "Selection")
    for action in selection.actions():
        if plain(action.text()) in ("Clear selection",) or "Keep" in plain(
                action.text()):
            assert not action.isEnabled(), plain(action.text())


def test_the_whole_model_submenu_keeps_representation_and_colour(window):
    model = _submenu(_menu(window), "Whole model")
    titles = [plain(a.text()) for a in model.actions() if a.menu()]
    assert "Representation" in titles
    assert "Colour by" in titles
    assert "Ghost the rest" in titles, "no way to fade the model from here"


def test_ghosting_from_the_menu_sets_the_opacity(window):
    ghost = _submenu(_submenu(_menu(window), "Whole model"), "Ghost the rest")
    for action in ghost.actions():
        if "25" in plain(action.text()):
            action.trigger()
    assert window.selection_groups.rest_opacity == pytest.approx(0.25)


def test_nothing_was_lost_in_the_reorganisation(window):
    """Every entry the flat menu had is still reachable, somewhere."""
    menu = _menu(window)
    everything = {plain(a.text()) for a in walk_menu(menu)}
    for kept in ("Clear selection", "Reset the view\tR", "Spin\tSpace",
                 "Orthographic projection\tO"):
        assert kept in everything, f"{kept} was lost"
