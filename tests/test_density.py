"""Cryo-EM density as the chicken-wire mesh structure papers draw.

Saotome 2018 draws density twice: Figure 3d's yellow mesh around the
cytosolic plug, and Figure 4a and d's magenta mesh around the putative
lipid. Both are wireframe isosurfaces at a chosen contour, cropped to a
small box around the feature — a whole map as wire would be opaque.

Contours are in sigma, the map's own standard deviations above its mean,
because that is the unit the papers quote and the only one comparable
between maps.
"""

from __future__ import annotations

import numpy as np
import pytest

mrcfile = pytest.importorskip("mrcfile")

from piezo1.structure.density import DensityMap, mesh_edges, read_map  # noqa: E402


@pytest.fixture
def blob_map(tmp_path):
    """A map holding one Gaussian blob at a known place.

    Synthetic on purpose: the contour, the crop and the wireframe are
    geometry, and a map whose answer is known by construction tests
    them better than a deposited one would.
    """
    n = 40
    grid = np.indices((n, n, n)).astype(np.float32)
    centre = np.array([20.0, 20.0, 20.0])[:, None, None, None]
    r2 = ((grid - centre) ** 2).sum(axis=0)
    data = np.exp(-r2 / 18.0).astype(np.float32)
    path = tmp_path / "blob.mrc"
    with mrcfile.new(str(path)) as f:
        f.set_data(data)
        f.voxel_size = 1.5
    return path


def test_reading_a_map_gives_its_shape_and_voxel_size(blob_map):
    dm = read_map(blob_map)
    assert isinstance(dm, DensityMap)
    assert dm.data.shape == (40, 40, 40)
    assert np.allclose(dm.voxel_size, 1.5)


def test_sigma_is_the_maps_own_standard_deviation(blob_map):
    """The unit the papers quote: 'contoured at 5 sigma'."""
    dm = read_map(blob_map)
    expected = dm.data.mean() + 3.0 * dm.data.std()
    assert np.isclose(dm.level_for_sigma(3.0), expected)


def test_a_surface_at_a_low_contour_encloses_the_blob(blob_map):
    dm = read_map(blob_map)
    verts, faces = dm.surface(sigma=2.0)
    assert len(verts) > 0 and len(faces) > 0
    # The blob sits at voxel (20,20,20), so at 1.5 A per voxel its
    # surface must surround 30 A in each axis.
    centre = verts.mean(axis=0)
    assert np.allclose(centre, 30.0, atol=3.0)


def test_a_contour_above_the_maps_maximum_gives_nothing(blob_map):
    """Rather than raising: too high a contour is a dial the user
    turned, not an error."""
    dm = read_map(blob_map)
    verts, faces = dm.surface(sigma=500.0)
    assert len(verts) == 0 and len(faces) == 0


def test_raising_the_contour_shrinks_the_surface(blob_map):
    dm = read_map(blob_map)
    low, _ = dm.surface(sigma=1.0)
    high, _ = dm.surface(sigma=3.0)
    def extent(v):
        return float(np.linalg.norm(v.max(axis=0) - v.min(axis=0)))
    assert extent(high) < extent(low)


def test_cropping_keeps_only_density_near_the_point(blob_map):
    """The paper's panels show a blob, not a map: 4d is one lipid."""
    dm = read_map(blob_map)
    near = dm.cropped(centre=(30.0, 30.0, 30.0), radius=8.0)
    assert near.data.size < dm.data.size
    v, _f = near.surface(sigma=2.0)
    assert len(v) > 0


def test_cropping_away_from_the_blob_leaves_no_surface(blob_map):
    dm = read_map(blob_map)
    far = dm.cropped(centre=(5.0, 5.0, 5.0), radius=4.0)
    v, _f = far.surface(sigma=2.0)
    assert len(v) == 0


def test_a_crop_contours_at_the_whole_maps_sigma(blob_map):
    """Otherwise "3 sigma" means a different density in every box.

    A crop of empty map would also raise a surface out of its own
    noise, which is how the bug showed itself.
    """
    dm = read_map(blob_map)
    near = dm.cropped(centre=(30.0, 30.0, 30.0), radius=8.0)
    assert np.isclose(near.level_for_sigma(3.0), dm.level_for_sigma(3.0))


def test_a_crop_outside_the_map_is_empty_rather_than_an_error(blob_map):
    dm = read_map(blob_map)
    out = dm.cropped(centre=(900.0, 900.0, 900.0), radius=5.0)
    assert out.data.size == 0
    assert out.surface(sigma=1.0)[0].shape == (0, 3)


def test_mesh_edges_turns_triangles_into_wire(blob_map):
    """Chicken wire: the triangle edges, each once."""
    verts = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]],
                     dtype=np.float32)
    faces = np.array([[0, 1, 2], [1, 3, 2]])
    starts, ends = mesh_edges(verts, faces)
    # Two triangles sharing one edge: 5 unique edges, not 6.
    assert len(starts) == 5
    assert len(starts) == len(ends)


def test_an_empty_surface_makes_no_wire(blob_map):
    starts, ends = mesh_edges(np.zeros((0, 3)), np.zeros((0, 3), dtype=int))
    assert len(starts) == 0 and len(ends) == 0
