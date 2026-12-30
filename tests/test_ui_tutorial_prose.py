"""The tutorial panel renders markers, and reports a pack's broken ones."""

from __future__ import annotations

import pytest

pytest.importorskip("PyQt6")


def test_the_panel_shows_the_control_name_not_the_brackets(qapp):
    from piezo1.tour import TourStep
    from piezo1.ui.tour_panel import TourPanel

    panel = TourPanel()
    step = TourStep(key="k", title="t", body="<p>Body</p>",
                    try_this="Open [[Annotate ▸ Sequences]] and look.")
    panel._step = step
    panel._render()
    shown = panel.try_this.text()
    assert "[[" not in shown
    assert "<b>Annotate ▸ Sequences</b>" in shown


def test_a_pack_marker_that_names_nothing_is_listed_as_a_problem(qapp):
    """Review Focus 2: the pack still loads; the panel says what is wrong."""
    from piezo1.tour import TourStep
    from piezo1.ui.tour_panel import TourPanel

    panel = TourPanel()
    step = TourStep(key="k", title="t", body="<p>[[Measure ▸ No such thing]]</p>")
    assert panel.marker_problems(step) == ("Measure ▸ No such thing",)


def test_no_tooltip_shows_a_user_the_raw_brackets(qapp):
    """A marker is for the test to resolve; the reader sees a control's name."""
    from piezo1.ui.main_window import MainWindow
    from piezo1.ui.menu_index import index_actions

    window = MainWindow()
    try:
        raw = []
        for label, action in index_actions(window).items():
            for text in (action.toolTip(), action.statusTip()):
                if "[[" in text:
                    raw.append(label)
        assert not raw, f"menu entries showing raw markers: {raw}"
    finally:
        window.close()


def test_a_status_message_renders_its_marker_as_plain_text(qapp):
    from piezo1.ui.main_window import MainWindow

    window = MainWindow()
    try:
        window._set_status("Pick a row in [[Tags & ligands ▸ Candidate drug sites]]")
        shown = window.status_label.text()
        assert "[[" not in shown
        assert "Candidate drug sites" in shown
    finally:
        window.close()
