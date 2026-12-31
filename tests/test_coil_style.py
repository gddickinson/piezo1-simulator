"""The coiled-helix cartoon, as structure papers draw it.

`build_cartoon` smooths a helix hard on purpose: its own comment says a
ribbon following the raw C-alpha trace "looks like a spring". That
spring is exactly what Saotome 2018 Figure 1d draws, and what this style
keeps — the helix turns stay visible instead of being flattened into a
ribbon.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.render.geometry_builders import build_cartoon, build_coil
from piezo1.render.representations import STYLE_LABELS, Style


def _helix(n=24, radius=2.3, rise=1.5, turn=100.0):
    """An ideal alpha helix as C-alpha positions."""
    angles = np.radians(turn) * np.arange(n)
    return np.column_stack([radius * np.cos(angles),
                            radius * np.sin(angles),
                            rise * np.arange(n)])


def _colors(n):
    return np.tile(np.array([0.2, 0.5, 0.9]), (n, 1))


def test_the_style_is_registered_and_labelled():
    assert Style.COIL.value == "coil"
    assert dict(STYLE_LABELS)[Style.COIL]


def test_a_coil_of_a_helix_produces_geometry():
    mesh = build_coil(_helix(), _colors(24))
    assert mesh.n_vertices > 0
    assert len(mesh.indices) > 0


def test_the_coil_follows_the_helix_instead_of_flattening_it():
    """The test that matters: the drawn path must keep the turns.

    A helix of radius 2.3 A has C-alphas that far off its own axis. The
    cartoon smooths them onto the axis; the coil must not.
    """
    ca = _helix()
    axis_xy = ca[:, :2].mean(axis=0)

    coil = build_coil(ca, _colors(len(ca)))
    cartoon = build_cartoon(ca, np.zeros(len(ca), dtype=np.int32),
                            _colors(len(ca)))

    def spread(mesh):
        xy = np.asarray(mesh.positions).reshape(-1, 3)[:, :2]
        return float(np.mean(np.linalg.norm(xy - axis_xy, axis=1)))

    assert spread(coil) > spread(cartoon), (
        "the coil is no further off the helix axis than the flattened "
        "cartoon, so it is not following the turns")


def test_the_coil_stays_near_the_alpha_carbons():
    """Following the turns is not the same as wandering off."""
    ca = _helix()
    mesh = build_coil(ca, _colors(len(ca)))
    pts = np.asarray(mesh.positions).reshape(-1, 3)
    # The bound is the tube's own radius (0.5 A) plus how far the spline
    # cuts inside the chord between consecutive C-alphas, which for a
    # 100-degree turn at 2.3 A radius is about 1.5 A. Anything beyond
    # that would mean the path had left the backbone.
    d = np.linalg.norm(pts[:, None, :] - ca[None, :, :], axis=2).min(axis=1)
    assert d.max() < 2.5


def test_a_short_segment_is_dropped_rather_than_crashing():
    assert build_coil(np.zeros((1, 3)), _colors(1)).n_vertices == 0


def test_the_radius_is_honoured():
    thin = build_coil(_helix(), _colors(24), radius=0.3)
    thick = build_coil(_helix(), _colors(24), radius=0.9)
    def extent(m):
        p = np.asarray(m.positions).reshape(-1, 3)
        return float(np.linalg.norm(p.max(axis=0) - p.min(axis=0)))
    assert extent(thick) > extent(thin)


def test_the_coil_is_one_of_the_ribbon_styles():
    """It must build through the ribbon path, not the atom path, or it
    would draw nothing."""
    from piezo1.render.representations import RIBBON_STYLES
    assert Style.COIL in RIBBON_STYLES
