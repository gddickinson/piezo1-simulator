"""**A chapter's question is marked against the running viewer, not a model of it.**

The marking logic is checked without a display in ``test_learn_the_viewer.py``.
What needs the real window is the other half, and it is the half that would
rot: that the state each question reads is the state the application actually
keeps. ``color_by`` has to be the renderer's colouring, ``n_labels`` the label
store's count, ``own_file`` the record's own flag — and a question reading an
attribute that has been renamed would pass every Qt-free test while telling
every reader they had failed.

So each chapter is driven here: the control is operated through the same
objects a user's press reaches, the question is marked, and the verdict has to
be the right one. The camera chapter is the sharpest of them, because "has it
moved" is meaningless without a baseline and the baseline is taken when the
step arrives.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402
from piezo1.tutorials import tutorial_by_key  # noqa: E402
from piezo1.ui.learn_state import read_state  # noqa: E402

STEPS = {step.key: step for step in tutorial_by_key("viewer").steps}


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
    if win.structure is None:
        pytest.skip("no default structure could be loaded")
    yield win
    for controller in ("analysis", "physics", "overlay"):
        cleanup = getattr(getattr(win, controller, None), "cleanup", None)
        if cleanup is not None:
            cleanup()
    app.processEvents()
    win.close()


@pytest.fixture
def check(window):
    """The question strip, on this window, with no step chosen."""
    strip = window.tour_panel.check
    assert strip.window is window, (
        "the question strip was never given the window, so every answer "
        "would be marked against nothing")
    yield strip
    strip.set_step(type("Step", (), {"check": None})())


def mark(strip, step, answer: str = "") -> tuple[bool, str]:
    strip.set_step(step)
    strip.answer.setText(answer)
    strip.mark()
    text = strip.verdict.text()
    return text.startswith("<b>✓"), text


# ------------------------------------------------------- the strip itself

def test_a_step_with_no_question_shows_no_strip(check, window):
    plain = tutorial_by_key("meet").steps[0]
    check.set_step(plain)
    assert check.isHidden(), "a step that asks nothing still showed a question"


def test_a_step_with_a_question_shows_it_and_clears_the_last_verdict(check):
    check.set_step(STEPS["colour"])
    assert "Check yourself" in check.question.text()
    assert STEPS["colour"].check.ask.split(",")[0] in check.question.text()
    check._say(True, "stale")
    check.set_step(STEPS["draw"])
    assert check.verdict.text() == "", "the last step's verdict was left up"


def test_the_answer_box_is_only_there_for_a_question_that_wants_a_number(check):
    check.set_step(STEPS["pore"])
    assert check.answer.isVisibleTo(check)
    check.set_step(STEPS["colour"])
    assert not check.answer.isVisibleTo(check)


def test_show_me_the_control_takes_the_reader_to_it(check, window):
    check.set_step(STEPS["measure"])
    check.reveal_control()
    assert window.rail.current() == "Measure"
    assert window.group_panels["Measure"].is_open("Distances and angles")


def test_no_chapter_is_already_answered_when_the_reader_arrives(window, app):
    """Arriving at a chapter must not mark you correct for arriving.

    Two ways to get this wrong were in the first build: the camera baseline
    was taken before the step reframed the model, so every reader was told
    they had turned it, and the selection chapter pre-selected the beam it
    then asked for. Both are caught by walking the tutorial as a reader
    does — row by row, through the controller — and marking each question
    before touching anything.
    """
    window._start_tour("viewer")
    app.processEvents()
    panel = window.tour_panel
    strip = panel.check
    already = []
    for row, step in enumerate(panel.tutorial.steps):
        panel.steps.setCurrentRow(row)
        app.processEvents()
        strip.answer.setText("")
        strip.mark()
        if strip.verdict.text().startswith("<b>✓"):
            already.append(f"{step.key}: {strip.verdict.text()[:90]}")
    assert not already, already


# --------------------------------------------------- each chapter, marked

def test_the_camera_chapter_knows_the_camera_moved_since_the_step_arrived(
        check, window, app):
    check.set_step(STEPS["turn"])
    ok, _ = mark(check, STEPS["turn"])
    assert not ok, "the camera had not moved and the check said it had"
    check.set_step(STEPS["turn"])            # baseline taken here
    window.viewport.scene.camera.distance *= 1.4
    check.mark()
    assert check.verdict.text().startswith("<b>✓"), check.verdict.text()


def test_the_selection_chapter_accepts_a_beam_residue_and_not_the_pore(
        check, window):
    window._highlight([2456], "test")
    ok, why = mark(check, STEPS["click"])
    assert not ok and "2456" in why
    window._highlight([1310], "test")
    ok, why = mark(check, STEPS["click"])
    assert ok, why
    window._highlight([], "")


def test_the_colour_chapter_reads_the_renderers_own_colouring(check, window,
                                                              app):
    window.structure_panel.set_state(color_by="domain")
    app.processEvents()
    assert not mark(check, STEPS["colour"])[0]
    window.structure_panel.set_state(color_by="chain")
    app.processEvents()
    assert read_state(window)["color_by"] == "chain"
    ok, why = mark(check, STEPS["colour"])
    assert ok, why


def test_the_measuring_chapter_counts_the_measurements_the_panel_holds(
        check, window):
    measurements = window.measure_panel.set
    measurements.clear()
    assert not mark(check, STEPS["measure"])[0]
    xyz = window.structure.xyz
    measurements.add_atom(0, xyz[0], "A")
    measurements.add_atom(1, xyz[1], "B")
    assert read_state(window)["n_measurements"] == 1
    ok, why = mark(check, STEPS["measure"])
    assert ok, why
    measurements.clear()


def test_the_pore_chapter_is_marked_against_the_profile_that_ran(check, window,
                                                                 app):
    """The number the reader types is compared with the one on screen.

    The profile is started the way the chapter starts it — by arriving at
    the step — so the number marked is the number the panel prints.
    """
    from conftest import wait_until

    window._start_tour("viewer")
    app.processEvents()
    panel = window.tour_panel
    panel.steps.setCurrentRow(
        [s.key for s in panel.tutorial.steps].index("pore"))
    wait_until(app, lambda: window.analysis.pore is not None,
               "the pore profile never arrived")
    measured = read_state(window)["pore_bottleneck"]
    assert measured is not None
    ok, why = mark(check, STEPS["pore"], f"{measured:.2f}")
    assert ok, why
    assert f"{measured:.2f}" in why
    wrong, why = mark(check, STEPS["pore"], f"{measured + 1.0:.2f}")
    assert not wrong and f"{measured:.2f}" in why


def test_the_comparison_chapter_reads_the_superposition_result(check, window):
    from piezo1.ui.overlay_controller import OverlayResult

    assert not mark(check, STEPS["compare"])[0]
    import numpy as np
    window.overlay.result = OverlayResult(
        structure=window.structure, rotation=np.eye(3),
        translation=np.zeros(3), centroid=np.zeros(3),
        rmsd=1.91, rmsd_by_label=1.91, n_common=905)
    try:
        ok, why = mark(check, STEPS["compare"])
        assert ok, why
    finally:
        window.overlay.result = None


def test_the_labelling_chapter_counts_the_labels_on_the_structure(check,
                                                                  window):
    from piezo1.ui.labels import Label, ResidueAnchor

    window.label_store.clear()
    assert not mark(check, STEPS["draw"])[0]
    window.label_store.add("test", Label(text="F2494",
                                         anchor=ResidueAnchor(2494)))
    assert read_state(window)["n_labels"] == 1
    ok, why = mark(check, STEPS["draw"])
    assert ok, why
    window.label_store.clear()


def test_the_figure_chapter_reads_the_rendering_preset(check, window, app):
    assert not mark(check, STEPS["figure"])[0]
    window._figure_mode(True)
    app.processEvents()
    try:
        assert read_state(window)["preset"] == "paper"
        ok, why = mark(check, STEPS["figure"])
        assert ok, why
    finally:
        window._figure_mode(False)
        app.processEvents()


def test_the_own_file_chapter_knows_a_file_from_a_catalogued_entry(check,
                                                                   window,
                                                                   app):
    from piezo1.core.structure import Structure

    started_on = window.record.pdb
    assert not mark(check, STEPS["own"])[0]
    try:
        window.show_opened_structure(
            Structure.from_file(STRUCTURE_DIR / "8YEZ.cif"), "human")
        app.processEvents()
        assert read_state(window)["own_file"] is True
        ok, why = mark(check, STEPS["own"])
        assert ok, why
    finally:
        window.load_structure(started_on)
        app.processEvents()


def test_the_last_chapter_is_marked_on_the_glossary_being_open(check, window):
    assert not mark(check, STEPS["rest"])[0]
    window._show_glossary()
    try:
        ok, why = mark(check, STEPS["rest"])
        assert ok, why
    finally:
        window._glossary_window.close()


def test_the_verdict_reaches_the_status_bar_as_well_as_the_panel(check,
                                                                 window):
    mark(check, STEPS["colour"])
    assert "check:" in window.status_label.text()
