"""A sealed shell refuses, a 5.14 A hole reads 5.01 A, and PIEZO1 reads 3.3-6.2 A.

The aperture search is a checking instrument — it is what lets the lateral
conduction route say no — so it is calibrated here on geometry whose answer is
known without it: a sphere of atoms tiled at 2 A spacing, with a circular hole
of a radius trigonometry gives. The instrument must report that hole to within
the grid step, must report nothing at all when the hole is closed, and must
give the same answer at 0.5 and 1.0 A grids.

Measured on the deposited entries, the widest sphere that can leave the cap
vestibule sideways is 4.27 A on 8YEZ, 6.16 A on 8IXO, 3.34 A on 7WLT and
3.43 A on 7WLU; for the intracellular portals, 3.34, 4.57, 3.43 and 5.36 A.
Every one of those passes the 1.5 A radius of a water molecule, so on these
four entries the openings refuse nothing: the lateral route's permissiveness
comes from the truncated axis, not from the portals.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.config import STRUCTURE_DIR
from piezo1.structure.lateral_portal import PortalAperture, aperture_through

#: The tiled sphere's radius and the atom radius used throughout, Angstrom.
SHELL_RADIUS, ATOM_RADIUS, SPACING = 20.0, 1.7, 2.0

AXIS_POINT = np.zeros(3)
AXIS_DIRECTION = np.array([0.0, 0.0, 1.0])


def tiled_shell(hole_deg: float | None = None):
    """Atoms on a sphere, optionally with a circular hole facing +x.

    A Fibonacci lattice, so the spacing is even and the hole's rim is not an
    artefact of where a grid's rows happen to fall. The hole is every atom
    within ``hole_deg`` of the +x direction, whose rim therefore lies on a
    circle of radius ``R sin(hole_deg)`` — the known answer, less the atom
    radius, because the sphere that passes must clear the atoms' surfaces.
    That circle is where the rim would be on a continuous sphere; on a lattice
    of 2 A spacing the nearest retained atom sits up to a spacing either side
    of it, which is why the tolerance below is the grid step rather than zero
    (the 15° hole measures 3.61 A against 3.48 A from the formula).
    """
    count = int(4.0 * np.pi * SHELL_RADIUS ** 2 / SPACING ** 2)
    index = np.arange(count) + 0.5
    polar = np.arccos(1.0 - 2.0 * index / count)
    azimuth = np.pi * (1.0 + 5.0 ** 0.5) * index
    xyz = SHELL_RADIUS * np.stack([np.sin(polar) * np.cos(azimuth),
                                   np.sin(polar) * np.sin(azimuth),
                                   np.cos(polar)], axis=1)
    if hole_deg is not None:
        off_axis = np.degrees(np.arccos(np.clip(xyz[:, 0] / SHELL_RADIUS,
                                                -1.0, 1.0)))
        xyz = xyz[off_axis > hole_deg]
    return xyz, np.full(len(xyz), ATOM_RADIUS)


def expected_radius(hole_deg: float) -> float:
    return SHELL_RADIUS * np.sin(np.radians(hole_deg)) - ATOM_RADIUS


def measure(hole_deg, **kwargs) -> PortalAperture:
    xyz, radii = tiled_shell(hole_deg)
    return aperture_through(xyz, radii, AXIS_POINT, AXIS_DIRECTION, -6.0, 6.0,
                            bulk_radius=SHELL_RADIUS + 6.0, **kwargs)


# ----------------------------------------------------------- calibration


def test_a_sealed_shell_reports_no_way_out():
    """The instrument can say no, which is the whole point of adding it."""
    result = measure(None)
    assert result.radius == 0.0
    assert not result.open_to_bulk
    assert not result.passes(1.0)
    assert "no path" in result.summary()


@pytest.mark.parametrize("hole_deg", [10.0, 15.0, 20.0, 30.0])
def test_a_hole_of_known_radius_is_measured_to_within_the_grid_step(hole_deg):
    result = measure(hole_deg)
    expected = expected_radius(hole_deg)
    assert abs(result.radius - expected) <= result.grid_step, (
        f"{hole_deg}° hole: measured {result.radius:.2f} A against "
        f"{expected:.2f} A from trigonometry")


def test_the_answer_does_not_depend_on_the_grid():
    fine = measure(20.0, grid_step=0.5).radius
    coarse = measure(20.0, grid_step=1.0).radius
    assert abs(fine - coarse) < 0.2, (fine, coarse)


def test_a_hole_too_small_for_the_sphere_is_refused_not_squeezed():
    """A 5° hole is 0.04 A of clearance: below the grid, so: no path."""
    assert measure(5.0).radius == 0.0


def test_the_opening_is_reported_where_it_is():
    """The reported heading points at the hole, which faces +x.

    Not the azimuth: that is measured in the frame the axis defines, whose
    first basis vector here is +y, so the hole sits at 270° in it. A caller
    comparing directions or drawing one wants ``heading``, in world
    coordinates, which is why it exists.
    """
    result = measure(20.0)
    assert float(np.dot(result.heading, [1.0, 0.0, 0.0])) > 0.95, (
        f"heading {result.heading} does not point at the hole")
    assert abs(result.height) < 2.0


def test_a_band_with_no_atoms_to_measure_against_is_refused():
    thin = aperture_through(np.zeros((3, 3)), np.full(3, 1.7), AXIS_POINT,
                            AXIS_DIRECTION, -6.0, 6.0)
    assert "atoms" in thin.refused
    empty = aperture_through(*tiled_shell(20.0), AXIS_POINT, AXIS_DIRECTION,
                             6.0, 6.0)
    assert "empty band" in empty.refused


def test_the_caveat_names_what_the_number_is_not():
    result = measure(20.0)
    for word in ("STERIC", "wetting", "lipid", "unresolved"):
        assert word in result.caveat()


# ------------------------------------------------------- the measurement


ENTRIES = {"8YEZ": (4.27, 3.34), "8IXO": (6.16, 4.57),
           "7WLT": (3.34, 3.43), "7WLU": (3.43, 5.36)}


@pytest.mark.parametrize("pdb,expected", sorted(ENTRIES.items()))
def test_the_side_openings_of_each_entry(pdb, expected):
    from piezo1.analysis.portals import side_portals
    from piezo1.core.structure import Structure

    path = STRUCTURE_DIR / f"{pdb}.cif"
    if not path.exists():
        pytest.skip(f"{pdb} not downloaded — run python -m piezo1.io.fetch")
    portals = side_portals(Structure.from_file(path))
    assert not portals.refused, portals.refused
    assert portals.entry.radius == pytest.approx(expected[0], abs=0.1)
    assert portals.exit.radius == pytest.approx(expected[1], abs=0.1)


@pytest.mark.parametrize("pdb", sorted(ENTRIES))
def test_each_path_leaves_through_the_wall_it_was_asked_about(pdb):
    """The lining says where the sphere left: cap residues, then CTD residues.

    A blade residue here would mean the search escaped between blade helices
    instead of through the opening — which is what it did until the exit
    radius was tied to the wall being crossed.
    """
    from piezo1.analysis.portals import side_portals
    from piezo1.core.structure import Structure

    path = STRUCTURE_DIR / f"{pdb}.cif"
    if not path.exists():
        pytest.skip(f"{pdb} not downloaded — run python -m piezo1.io.fetch")
    portals = side_portals(Structure.from_file(path))
    lowest = min(portals.entry.lining + portals.exit.lining)
    assert lowest > 2000, (
        f"{pdb}: the tightest point is lined by residue {lowest}, which is in "
        f"a blade, not in the cap or the CTD")


def test_a_band_is_bounded_by_its_residues_and_leaves_room_for_the_mouth():
    """The band spans the bounding residues plus the padding, and no more.

    Checked against the residues' own heights, measured independently here:
    on 8YEZ the cap gate and its loops occupy z = 17.5 to 32.5 A, so the band
    is 13.5 to 36.5 A at the registered 4 A padding, and the exit radius is
    the residues' own radial extent plus the registered 12 A margin.
    """
    import numpy as np

    from piezo1.analysis.portals import ENTRY_GROUPS, band_geometry
    from piezo1.core.structure import Structure
    from piezo1.parameters import PARAMETERS
    from piezo1.structure.protomers import protomer_blocks
    from piezo1.structure.superpose import detect_c3_axis

    path = STRUCTURE_DIR / "8YEZ.cif"
    if not path.exists():
        pytest.skip("8YEZ not downloaded — run python -m piezo1.io.fetch")
    structure = Structure.from_file(path)
    blocks, _chains = protomer_blocks(structure)
    axis = detect_c3_axis(blocks)

    pad = PARAMETERS.value("portal.band_pad")
    margin = PARAMETERS.value("portal.wall_margin")
    z_lo, z_hi, exit_radius = band_geometry(structure, axis, ENTRY_GROUPS,
                                            "human")
    numbers = [2316, 2317, 2318, 2319, 2310, 2312, 2366, 2367]
    mask = np.isin(structure.res_seq, numbers)
    xyz = structure.xyz[mask].astype(float)
    heights = axis.project(xyz)
    assert z_lo == pytest.approx(heights.min() - pad, abs=0.01)
    assert z_hi == pytest.approx(heights.max() + pad, abs=0.01)
    assert exit_radius == pytest.approx(axis.radial(xyz).max() + margin,
                                        abs=0.01)
    assert (z_lo, z_hi) == pytest.approx((13.5, 36.5), abs=0.6)
    assert band_geometry(structure, axis, ("no_such_group",), "human") is None


def test_the_openings_pass_a_water_on_every_entry():
    """The null result, with its numbers: no entry is refused on sterics."""
    from piezo1.analysis.hydration import WATER_RADIUS_NM

    water = WATER_RADIUS_NM * 10.0
    narrowest = min(min(pair) for pair in ENTRIES.values())
    assert narrowest > water, (narrowest, water)
    assert narrowest == 3.34
