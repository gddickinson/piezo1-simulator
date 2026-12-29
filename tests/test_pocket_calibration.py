"""Calibration of the cavity detector against a known ligand site.

The detector is the input to everything downstream, so it is judged first
against complexes this project cannot influence (none is a PIEZO). The
load-bearing tests are the ones that can fail: absurd settings, the detector as
shipped on indinavir's site, and a ligand moved off the protein.
"""

import copy

import numpy as np
import pytest

from piezo1.analysis import pocket_calibration as pc
from piezo1.analysis.pockets import Pocket
from piezo1.parameters import PARAMETERS as _P

#: A small explicit grid: the full registered scan takes about a minute and the
#: shape of the result is visible on the three clustering distances alone.
SMALL = {"r_max": [5.5], "min_neighbours": [30.0],
         "cluster_distance": [1.5, 1.75, 2.0]}


@pytest.fixture(scope="module")
def structures():
    out = {}
    for entry, _lig in pc.BENCHMARK:
        try:
            out[entry] = pc._load(entry)
        except Exception as exc:                       # offline, no cache
            pytest.skip(f"benchmark {entry} unavailable: {exc}")
    return out


@pytest.fixture(scope="module")
def recovering(structures):
    found = pc.recovering_settings(grid=SMALL)
    assert found, "no setting in the small grid recovers every benchmark site"
    return found


@pytest.fixture(scope="module")
def chosen(recovering):
    return pc.chosen_settings(recovering)


def _ball(centre, radius, n=1):
    centre = np.asarray(centre, dtype=float)
    return Pocket(index=1, centers=np.tile(centre, (n, 1)),
                  radii=np.full(n, float(radius)))


# --------------------------------------------------------------- the geometry

def test_ligand_overlap_is_exact_on_constructed_cases():
    """Enumerable answers, no structure involved."""
    pocket = _ball([0, 0, 0], 4.0)
    inside = np.array([[0, 0, 0], [1, 1, 1], [0, 0, 3.9]])
    outside = np.array([[0, 0, 4.1], [30, 0, 0]])
    assert pc.ligand_overlap(pocket, inside) == 1.0
    assert pc.ligand_overlap(pocket, outside) == 0.0
    assert pc.ligand_overlap(pocket, np.vstack([inside, outside])) == 3 / 5
    assert pc.ligand_overlap(pocket, np.zeros((0, 3))) == 0.0


def test_overlap_uses_each_spheres_own_radius():
    """A small sphere far from the ligand must not borrow a large one's reach."""
    pocket = Pocket(index=1, centers=np.array([[0, 0, 0], [20, 0, 0]], float),
                    radii=np.array([6.0, 1.0]))
    atoms = np.array([[5.0, 0, 0], [22.0, 0, 0]])     # in the first, outside the second
    assert pc.ligand_overlap(pocket, atoms) == 0.5


# ------------------------------------------------- the detector on a known site

def test_the_detector_recovers_a_known_ligand_pocket(chosen):
    cal = pc.calibrate_detector(*pc.BENCHMARK[0], **chosen)
    assert cal.recovered, cal
    assert cal.rank is not None and cal.rank <= _P.value("calibration.max_rank")
    lo, hi = (_P.value("calibration.drug_volume_min"),
              _P.value("calibration.drug_volume_max"))
    assert lo <= cal.volume <= hi, cal.volume


def test_the_recovered_pocket_actually_contains_the_ligand(chosen):
    """Rank alone is not recovery: the pocket must hold the ligand's atoms."""
    cal = pc.calibrate_detector(*pc.BENCHMARK[0], **chosen)
    assert cal.overlap >= _P.value("calibration.min_overlap"), cal.overlap


def test_every_benchmark_entry_recovers_at_the_chosen_settings(chosen):
    """The intersection is the point: soluble *and* membrane."""
    for entry, ligand in pc.BENCHMARK:
        cal = pc.calibrate_detector(entry, ligand, **chosen)
        assert cal.recovered, (entry, cal.reason)


def test_the_benchmark_contains_a_membrane_protein_and_no_piezo():
    """PIEZO1 sits in lipid; a soluble-only calibration would not transfer."""
    ids = {e for e, _ in pc.BENCHMARK}
    assert ids & {"4EIY", "2RH1"}, "no membrane protein in the benchmark"
    from piezo1.io.registry import load_registry
    registry = load_registry()
    assert all(registry.get(i) is None for i in ids)


