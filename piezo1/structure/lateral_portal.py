"""How wide the way out sideways is, measured rather than assumed.

The lateral pathway was a **truncation**: asked to model the route Liu et al.
2025 describe — in through the cap's lateral gates, out through the
intracellular portals — the conduction model dropped the slices above and below
the two curated constrictions and used the pore's own radius at the cut as the
mouth. That makes every lateral current an upper bound, and it makes the
lateral route unable to refuse anything: a channel whose side openings are
sealed is scored on the stretch between them, which is the stretch that was
open to begin with.

So this measures the opening. The quantity is **the widest bottleneck along any
path from the axis to bulk solvent within a band of heights**: the largest
sphere that can be carried out sideways. It is found by binary search on the
sphere's radius, with a flood fill at each trial deciding whether a path of
that clearance exists at all, so the answer is a property of the whole
three-dimensional opening rather than of one direction through it.

**What it is not.** It is not a free-energy barrier and says nothing about
dehydration: a 3 Å aperture lined by hydrophobic residues may still be dry, and
that is what the wetting model is for. It is a steric ceiling — nothing wider
than this gets out this way — and the resolution of the entry bounds it, since
an unresolved loop is an opening this search walks straight through. Both
caveats travel with the result and are printed wherever it is shown.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from ..parameters import PARAMETERS as _P

__all__ = ["PortalAperture", "aperture_through", "portal_aperture"]

#: How far from the axis counts as "out", Angstrom, by default. Callers
#: normally derive it from the wall they are asking about — see
#: :func:`piezo1.analysis.portals.side_portals`, which sets it from the radial
#: extent of the residues bounding each opening. The default is a vestibule
#: wall's own scale, NOT the edge of the protein: PIEZO1's blades reach 103-119
#: A from the axis on the entries measured here, and a search allowed to run
#: that far leaves between blade helices and reports a blade residue as the
#: lining of the cap gate.


@dataclass(frozen=True)
class PortalAperture:
    """The widest sphere that can leave the axis sideways in one band."""

    #: Radius in Angstrom of the widest sphere with a path out. 0.0 when none.
    radius: float
    #: The band searched, as heights along the axis relative to its point.
    band: tuple[float, float] = (0.0, 0.0)
    #: Where the path is tightest: height along the axis, and the azimuth in
    #: degrees measured in the frame the axis defines — which is not the world
    #: frame, so for drawing or comparing directions use ``heading``.
    height: float = float("nan")
    azimuth: float = float("nan")
    #: The tightest point's outward direction in world coordinates, as a unit
    #: vector perpendicular to the axis. Zeros when nothing was measured.
    heading: tuple = (0.0, 0.0, 0.0)
    #: Residue numbers whose atoms touch the sphere at its tightest point.
    #: Read this: a number belonging to another part of the protein means the
    #: path left somewhere other than the opening that was asked about.
    lining: tuple = ()
    grid_step: float = 0.0
    bulk_radius: float = 0.0
    #: Why no measurement could be made, when none could.
    refused: str = ""
    notes: tuple = field(default_factory=tuple)

    @property
    def open_to_bulk(self) -> bool:
        return self.radius > 0.0 and not self.refused

    def passes(self, ion_radius_a: float) -> bool:
        """Whether a sphere of this radius has a way out. Steric only."""
        return self.open_to_bulk and self.radius >= ion_radius_a

    def caveat(self) -> str:
        return (f"a STERIC ceiling, not a barrier: nothing wider than this "
                f"leaves sideways in this band, and whether anything does "
                f"depends on wetting and on charge, which this does not "
                f"measure. \"Out\" means {self.bulk_radius:.0f} A from the "
                f"axis, past the wall these residues line, not bulk water: at "
                f"heights inside the membrane the space beyond that wall is "
                f"lipid. An unresolved loop is an opening this search walks "
                f"through, so a poorly resolved entry reports too wide.")

    def summary(self) -> str:
        if self.refused:
            return f"lateral aperture refused: {self.refused}"
        if not self.open_to_bulk:
            return (f"no path out sideways between z = {self.band[0]:.1f} and "
                    f"{self.band[1]:.1f} A wider than "
                    f"{self.grid_step:.2f} A, the grid step")
        lining = ", ".join(str(r) for r in self.lining[:6]) or "n/a"
        return (f"widest sphere out sideways {self.radius:.2f} A, tightest at "
                f"z = {self.height:.1f} A and azimuth {self.azimuth:.0f}°, "
                f"lined by {lining} (band z = {self.band[0]:.1f} to "
                f"{self.band[1]:.1f} A, grid {self.grid_step:.2f} A)")


def _frame(direction: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    direction = np.asarray(direction, dtype=float)
    direction = direction / np.linalg.norm(direction)
    seed = np.array([1.0, 0.0, 0.0])
    if abs(float(direction @ seed)) > 0.9:
        seed = np.array([0.0, 1.0, 0.0])
    e1 = np.cross(direction, seed)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(direction, e1)
    return direction, e1, e2


def _clearance_grid(points: np.ndarray, tree: cKDTree, radii: np.ndarray,
                    neighbours: int = 12) -> np.ndarray:
    """Distance from each point to the nearest atom *surface*.

    The Apollonius distance ``|p - c| - r`` over the ``neighbours`` nearest
    centres rather than over every atom: the atom whose surface is nearest is
    within the nearest twelve centres unless the radii differ by more than the
    gap between them, which for protein atoms (1.52-1.80 A) they never do.
    """
    distance, index = tree.query(points, k=min(neighbours, len(tree.data)),
                                 workers=-1)
    distance = np.atleast_2d(distance)
    index = np.atleast_2d(index)
    return (distance - radii[index]).min(axis=1)


def aperture_through(xyz: np.ndarray, radii: np.ndarray,
                     axis_point: np.ndarray, direction: np.ndarray,
                     z_lo: float, z_hi: float, *,
                     grid_step: float | None = None,
                     bulk_radius: float | None = None,
                     start_radius: float | None = None,
                     tolerance: float = 0.05,
                     ceiling: float | None = None) -> PortalAperture:
    """The widest sphere that can travel from the axis to bulk in a band.

    Binary search on the radius. At each trial the cells whose clearance
    clears it are flooded, and the trial succeeds when one connected region
    holds both a cell on the axis and a cell past ``bulk_radius``. A path
    exists for every radius below one that succeeds, so the search is sound:
    the free set only grows as the radius falls.
    """
    # Resolved here rather than in the signature, so an override takes effect
    # on the next call instead of being frozen at import — as pore_profile does.
    grid_step = _P.value("portal.grid_step") if grid_step is None else grid_step
    if bulk_radius is None:
        bulk_radius = _P.value("portal.wall_margin") + 15.0
    if start_radius is None:
        start_radius = _P.value("portal.start_radius")
    ceiling = _P.value("portal.ceiling") if ceiling is None else ceiling

    xyz = np.asarray(xyz, dtype=float)
    radii = np.asarray(radii, dtype=float)
    if len(xyz) < 10:
        return PortalAperture(0.0, (z_lo, z_hi),
                              refused=f"only {len(xyz)} atoms to measure against")
    if not (z_hi > z_lo):
        return PortalAperture(0.0, (z_lo, z_hi),
                              refused=f"empty band: z {z_lo:.1f} to {z_hi:.1f}")

    direction, e1, e2 = _frame(direction)
    axis_point = np.asarray(axis_point, dtype=float)

    reach = bulk_radius + 2.0 * grid_step
    ticks = np.arange(-reach, reach + grid_step * 0.5, grid_step)
    heights = np.arange(z_lo, z_hi + grid_step * 0.5, grid_step)
    u, v, w = np.meshgrid(ticks, ticks, heights, indexing="ij")
    flat = np.stack([u.ravel(), v.ravel(), w.ravel()], axis=1)
    points = (axis_point + flat[:, 0:1] * e1 + flat[:, 1:2] * e2
              + flat[:, 2:3] * direction)

    tree = cKDTree(xyz)
    clearance = _clearance_grid(points, tree, radii).reshape(u.shape)
    radial = np.sqrt(u ** 2 + v ** 2)
    on_axis = radial <= start_radius
    in_bulk = radial >= bulk_radius
    # The corners of a square grid reach further than `bulk_radius` in one
    # direction only; excluding them keeps "out" a cylinder, not a box.
    in_bulk &= radial <= reach

    def reaches(threshold: float) -> np.ndarray | None:
        """The free cells of a region joining the axis to bulk, or None."""
        free = clearance >= threshold
        if not (free & on_axis).any() or not (free & in_bulk).any():
            return None
        labels, _count = ndimage.label(free, structure=np.ones((3, 3, 3)))
        axis_labels = set(np.unique(labels[free & on_axis])) - {0}
        bulk_labels = set(np.unique(labels[free & in_bulk])) - {0}
        shared = axis_labels & bulk_labels
        if not shared:
            return None
        return np.isin(labels, list(shared)) & free

    if reaches(grid_step) is None:
        return PortalAperture(0.0, (z_lo, z_hi), grid_step=grid_step,
                              bulk_radius=bulk_radius,
                              notes=("no path at the grid step itself",))

    low, high = grid_step, ceiling
    if reaches(high) is not None:
        low = high                       # wide open; report the ceiling
    else:
        while high - low > tolerance:
            middle = 0.5 * (low + high)
            if reaches(middle) is not None:
                low = middle
            else:
                high = middle

    region = reaches(low)
    assert region is not None
    # Where the path is tightest: the pinch between the two sides, not simply
    # the narrowest cell of the winning region. The region includes the whole
    # outside of the protein, whose surface cells are as tight as the opening
    # and thousands of times more numerous, so "narrowest cell" reports an
    # arbitrary patch of surface — on the calibration shell it named a point
    # 194 degrees from the only hole. At a radius the path cannot take, the
    # axis side and the bulk side fall into separate regions; the choke point
    # is the cell of the passable region that is closest to BOTH.
    blocked = clearance >= min(low + tolerance * 2.0, ceiling)
    labels, _count = ndimage.label(blocked, structure=np.ones((3, 3, 3)))
    axis_side = np.isin(labels, list(set(np.unique(labels[blocked & on_axis]))
                                     - {0})) if (blocked & on_axis).any() else on_axis
    bulk_side = np.isin(labels, list(set(np.unique(labels[blocked & in_bulk]))
                                     - {0})) if (blocked & in_bulk).any() else in_bulk
    to_axis = ndimage.distance_transform_edt(~axis_side)
    to_bulk = ndimage.distance_transform_edt(~bulk_side)
    pinch = np.where(region, to_axis + to_bulk, np.inf)
    candidate = int(np.argmin(pinch))
    i, j, k = np.unravel_index(candidate, radial.shape)
    spot = (axis_point + float(u[i, j, k]) * e1 + float(v[i, j, k]) * e2
            + float(w[i, j, k]) * direction)
    near = tree.query_ball_point(spot, low + 2.0)
    lining = tuple(sorted({int(n) for n in near})) if near else ()
    azimuth = float(np.degrees(np.arctan2(float(v[i, j, k]),
                                          float(u[i, j, k]))) % 360.0)
    outward = float(u[i, j, k]) * e1 + float(v[i, j, k]) * e2
    length = float(np.linalg.norm(outward))
    heading = tuple(outward / length) if length > 1e-9 else (0.0, 0.0, 0.0)
    return PortalAperture(radius=float(low), band=(float(z_lo), float(z_hi)),
                          height=float(w[i, j, k]), azimuth=azimuth,
                          heading=heading,
                          lining=lining, grid_step=grid_step,
                          bulk_radius=bulk_radius)


def portal_aperture(structure, axis, z_lo: float, z_hi: float,
                    protein_only: bool = True, **kwargs) -> PortalAperture:
    """:func:`aperture_through` for a structure, with residue numbers in it.

    Ligands and lipids are excluded by default, for the reason the pore
    profiler excludes them: a lipid acyl chain across the portal would be
    reported as the protein closing it.
    """
    from .pore import _pore_atoms

    mask = _pore_atoms(structure, protein_only)
    result = aperture_through(structure.xyz[mask], structure.vdw_radii()[mask],
                              axis.point, axis.direction, z_lo, z_hi, **kwargs)
    if not result.lining:
        return result
    numbers = structure.res_seq[mask]
    residues = tuple(sorted({int(numbers[i]) for i in result.lining
                             if i < len(numbers)}))
    return PortalAperture(**{**result.__dict__, "lining": residues})
