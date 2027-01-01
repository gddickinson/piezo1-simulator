"""Pore-radius profiling along the ion conduction pathway.

Answers the question a viewer cannot: *is this structure open?* At each height
along the three-fold axis we find the largest sphere that fits in the pore
without overlapping any atom — the same quantity HOLE and CHAP report — and the
narrowest such sphere is the gate.

HOLE itself is not usable here: it has no Apple-Silicon build, and
MDAnalysis's ``hole2`` wrapper is an empty stub as of 2.10. This module is a
self-contained numpy implementation.

**The leash matters.** The clearance function has no interior maximum: a probe
free to wander leaves the pore sideways and grows without bound (unconstrained,
on real PIEZO1 coordinates, it escapes to R ≈ 6188 Å — it has found the bulk
solvent outside the protein, which is a true maximum and a useless answer). The
probe centre is therefore tethered within ``leash`` Å of the axis, which is
what makes the profile mean "radius of *the pore*".
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.spatial import cKDTree

from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from .superpose import SymmetryAxis

__all__ = ["PoreProfile", "pore_profile", "PoreSlice", "radius_at"]

#: How far below the true largest sphere a reported radius may fall, Angstrom.
#: Numerical, not scientific: a tenth of the last digit the viewer prints.
SEARCH_TOLERANCE = 0.001


@dataclass
class PoreSlice:
    z: float                  # height along the axis, Angstrom
    radius: float             # largest fitting sphere radius, Angstrom
    center: np.ndarray        # probe centre in world coordinates
    lining: tuple[int, ...] = ()      # residue numbers touching the probe
    lining_names: tuple[str, ...] = ()   # parallel to `lining`, same order


@dataclass
class PoreProfile:
    """Radius as a function of position along the conduction axis."""

    z: np.ndarray
    radius: np.ndarray
    centers: np.ndarray
    slices: list[PoreSlice] = field(default_factory=list)
    axis: SymmetryAxis | None = None
    meta: dict = field(default_factory=dict)

    # ------------------------------------------------------------- summary

    @property
    def bottleneck_index(self) -> int:
        return int(np.argmin(self.radius))

    @property
    def bottleneck_radius(self) -> float:
        return float(self.radius.min())

    @property
    def bottleneck_z(self) -> float:
        return float(self.z[self.bottleneck_index])

    def bottleneck_lining(self) -> tuple[int, ...]:
        return self.slices[self.bottleneck_index].lining if self.slices else ()

    def constrictions(self, threshold: float | None = None,
                      min_separation: float = 5.0) -> list[PoreSlice]:
        """Local minima narrower than ``threshold`` Å, i.e. candidate gates.

        ``threshold`` resolves from the registry at call time when not given,
        so an override takes effect on the next call rather than at import.

        3.0 Å is the conventional cut: a sphere of that radius is roughly a
        hydrated ion, so anything narrower is a barrier to permeation.
        """
        if threshold is None:
            threshold = _P.value("pore.constriction_threshold")
        out: list[PoreSlice] = []
        r = self.radius
        for i in range(1, len(r) - 1):
            if r[i] <= r[i - 1] and r[i] <= r[i + 1] and r[i] < threshold:
                if out and abs(self.z[i] - out[-1].z) < min_separation:
                    if r[i] < out[-1].radius:
                        out[-1] = self.slices[i]
                    continue
                out.append(self.slices[i])
        return out

    def is_conductive(self, ion_radius: float | None = None) -> bool:
        """Whether a dehydrated cation could pass the narrowest point.

        1.6 Å is roughly the Pauling radius of a hydrated-then-partly-stripped
        Na+/K+; this is a coarse indicator, not a permeation calculation.
        Resolved at call time, so an override applies to the next call.
        """
        if ion_radius is None:
            ion_radius = _P.value("pore.ion_radius")
        return self.bottleneck_radius >= ion_radius

    def summary(self) -> str:
        lining = ", ".join(str(r) for r in self.bottleneck_lining()[:6])
        return (f"bottleneck {self.bottleneck_radius:.2f} A at z = "
                f"{self.bottleneck_z:.1f} A, lined by {lining or 'n/a'}")


# --------------------------------------------------------------------------
# Core computation
# --------------------------------------------------------------------------

def _clearance(point: np.ndarray, tree: cKDTree, radii: np.ndarray,
               search: float) -> tuple[float, np.ndarray]:
    """Distance from ``point`` to the nearest atom *surface*.

    Returns ``(clearance, indices_of_touching_atoms)``. The Apollonius
    (additively weighted) distance is ``|p - c_i| - r_i``, so atoms of
    different size are handled correctly rather than by a single probe radius.
    """
    idx = tree.query_ball_point(point, search)
    if not idx:
        return search, np.zeros(0, dtype=int)
    idx = np.asarray(idx)
    d = np.linalg.norm(tree.data[idx] - point, axis=1) - radii[idx]
    best = float(d.min())
    touching = idx[d < best + 0.6]
    return best, touching


def _optimise_slice(z: float, axis_point: np.ndarray, e1: np.ndarray,
                    e2: np.ndarray, direction: np.ndarray, tree: cKDTree,
                    radii: np.ndarray, leash: float, search: float,
                    tolerance: float = SEARCH_TOLERANCE
                    ) -> tuple[float, np.ndarray, np.ndarray]:
    """Largest fitting sphere in one plane, with the probe tethered to the axis.

    Branch and bound, so the answer is the global maximum to ``tolerance``.
    Moving the probe by x changes its clearance by at most x, so a square
    whose centre has clearance v holds nothing better than v plus its
    half-diagonal. Squares that cannot beat the best point so far are dropped
    and the rest are quartered. A local search is not enough: the clearance
    has a ridge wherever the nearest atom changes, and stepping along fixed
    directions stalls on it.
    """
    origin = axis_point + direction * z
    near = np.asarray(tree.query_ball_point(origin, leash + search), dtype=int)
    if not len(near):
        return search, origin, np.zeros(0, dtype=int)

    # No point on the leash clears more than the axis does plus the leash, so
    # an atom further off than that can never be the one that limits it.
    gap = np.linalg.norm(tree.data[near] - origin, axis=1) - radii[near]
    near = near[gap <= gap.min() + 2.0 * leash]
    rel = tree.data[near] - origin
    atoms = np.stack([rel @ e1, rel @ e2], axis=1)
    height2 = (rel @ direction) ** 2
    r = radii[near]

    def clearance(points: np.ndarray) -> np.ndarray:
        flat2 = ((points[:, None, :] - atoms[None, :, :]) ** 2).sum(axis=2)
        return np.minimum((np.sqrt(flat2 + height2) - r).min(axis=1), search)

    half = leash / 8.0
    ticks = np.arange(-leash + half, leash, 2.0 * half)
    cells = np.stack(np.meshgrid(ticks, ticks), axis=-1).reshape(-1, 2)
    quarters = np.array([[-1, -1], [-1, 1], [1, -1], [1, 1]], dtype=float)
    best_val, best_off = float(clearance(np.zeros((1, 2)))[0]), np.zeros(2)
    while len(cells):
        # A square straddling the leash is judged at the nearest allowed
        # point, which is no further from its allowed part than its centre is.
        norm = np.linalg.norm(cells, axis=1)
        reach = half * np.sqrt(2.0)
        inside = norm <= leash + reach
        cells, norm = cells[inside], norm[inside]
        if not len(cells):
            break
        points = cells * np.minimum(1.0, leash / np.maximum(norm, 1e-12))[:, None]
        values = clearance(points)
        i = int(np.argmax(values))
        if values[i] > best_val:
            best_val, best_off = float(values[i]), points[i]
        cells = cells[values + reach > best_val + tolerance]
        half *= 0.5
        cells = (cells[:, None, :] + half * quarters).reshape(-1, 2)

    centre = origin + best_off[0] * e1 + best_off[1] * e2
    _, touching = _clearance(centre, tree, radii, search)
    return max(best_val, 0.0), centre, touching


def _frame(axis: SymmetryAxis) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The axis direction and two unit vectors perpendicular to it."""
    direction = axis.direction / np.linalg.norm(axis.direction)
    tmp = np.array([0.0, 0.0, 1.0])
    if abs(np.dot(tmp, direction)) > 0.9:
        tmp = np.array([0.0, 1.0, 0.0])
    e1 = np.cross(direction, tmp)
    e1 /= np.linalg.norm(e1)
    return direction, e1, np.cross(direction, e1)


