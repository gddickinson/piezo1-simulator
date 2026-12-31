"""A camera that can be written down and read back.

A figure's view is only reproducible if the camera is data. The round
trip must also be exact: set_orientation exists because orbit() composes
with what is already there, so a restore that accumulates leaves the same
figure at a different angle every time it is opened.
"""

from __future__ import annotations

import json

import numpy as np

from piezo1.render.camera import Camera


def _posed() -> Camera:
    cam = Camera()
    cam.orbit(0.3, -0.2)
    cam.zoom(1.4)
    cam.translate(5.0, -3.0)
    cam.pivot = np.array([1.0, 2.0, 3.0])
    return cam


def test_a_camera_survives_a_round_trip():
    before = _posed()
    after = Camera.from_dict(before.to_dict())
    for a, b in zip(before.matrices(), after.matrices(), strict=True):
        assert np.allclose(a, b)


def test_the_dict_is_json_serialisable():
    json.dumps(_posed().to_dict())


def test_the_dict_holds_every_field_the_view_depends_on():
    data = _posed().to_dict()
    assert set(data) >= {"pivot", "distance", "rotation", "fov",
                         "orthographic", "pan"}


def test_from_dict_ignores_keys_it_does_not_know():
    """A figure written by a later version must not crash this one."""
    data = _posed().to_dict()
    data["lens_flare"] = True
    Camera.from_dict(data)


def test_from_dict_fills_missing_keys_with_the_defaults():
    cam = Camera.from_dict({"distance": 42.0})
    assert cam.distance == 42.0
    assert cam.fov == Camera().fov
    assert np.allclose(cam.rotation, Camera().rotation)


def test_from_dict_of_nothing_is_a_default_camera():
    assert np.allclose(Camera.from_dict({}).rotation, Camera().rotation)


def test_a_round_trip_does_not_accumulate_rotation():
    """Unlike orbit(), which composes with the rotation already there."""
    cam = _posed()
    expected = cam.matrices()
    for _ in range(5):
        cam = Camera.from_dict(cam.to_dict())
    for a, b in zip(expected, cam.matrices(), strict=True):
        assert np.allclose(a, b)


def test_the_orthographic_flag_round_trips():
    cam = _posed()
    cam.orthographic = True
    assert Camera.from_dict(cam.to_dict()).orthographic is True


def test_the_arrays_come_back_as_arrays_not_lists():
    cam = Camera.from_dict(_posed().to_dict())
    assert isinstance(cam.rotation, np.ndarray)
    assert isinstance(cam.pivot, np.ndarray)
    assert isinstance(cam.pan, np.ndarray)