# ---------------------------------------------- the calibration can say "no"

def test_absurd_settings_fail_to_recover_the_site():
    cal = pc.calibrate_detector(*pc.BENCHMARK[0], r_min=0.5, r_max=0.9)
    assert not cal.recovered
    assert cal.reason


# NB: this pins an outcome that exists only because today's registry default for
# pockets.cluster_distance is 2.0. If that default moves, editing this test is a
# deliberate act, not a mystery failure.
def test_the_detector_as_shipped_does_not_recover_indinavirs_site(structures):
    """At the registry defaults the site is swallowed by a blob.

    Overlap there is perfect and rank 1; it is the volume that fails. This is
    the case that shows overlap alone is not recovery, and that the criterion
    has a failing input on real data and not only on a planted one.
    """
    cal = pc.calibrate_detector("1HSG", "MK1", structure=structures["1HSG"])
    assert cal.overlap >= _P.value("calibration.min_overlap")
    assert not cal.recovered
    assert cal.volume > _P.value("calibration.drug_volume_max")


def test_a_ligand_moved_off_the_protein_is_not_recovered(structures, chosen):
    """Planted null: the same ligand, 60 A away, must score zero overlap."""
    moved = copy.copy(structures["3PTB"])
    moved.xyz = structures["3PTB"].xyz.copy()
    sel = moved.hetero & (moved.res_name == "BEN")
    moved.xyz[sel] += np.float32(60.0)
    cal = pc.calibrate_detector("3PTB", "BEN", structure=moved, **chosen)
    assert cal.overlap == 0.0
    assert not cal.recovered


def test_unknown_ligand_is_refused_not_scored(structures):
    with pytest.raises(ValueError, match="no heavy atoms"):
        pc.calibrate_detector("3PTB", "XXX", structure=structures["3PTB"])


# ------------------------------------------------------------ the scan itself

def test_the_scan_covers_the_whole_grid_and_varies_the_outcome(structures):
    scan = pc.settings_scan("1HSG", "MK1", grid=SMALL)
    assert len(scan) == 3
    assert [c.settings["cluster_distance"] for c in scan] == [1.5, 1.75, 2.0]
    assert {c.recovered for c in scan} == {True, False}, \
        "a scan that gives one answer everywhere calibrates nothing"


def test_the_default_scan_follows_the_registered_axes():
    grid = pc.default_grid()
    assert set(grid) == set(pc.SCAN_AXES)
    assert len(grid["cluster_distance"]) == int(_P.value("calibration.scan_cluster_distance_n"))
    assert grid["cluster_distance"][-1] == _P.value("calibration.scan_cluster_distance_hi")


def test_chosen_settings_is_the_nearest_to_the_defaults():
    ref = {"r_max": 5.5, "min_neighbours": 30, "cluster_distance": 2.0}
    near = {"r_max": 5.5, "min_neighbours": 30, "cluster_distance": 1.75}
    far = {"r_max": 4.5, "min_neighbours": 0, "cluster_distance": 1.5}
    assert pc.chosen_settings([far, near], ref) == near
    assert pc.chosen_settings([ref, near], ref) == ref
    assert pc.chosen_settings([], ref) is None


def test_recovering_settings_is_an_intersection(recovering, structures):
    """Everything returned recovers every entry; nothing else does."""
    for settings in recovering:
        for entry, ligand in pc.BENCHMARK:
            assert pc.calibrate_detector(entry, ligand, structure=structures[entry],
                                         **settings).recovered
    assert {"r_max": 5.5, "min_neighbours": 30.0, "cluster_distance": 2.0} \
        not in recovering


# ------------------------------------------------------------- PIEZO1 itself

def test_piezo1_pocket_sizes_are_reported_against_the_drug_sized_band(
        structure_by_id, chosen):
    if structure_by_id("7WLT") is None:
        pytest.skip("7WLT not downloaded; run python -m piezo1.io.fetch")
    sizes = pc.piezo1_pocket_sizes(["7WLT"], chosen)["7WLT"]
    assert "n_drug_sized" in sizes and "median_volume" in sizes
    assert sizes["settings"] == chosen          # recorded with the result
    assert sizes["n_pockets"] >= sizes["n_drug_sized"]
    assert sizes["n_residues"] > 0
    assert len(sizes["volumes"]) == sizes["n_pockets"]