def _pore_atoms(structure: Structure, protein_only: bool) -> np.ndarray:
    if not protein_only:
        return np.ones(structure.n_atoms, dtype=bool)
    return structure.mask_protein() & ~structure.hetero


def radius_at(structure: Structure, profile: PoreProfile, heights) -> np.ndarray:
    """Pore radius at exactly these heights, whatever slices ``profile`` has.

    Uses the profile's own axis, leash and atoms, so a height that is also a
    slice returns that slice's radius.
    """
    mask = _pore_atoms(structure, profile.meta["protein_only"])
    tree = cKDTree(structure.xyz[mask].astype(np.float64))
    radii = structure.vdw_radii()[mask].astype(np.float64)
    direction, e1, e2 = _frame(profile.axis)
    return np.array([
        _optimise_slice(float(z), profile.axis.point, e1, e2, direction, tree,
                        radii, profile.meta["leash"], profile.meta["search"])[0]
        for z in np.atleast_1d(heights)], dtype=float)


def pore_profile(structure: Structure, axis: SymmetryAxis,
                 z_min: float | None = None, z_max: float | None = None,
                 step: float | None = None, leash: float | None = None,
                 search: float | None = None, protein_only: bool = True,
                 offset: float = 0.0) -> PoreProfile:
    """Compute the pore-radius profile of a channel about its symmetry axis.

    Parameters
    ----------
    structure:
        The model. Ligands and lipids are excluded by default: a lipid acyl
        chain lying in the vestibule would otherwise be reported as a
        constriction of the protein.
    axis:
        The conduction axis, normally from
        :func:`piezo1.structure.superpose.detect_c3_axis`.
    z_min, z_max:
        Range along the axis, relative to ``axis.point``. Defaults span the
        atoms lying within ``leash`` of the axis.
    step:
        Slice spacing in Angstrom.
    leash:
        Maximum distance of the probe centre from the axis. See the module
        docstring — without this the answer is meaningless.
    offset:
        Shifts every slice along the axis, in Angstrom, without changing the
        range the profile covers. For checking that an answer does not depend
        on where the slices fall.
    """
    # Resolved here rather than in the signature, so an override takes effect
    # on the next call instead of being frozen at import.
    if step is None:
        step = _P.value("pore.step")
    if leash is None:
        leash = _P.value("pore.leash")
    if search is None:
        search = _P.value("pore.search")

    mask = _pore_atoms(structure, protein_only)
    xyz = structure.xyz[mask].astype(np.float64)
    radii = structure.vdw_radii()[mask].astype(np.float64)
    res_seq = structure.res_seq[mask]
    res_name = structure.res_name[mask]
    if len(xyz) < 100:
        raise ValueError("too few atoms to profile a pore")

    tree = cKDTree(xyz)
    direction, e1, e2 = _frame(axis)

    proj = axis.project(xyz)
    radial = axis.radial(xyz)
    near = radial < leash + 12.0
    if z_min is None:
        z_min = float(np.percentile(proj[near], 1)) if near.any() else float(proj.min())
    if z_max is None:
        z_max = float(np.percentile(proj[near], 99)) if near.any() else float(proj.max())

    zs = np.arange(z_min + offset, z_max + step * 0.5, step)
    radius = np.zeros(len(zs))
    centers = np.zeros((len(zs), 3))
    slices: list[PoreSlice] = []

    for i, z in enumerate(zs):
        r, c, touching = _optimise_slice(z, axis.point, e1, e2, direction,
                                         tree, radii, leash, search)
        radius[i] = r
        centers[i] = c
        # Numbers and names must come out of the SAME de-duplication, or they
        # are not parallel and every consumer that zips them mislabels the
        # pore. They were two independently sorted sets until Round 84c: on
        # 8YEZ that reported the worst dewetted residue as GLU2510 when it is
        # PRO2510, and on 11YE as LEU2427 when it is ILE2296 — a different
        # residue, not just a different name. `zip` also truncates to the
        # shorter tuple, so a slice touching three residues that share a name
        # contributed one lining point instead of three.
        if len(touching):
            unique, first = np.unique(res_seq[touching], return_index=True)
            lining_res = tuple(int(v) for v in unique)
            lining_nm = tuple(str(v) for v in res_name[touching][first])
        else:
            lining_res, lining_nm = (), ()
        slices.append(PoreSlice(z=float(z), radius=float(r), center=c,
                                lining=lining_res, lining_names=lining_nm))

    return PoreProfile(z=zs, radius=radius, centers=centers, slices=slices,
                       axis=axis,
                       meta={"leash": leash, "step": step, "search": search,
                             "z_range": (z_min, z_max),
                             "n_atoms": int(len(xyz)),
                             "protein_only": protein_only,
                             "note": ("Radius is the largest sphere fitting "
                                      "without overlapping any van der Waals "
                                      "surface, with the probe tethered within "
                                      f"{leash} A of the axis.")})
