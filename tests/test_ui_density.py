"""The density controller: what it draws, and what it refuses to draw."""

from __future__ import annotations

import numpy as np
import pytest

mrcfile = pytest.importorskip("mrcfile")

from piezo1.ui.density_controller import (  # noqa: E402
    MAX_SEGMENTS,
    NAME,
    DensityController,
)


class _Camera:
    pivot = np.zeros(3)


class _Scene:
    def __init__(self):
        self.camera = _Camera()
        self.removed = []
        self.uploads = {}

    def cylinders(self, name):
        scene = self

        class _Batch:
            def upload(self, starts, ends, radii, c0, c1):
                scene.uploads[name] = len(starts)
        return _Batch()

    def remove(self, name):
        self.removed.append(name)


class _Viewport:
    def __init__(self):
        self.scene = _Scene()

    def update(self):
        pass


class _Window:
    def __init__(self):
        self.viewport = _Viewport()
        self.structure = None
        self.selected_residues = []
        self.status = ""

    def _set_status(self, text):
        self.status = text


@pytest.fixture
def win():
    return _Window()


@pytest.fixture
def blob(tmp_path):
    n = 40
    g = np.indices((n, n, n)).astype(np.float32)
    c = np.array([20.0, 20.0, 20.0])[:, None, None, None]
    data = np.exp(-((g - c) ** 2).sum(0) / 20.0).astype(np.float32)
    path = tmp_path / "b.mrc"
    with mrcfile.new(str(path)) as f:
        f.set_data(data)
        f.voxel_size = 1.0
    return path


def test_without_a_map_it_says_so_and_draws_nothing(win):
    DensityController(win).show(True)
    assert "map" in win.status.lower()
    assert win.viewport.scene.uploads == {}


def test_a_file_that_is_not_a_map_is_reported_not_raised(win, tmp_path):
    bad = tmp_path / "notamap.mrc"
    bad.write_text("this is not a density map")
    ctl = DensityController(win)
    assert ctl.load(bad) is False
    assert ctl.map is None
    assert "could not read" in win.status


def test_loading_reports_the_maps_shape_and_sigma(win, blob):
    ctl = DensityController(win)
    assert ctl.load(blob) is True
    assert "40x40x40" in win.status
    assert "sigma" in win.status


def test_it_draws_wire_where_the_blob_is(win, blob):
    ctl = DensityController(win)
    ctl.load(blob)
    win.viewport.scene.camera.pivot = np.array([20.0, 20.0, 20.0])
    ctl.set_radius(10.0)
    ctl.show(True)
    assert ctl.visible
    assert win.viewport.scene.uploads.get(NAME, 0) > 0


def test_an_empty_box_draws_nothing_and_says_why(win, blob):
    ctl = DensityController(win)
    ctl.load(blob)
    win.viewport.scene.camera.pivot = np.array([2.0, 2.0, 2.0])
    ctl.set_radius(2.0)
    ctl.show(True)
    assert not ctl.visible
    assert "no density" in win.status


def test_too_high_a_contour_empties_the_view_rather_than_erroring(win, blob):
    ctl = DensityController(win)
    ctl.load(blob)
    win.viewport.scene.camera.pivot = np.array([20.0, 20.0, 20.0])
    ctl.set_radius(10.0)
    ctl.show(True)
    ctl.set_sigma(900.0)
    assert not ctl.visible
    assert "no density" in win.status


def test_turning_it_off_removes_the_batch(win, blob):
    ctl = DensityController(win)
    ctl.load(blob)
    win.viewport.scene.camera.pivot = np.array([20.0, 20.0, 20.0])
    ctl.set_radius(10.0)
    ctl.show(True)
    ctl.show(False)
    assert NAME in win.viewport.scene.removed
    assert not ctl.visible


def test_a_box_too_big_to_wire_is_refused_with_a_count(win, blob,
                                                       monkeypatch):
    """Fog is not a drawing. The reader is told the number and asked
    for a tighter box, not handed a silently truncated mesh."""
    monkeypatch.setattr("piezo1.ui.density_controller.MAX_SEGMENTS", 10)
    ctl = DensityController(win)
    ctl.load(blob)
    win.viewport.scene.camera.pivot = np.array([20.0, 20.0, 20.0])
    ctl.set_radius(15.0)
    ctl.show(True)
    assert not ctl.visible
    assert "too many to draw" in win.status


def test_the_selection_wins_over_the_view_centre(win, blob):
    """The reader asking about density has already pointed at something."""
    class _St:
        res_seq = np.array([10, 10, 99])
        xyz = np.array([[5.0, 5.0, 5.0], [7.0, 7.0, 7.0],
                        [90.0, 90.0, 90.0]])
    win.structure = _St()
    win.selected_residues = [10]
    ctl = DensityController(win)
    ctl.load(blob)
    assert np.allclose(ctl.centre(), [6.0, 6.0, 6.0])


def test_with_no_selection_it_centres_on_the_view(win, blob):
    win.viewport.scene.camera.pivot = np.array([3.0, 4.0, 5.0])
    ctl = DensityController(win)
    ctl.load(blob)
    assert np.allclose(ctl.centre(), [3.0, 4.0, 5.0])


# ---------------------------------------------- the two whole-map menu entries

class _Action:
    def __init__(self, checked=True):
        self.checked = checked

    def isChecked(self):
        return self.checked

    def setChecked(self, on):
        self.checked = on

    def blockSignals(self, on):
        pass


@pytest.fixture
def surfaces(win, blob):
    """A controller whose drawn surfaces can be listed, and its two ticks."""
    from piezo1.ui.density_figure import SURFACE_LABELS

    drawn = {}
    win.actions_by_label = {v: _Action() for v in SURFACE_LABELS.values()}
    win.viewport.scene.remove = lambda name: drawn.pop(name, None)
    ctl = DensityController(win)
    ctl._upload_mesh = lambda name, *rest: drawn.__setitem__(name, rest)
    return ctl, drawn, win.actions_by_label


@pytest.mark.parametrize("toggle, name, sigma", [
    ("toggle_solid", "density_solid", "3 sigma"),
    ("toggle_micelle", "density_micelle", "0.8 sigma")])
def test_a_surface_is_drawn_at_its_contour_and_can_be_taken_down(
        surfaces, win, blob, toggle, name, sigma):
    """The tick itself was being used as the contour, on and off."""
    ctl, drawn, _ = surfaces
    ctl.load(blob)
    getattr(ctl, toggle)(True)
    assert list(drawn) == [name]
    assert sigma in win.status
    getattr(ctl, toggle)(False)
    assert drawn == {}


def test_with_no_map_neither_surface_stays_ticked(surfaces, win):
    ctl, drawn, actions = surfaces
    ctl.toggle_solid(True)
    ctl.toggle_micelle(True)
    assert drawn == {} and "density map" in win.status
    assert not any(a.isChecked() for a in actions.values())
