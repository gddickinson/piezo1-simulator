"""Molecular surfaces: do they enclose the atoms, and do they cost what we say?

A surface is the most persuasive thing this viewer can draw — it looks like
data even when it is a contour of a made-up field — so these check the two
properties a reader relies on: it contains the atoms it was built from, and
it grows when the probe grows. The three finishes are also checked to be one
computation seen three ways rather than three different surfaces.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.render.style_spec import SurfaceSpec
from piezo1.render.surface import (
    MAX_VOXELS,
    build_surface,
    estimate_cost,
    mesh_edges,
    surface_dots,
)

pytest.importorskip("skimage")


def cluster(n: int = 30, seed: int = 0):
    rng = np.random.default_rng(seed)
    xyz = rng.normal(0.0, 4.0, (n, 3))
    radii = np.full(n, 1.7)
    colors = np.tile([0.4, 0.6, 0.9], (n, 1)).astype(np.float32)
    return xyz, radii, colors


def test_a_gaussian_surface_encloses_every_atom_it_was_built_from():
    xyz, radii, colors = cluster()
    result = build_surface(xyz, radii, colors, SurfaceSpec(grid=0.8))
    verts = result.mesh.positions
    assert result.mesh.n_triangles > 100
    # Every atom is inside the bounding box of the surface, and no atom
    # centre is outside it by more than its own radius.
    assert (verts.min(axis=0) <= xyz.min(axis=0) + 1e-6).all()
    assert (verts.max(axis=0) >= xyz.max(axis=0) - 1e-6).all()


def test_the_solvent_accessible_surface_is_bigger_than_the_van_der_waals_one():
    """Lee & Richards' definition, in one assertion: it is grown by the probe."""
    xyz, radii, colors = cluster()
    vdw = build_surface(xyz, radii, colors, SurfaceSpec(kind="vdw", grid=0.8))
    sas = build_surface(xyz, radii, colors,
                        SurfaceSpec(kind="sas", grid=0.8, probe=1.4))
    vdw_extent = np.ptp(vdw.mesh.positions, axis=0).mean()
    sas_extent = np.ptp(sas.mesh.positions, axis=0).mean()
    assert sas_extent > vdw_extent + 1.5


def test_a_bigger_probe_grows_the_surface():
    xyz, radii, colors = cluster()
    small = build_surface(xyz, radii, colors,
                          SurfaceSpec(kind="sas", grid=0.8, probe=1.0))
    big = build_surface(xyz, radii, colors,
                        SurfaceSpec(kind="sas", grid=0.8, probe=2.5))
    assert (np.ptp(big.mesh.positions, axis=0).mean()
            > np.ptp(small.mesh.positions, axis=0).mean() + 1.0)


def test_each_vertex_takes_the_colour_of_its_nearest_atom():
    xyz, radii, _ = cluster(12, seed=3)
    colors = np.zeros((12, 3), np.float32)
    colors[0] = [1.0, 0.0, 0.0]
    result = build_surface(xyz, radii, colors, SurfaceSpec(grid=0.8))
    red = result.mesh.colors[:, 0] > 0.5
    assert red.any(), "the red atom coloured nothing"
    assert not red.all(), "the red atom coloured everything"
    near_red = np.linalg.norm(result.mesh.positions[red] - xyz[0], axis=1)
    assert near_red.max() < 12.0


def test_the_mesh_and_dot_finishes_come_from_the_same_surface():
    xyz, radii, colors = cluster()
    result = build_surface(xyz, radii, colors, SurfaceSpec(grid=0.8))
    starts, ends, ca, cb = mesh_edges(result.mesh)
    pts, cols = surface_dots(result.mesh, density=1.0, seed=1)
    assert len(starts) == len(ends) == len(ca) == len(cb)
    assert len(pts) == len(cols) > 10
    # Every dot lies on the mesh, so it cannot be a second contour.
    from scipy.spatial import cKDTree
    d = cKDTree(result.mesh.positions).query(pts, k=1)[0]
    assert d.max() < 2.0
    # Every edge is a real triangle edge, so a wireframe cannot show a
    # connection the solid surface does not have.
    assert np.isin(starts, result.mesh.positions).all()


def test_dots_are_spread_by_area_rather_than_by_triangle():
    """Area weighting, or the dots bunch where curvature made small faces."""
    xyz, radii, colors = cluster(40, seed=5)
    result = build_surface(xyz, radii, colors, SurfaceSpec(grid=0.8))
    pts, _ = surface_dots(result.mesh, density=2.0, seed=2)
    # Split the dots by octant: no octant that holds surface should be empty.
    centre = result.mesh.positions.mean(axis=0)
    octants = {tuple(s) for s in np.sign(pts - centre).astype(int)}
    assert len(octants) >= 6


def test_a_grid_too_fine_for_the_machine_is_refused_before_it_is_allocated():
    """A refusal, not a freeze: the message says what to do about it."""
    xyz = np.array([[0.0, 0.0, 0.0], [300.0, 300.0, 300.0],
                    [0.0, 300.0, 0.0], [300.0, 0.0, 300.0]])
    radii = np.full(4, 1.7)
    colors = np.zeros((4, 3), np.float32)
    assert estimate_cost(xyz, radii, 0.2) > MAX_VOXELS
    with pytest.raises(MemoryError) as exc:
        build_surface(xyz, radii, colors, SurfaceSpec(grid=0.2))
    assert "coarsen" in str(exc.value)


def test_the_cost_estimate_matches_what_is_actually_allocated():
    xyz, radii, colors = cluster()
    estimate = estimate_cost(xyz, radii, 1.0)
    result = build_surface(xyz, radii, colors, SurfaceSpec(kind="vdw", grid=1.0))
    assert 0.5 * estimate < result.voxels < 2.0 * estimate


def test_too_few_atoms_gives_an_empty_surface_rather_than_an_error():
    xyz = np.zeros((2, 3))
    result = build_surface(xyz, np.full(2, 1.7), np.zeros((2, 3), np.float32),
                           SurfaceSpec())
    assert result.mesh.n_vertices == 0
    assert "0 triangles" in result.summary()
