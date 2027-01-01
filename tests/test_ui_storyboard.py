"""**The storyboard driven on the real window, and the movie it really writes.**

The movie assertions are made on the **file**, not on the call: the failure
this guards is a renderer that captures frames from a scene nothing was drawn
into, which returns the right number of images and writes a valid GIF of an
empty background. So the written file is reopened, its frame count checked
against the plan the panel promised, and one interpolated frame compared with
one held frame to confirm the
``INTERPOLATED CAMERA MOVE`` band really reached the pixels.

The views come from ``SessionController._capture`` through the panel's own
button, so what is saved here is the same state a saved session holds.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")
pytest.importorskip("PIL")

from PyQt6.QtWidgets import QApplication                     # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR      # noqa: E402
from piezo1.render.storyboard_movie import frame_plan        # noqa: E402

REFERENCE = "7WLT"
OTHER = "8YEZ"

# Interface geometry: a short movie so the suite stays quick. The frame counts
# under test are whatever the storyboard says, not these values.
HOLD = 2
MOVE = 3
SIZE = (240, 180)


def _collapsed(plan: list) -> list:
    """The plan as a GIF stores it: a run of identical held frames once.

    Only consecutive held frames of one view are identical — a moving frame
    carries a different camera and the interpolation band, and a title card is
    its own image.
    """
    kept: list = []
    for frame in plan:
        previous = kept[-1] if kept else None
        if (previous is not None and frame.held and previous.held
                and previous.view == frame.view):
            continue
        kept.append(frame)
    return kept


def _distinct(plan: list) -> int:
    return len(_collapsed(plan))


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
    for pdb in (REFERENCE, OTHER):
        if not (STRUCTURE_DIR / f"{pdb}.cif").exists():
            pytest.skip(f"{pdb} not downloaded; run python -m piezo1.io.fetch")
    from piezo1.render.scene import Scene
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.resize(1000, 700)
    win.show()
    app.processEvents()
    try:
        ctx = moderngl.create_standalone_context(require=410)
    except Exception as exc:                           # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")
    scene = Scene(ctx, RenderSettings(samples=1))
    scene.resize(1000, 700)
    win.viewport.scene = scene
    win._on_scene_ready(scene)
    app.processEvents()
    if win.structure is None:
        pytest.skip("no default structure could be loaded")
    win.load_structure(REFERENCE)
    app.processEvents()
    yield win
    for controller in ("analysis", "physics", "overlay", "side_by_side"):
        cleanup = getattr(getattr(win, controller, None), "cleanup", None)
        if cleanup is not None:
            cleanup()
    app.processEvents()
    win.close()


@pytest.fixture
def board(window, app):
    """Three saved views: two of one entry, one of another."""
    controller = window.storyboard
    controller.board.views.clear()
    panel = window.storyboard_panel

    panel.set_caption("the closed dome, from the side")
    panel.add_button.click()
    window.viewport.scene.camera.distance = 220.0
    panel.set_caption("closer on the pore")
    panel.add_button.click()
    window.load_structure(OTHER)
    app.processEvents()
    panel.set_caption("a human entry for comparison")
    panel.title_card_check.setChecked(True)
    panel.add_button.click()
    panel.title_card_check.setChecked(False)

    for view in controller.board.views:
        view.hold_frames = HOLD
        view.move_frames = MOVE
    controller._refresh(0)
    yield controller
    window.load_structure(REFERENCE)
    app.processEvents()


# ------------------------------------------------------- saving the views

def test_a_saved_view_carries_the_caption_and_the_state_on_screen(board, window):
    views = board.board.views
    assert len(views) == 3
    assert views[0].caption == "the closed dome, from the side"
    assert views[0].session.structure == REFERENCE
    assert views[2].session.structure == OTHER
    assert views[2].title_card is True
    assert views[1].session.camera_distance == pytest.approx(220.0)


def test_the_panel_lists_every_view_and_marks_cuts_against_moves(board, window):
    listed = window.storyboard_panel.list
    assert listed.count() == 3
    assert "[cut]" in listed.item(0).text()
    assert "[move]" in listed.item(1).text(), (
        "two views of one entry are joined by an interpolated camera move")
    assert "[cut]" in listed.item(2).text(), (
        "a change of structure must be a cut, never a move")
    assert "3 views" in window.storyboard_panel.summary.text()


def test_reordering_changes_the_order_and_the_panel_agrees(board, window):
    window.storyboard_panel.list.setCurrentRow(2)
    window.storyboard_panel.up_button.click()
    assert [v.caption[:6] for v in board.board.views] == [
        "the cl", "a huma", "closer"]
    assert "a human entry" in window.storyboard_panel.list.item(1).text()
    # Moving a view between two entries turns what was a move into two cuts.
    assert "[cut]" in window.storyboard_panel.list.item(1).text()


def test_removing_a_view_drops_it_and_leaves_the_rest(board, window):
    window.storyboard_panel.list.setCurrentRow(1)
    window.storyboard_panel.remove_button.click()
    assert len(board.board.views) == 2
    assert window.storyboard_panel.list.count() == 2


def test_going_to_a_view_puts_the_window_back_into_it(board, window, app):
    window.storyboard_panel.list.setCurrentRow(2)
    window.storyboard_panel.restore_button.click()
    app.processEvents()
    assert window.record is not None and window.record.pdb == OTHER
    assert window.storyboard_panel.caption() == "a human entry for comparison"


# ------------------------------------------------------------- the movie

def test_the_movie_is_written_with_the_frames_the_panel_promised(
        board, window, tmp_path):
    from PIL import Image

    plan = frame_plan(board.board)
    promised = board.board.n_frames()
    assert promised == len(plan)

    path = board.render_movie(tmp_path / "story.gif", size=SIZE, fps=10)
    assert path.exists(), "no file was written"
    assert path.stat().st_size > 0
    with Image.open(path) as movie:
        assert movie.size == SIZE
        stored, duration = [], 0
        for index in range(movie.n_frames):
            movie.seek(index)
            stored.append(np.asarray(movie.convert("RGB"), dtype=float))
            duration += int(movie.info.get("duration", 0))

    # Every promised frame is in the file. GIF stores a run of identical
    # frames once and lengthens that frame's duration instead, so a held view
    # is one stored frame carrying the whole dwell — which is why the check is
    # on the total running time, at 10 fps, and on the count *after* those runs
    # collapse.
    assert duration == promised * 100, (
        f"the panel promised {promised} frames at 10 fps, which is "
        f"{promised * 100} ms, and the file runs for {duration} ms")
    assert len(stored) == _distinct(plan), (
        f"{len(stored)} stored frames against {_distinct(plan)} distinct "
        f"frames in the plan")

    # Something was drawn: a movie of an empty background is the failure a
    # frame count alone would pass.
    assert max(f.std() for f in stored) > 5.0, (
        "every frame is flat; nothing was drawn into the scene")

    moving = [i for i, f in enumerate(_collapsed(plan)) if f.interpolated]
    held = [i for i, f in enumerate(_collapsed(plan)) if f.held]
    assert moving and held, "this storyboard has no move to check"
    band_moving = stored[moving[0]][-24:, :, :].mean(axis=(0, 1))
    band_held = stored[held[0]][-24:, :, :].mean(axis=(0, 1))
    assert band_moving[0] > band_held[0] + 5.0, (
        "the interpolated frame's warning band did not reach the written "
        f"file: bottom band is {band_moving} against {band_held}")


def test_the_window_can_still_draw_after_an_export(board, window, tmp_path):
    """The export's own context must not be left current.

    The Animator makes its own context current and leaves none current when it
    is released, so the next buffer the viewport uploads fails with "cannot
    create buffer" — the window goes blank the first time anything is redrawn
    after a movie is written, which looks like an unrelated crash.
    """
    board.render_movie(tmp_path / "again.gif", size=SIZE, fps=10)
    window.view.rebuild()                    # would raise before the restore
    assert window.viewport.scene.batches


def test_an_empty_storyboard_writes_nothing_and_says_so(window):
    window.storyboard.board.views.clear()
    window.storyboard.export_movie()
    assert "nothing to export" in window.status_label.text()


# -------------------------------------------------------------- the file

def test_a_storyboard_written_from_the_window_reads_back(board, window, tmp_path):
    from piezo1.io.storyboard import load_storyboard, save_storyboard

    path = save_storyboard(board.board, tmp_path / "board.json")
    back = load_storyboard(path)
    assert [v.caption for v in back.views] == [v.caption
                                               for v in board.board.views]
    assert back.n_frames() == board.board.n_frames()


def test_a_storyboard_file_this_build_cannot_read_is_refused(window, tmp_path,
                                                             monkeypatch):
    import json

    from PyQt6.QtWidgets import QFileDialog, QMessageBox

    path = tmp_path / "future.json"
    path.write_text(json.dumps({"format_version": 99, "views": []}))
    before = list(window.storyboard.board.views)
    monkeypatch.setattr(QFileDialog, "getOpenFileName",
                        staticmethod(lambda *a, **k: (str(path), "")))
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda *a, **k: None))
    window.storyboard.load()
    assert "newer than this build" in window.status_label.text()
    assert window.storyboard.board.views == before, (
        "the refused file changed the storyboard anyway")
