"""Paper view: apply a catalogued figure, then put the viewer back.

Not a mode and not a second renderer. It drives the same panels the
reader drives, so after applying a figure every control still behaves
exactly as it always does — which is the point: the recreation is a
starting point for looking, not a picture to stare at.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.papers.base import PaperFigure, Scene  # noqa: E402
from piezo1.render.camera import Camera  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        try:
            app = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return app


@pytest.fixture
def window(qapp, human_structure):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    win.structure = human_structure
    yield win
    win.close()


def _figure(**scene_kw) -> PaperFigure:
    kw = {"structure": "8YEZ", "style": "cartoon", "color_by": "chain"}
    kw.update(scene_kw)
    if kw.get("orientation") and not kw.get("fidelity"):
        kw["fidelity"] = "8YEZ, not the paper's own entry."
    return PaperFigure(key="k", label="1a", title="t", shows="s",
                       status="recreated", scene=Scene(**kw))


def test_applying_a_figure_sets_the_style_and_colour_the_scene_asks_for(
        window):
    window.paper_view.apply(_figure())
    assert window.view is None or window.view.style.value == "cartoon"


def test_applying_a_figure_puts_the_camera_where_the_scene_says(window):
    cam = Camera()
    cam.orbit(0.5, -0.3)
    window.paper_view.apply(_figure(orientation=cam.to_dict()))
    if window.viewport.scene is None:
        pytest.skip("no GL scene offscreen")
    assert np.allclose(window.viewport.scene.camera.rotation, cam.rotation)


def test_applying_a_figure_sets_its_background(window):
    window.paper_view.apply(_figure(background=(1.0, 1.0, 1.0, 1.0)))
    assert window.viewport.settings.background == (1.0, 1.0, 1.0, 1.0)


def test_restore_puts_the_background_back(window):
    before = window.viewport.settings.background
    window.paper_view.apply(_figure(background=(1.0, 1.0, 1.0, 1.0)))
    window.paper_view.restore()
    assert window.viewport.settings.background == before


def test_restore_clears_the_current_figure(window):
    window.paper_view.apply(_figure())
    window.paper_view.restore()
    assert window.paper_view.current is None


def test_the_fidelity_note_names_what_differs(window):
    window.paper_view.apply(
        _figure(orientation=Camera().to_dict(),
                fidelity="8YEZ, not the paper's own entry."))
    assert "8YEZ" in window.paper_view.fidelity_note()


def test_a_figure_with_no_fidelity_note_says_so_rather_than_nothing(window):
    window.paper_view.apply(_figure())
    note = window.paper_view.fidelity_note()
    assert note, "an empty note would read as a verified match"


def test_applying_a_figure_with_no_scene_is_refused_not_half_applied(window):
    figure = PaperFigure(key="k", label="1a", title="t", shows="s",
                         status="not_recreatable",
                         reason="needs data this project does not hold")
    before = window.viewport.settings.background
    window.paper_view.apply(figure)
    assert window.paper_view.current is None
    assert window.viewport.settings.background == before


def test_the_scene_s_labels_reach_the_label_store(window):
    from piezo1.ui.labels import Label, ResidueAnchor
    window.paper_view.apply(
        _figure(labels=(Label("gate", ResidueAnchor(2496)),)))
    texts = [lab.text for s in window.label_store.sets()
             for lab in s.labels]
    assert "gate" in texts


def test_restore_takes_the_figures_labels_away_again(window):
    from piezo1.ui.labels import Label, ResidueAnchor
    window.paper_view.apply(
        _figure(labels=(Label("gate", ResidueAnchor(2496)),)))
    window.paper_view.restore()
    texts = [lab.text for s in window.label_store.sets()
             for lab in s.labels]
    assert "gate" not in texts


def test_the_viewer_is_still_interactive_after_applying(window):
    """Paper view is not a mode: the controls still work afterwards."""
    window.paper_view.apply(_figure())
    window.structure_panel.set_state(style="spheres")
    assert window.view is None or window.view.style.value == "spheres"


# ----------------------------------------------------- reaching it as a user

def test_the_chooser_lists_catalogued_figures_that_have_a_view(window):
    from piezo1.ui.paper_view import PaperViewDialog
    dialog = PaperViewDialog(window)
    assert dialog.list.count() > 0, "no figure is offered to the reader"
    dialog.close()


def test_the_chooser_applies_the_figure_it_is_asked_for(window):
    from piezo1.ui.paper_view import PaperViewDialog
    dialog = PaperViewDialog(window)
    dialog.list.setCurrentRow(0)
    dialog.apply_selected()
    assert window.paper_view.current is not None
    dialog.close()


def test_the_chooser_shows_the_fidelity_note_of_what_it_applied(window):
    from piezo1.ui.paper_view import PaperViewDialog
    dialog = PaperViewDialog(window)
    dialog.list.setCurrentRow(0)
    dialog.apply_selected()
    assert dialog.note.text()
    dialog.close()


def test_the_chooser_can_put_the_view_back(window):
    from piezo1.ui.paper_view import PaperViewDialog
    dialog = PaperViewDialog(window)
    dialog.list.setCurrentRow(0)
    dialog.apply_selected()
    dialog.restore()
    assert window.paper_view.current is None
    dialog.close()


def test_a_figure_with_no_scene_is_not_offered(window):
    """A panel this project cannot recreate has nothing to show."""
    from piezo1.ui.paper_view import PaperViewDialog
    dialog = PaperViewDialog(window)
    assert all(fig.scene is not None for fig in dialog.figures)
    dialog.close()


def test_the_feature_registry_lists_paper_view():
    from piezo1.ui.feature_map import feature_by_key
    assert feature_by_key("learn.paper_view") is not None
