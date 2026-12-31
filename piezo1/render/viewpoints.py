"""Camera orientations derived from the canonical frame, not guessed.

:mod:`piezo1.structure.frame` puts every entry into a frame defined by
its own symmetry: the three-fold axis on **+z**, the cytosolic side at
**−z**, the axis through the origin. That makes three of the viewpoints
papers actually use into computable directions rather than someone's
taste:

====================  =========================================
``extracellular``     down the axis, camera on the +z side
``intracellular``     down the axis, camera on the −z side
``side``              perpendicular to the axis, +z up
====================  =========================================

This is what lets a catalogued figure claim to match a published panel.
The claim is only as good as the frame, so it holds in the canonical
alignment mode and not in ``deposited``, where the entry keeps whatever
orientation its depositor's refinement ended in.

The roll about the viewing axis is a free parameter, and for the two
axial views it is free in a way that does not matter: a C3 trimer is
mapped onto itself by 120°, so any choice gives the same picture. For
the side view the roll is fixed by the convention every PIEZO figure
follows — extracellular side up.
"""

from __future__ import annotations

import numpy as np

__all__ = ["CANONICAL_VIEWS", "axis_view", "quat_from_matrix",
           "view_rotation", "turned_view"]

#: Each view as the rows of its view rotation: right, up, and the
#: direction from the pivot towards the camera. ``view_matrix`` uses
#: exactly this third row, so the table is the definition, not a
#: description of one.
CANONICAL_VIEWS: dict[str, tuple[tuple, tuple, tuple]] = {
    # Looking down on the cell from outside: the three-bladed propeller.
    "extracellular": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    # The same axis from the cytosol, so the handedness reads reversed.
    "intracellular": ((1, 0, 0), (0, -1, 0), (0, 0, -1)),
    # Across the membrane plane, cap up: the dome and its curvature.
    "side": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
}


def quat_from_matrix(m) -> np.ndarray:
    """``(w, x, y, z)`` for a rotation matrix.

    Branching on the largest diagonal term rather than always using the
    trace: at a 180° turn the trace branch divides by something near
    zero, and the quietest way that fails is a mirrored molecule, which
    looks plausible and is wrong.
    """
    m = np.asarray(m, dtype=float)
    trace = float(np.trace(m))
    if trace > 0.0:
        s = np.sqrt(trace + 1.0) * 2.0
        return np.array([0.25 * s,
                         (m[2, 1] - m[1, 2]) / s,
                         (m[0, 2] - m[2, 0]) / s,
                         (m[1, 0] - m[0, 1]) / s])
    if m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = np.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2.0
        return np.array([(m[2, 1] - m[1, 2]) / s, 0.25 * s,
                         (m[0, 1] + m[1, 0]) / s,
                         (m[0, 2] + m[2, 0]) / s])
    if m[1, 1] > m[2, 2]:
        s = np.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2.0
        return np.array([(m[0, 2] - m[2, 0]) / s,
                         (m[0, 1] + m[1, 0]) / s, 0.25 * s,
                         (m[1, 2] + m[2, 1]) / s])
    s = np.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2.0
    return np.array([(m[1, 0] - m[0, 1]) / s,
                     (m[0, 2] + m[2, 0]) / s,
                     (m[1, 2] + m[2, 1]) / s, 0.25 * s])


def view_rotation(view: str, roll_deg: float = 0.0) -> np.ndarray:
    """The rotation quaternion for a named canonical view.

    ``roll_deg`` turns the picture about the viewing axis and moves the
    camera nowhere.
    """
    try:
        right, up, back = CANONICAL_VIEWS[view]
    except KeyError:
        raise ValueError(
            f"{view!r} is not a canonical view; choose one of "
            f"{', '.join(sorted(CANONICAL_VIEWS))}") from None

    right = np.asarray(right, dtype=float)
    up = np.asarray(up, dtype=float)
    back = np.asarray(back, dtype=float)
    if roll_deg:
        angle = np.radians(float(roll_deg))
        cos, sin = np.cos(angle), np.sin(angle)
        right, up = cos * right + sin * up, -sin * right + cos * up
    return quat_from_matrix(np.vstack([right, up, back]))


def axis_view(view: str, distance: float | None = 400.0,
              roll_deg: float = 0.0, fov: float = 35.0) -> dict:
    """A stored orientation for a figure's :class:`~piezo1.papers.base.Scene`.

    The extra ``view`` key names how the camera was set, so a figure's
    note can say "down the three-fold axis" instead of presenting a
    quaternion as though someone had measured it by hand.
    :meth:`Camera.from_dict` ignores keys it does not know, so carrying
    it costs nothing.

    `distance` of None records the direction alone, leaving where the
    camera sits to whatever framed the shot. Use it for a close-up
    panel: a paper that says "top-down view of the constriction" has
    named a direction, and inventing a distance to go with it pulls the
    camera off the two residues the panel is about.
    """
    if distance is not None and float(distance) <= 0.0:
        raise ValueError("distance must be positive; a camera at or "
                         "behind the pivot sits inside the model. Pass "
                         "None for a direction with no distance.")
    spec = {"view": view,
            "rotation": view_rotation(view, roll_deg).tolist(),
            "fov": float(fov),
            "orthographic": False}
    if distance is not None:
        spec["distance"] = float(distance)
        spec["pivot"] = [0.0, 0.0, 0.0]
        spec["pan"] = [0.0, 0.0, 0.0]
    return spec


def turned_view(view: str, yaw: float = 0.0, pitch: float = 0.0,
                roll: float = 0.0) -> np.ndarray:
    """A canonical view, then turned — the quaternion, in that order.

    The turns are about the **camera's** own axes, not the molecule's, and
    they compose in the order a person would say them: yaw swings the model
    left or right about the up axis of the picture, pitch tips it towards or
    away from the reader, roll spins the picture in its frame. That is what
    makes a panel's view writable as three numbers a reader can check against
    the printed picture, instead of a quaternion nobody can read.

    Matching a published panel needs this. A paper's "side view" is rarely
    exactly perpendicular to the symmetry axis, and the free roll of an axial
    view decides which blade points where.
    """
    right, up, back = (np.asarray(v, dtype=float)
                       for v in CANONICAL_VIEWS[view])
    base = np.vstack([right, up, back])

    def _about(axis: int, degrees: float) -> np.ndarray:
        angle = np.radians(float(degrees))
        cos, sin = np.cos(angle), np.sin(angle)
        m = np.eye(3)
        i, j = [(1, 2), (2, 0), (0, 1)][axis]
        m[i, i] = m[j, j] = cos
        m[i, j], m[j, i] = -sin, sin
        return m

    turned = _about(2, roll) @ _about(0, pitch) @ _about(1, yaw) @ base
    return quat_from_matrix(turned)
