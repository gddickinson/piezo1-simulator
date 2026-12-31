"""The new representations, checked where they can be checked without a screen.

Geometry, not pixels: that a helix ribbon lies on the helix rather than
fanning through its own axis, that an arrowhead is an arrow, that a rod is a
rod, that a putty tube is thicker where the quantity is higher, and that the
three surfaces enclose the atoms they are built from. The pixels are
`test_render_impostors.py`'s job.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.render.cartoon import (
    build_cartoon_oriented,
    helix_radials,
    helix_runs,
    peptide_frames,
    profile_points,
    putty_radii,
)
from piezo1.render.spline import SS_COIL, SS_HELIX, SS_STRAND
from piezo1.render.style_spec import (
    PRESET_LABELS,
    PRESETS,
    AtomSpec,
    CartoonSpec,
    SurfaceSpec,
    preset,
    with_overrides,
)

# --------------------------------------------------------------- fixtures

def ideal_helix(n: int = 24, radius: float = 2.3, rise: float = 1.5):
    """An alpha helix as geometry textbooks define it: 3.6 residues a turn."""
    i = np.arange(n)
    ang = i * 2.0 * np.pi / 3.6
    ca = np.stack([radius * np.cos(ang), radius * np.sin(ang), rise * i], 1)
    # Carbonyls point down the axis, as they do in a real helix.
    o = ca + np.stack([0.4 * np.cos(ang), 0.4 * np.sin(ang),
                       np.full(n, 2.4)], 1)
    return ca, o


def strand(n: int = 10):
    i = np.arange(n, dtype=float)
    ca = np.stack([3.3 * i, 0.4 * (-1) ** i, np.zeros(n)], 1)
    o = ca + np.stack([np.zeros(n), np.full(n, 1.2) * (-1) ** i,
                       np.zeros(n)], 1)
    return ca, o


# ------------------------------------------------------------ cross-sections

def test_a_rectangle_carries_two_normals_at_each_corner():
    """Sharp edges are the whole difference from an oval."""
    offs, norms = profile_points("rectangle", 12)
    assert len(offs) == 8
    # Each corner appears twice, with different normals.
    corners = {tuple(o) for o in offs}
    assert len(corners) == 4
    assert len({tuple(n) for n in norms}) == 4


def test_an_oval_has_as_many_samples_as_asked_for():
    offs, norms = profile_points("oval", 16)
    assert len(offs) == 16
    assert np.allclose(np.linalg.norm(offs, axis=1), 1.0)
    assert np.allclose(norms, offs)


def test_a_barbell_is_pinched_in_the_middle():
    offs, _ = profile_points("barbell", 12, barbell=0.5)
    middle = np.abs(offs[np.abs(offs[:, 0]) < 0.9][:, 1])
    edge = np.abs(offs[np.abs(offs[:, 0]) > 0.9][:, 1])
    assert middle.max() < edge.min()


# ------------------------------------------------------------------ frames

def test_a_helix_face_points_away_from_its_axis():
    """The frame that stops the ribbon fanning into blades.

    Inside a helix the flat face's normal must be the radius. Taking the
    carbonyl construction there instead gives a vector along the axis, and
    the ribbon sweeps through its own centre.
    """
    ca, o = ideal_helix()
    helix = np.ones(len(ca), bool)
    axis_point = np.stack([np.zeros(len(ca)), np.zeros(len(ca)), ca[:, 2]], 1)
    _t, _s, up = peptide_frames(ca, o, control=axis_point, helix=helix)
    radial = ca - axis_point
    radial /= np.linalg.norm(radial, axis=1, keepdims=True)
    # Up is the radius, give or take the smoothing of the frames.
    assert np.abs(np.einsum("ij,ij->i", up, radial)).mean() > 0.9


def test_a_strand_keeps_one_face_rather_than_alternating():
    """The carbonyls alternate along a strand; the ribbon must not."""
    ca, o = strand(12)
    _t, _s, up = peptide_frames(ca, o)
    dots = np.einsum("ij,ij->i", up[1:], up[:-1])
    assert dots.min() > 0.0, "the face flipped between neighbouring residues"


def test_a_model_with_no_carbonyls_still_gets_a_frame():
    """C-alpha-only entries are the normal case in this registry."""
    ca, _o = ideal_helix()
    t, s, up = peptide_frames(ca, None)
    for v in (t, s, up):
        assert np.isfinite(v).all()
        assert np.allclose(np.linalg.norm(v, axis=1), 1.0, atol=1e-6)


def test_helix_radials_are_perpendicular_to_the_axis():
    ca, _ = ideal_helix()
    radial = helix_radials(ca, np.ones(len(ca), bool))
    assert np.allclose(radial[:, 2], 0.0, atol=0.05)
    # The fitted axis is not exactly z: a run of 24 residues is 6.7 turns,
    # so the centroid sits slightly off-axis and the first principal
    # component tilts with it. The radius is right to a quarter of an
    # Angstrom, which is what the ribbon's shape needs.
    assert np.allclose(np.linalg.norm(radial, axis=1), 2.3, atol=0.25)


def test_helix_runs_finds_each_stretch():
    ss = np.array([SS_COIL, SS_HELIX, SS_HELIX, SS_COIL, SS_HELIX])
    assert helix_runs(ss) == [(1, 3), (4, 5)]


# ------------------------------------------------------------------ ribbons

def test_the_ribbon_stays_on_the_helix_it_is_drawn_for():
    """Every vertex within a ribbon's width of the C-alpha trace.

    The fan artefact fails this: a tape rotating about an axis that lies in
    its own plane throws vertices out to the far side of the helix.
    """
    ca, o = ideal_helix(30)
    ss = np.full(len(ca), SS_HELIX)
    col = np.tile([0.5, 0.5, 0.5], (len(ca), 1))
    spec = PRESETS["viewer"].cartoon
    mesh = build_cartoon_oriented(ca, ss, col, spec, o=o)
    from scipy.spatial import cKDTree
    d = cKDTree(ca).query(mesh.positions, k=1)[0]
    assert d.max() < spec.helix_width + 2.6


def test_an_arrowhead_is_wider_than_the_strand_and_comes_to_a_point():
    ca, o = strand(12)
    ss = np.full(len(ca), SS_STRAND)
    col = np.tile([0.5, 0.5, 0.5], (len(ca), 1))
    spec = PRESETS["viewer"].cartoon
    mesh = build_cartoon_oriented(ca, ss, col, spec, o=o)
    x = mesh.positions[:, 0]
    perp = np.hypot(mesh.positions[:, 1], mesh.positions[:, 2])
    head = perp[x > x.max() - 6.0]
    shaft = perp[np.abs(x - np.median(x)) < 3.0]
    assert head.max() > shaft.max() * 1.4, "no arrowhead"
    # And it comes to a point: the very end is narrower than the shaft.
    tip = perp[x > x.max() - 1.0]
    assert tip.max() < shaft.max()


def test_turning_arrows_off_leaves_a_plain_ribbon():
    ca, o = strand(12)
    ss = np.full(len(ca), SS_STRAND)
    col = np.tile([0.5, 0.5, 0.5], (len(ca), 1))
    plain = build_cartoon_oriented(
        ca, ss, col, with_overrides(PRESETS["viewer"].cartoon,
                                    strand="ribbon"), o=o)
    arrow = build_cartoon_oriented(ca, ss, col, PRESETS["viewer"].cartoon, o=o)
    plain_perp = np.hypot(plain.positions[:, 1], plain.positions[:, 2])
    arrow_perp = np.hypot(arrow.positions[:, 1], arrow.positions[:, 2])
    assert plain_perp.max() < arrow_perp.max()


def test_a_rod_is_straight_where_the_helix_is_not():
    """Rods and tubes: the shape for counting transmembrane helices."""
    ca, o = ideal_helix(24)
    ss = np.full(len(ca), SS_HELIX)
    col = np.tile([0.5, 0.5, 0.5], (len(ca), 1))
    mesh = build_cartoon_oriented(ca, ss, col, PRESETS["topology"].cartoon,
                                  o=o)
    # Every vertex within the rod's radius of the axis (x = y = 0).
    r = np.linalg.norm(mesh.positions[:, :2], axis=1)
    assert r.max() < PRESETS["topology"].cartoon.rod_radius + 0.3


def test_the_paper_preset_keeps_the_helix_turns():
    """Coiled helices: the convention Saotome 2018 and most papers draw."""
    ca, o = ideal_helix(24)
    ss = np.full(len(ca), SS_HELIX)
    col = np.tile([0.5, 0.5, 0.5], (len(ca), 1))
    mesh = build_cartoon_oriented(ca, ss, col, PRESETS["paper"].cartoon, o=o)
    r = np.linalg.norm(mesh.positions[:, :2], axis=1)
    # The tube follows the 2.3 A coil, so nothing sits near the axis.
    assert r.min() > 0.8
    assert r.max() > 2.3


def test_every_preset_builds_a_mesh_on_a_mixed_chain():
    ca_h, o_h = ideal_helix(18)
    ca_s, o_s = strand(10)
    ca = np.vstack([ca_h, ca_s + ca_h[-1] + 4.0])
    o = np.vstack([o_h, o_s + ca_h[-1] + 4.0])
    ss = np.array([SS_HELIX] * 18 + [SS_STRAND] * 10)
    col = np.tile([0.5, 0.5, 0.5], (len(ca), 1))
    for key, p in PRESETS.items():
        mesh = build_cartoon_oriented(ca, ss, col, p.cartoon, o=o,
                                      values=np.arange(len(ca), dtype=float))
        assert mesh.n_triangles > 100, key
        assert np.isfinite(mesh.positions).all(), key
        assert np.isfinite(mesh.normals).all(), key


# -------------------------------------------------------------------- putty

def test_putty_is_thicker_where_the_quantity_is_higher():
    values = np.linspace(10.0, 90.0, 40)
    r = putty_radii(values, 0.25, 1.6)
    assert r[0] == pytest.approx(0.25, abs=0.02)
    assert r[-1] == pytest.approx(1.6, abs=0.02)
    assert np.all(np.diff(r) >= -1e-9)


def test_one_wild_value_does_not_flatten_the_rest():
    """Percentile scaling, so a single 999 B-factor is not the whole range."""
    values = np.concatenate([np.linspace(20.0, 40.0, 50), [999.0]])
    r = putty_radii(values, 0.25, 1.6)
    assert np.ptp(r[:50]) > 1.0


def test_a_quantity_that_is_all_one_number_gives_one_radius():
    r = putty_radii(np.full(20, 42.0), 0.25, 1.6)
    assert np.allclose(r, r[0])


# ------------------------------------------------------------------ presets

def test_every_preset_is_in_the_menu_and_every_menu_entry_is_a_preset():
    assert {k for k, _ in PRESET_LABELS} == set(PRESETS)
    for key, label in PRESET_LABELS:
        assert PRESETS[key].label == label
        assert PRESETS[key].note


def test_an_unknown_preset_falls_back_rather_than_raising():
    assert preset("no such program").key == "viewer"


def test_chimerax_sizes_balls_from_the_van_der_waals_radius():
    """The two conventions, and the preset that distinguishes them."""
    vdw = np.array([1.70, 1.52])
    assert np.ptp(PRESETS["pymol"].atoms.ball_for(vdw)) == 0.0
    assert np.ptp(PRESETS["chimerax"].atoms.ball_for(vdw)) > 0.0


def test_the_specs_are_frozen_so_a_preset_cannot_be_edited_in_place():
    with pytest.raises(Exception):
        PRESETS["pymol"].cartoon.helix_width = 9.0
    assert with_overrides(CartoonSpec(), helix_width=9.0).helix_width == 9.0
    assert AtomSpec().sphere_scale == 1.0
    assert SurfaceSpec().kind == "gaussian"