def test_a_benchmark_entry_goes_through_the_same_size_report(chosen):
    """The report is detector-and-settings, not PIEZO-specific, so the
    benchmark proteins can be put through it as the context for a PIEZO1
    count."""
    sizes = pc.piezo1_pocket_sizes(["3PTB"], chosen)["3PTB"]
    assert sizes["n_pockets"] > 0
    # the same pocket set the recovery and band counts use
    assert sizes["n_drug_sized"] <= sizes["n_pockets"]
    assert sizes["pockets_per_100_residues"] == pytest.approx(
        100 * sizes["n_pockets"] / sizes["n_residues"])


def test_no_recovering_setting_is_reported_not_papered_over(monkeypatch):
    """If the benchmark cannot be met the result says it is uncalibrated."""
    monkeypatch.setattr(pc, "recovering_settings", lambda *a, **k: [])
    sizes = pc.piezo1_pocket_sizes(["3PTB"])["3PTB"]
    assert sizes["calibrated"] is False
    assert "no setting" in sizes["note"]


# ------------------------------------------- does the band separate anything?

def test_the_true_site_ranks_within_max_rank_in_every_entry(chosen):
    """Structural fact, independent of how many pockets there are."""
    got = pc.band_discrimination(chosen)
    assert set(got) == {e for e, _ in pc.BENCHMARK}
    for entry, row in got.items():
        assert row["recovered"], (entry, row)
        assert row["site_rank"] <= _P.value("calibration.max_rank"), (entry, row)
        assert row["site_in_band"]
        # dropped `0 < n_in_band <= n_pockets`: it holds for any list that
        # contains the in-band site, which the line above already asserts
        assert row["volume_ratio"] > 1.0     # a cavity holds more than its ligand


def test_the_band_rejects_a_blob_at_the_default_but_not_the_other_pockets():
    """The two halves of the conditional claim, both computed.

    At the registry default the band does work on indinavir's percolated
    object; but the other pockets of that entry are in-band regardless, so even
    there it separates a blob from a site, not a site from a patch.
    """
    row = pc.band_discrimination(None)["1HSG"]
    assert not row["site_in_band"] and not row["recovered"]
    assert row["n_in_band"] >= row["n_pockets"] - 1 > 0
    # the blob is the top-ranked, band-failing pocket; the rest are in-band


def test_the_default_regime_rejects_true_sites_at_the_upper_band_edge():
    """Computed, not quoted: at the registry default the band discards two of
    four true sites (1HSG, 2RH1) because they are blobs above the upper edge,
    while the other pockets of every entry stay in band. This is the two settings
    examined (default and chosen), not a grid-wide claim."""
    got = pc.band_discrimination(None)
    hi = _P.value("calibration.drug_volume_max")
    for entry in ("1HSG", "2RH1"):
        assert got[entry]["site_volume"] > hi and not got[entry]["recovered"], entry
    for entry in ("3PTB", "4EIY"):
        assert got[entry]["recovered"], entry
    for entry, row in got.items():
        missing = row["n_pockets"] - row["n_in_band"]
        assert missing <= 2, (entry, row)       # nearly all in band, even here
    assert got["2RH1"]["n_pockets"] - got["2RH1"]["n_in_band"] >= 1
    assert got["4EIY"]["n_in_band"] < got["4EIY"]["n_pockets"]


def test_the_pocket_list_is_a_ranked_prefix_so_the_cap_cannot_change_recovery(structures):
    """The top-N under a small cap equals the first N under a large one, so a
    true site ranked 1-2 cannot be displaced by raising the cap."""
    from piezo1.analysis.pockets import find_pockets
    s = structures["2RH1"]                       # 42 pockets at the default
    big = find_pockets(s, max_pockets=1000)
    small = find_pockets(s, max_pockets=30)
    assert len(big) > 30 >= len(small) == 30
    assert [round(p.volume, 6) for p in small] == [round(p.volume, 6) for p in big[:30]]
    assert [p.index for p in small] == [p.index for p in big[:30]]
