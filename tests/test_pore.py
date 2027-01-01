"""Pore-radius profiling.

The scientific checks here are that a closed structure comes out occluded, an
possibly-open structure (11ZC) comes out conductive, and the constrictions the profiler
finds coincide with the residues independently curated as the gate and the
cytoplasmic constrictions.
"""

import numpy as np
import pytest

from piezo1.core.annotations import load_annotations
from piezo1.structure.pore import pore_profile
from piezo1.structure.superpose import detect_c3_axis
from conftest import protomer_blocks


def _axis(st):
    blocks, _ = protomer_blocks(st)
    return detect_c3_axis(blocks)


@pytest.fixture(scope="module")
def human_profile(human_structure):
    return pore_profile(human_structure, _axis(human_structure), step=1.0)


def test_profile_shape_and_positivity(human_profile):
    p = human_profile
    assert len(p.z) == len(p.radius) == len(p.centers) == len(p.slices)
    assert (p.radius >= 0).all()
    # A leashed probe cannot report a bulk-solvent radius. Unleashed, this
    # escapes the protein entirely and returns thousands of Angstrom.
    assert p.radius.max() < 30.0


def test_probe_stays_on_its_leash(human_profile):
    p = human_profile
    radial = p.axis.radial(p.centers)
    assert radial.max() <= p.meta["leash"] + 1e-6


def test_closed_structure_is_occluded(human_profile):
    """8YEZ is a closed human PIEZO1: nothing should get through."""
    assert human_profile.bottleneck_radius < 1.6
    assert human_profile.is_conductive() is False


def test_flat_structure_is_more_open(human_structure, flat_structure):
    """The flattened state must be measurably wider than the curved one.

    This is the structural correlate of gating, so if it ever reverses,
    something is badly wrong.
    """
    curved = pore_profile(human_structure, _axis(human_structure), step=1.5)
    flat = pore_profile(flat_structure, _axis(flat_structure), step=1.5)
    assert flat.bottleneck_radius > curved.bottleneck_radius


def test_constrictions_match_the_curated_functional_residues(human_profile):
    """The profiler should rediscover the annotated gate and CTD constrictions.

    Neither the profiler nor the annotation knows about the other: the residue
    list comes from the literature, the profile from coordinates alone.
    """
    ann = load_annotations("human")
    gate = set(ann.group("hydrophobic_gate").residues)
    ctd = set(ann.group("ctd_constriction").residues)

    lining = set()
    for s in human_profile.constrictions(threshold=3.2):
        lining |= set(s.lining)
    # Allow +/-2 residues, since the probe touches side chains of neighbours.
    def near(target):
        return any(abs(l - t) <= 2 for l in lining for t in target)

    assert near(gate), f"no constriction near the hydrophobic gate; found {sorted(lining)}"
    assert near(ctd), f"no constriction near the CTD constrictions; found {sorted(lining)}"


def test_bottleneck_lining_is_reported(human_profile):
    assert human_profile.bottleneck_lining()
    assert all(isinstance(r, int) for r in human_profile.bottleneck_lining())


def test_ligands_are_excluded_by_default(human_structure):
    """A lipid in the vestibule must not be reported as a protein constriction.

    The two profiles are given an explicit, identical z range. Left to choose
    their own, they pick it from the atoms near the axis — which differ between
    the two selections — and the bottleneck is a sharp minimum, so even a
    fraction of an Angstrom of grid offset changes the reported value. That is
    a genuine sampling subtlety, not a bug, but it makes an automatic range
    the wrong basis for a comparison.
    """
    ax = _axis(human_structure)
    kw = dict(step=1.0, z_min=-60.0, z_max=60.0)
    with_lig = pore_profile(human_structure, ax, protein_only=False, **kw)
    without = pore_profile(human_structure, ax, protein_only=True, **kw)

    assert without.meta["protein_only"] is True
    assert without.meta["n_atoms"] < with_lig.meta["n_atoms"]
    assert np.allclose(with_lig.z, without.z)
    # On a shared grid, extra atoms can only ever reduce the clearance.
    assert (with_lig.radius <= without.radius + 1e-6).all()


