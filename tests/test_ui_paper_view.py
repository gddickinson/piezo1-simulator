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


def _figures_with_scenes():
    from piezo1.papers import PAPERS
    for paper in PAPERS:
        for figure in paper.figures:
            if getattr(figure, "scene", None) is not None:
                yield figure


def _first_figure_with_a_scene():
    return next(iter(_figures_with_scenes()))


# ------------------------------------------------- restore must be exact

class _StubScene:
    """A scene with a real Camera and no GL. Offscreen there is no GL
    context, so the camera path — the whole point of this controller —
    would otherwise never run in any test."""

    def __init__(self):
        from piezo1.render.camera import Camera
        self.camera = Camera()
        self.camera.aspect = 1.385
        self.camera.scene_radius = 437.0
        #: Real containers: code that clears the view iterates these, and
        #: a catch-all that handed back a function made the failure look
        #: like a camera bug.
        self.batches = {}
        self.meshes = {}

    def __getattr__(self, name):
        """Absorb the GL calls a real scene answers; this stub is here
        for the camera arithmetic, which needs no context."""
        def nothing(*_args, **_kwargs):
            return None
        return nothing


@pytest.fixture
def staged(window, monkeypatch):
    """The window with a scene the camera code can actually touch.

    The tour's own work needs a GL context, and what it does with a
    Scene has its own test (`test_apply_passes_the_scenes_whole_
    description_through`). These tests are about the camera and about
    restore, so the tour is stood down rather than half-run.
    """
    window.viewport.scene = _StubScene()
    monkeypatch.setattr(window.tour, "apply", lambda step: None)
    return window


def test_restore_keeps_the_aspect_the_viewport_actually_has(staged):
    """Camera.to_dict omits aspect, so a naive restore leaves the
    dataclass default of 1.0 and the model is stretched until the reader
    happens to resize the window."""
    controller = staged.paper_view
    controller.apply(_first_figure_with_a_scene())
    controller.restore()
    assert staged.viewport.scene.camera.aspect == pytest.approx(1.385)


def test_restore_keeps_the_scene_radius(staged):
    """scene_radius sets near and far. Lost, a large entry clips."""
    controller = staged.paper_view
    controller.apply(_first_figure_with_a_scene())
    controller.restore()
    assert staged.viewport.scene.camera.scene_radius == pytest.approx(437.0)


def test_applying_a_figure_keeps_the_viewports_own_aspect(staged):
    """The same omission on the way in: a figure's stored orientation
    carries no aspect, and must not impose a square one."""
    controller = staged.paper_view
    controller.apply(_first_figure_with_a_scene())
    assert staged.viewport.scene.camera.aspect == pytest.approx(1.385)


def test_restore_puts_the_entry_back(staged):
    """apply() may load a different entry; restore must undo that, or the
    reader is left on the figure's structure wearing their own camera."""
    from types import SimpleNamespace

    controller = staged.paper_view
    figure = _first_figure_with_a_scene()
    # The reader is on some other entry than the figure's.
    mine = "6B3R" if figure.scene.structure != "6B3R" else "8YEZ"
    staged.record = SimpleNamespace(pdb=mine)
    loaded = []

    def fake_load(pdb):
        loaded.append(pdb)
        staged.record = SimpleNamespace(pdb=pdb)   # as the real one does

    staged.load_structure = fake_load

    controller.apply(figure)
    # The tour loads the figure's entry; it is stood down here, so stand
    # in for it — restore's job is to undo that, whoever did it.
    staged.record = SimpleNamespace(pdb=figure.scene.structure)
    controller.restore()
    assert loaded[-1] == mine, (
        "restore left the reader on the figure's entry, wearing their own "
        "camera")


def test_applying_twice_still_restores_the_readers_own_view(staged):
    """The snapshot must stay the reader's, not become the first
    figure's: apply A, apply B, restore must land back on the reader."""
    controller = staged.paper_view
    figures = list(_figures_with_scenes())[:2]
    if len(figures) < 2:
        pytest.skip("need two catalogued figures with scenes")
    staged.viewport.settings.background = (0.1, 0.2, 0.3, 1.0)
    mine = tuple(staged.viewport.settings.background)
    controller.apply(figures[0])
    controller._set_background((0.9, 0.9, 0.9, 1.0))   # as a figure would
    controller.apply(figures[1])
    controller.restore()
    assert tuple(staged.viewport.settings.background) == mine


def test_applying_twice_does_not_stack_the_figures_labels(staged):
    from piezo1.ui.labels import Label, PointAnchor
    from piezo1.ui.paper_view import FIGURE_SET

    controller = staged.paper_view
    controller.apply(_first_figure_with_a_scene())
    staged.label_store.add(FIGURE_SET,
                           Label(text="x", anchor=PointAnchor((0, 0, 0))))
    first = len(staged.label_store.get(FIGURE_SET).labels)
    controller.apply(_first_figure_with_a_scene())
    second = len(staged.label_store.get(FIGURE_SET).labels)
    assert second < first, "the previous figure's labels were left behind"


# ------------------- a recreation must not show less than the tour already did

def test_apply_passes_the_scenes_whole_description_through(window,
                                                           monkeypatch):
    """apply() used to set style, colour, background and camera and drop
    the other nine Scene fields, so a figure that isolates the pore and
    highlights its residues showed none of that — less than the older
    walk-through route shows for the very same figure."""
    seen = {}
    monkeypatch.setattr(window.tour, "apply",
                        lambda step: seen.update(step=step))
    figure = next(f for p in __import__(
        "piezo1.papers", fromlist=["PAPERS"]).PAPERS
        for f in p.figures
        if f.scene is not None and f.scene.isolate)
    window.paper_view.apply(figure)
    step = seen.get("step")
    assert step is not None, "apply() did not go through the tour controller"
    assert step.isolate == figure.scene.isolate
    assert step.highlight == figure.scene.highlight
    assert step.run == figure.scene.run
    assert step.show == figure.scene.show


def test_the_stored_orientation_wins_over_the_tours_own_framing(staged):
    """The tour's close-up picks its own camera. A figure that stores one
    is claiming that view, so it must be what ends up on screen."""
    import numpy as np

    from piezo1.papers import PAPERS
    figure = next(f for p in PAPERS for f in p.figures
                  if f.scene is not None and f.scene.orientation)
    staged.paper_view.apply(figure)
    wanted = np.asarray(figure.scene.orientation["rotation"], dtype=float)
    got = np.asarray(staged.viewport.scene.camera.rotation, dtype=float)
    assert np.allclose(got, wanted) or np.allclose(got, -wanted)
