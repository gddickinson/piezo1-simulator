"""Removing what was drawn on the structure, and seeing that it is there.

The reader could not take the ion animation off. Pressing its button again
would have, but a pressed button looked like the others; the candidate-site
cavity had no off switch; and a refused animation left its sentence up.
"""

from __future__ import annotations

import pytest

from test_ui_load_hygiene import (  # noqa: F401 - fixtures
    CONDUCTING,
    OTHER,
    app,
    window,
)

from piezo1.ui.clear_drawn import clear_drawn, drawn_now  # noqa: E402

REMOVE = "Remove everything drawn"
TOGGLES = ("Ion flux animation", "Dome surface", "Micelle density (modelled)",
           "Planar membrane (one protomer)")


def _batches(win) -> set:
    return set(win.viewport.scene.batches)


def settle(win, seconds: float = 60.0) -> None:
    """Wait for a drawing that is being measured in the background."""
    import time

    from PyQt6.QtWidgets import QApplication
    end = time.time() + seconds
    while win._runner().busy and time.time() < end:
        QApplication.processEvents()
        time.sleep(0.01)
    assert not win._runner().busy


def _structure_panel(win):
    from piezo1.ui.panels.groups import GroupPanel
    return next(p for p in win.findChildren(GroupPanel)
                if p.launcher(REMOVE) is not None)


@pytest.fixture
def clean(window):  # noqa: F811
    window.load_structure(CONDUCTING)
    yield window
    clear_drawn(window)


def test_the_button_removes_every_drawing_and_lifts_every_toggle(clean, app):  # noqa: F811
    before = _batches(clean)
    for label in TOGGLES:
        clean.actions_by_label[label].setChecked(True)
    settle(clean)
    clean.ion_flux._step(0.5)
    assert len(_batches(clean) - before) >= len(TOGGLES)

    _structure_panel(clean).launcher(REMOVE).click()
    assert _batches(clean) == before
    assert drawn_now(clean) == []
    assert not clean.ion_flux._running
    assert "removed" in clean.status_label.text()


def test_a_drawing_whose_toggle_was_never_ticked_goes_too(clean):
    before = _batches(clean)
    clean.dome_surface.show(True)
    clean.drug_sites._names.append("drug_site:1")
    clean.viewport.scene.spheres("drug_site:1")
    assert _batches(clean) != before
    clear_drawn(clean)
    assert _batches(clean) == before


def test_the_colouring_goes_back_to_the_chosen_scheme(clean):
    clean.actions_by_label["Colour by electrostatics"].setChecked(True)
    assert clean.electrostatics.visible
    clear_drawn(clean)
    assert not clean.electrostatics.visible
    assert clean.view.color_by == clean._current_color()


def test_a_drawing_removed_before_it_is_ready_stays_off(clean):
    label = "Micelle density (modelled)"
    clean.actions_by_label[label].setChecked(True)
    clean.actions_by_label[label].setChecked(False)
    settle(clean)
    assert "micelle_envelope" not in clean.viewport.scene.batches


def test_with_nothing_drawn_it_says_so(clean):
    clear_drawn(clean)
    assert clean.status_label.text() == "nothing was drawn on the structure"


def test_loading_a_structure_lifts_the_toggles_it_cleared(clean):
    clean.actions_by_label["Dome surface"].setChecked(True)
    clean.load_structure(OTHER)
    assert not clean.actions_by_label["Dome surface"].isChecked()


def test_a_refused_ion_animation_leaves_no_text_over_the_model(clean):
    clean.load_structure(OTHER)                  # closed: no ions are drawn
    clean.actions_by_label["Ion flux animation"].setChecked(True)
    settle(clean)                                # measured in the background
    assert not clean.actions_by_label["Ion flux animation"].isChecked()
    assert "no ions are drawn" in clean.status_label.text()
    hud = clean.viewport.hud
    assert not hud.readouts.get("ion_flux")
    assert not hud.clock_text


def test_a_toggle_that_is_on_looks_different_from_one_that_is_off(clean, app):  # noqa: F811
    from piezo1.ui.theme import apply_dark_theme

    apply_dark_theme(app)
    button = _structure_panel(clean).control_for("Dome surface")
    off = button.grab().toImage()
    clean.actions_by_label["Dome surface"].setChecked(True)
    on = button.grab().toImage()
    corner = (on.width() // 10, on.height() // 2)
    assert on.pixelColor(*corner) != off.pixelColor(*corner)
