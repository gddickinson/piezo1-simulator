"""Camera orientations derived from the canonical frame, not guessed.

`structure/frame.py` puts every entry's three-fold axis on +z with the
cytosolic side at -z. That makes "seen from outside the cell", "seen
from the cytosol" and "seen from the side" computable directions rather
than someone's taste, which is the whole reason a figure may claim to
match a published panel.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.render.camera import Camera, quat_to_matrix
from piezo1.render.viewpoints import (
    CANONICAL_VIEWS,
    axis_view,
    quat_from_matrix,
    view_rotation,
)


def _eye_direction(quat) -> np.ndarray:
    """Unit vector from the pivot towards the camera.

    view_matrix uses rot's third row as that direction, so this is the
    one honest way to ask where the camera is.
    """
    return np.asarray(quat_to_matrix(np.asarray(quat, dtype=float))[2])


def test_the_three_views_are_named():
    assert set(CANONICAL_VIEWS) == {"extracellular", "intracellular", "side"}


def test_the_extracellular_view_looks_down_the_axis_from_outside():
    """+z is the extracellular side in the canonical frame."""
    assert _eye_direction(view_rotation("extracellular")) == \
        pytest.approx([0.0, 0.0, 1.0], abs=1e-9)


def test_the_intracellular_view_looks_from_the_cytosol():
    assert _eye_direction(view_rotation("intracellular")) == \
        pytest.approx([0.0, 0.0, -1.0], abs=1e-9)


def test_the_side_view_looks_along_the_membrane_plane():
    """Perpendicular to the axis: the z component is what must be zero."""
    direction = _eye_direction(view_rotation("side"))
    assert abs(direction[2]) < 1e-9
    assert np.linalg.norm(direction) == pytest.approx(1.0)


def test_the_side_view_puts_the_extracellular_side_up():
    """Cap up, cytosol down — the convention every PIEZO figure uses."""
    up = np.asarray(quat_to_matrix(view_rotation("side"))[1])
    assert up == pytest.approx([0.0, 0.0, 1.0], abs=1e-9)


def test_every_view_rotation_is_a_unit_quaternion():
    for name in CANONICAL_VIEWS:
        assert np.linalg.norm(view_rotation(name)) == pytest.approx(1.0)


def test_every_view_rotation_is_a_proper_rotation():
    """det -1 would be a mirror: the molecule's handedness would flip."""
    for name in CANONICAL_VIEWS:
        m = quat_to_matrix(view_rotation(name))
        assert np.linalg.det(m) == pytest.approx(1.0)
        assert m @ m.T == pytest.approx(np.eye(3), abs=1e-9)


def test_an_unknown_view_is_refused_by_name():
    with pytest.raises(ValueError, match="oblique"):
        view_rotation("oblique")


def test_the_roll_turns_about_the_viewing_axis_only():
    """Rolling must not move the camera off the axis it looks down."""
    plain = _eye_direction(view_rotation("extracellular"))
    rolled = _eye_direction(view_rotation("extracellular", roll_deg=40.0))
    assert rolled == pytest.approx(plain, abs=1e-9)


def test_a_roll_of_120_degrees_is_the_same_picture_for_a_c3_trimer():
    """The frame's own note: fixing the roll about z is only ever defined
    up to 120 degrees, because that rotation maps the molecule onto
    itself. So the two rotations differ, and the picture does not."""
    plain = view_rotation("extracellular")
    turned = view_rotation("extracellular", roll_deg=120.0)
    assert not np.allclose(plain, turned)
    assert _eye_direction(plain) == pytest.approx(_eye_direction(turned),
                                                  abs=1e-9)


# ------------------------------------------------------- the stored dict

def test_axis_view_returns_something_camera_can_read():
    data = axis_view("side", distance=430.0)
    camera = Camera.from_dict(data)
    assert camera.distance == pytest.approx(430.0)
    assert _eye_direction(camera.rotation)[2] == pytest.approx(0.0, abs=1e-9)


def test_axis_view_round_trips_through_to_dict():
    """A figure's stored orientation must survive being read back."""
    data = axis_view("extracellular", distance=380.0)
    again = Camera.from_dict(data).to_dict()
    assert Camera.from_dict(again).rotation == \
        pytest.approx(Camera.from_dict(data).rotation)


def test_axis_view_records_which_view_it_is():
    """So a figure's note can say how its camera was set, rather than
    presenting a quaternion as if someone had measured it by hand."""
    assert axis_view("side")["view"] == "side"


def test_axis_view_refuses_a_distance_that_would_sit_inside_the_model():
    with pytest.raises(ValueError):
        axis_view("side", distance=0.0)


def test_quat_from_matrix_inverts_quat_to_matrix():
    for name in CANONICAL_VIEWS:
        q = view_rotation(name)
        back = quat_from_matrix(quat_to_matrix(q))
        # q and -q are the same rotation
        assert (back == pytest.approx(q, abs=1e-9)
                or back == pytest.approx(-np.asarray(q), abs=1e-9))


def test_quat_from_matrix_handles_a_180_degree_turn():
    """The trace-based branch is unstable there; a wrong branch silently
    mirrors the molecule."""
    m = np.diag([1.0, -1.0, -1.0])          # 180 degrees about x
    q = quat_from_matrix(m)
    assert quat_to_matrix(q) == pytest.approx(m, abs=1e-9)


# ------------------------------------- a direction without a distance

def test_a_view_with_no_distance_omits_it():
    """A paper that names "top-down" has named a direction, not a
    camera position. Authoring a distance there invents a number the
    paper does not give, and on a close-up panel it pulls the camera
    back off the residues the panel is about."""
    spec = axis_view("extracellular", distance=None)
    assert "distance" not in spec
    assert "pivot" not in spec
    assert spec["view"] == "extracellular"
    assert len(spec["rotation"]) == 4


def test_a_view_with_no_distance_still_turns_the_camera():
    with_d = axis_view("side", distance=300.0)
    without = axis_view("side", distance=None)
    assert np.allclose(with_d["rotation"], without["rotation"])


def test_a_distance_of_zero_is_still_refused():
    """None means "unstated"; zero means "inside the model"."""
    with pytest.raises(ValueError):
        axis_view("side", distance=0.0)
