"""The colour key must not sit on top of the scale bar.

Both are drawn in the bottom-left corner of the viewport, so the key has to
be lifted clear of whatever the HUD reserves down there.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PyQt6")


@pytest.fixture
def viewport(qtbot):
    from PyQt6.QtWidgets import QWidget
    w = QWidget()
    w.resize(900, 700)
    qtbot.addWidget(w)
    return w


def _key(viewport, qtbot):
    from piezo1.render.representations import ColorBy
    from piezo1.ui.view_key_overlay import ViewKeyOverlay

    class _View:
        color_by = ColorBy.SECONDARY
        name = "6B3R"

    overlay = ViewKeyOverlay(viewport)
    qtbot.addWidget(overlay)
    overlay.show_mode(ColorBy.SECONDARY, _View(), None)
    return overlay


def test_the_key_clears_the_band_the_scale_bar_draws_in(viewport, qtbot):
    from piezo1.ui.hud import HudOverlay

    overlay = _key(viewport, qtbot)
    reserved = HudOverlay.bottom_left_reserved()
    bottom_gap = viewport.height() - (overlay.y() + overlay.height())
    assert bottom_gap >= reserved, (
        f"the key's bottom edge leaves {bottom_gap} px, but the scale bar "
        f"needs {reserved} px")


def test_the_key_still_sits_at_the_left_edge(viewport, qtbot):
    overlay = _key(viewport, qtbot)
    assert 0 < overlay.x() < 40


def test_a_short_viewport_does_not_push_the_key_off_the_top(viewport, qtbot):
    viewport.resize(900, 180)
    overlay = _key(viewport, qtbot)
    assert overlay.y() >= 0


def test_the_rail_shows_the_ampersand_in_tags_and_ligands(qtbot):
    """Qt reads a single & in a button's text as a mnemonic marker and
    swallows it, so the rail drew "Tags  ligands". The label has to carry
    a doubled && for one ampersand to reach the screen."""
    from piezo1.ui.feature_map import GROUPS
    from piezo1.ui.task_rail import TaskRail

    rail = TaskRail(None)
    qtbot.addWidget(rail)
    group = next(g for g in GROUPS if "&" in g)
    action = rail.action_for(group)
    assert action.text() == group.replace("&", "&&"), (
        f"the rail would draw {action.text()!r} without its ampersand")


def test_the_dock_title_shows_the_ampersand_too(qtbot):
    """A QDockWidget title treats & the same way the rail's buttons do."""
    from piezo1.ui.feature_map import GROUPS
    from piezo1.ui.task_panels import dock_title

    group = next(g for g in GROUPS if "&" in g)
    assert dock_title(group) == group.replace("&", "&&")
    plain = next(g for g in GROUPS if "&" not in g)
    assert dock_title(plain) == plain
