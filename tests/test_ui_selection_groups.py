"""The Selections panel: keeping a selection, styling it, ghosting the rest."""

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


def test_the_selections_section_is_in_annotate(window):
    assert "Selections" in window.group_panels["Annotate"].section_titles()


def test_keeping_the_current_selection_makes_a_group(window):
    window.selected_residues = [2483, 2485]
    window.selection_label = "pore gate"
    window.selection_panel.keep_current()
    assert len(window.selection_groups.groups) == 1
    group = next(iter(window.selection_groups.groups))
    assert group.residues == frozenset({2483, 2485})
    assert group.name == "pore gate", "the group takes the selection's name"


def test_keeping_nothing_says_so_rather_than_making_an_empty_group(window):
    window.selected_residues = []
    window.selection_panel.keep_current()
    assert len(window.selection_groups.groups) == 0
    assert "select" in window.status_label.text().lower()


def test_a_group_can_be_restyled_and_recoloured_from_the_panel(window):
    window.selected_residues = [2483]
    window.selection_label = "site"
    window.selection_panel.keep_current()
    window.selection_panel.set_style_of("site", "sticks")
    window.selection_panel.set_colour_of("site", (0.9, 0.1, 0.1))
    group = window.selection_groups.groups["site"]
    assert group.style == "sticks"
    assert group.colour == (0.9, 0.1, 0.1)


def test_two_groups_can_be_shown_at_once_each_with_its_own_look(window):
    """The case that asked for this: a binding site in red sticks while the
    gate stays gold spheres."""
    window.selected_residues = [2483]
    window.selection_label = "gate"
    window.selection_panel.keep_current()
    window.selected_residues = [1974, 1977]
    window.selection_label = "binding site"
    window.selection_panel.keep_current()
    window.selection_panel.set_style_of("binding site", "sticks")
    window.selection_panel.set_colour_of("binding site", (0.9, 0.1, 0.1))

    groups = window.selection_groups.groups
    assert [g.name for g in groups] == ["gate", "binding site"]
    assert groups["gate"].style == "spheres"
    assert groups["gate"].colour == groups["gate"].DEFAULT_COLOUR
    assert groups["binding site"].style == "sticks"
    assert all(g.visible for g in groups)


def test_the_ghost_control_sets_the_rest_opacity(window):
    window.selection_panel.set_rest_opacity(25)
    assert window.selection_groups.rest_opacity == pytest.approx(0.25)


def test_the_panel_lists_the_groups_it_holds(window):
    window.selected_residues = [2483]
    window.selection_label = "gate"
    window.selection_panel.keep_current()
    rows = [window.selection_panel.table.item(r, 0).text()
            for r in range(window.selection_panel.table.rowCount())]
    assert "gate" in rows
