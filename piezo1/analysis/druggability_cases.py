"""Constructed cavities whose answer is known without running the scorer.

An enclosed spherical cavity and an open convex patch under the *same* alpha
spheres: same volume exactly, so any separation between their scores is the
walls and not the size. They are built here, from arithmetic, because
``druggability.calibration`` and the tests both need them and neither may
borrow the detector's own output as the thing the detector is judged on.

Every builder takes residue and atom names, so the same geometry can be made
lined by leucines, by aspartates, or with backbone atoms only -- the
side-chain-free case the composition terms must refuse.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from .pockets import Pocket, _monte_carlo_volume

__all__ = ["CASE_RADIUS", "analytic_cavity", "analytic_surface_patch", "sphere_structure",
           "ball_pocket"]

#: Construction geometry of the test objects. These size a *test fixture*, not
#: a calculation; each is exempt in ``parameter_audit_exemptions`` with that
#: reason.
CASE_RADIUS = 6.0        # A, the ball of alpha spheres in calibration()
_WALL_GAP = 3.0          # A between the cavity's alpha spheres and the wall
_ATOM_SPACING = 2.4      # A between wall atoms
_SPHERE_SPACING = 2.0    # A between alpha-sphere centres
_SPHERE_RADIUS = 3.5     # A, each alpha sphere
_DOME_RADIUS = 14.0      # A, curvature of the convex patch
_DOME_HALF_ANGLE = 70.0  # degrees, angular extent of the patch


def sphere_structure(xyz, res_name="LEU", atom_name="CD1", name="analytic"
                     ) -> Structure:
    """One atom per residue, every atom carbon, so ``mask_protein`` takes all."""
    xyz = np.asarray(xyz, dtype=np.float32)
    n = len(xyz)
    return Structure(
        xyz=xyz, element=np.array(["C"] * n),
        res_name=np.array([res_name] * n), res_seq=np.arange(n, dtype=np.int64),
        chain=np.array(["A"] * n), atom_name=np.array([atom_name] * n),
        hetero=np.zeros(n, dtype=bool),
        b_factor=np.zeros(n, dtype=np.float32),
        occupancy=np.ones(n, dtype=np.float32),
        alt_loc=np.array([""] * n), entity=np.array(["1"] * n), name=name)


def _fibonacci(n: int) -> np.ndarray:
    i = np.arange(n) + 0.5
    phi = np.arccos(1.0 - 2.0 * i / n)
    theta = np.pi * (1.0 + 5.0 ** 0.5) * i
    return np.stack([np.cos(theta) * np.sin(phi), np.sin(theta) * np.sin(phi),
                     np.cos(phi)], axis=1)


def ball_pocket(radius: float, wall_xyz: np.ndarray) -> Pocket:
    """Alpha spheres filling a ball of ``radius`` at the origin, lined by the
    atoms of ``wall_xyz`` within the registered lining cutoff."""
    g = np.arange(-radius, radius + 1e-9, _SPHERE_SPACING)
    grid = np.stack(np.meshgrid(g, g, g), -1).reshape(-1, 3)
    centers = grid[np.linalg.norm(grid, axis=1) <= radius]
    radii = np.full(len(centers), _SPHERE_RADIUS)
    near = cKDTree(wall_xyz).query_ball_point(centers, _P.value("pockets.lining_cutoff"))
    atoms = np.unique(np.concatenate([np.asarray(n, int) for n in near if len(n)]))
    return Pocket(index=1, centers=centers, radii=radii,
                  residues=tuple(int(a) for a in atoms),
                  chains=("A",), atom_indices=atoms,
                  meta={"volume": _monte_carlo_volume(centers, radii)})


def analytic_cavity(radius: float, res_name: str = "LEU",
                    atom_name: str = "CD1"):
    """A ball of alpha spheres fully walled in by a shell of atoms."""
    r_wall = radius + _WALL_GAP
    n = int(4.0 * np.pi * r_wall ** 2 / _ATOM_SPACING ** 2)
    wall = _fibonacci(n) * r_wall
    return ball_pocket(radius, wall), sphere_structure(wall, res_name, atom_name,
                                                       "analytic_cavity")


def analytic_surface_patch(radius: float, res_name: str = "LEU",
                           atom_name: str = "CD1"):
    """The same ball of spheres resting on a convex dome of atoms, open above."""
    apex_z = -(radius + _WALL_GAP)
    centre = np.array([0.0, 0.0, apex_z - _DOME_RADIUS])
    # rejection-free: fibonacci points on a sphere, kept inside the cap
    pts = _fibonacci(int(4.0 * np.pi * _DOME_RADIUS ** 2 / _ATOM_SPACING ** 2))
    keep = pts[:, 2] >= np.cos(np.radians(_DOME_HALF_ANGLE))
    wall = centre + pts[keep] * _DOME_RADIUS
    return ball_pocket(radius, wall), sphere_structure(wall, res_name, atom_name,
                                                       "analytic_patch")
