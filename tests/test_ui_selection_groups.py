"""The Selections panel and the styling of a live selection.

The first version put a combo box in every table row and rebuilt the table
whenever one of them changed — destroying the very widget whose signal was
running, so choosing a style in the real application did nothing. The panel is
now a list of groups and one editor below it, which is both steadier and
easier to follow.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")


@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    yield win
    win.close()


@pytest.fixture
def panel(window):
    return window.selection_panel


def _keep(window, residues, name):
    window.selected_residues = list(residues)
    window.selection_label = name
    window.selection_panel.keep_current()


# ------------------------------------------------------------ the live selection


def test_the_live_selection_can_be_restyled_without_keeping_it(window):
    """What the right-click menu needs: change how the current selection looks
    before deciding whether it is worth a name."""
    window.selected_residues, window.selection_label = [2483], "gate"
    window.selection_groups.set_current_style("sticks")
    assert window.selection_groups.current_style == "sticks"
    window.selection_groups.set_current_colour((0.9, 0.1, 0.1))
    assert window.selection_groups.current_colour == (0.9, 0.1, 0.1)


def test_a_kept_group_takes_the_look_the_selection_already_had(window):
    """Style it, then keep it: the group is what you were looking at."""
    window.selected_residues, window.selection_label = [2483], "gate"
    window.selection_groups.set_current_style("ball_and_stick")
    window.selection_groups.set_current_colour((0.2, 0.4, 0.9))
    window.selection_panel.keep_current()
    group = window.selection_groups.groups["gate"]
    assert group.style == "ball_and_stick"
    assert group.colour == (0.2, 0.4, 0.9)


def test_the_live_selection_starts_gold_spheres_again_after_it_is_kept(window):
    """Otherwise the next selection silently inherits the last one's look."""
    from piezo1.ui.selection_groups import SelectionGroup

    window.selected_residues, window.selection_label = [2483], "gate"
    window.selection_groups.set_current_style("sticks")
    window.selection_panel.keep_current()
    assert window.selection_groups.current_style == "spheres"
    assert window.selection_groups.current_colour == SelectionGroup.DEFAULT_COLOUR


# ----------------------------------------------------------------- the panel


def test_the_selections_section_is_in_annotate(window):
    assert "Selections" in window.group_panels["Annotate"].section_titles()


def test_keeping_the_current_selection_makes_a_group(window):
    _keep(window, [2483, 2485], "pore gate")
    assert [g.name for g in window.selection_groups.groups] == ["pore gate"]
    assert window.selection_groups.groups["pore gate"].residues == frozenset(
        {2483, 2485})


def test_keeping_nothing_says_so_rather_than_making_an_empty_group(window):
    window.selected_residues = []
    window.selection_panel.keep_current()
    assert len(window.selection_groups.groups) == 0
    assert "select" in window.status_label.text().lower()


def test_the_list_shows_every_group_and_selects_the_newest(panel, window):
    _keep(window, [1], "one")
    _keep(window, [2], "two")
    rows = [panel.list.item(i).text() for i in range(panel.list.count())]
    assert "one" in rows[0] and "two" in rows[1]
    assert panel.current_name() == "two", (
        "the group just made should be the one being edited")


def test_changing_the_style_does_not_destroy_the_control_being_used(panel,
                                                                    window):
    """The reported bug. The editor is built once and reused, so the combo the
    user is holding open is still there when their choice arrives."""
    _keep(window, [1], "one")
    combo = panel.style_combo
    combo.setCurrentIndex(1)                       # Sticks
    assert window.selection_groups.groups["one"].style == "sticks"
    assert panel.style_combo is combo, "the combo was replaced mid-use"
    combo.setCurrentIndex(2)                       # and again
    assert window.selection_groups.groups["one"].style == "ball_and_stick"
    assert panel.style_combo is combo


def test_the_editor_follows_whichever_group_is_selected(panel, window):
    _keep(window, [1], "one")
    _keep(window, [2], "two")
    panel.list.setCurrentRow(0)
    assert panel.current_name() == "one"
    panel.style_combo.setCurrentIndex(1)
    assert window.selection_groups.groups["one"].style == "sticks"
    assert window.selection_groups.groups["two"].style == "spheres", (
        "editing one group changed another")


def test_renaming_keeps_editing_the_same_group(panel, window):
    """The old panel captured the name when it built the row, so after a
    rename every control still edited the group that no longer existed."""
    _keep(window, [1], "one")
    panel.name_edit.setText("binding site")
    panel.rename_current()
    assert panel.current_name() == "binding site"
    panel.style_combo.setCurrentIndex(1)
    assert window.selection_groups.groups["binding site"].style == "sticks"


def test_hiding_and_removing_a_group(panel, window):
    _keep(window, [1], "one")
    panel.set_shown(False)
    assert window.selection_groups.groups["one"].visible is False
    panel.remove_current()
    assert len(window.selection_groups.groups) == 0


def test_the_editor_is_disabled_when_there_is_nothing_to_edit(panel, window):
    assert not panel.style_combo.isEnabled()
    _keep(window, [1], "one")
    assert panel.style_combo.isEnabled()
    panel.remove_current()
    assert not panel.style_combo.isEnabled()


def test_the_ghost_control_sets_the_rest_opacity(panel, window):
    panel.set_rest_opacity(25)
    assert window.selection_groups.rest_opacity == pytest.approx(0.25)


def test_two_groups_can_be_shown_at_once_each_with_its_own_look(panel, window):
    _keep(window, [2483], "gate")
    _keep(window, [1974, 1977], "binding site")
    panel.style_combo.setCurrentIndex(1)
    panel.set_colour((0.9, 0.1, 0.1))
    groups = window.selection_groups.groups
    assert [g.name for g in groups] == ["gate", "binding site"]
    assert groups["gate"].style == "spheres"
    assert groups["binding site"].style == "sticks"
    assert groups["binding site"].colour == (0.9, 0.1, 0.1)
