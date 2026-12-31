"""Molecular surfaces: van der Waals, solvent-accessible and Gaussian.

Three of the four surface families in Li & Wei's review of biomolecule
visualisation (Curr Issues Mol Biol 2024;46:1318). All three are computed the
same way — a scalar field on a grid, contoured by marching cubes — and differ
only in what the field is:

* **van der Waals**: inside if any atom's own sphere contains the point. The
  union of the atoms, with the creases between them left in.
* **solvent-accessible** (Lee & Richards 1971): the same with every radius
  grown by the probe, so the surface is where a water's *centre* can reach.
* **Gaussian** (Blinn 1982): each atom a Gaussian, summed and contoured. The
  creases smooth out, and the result looks like a cryo-EM map at moderate
  resolution — which is the point when the thing beside it on screen is one.

The solvent-*excluded* surface, the fourth family, is not here: it needs the
rolling-probe construction rather than a contour, and a wrong SES is worse
than none, because it would be read as a cavity analysis.

Cost is cubic in the grid spacing and the structure is big: the PIEZO1 trimer
spans about 290 x 290 x 160 Angstrom, which at 1.5 A is 4.1 million voxels.
:func:`estimate_cost` says how many before anything is allocated, so the
caller can refuse rather than freeze.
"""

from __future__ import annotations

import numpy as np

from .geometry_builders import Mesh

__all__ = ["build_surface", "surface_dots", "mesh_edges", "estimate_cost",
           "SurfaceResult"]

#: Hard ceiling on grid points. Above this the caller is told to coarsen
#: rather than wait: 40 million voxels is 160 MB of float32 before marching
#: cubes has allocated anything of its own.
MAX_VOXELS = 40_000_000


class SurfaceResult:
    """A surface and what it cost, so the status line can say both."""

    def __init__(self, mesh: Mesh, n_atoms: int, voxels: int, kind: str,
                 level: float) -> None:
        self.mesh = mesh
        self.n_atoms = n_atoms
        self.voxels = voxels
        self.kind = kind
        self.level = level

    def summary(self) -> str:
        return (f"{self.kind} surface: {self.mesh.n_triangles:,} triangles "
                f"from {self.n_atoms:,} atoms on a {self.voxels:,}-point grid")


def estimate_cost(xyz: np.ndarray, radii: np.ndarray, grid: float,
                  pad: float = 3.0) -> int:
    """How many grid points this surface would need."""
    if len(xyz) == 0:
        return 0
    lo = xyz.min(axis=0) - radii.max() - pad
    hi = xyz.max(axis=0) + radii.max() + pad
    n = np.maximum(np.ceil((hi - lo) / max(grid, 0.2)).astype(int) + 1, 2)
    return int(np.prod(n.astype(np.int64)))


def _field(xyz, radii, grid, kind, sigma_scale, probe, pad=3.0):
    """Scalar field, its origin and spacing, for the chosen surface kind."""
    from scipy.spatial import cKDTree

    radii = np.asarray(radii, float)
    if kind == "sas":
        radii = radii + probe
    reach = float(radii.max()) + (3.0 * sigma_scale * float(radii.max())
                                  if kind == "gaussian" else 0.0)
    lo = xyz.min(axis=0) - reach - pad
    hi = xyz.max(axis=0) + reach + pad
    shape = np.maximum(np.ceil((hi - lo) / grid).astype(int) + 1, 2)
    if int(np.prod(shape.astype(np.int64))) > MAX_VOXELS:
        raise MemoryError(
            f"a {grid:.1f} A grid over this selection needs "
            f"{int(np.prod(shape.astype(np.int64))):,} points; coarsen the "
            f"grid or show fewer atoms")

    axes = [lo[d] + np.arange(shape[d]) * grid for d in range(3)]
    pts = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    field = np.zeros(len(pts), dtype=np.float32)
    tree = cKDTree(xyz)

    if kind == "gaussian":
        sigma = np.maximum(radii * sigma_scale, 0.4)
        cutoff = float((3.0 * sigma).max())
        for j, idx in enumerate(tree.query_ball_point(pts, cutoff,
                                                      return_sorted=False)):
            if not idx:
                continue
            d2 = ((pts[j] - xyz[idx]) ** 2).sum(axis=1)
            field[j] = np.exp(-d2 / (2.0 * sigma[idx] ** 2)).sum()
    else:
        # Inside-ness as "how far inside the nearest atom", which contours
        # at 0 exactly on the union of the spheres.
        cutoff = float(radii.max())
        for j, idx in enumerate(tree.query_ball_point(pts, cutoff,
                                                      return_sorted=False)):
            if not idx:
                continue
            d = np.linalg.norm(pts[j] - xyz[idx], axis=1)
            field[j] = float((radii[idx] - d).max())
    return field.reshape(shape), lo, grid


