"""A loaded simulation moves the model, and a mismatched one moves nothing.

Driven in a real window, because the thing worth checking is that the frames
reach the drawn coordinates and that a refusal leaves the structure exactly as
it was — the failure mode of a player is a half-applied frame, which looks like
a simulation and is not one.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402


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
    win.resize(1100, 760)
    win.show()
    app.processEvents()
    try:
        ctx = moderngl.create_standalone_context(require=410)
    except Exception as exc:                           # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")
    scene = Scene(ctx, RenderSettings(samples=1))
    scene.resize(1100, 760)
    win.viewport.scene = scene
    win._on_scene_ready(scene)
    win.load_structure("8YEZ")
    app.processEvents()
    if win.structure is None or win.view is None:
        pytest.skip("no default structure could be loaded")
    yield win
    win.own_simulation.reset()
    app.processEvents()
    win.close()


@pytest.fixture
def frames(window, tmp_path):
    """Three frames: the entry, the entry pushed 2 A along x, and back."""
    base = np.array(window.view.structure.xyz, dtype=np.float32)
    pushed = base.copy()
    pushed[:, 0] += 2.0
    path = tmp_path / "frames.npy"
    np.save(path, np.stack([base, pushed, base]))
    return path


def test_loading_frames_moves_the_drawn_model(window, frames, app):
    start = np.array(window.view.structure.xyz, dtype=np.float32)
    assert window.own_simulation.load(frames)
    app.processEvents()

    window.own_simulation.show_frame(1)
    app.processEvents()
    moved = np.array(window.view.structure.xyz, dtype=np.float32)
    assert np.allclose(moved[:, 0] - start[:, 0], 2.0, atol=1e-3), (
        "frame 2 pushes every atom 2 A along x and the drawn model must follow")

    window.own_simulation.show_frame(0)
    app.processEvents()
    assert np.allclose(window.view.structure.xyz, start, atol=1e-3)
    window.own_simulation.reset()


def test_the_status_line_reports_drift_and_step(window, frames):
    window.own_simulation.load(frames)
    said = window.status_label.text()
    assert "3 frames" in said
    assert "centre moves" in said and "largest single-atom step" in said
    window.own_simulation.reset()


def test_stepping_wraps_and_the_clock_counts_frames(window, frames, app):
    window.own_simulation.load(frames)
    window.own_simulation.step(-1)
    assert window.own_simulation.index == 2
    window.own_simulation.step(1)
    assert window.own_simulation.index == 0
    clock = getattr(window.viewport.hud, "clock_text", "") or ""
    if clock:
        assert "frame 1 of 3" in clock
        assert "second" not in clock, (
            "the file carries no time step, so the clock must not imply one")
    window.own_simulation.reset()


def test_a_trajectory_of_other_atoms_is_refused_and_changes_nothing(
        window, tmp_path, app):
    before = np.array(window.view.structure.xyz, dtype=np.float32)
    path = tmp_path / "other.npy"
    np.save(path, np.zeros((4, 17, 3), dtype=np.float32))
    assert not window.own_simulation.load(path)
    app.processEvents()
    assert np.allclose(window.view.structure.xyz, before), (
        "a refused file must leave the model exactly as it was")
    assert "17 atoms" in window.status_label.text()
    assert window.own_simulation.trajectory is None


def test_resetting_puts_the_entry_back(window, frames, app):
    start = np.array(window.view.structure.xyz, dtype=np.float32)
    window.own_simulation.load(frames)
    window.own_simulation.show_frame(1)
    app.processEvents()
    window.own_simulation.reset()
    app.processEvents()
    assert np.allclose(window.view.structure.xyz, start, atol=1e-3)
    assert window.own_simulation.trajectory is None


def test_loading_a_structure_drops_the_simulation(window, frames, app):
    window.own_simulation.load(frames)
    assert window.own_simulation.trajectory is not None
    window.load_structure("7WLT")
    app.processEvents()
    assert window.own_simulation.trajectory is None, (
        "frames belong to the atoms they were loaded against")
    window.load_structure("8YEZ")
    app.processEvents()


def test_measuring_one_frame_matches_the_entrys_own_pore(window, frames):
    """The frame measurement goes through the same profiler as the entry.

    8YEZ's own bottleneck is 1.02 A; frame 1 of this trajectory is 8YEZ, so
    the two must agree to the search tolerance. A player that measured a
    differently oriented or differently scaled copy would not.
    """
    from piezo1.analysis.frame_measures import measure_frame

    window.own_simulation.load(frames)
    measure = measure_frame(window.structure,
                            window.own_simulation.trajectory.frame(0),
                            dome=False)
    assert not measure.refused, measure.refused
    assert measure.bottleneck_radius == pytest.approx(1.02, abs=0.05)
    window.own_simulation.reset()


def test_the_table_holds_a_row_for_every_frame_and_its_refusals(window,
                                                                frames):
    from piezo1.analysis.frame_measures import (MEASURE_FIELDS, FrameMeasure)

    window.own_simulation.load(frames)
    window.own_simulation.measures = [
        FrameMeasure(frame=0, label="1", bottleneck_radius=1.02,
                     bottleneck_z=-12.0),
        FrameMeasure(frame=1, label="2", refused="no three-fold axis"),
    ]
    rows = window.own_simulation.result_rows()
    assert len(rows) == 2
    assert set(rows[0]) == set(MEASURE_FIELDS)
    assert rows[1]["refused"] == "no three-fold axis"
    window.own_simulation.show_result()
    said = window.status_label.text()
    assert "simulation.frames" in said
    window.own_simulation.reset()