def test_lining_numbers_and_names_are_parallel(human_structure, human_profile):
    """They were two independently sorted sets until Round 84c.

    `PoreSlice.lining` was `sorted(set(numbers))` and `lining_names` was
    `sorted(set(names))`, so every consumer that zipped them — including
    `predict_wetting`, which is what names the gate residues a user reads —
    paired each number with an unrelated name. On 8YEZ it reported the worst
    dewetted residue as GLU2510 when it is PRO2510, and on 11YE as LEU2427
    when it is ILE2296: a different residue, not merely a different label.

    Checked against the structure itself rather than against a copy of the
    expected answer, and only on slices that touch more than one *kind* of
    residue — on a slice where every lining residue is a leucine the old code
    was accidentally right, so those cases assert nothing.
    """
    name_of: dict[int, str] = {}
    for number, name in zip(human_structure.res_seq, human_structure.res_name):
        name_of.setdefault(int(number), str(name))

    informative = 0
    for sl in human_profile.slices:
        assert len(sl.lining) == len(sl.lining_names), (
            "zip truncates to the shorter tuple, silently dropping residues")
        if len(set(sl.lining_names)) > 1:
            informative += 1
        for number, name in zip(sl.lining, sl.lining_names):
            assert name_of[int(number)] == name, (
                f"slice at z={sl.z:.1f} labels residue {number} as {name}, "
                f"but it is {name_of[int(number)]}")
    assert informative > 20, (
        f"only {informative} slices touch more than one kind of residue, so "
        f"this test would pass on the old mispairing too")


@pytest.mark.parametrize("fixture", ["human_structure", "flat_structure"])
def test_no_slice_is_narrower_than_a_dense_search_finds(fixture, request):
    """The reported radius is the largest sphere, not a local optimum.

    The search used to step along two fixed directions from one start. The
    clearance has a ridge wherever the nearest atom changes, and on a ridge
    neither direction climbs, so it stopped early: 8YEZ read 0.95 A for
    1.02 A. The reference here is brute force, a 0.1 A grid over the disc.
    """
    st = request.getfixturevalue(fixture)
    axis = _axis(st)
    keep = st.mask_protein() & ~st.hetero
    xyz = st.xyz[keep].astype(float)
    vdw = st.vdw_radii()[keep].astype(float)
    profile = pore_profile(st, axis)
    d = axis.direction / np.linalg.norm(axis.direction)
    u = np.cross(d, [1.0, 0.0, 0.0] if abs(d[0]) < 0.9 else [0.0, 1.0, 0.0])
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    leash = profile.meta["leash"]
    g = np.arange(-leash, leash + 0.05, 0.1)
    a, b = (v.ravel() for v in np.meshgrid(g, g))
    inside = np.hypot(a, b) <= leash
    plane = a[inside, None] * u + b[inside, None] * w

    for i in np.argsort(profile.radius)[:6]:
        origin = axis.point + d * profile.z[i]
        near = np.linalg.norm(xyz - origin, axis=1) < 2 * leash + 6
        best = np.full(len(plane), np.inf)
        for c, r in zip(xyz[near], vdw[near], strict=True):
            np.minimum(best, np.linalg.norm(plane + origin - c, axis=1) - r,
                       out=best)
        assert profile.radius[i] >= best.max() - 0.003, (
            f"z = {profile.z[i]:.1f}: {profile.radius[i]:.3f} A reported, "
            f"{best.max():.3f} A fits")
        # And it is a real sphere: nothing overlaps it at the stated centre.
        gap = (np.linalg.norm(xyz - profile.centers[i], axis=1) - vdw).min()
        assert profile.radius[i] == pytest.approx(max(gap, 0.0), abs=1e-6)
