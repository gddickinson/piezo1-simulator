"""A close-up should say where it is, not only what it shows.

`isolate` hides everything outside the site's radius, so a reader looking
at three side chains cannot tell whether they sit at the pore or out on a
blade. Ghosting the rest keeps the whole protein on screen at low opacity
and answers that.
"""

from __future__ import annotations

import pytest


def test_a_step_can_ask_for_the_rest_to_be_ghosted():
    from piezo1.tour import TourStep

    step = TourStep(key="k", title="t", body="b", ghost_rest=0.25)
    assert step.ghost_rest == 0.25


def test_ghosting_is_off_unless_a_step_asks():
    from piezo1.tour import TourStep

    assert TourStep(key="k", title="t", body="b").ghost_rest == 0.0


def test_the_site_close_ups_ghost_the_rest_by_default():
    """The tutorial George was reading is the one that needed this."""
    from piezo1.tutorials_sites import SITES

    steps = [s for s in SITES if s.isolate]
    assert steps, "no isolated close-up steps to check"
    bare = [s.key for s in steps if not s.ghost_rest]
    assert not bare, f"close-ups with nothing around them: {bare}"
    assert {s.ghost_rest for s in steps} == {0.25}


def test_the_default_is_a_quarter():
    from piezo1.tour import DEFAULT_GHOST_REST

    assert DEFAULT_GHOST_REST == 0.25


# ------------------------------------------------------- what reaches the screen

import pytest  # noqa: E402

pytest.importorskip("PyQt6")


@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    yield win
    win.close()


def test_a_ghosted_close_up_leaves_the_whole_model_drawn(window):
    """The complaint: an isolated close-up hides the protein, so the
    reader cannot place the site. Ghosted, every residue stays visible."""
    from piezo1.tour import TourStep

    step = TourStep(key="k", title="t", body="b", isolate=12.0,
                    ghost_rest=0.25)
    window.selected_residues = [2447, 2450, 2454]
    window.tour._isolate(step)

    assert window.view is None or window.view.visible_residues is None, (
        "a ghosted close-up must not hide the rest of the model")


def test_a_ghosted_close_up_dims_the_rest_to_the_steps_opacity(window):
    from piezo1.tour import TourStep

    step = TourStep(key="k", title="t", body="b", isolate=12.0,
                    ghost_rest=0.25)
    window.selected_residues = [2447]
    window.tour._isolate(step)
    assert window.selection_groups.rest_opacity == 0.25


def test_leaving_a_ghosted_step_puts_the_protein_back(window):
    from piezo1.tour import TourStep

    step = TourStep(key="k", title="t", body="b", isolate=12.0,
                    ghost_rest=0.25)
    window.selected_residues = [2447]
    window.tour._isolate(step)
    window.tour._isolate(TourStep(key="n", title="t", body="b"))
    assert window.selection_groups.rest_opacity == 1.0, (
        "the next step inherited the ghosting")


def test_the_reader_can_turn_ghosting_on_for_any_close_up(window):
    """George asked for display options, not only a per-step default, so
    the control is on the panel and overrides the step."""
    panel = window.tour_panel
    assert hasattr(panel, "ghost_check"), "no ghosting control on the panel"
    assert "ghost" in panel.ghost_check.text().lower()


def test_the_panel_control_ghosts_the_current_close_up(window):
    from piezo1.tour import TourStep

    panel = window.tour_panel
    step = TourStep(key="k", title="t", body="b", isolate=12.0)
    window.selected_residues = [2447]

    panel.ghost_check.setChecked(True)
    window.tour._isolate(step)
    assert window.selection_groups.rest_opacity == 0.25, (
        "a step without ghost_rest should still ghost when the reader asks")


def test_unticking_it_overrides_a_step_that_asks_for_ghosting(window):
    from piezo1.tour import TourStep

    panel = window.tour_panel
    step = TourStep(key="k", title="t", body="b", isolate=12.0,
                    ghost_rest=0.25)
    window.selected_residues = [2447]

    panel.ghost_check.setChecked(False)
    window.tour._isolate(step)
    assert window.selection_groups.rest_opacity == 1.0


def test_toggling_the_box_redraws_the_step_that_is_actually_up(window):
    """reapply_close_up has to read the step the controller really holds;
    reading a name it does not have would silently do nothing."""
    from piezo1.tour import TourStep

    step = TourStep(key="k", title="t", body="b", isolate=12.0)
    window.selected_residues = [2447]
    window.tour.step = step
    window.tour_panel.ghost_check.setChecked(False)
    assert window.selection_groups.rest_opacity == 1.0

    window.tour_panel.ghost_check.setChecked(True)
    assert window.selection_groups.rest_opacity == 0.25, (
        "toggling the box did not redraw the current close-up")


def test_a_ghosted_close_up_is_framed_wider_than_a_bare_one():
    """A 2.4x margin on three side chains fills the screen with them, so
    the ghosted protein behind is only its nearest neighbours. Seeing
    where the site sits needs the camera further back."""
    from piezo1.ui.tour_controller import CLOSE_UP_MARGIN, GHOSTED_MARGIN

    assert GHOSTED_MARGIN > CLOSE_UP_MARGIN


def test_the_ghosted_context_is_drawn_as_a_ribbon_not_a_thicket(window):
    """A close-up step asks for sticks so the side chains show. Ghosting
    the whole protein as sticks is a grey thicket that hides the shape;
    the site is painted as its own solid batch anyway, so the context
    reads far better as a cartoon."""
    from piezo1.tour import TourStep

    step = TourStep(key="k", title="t", body="b", structure="8YEZ",
                    style="sticks", isolate=12.0, ghost_rest=0.25)
    window.tour_panel.ghost_check.setChecked(True)
    assert window.tour.context_style(step) == "cartoon"


def test_without_ghosting_the_step_keeps_the_style_it_asked_for(window):
    from piezo1.tour import TourStep

    step = TourStep(key="k", title="t", body="b", structure="8YEZ",
                    style="sticks", isolate=12.0, ghost_rest=0.25)
    window.tour_panel.ghost_check.setChecked(False)
    assert window.tour.context_style(step) == "sticks"


def test_a_step_that_is_not_a_close_up_keeps_its_style(window):
    from piezo1.tour import TourStep

    step = TourStep(key="k", title="t", body="b", style="spheres")
    window.tour_panel.ghost_check.setChecked(True)
    assert window.tour.context_style(step) == "spheres"


def test_the_style_that_reaches_the_view_is_the_context_style(window):
    """context_style is only worth anything if _dress uses it: the step
    is applied in two places and missing one leaves sticks on screen."""
    from piezo1.tour import TourStep

    step = TourStep(key="k", title="t", body="b", structure="8YEZ",
                    style="sticks", color_by="element", isolate=12.0,
                    ghost_rest=0.25)
    window.tour_panel.ghost_check.setChecked(True)
    window.tour.run_step(step)
    if window.view is not None:
        assert window.view.style.value == "cartoon", (
            f"the view is {window.view.style.value}, not the ribbon the "
            f"ghosted context needs")