def build_surface(xyz: np.ndarray, radii: np.ndarray, colors: np.ndarray,
                  spec) -> SurfaceResult:
    """Contour the chosen field and colour each vertex by its nearest atom."""
    from scipy.spatial import cKDTree
    from skimage import measure

    xyz = np.asarray(xyz, float)
    radii = np.asarray(radii, float)
    if len(xyz) < 4:
        return SurfaceResult(Mesh.empty(), len(xyz), 0, spec.kind, spec.level)

    field, origin, step = _field(xyz, radii, spec.grid, spec.kind,
                                 spec.sigma_scale, spec.probe)
    level = spec.level if spec.kind == "gaussian" else 0.0
    level = float(np.clip(level, field.min() + 1e-6, field.max() - 1e-6))
    verts, faces, normals, _ = measure.marching_cubes(
        field, level=level, spacing=(step, step, step))
    verts = verts + origin
    # Marching cubes' normals point *down* the gradient; the field is high
    # inside, so they already point outwards. Flip would turn the surface
    # inside out and the lighting with it.
    nearest = cKDTree(xyz).query(verts, k=1)[1]
    vcolors = np.asarray(colors, np.float32)[nearest]
    mesh = Mesh(verts.astype(np.float32), normals.astype(np.float32),
                vcolors, faces.astype(np.int32).ravel())
    return SurfaceResult(mesh, len(xyz), int(field.size), spec.kind, level)


def mesh_edges(mesh: Mesh):
    """Unique triangle edges as ``(starts, ends, colors_a, colors_b)``.

    A wireframe of the surface rather than a second contour: the mesh finish
    and the solid finish are then the same geometry seen two ways, which is
    what "mesh" means in every other viewer.
    """
    tri = mesh.indices.reshape(-1, 3)
    e = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    e = np.sort(e, axis=1)
    e = np.unique(e, axis=0)
    return (mesh.positions[e[:, 0]], mesh.positions[e[:, 1]],
            mesh.colors[e[:, 0]], mesh.colors[e[:, 1]])


def surface_dots(mesh: Mesh, density: float = 0.8, seed: int = 0):
    """Points sampled over the surface, area-weighted, as ``(xyz, colors)``.

    Area-weighted so the dots are evenly spread over the surface rather than
    bunched where the triangles are small, which is where curvature is high —
    exactly the places a dot picture is read for.
    """
    tri = mesh.indices.reshape(-1, 3)
    if len(tri) == 0:
        return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.float32)
    p0, p1, p2 = (mesh.positions[tri[:, i]].astype(np.float64) for i in range(3))
    area = 0.5 * np.linalg.norm(np.cross(p1 - p0, p2 - p0), axis=1)
    total = float(area.sum())
    n = int(np.clip(total * density, 1, 4_000_000))
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(tri), size=n, p=area / max(total, 1e-9))
    u = rng.random(n)[:, None]
    v = rng.random(n)[:, None]
    over = (u + v > 1.0).ravel()
    u[over] = 1.0 - u[over]
    v[over] = 1.0 - v[over]
    pts = p0[pick] + u * (p1[pick] - p0[pick]) + v * (p2[pick] - p0[pick])
    cols = mesh.colors[tri[pick, 0]]
    return pts.astype(np.float32), cols.astype(np.float32)
