"""The dye-to-dye distance instrument, calibrated before it is believed.

A distance distribution is a measuring instrument, and an uncalibrated one
manufactures findings: it will return a plausible envelope for any pair of
residues and any tether, and a reader comparing it with a measurement has no
way to tell a working instrument from a broken one. So it is driven against
cases whose answers exist independently of it, and each calibration is able to
fail.

* **Zero-length tether.** With no linker and no tag offset the dye is at its
  residue's C-alpha, so the expected distribution must be the single number
  ``|CA_a - CA_b|`` computed straight from the coordinates. Exact, not close.
* **The tether moves the distribution by what it can reach.** The median of
  the envelope must sit within the two reaches of the C-alpha separation, and
  two different residue pairs must give different answers — an instrument that
  ignored its anchors would pass the first check and fail this one.
* **The overlap statistic.** 1.0 against itself, 0.0 against a distribution it
  does not meet, strictly between for a partial shift. A statistic with no
  input that makes it say "no" asserts nothing.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis.f1715_coverage import locate_residue
from piezo1.analysis.tag_distance import (DyeCloud, calibration,
                                          compare_with_measured, dye_body,
                                          dye_cloud, distances_across_states,
                                          expected_distances,
                                          histogram_overlap,
                                          shared_histogram)
from piezo1.analysis.tag_sites import TagBody, available_states, framed_entry
from piezo1.parameters import PARAMETERS as _P
from piezo1.structure.protomers import well_resolved_chains

#: No linker and no tag between the residue and the dye.
ZERO = TagBody(radius_of_gyration=0.0, anchor_to_centre=0.0)

CYTOSOLIC, BLADE = 2456, 1300


@pytest.fixture(scope="module")
def curved():
    if "7WLT" not in available_states(["7WLT"]):
        pytest.skip("7WLT.cif not downloaded — run python -m piezo1.io.fetch")
    return framed_entry("7WLT")


@pytest.fixture(scope="module")
def sites(curved):
    """(residue, chain) for the same residue on two protomers, and its partner."""
    chains = well_resolved_chains(curved)
    number = locate_residue(curved, CYTOSOLIC)
    other = locate_residue(curved, BLADE)
    return {"a": (number, chains[0]), "b": (number, chains[1]),
            "blade": (other, chains[0])}


def _ca(structure, residue: int, chain: str) -> np.ndarray:
    mask = (structure.mask_ca() & ~structure.hetero
            & (structure.chain == chain) & (structure.res_seq == residue))
    return structure.xyz[mask][0].astype(float)


# ------------------------------------------------------- the calibrations


def test_a_zero_length_tether_reproduces_the_c_alpha_separation_exactly(
        curved, sites):
    """The calibration the whole instrument rests on."""
    (ra, ca_chain), (rb, cb_chain) = sites["a"], sites["b"]
    direct = float(np.linalg.norm(_ca(curved, ra, ca_chain)
                                  - _ca(curved, rb, cb_chain)))
    result = expected_distances(curved, ra, ca_chain, rb, cb_chain,
                                dye=ZERO, linker_residues=0)
    assert len(result) == 1
    assert result.values[0] == pytest.approx(direct, abs=1e-9)
    assert result.anchor_separation == pytest.approx(direct, abs=1e-9)
    assert result.median == pytest.approx(direct, abs=1e-9)


def test_a_zero_length_tether_gives_a_different_answer_for_a_different_pair(
        curved, sites):
    """An instrument that ignored its anchors would pass the test above and
    this is what catches it."""
    (ra, ca_chain), (rb, cb_chain) = sites["a"], sites["b"]
    (rc, cc_chain) = sites["blade"]
    same = expected_distances(curved, ra, ca_chain, rb, cb_chain, dye=ZERO,
                              linker_residues=0)
    other = expected_distances(curved, ra, ca_chain, rc, cc_chain, dye=ZERO,
                               linker_residues=0)
    direct = float(np.linalg.norm(_ca(curved, ra, ca_chain)
                                  - _ca(curved, rc, cc_chain)))
    assert other.values[0] == pytest.approx(direct, abs=1e-9)
    assert abs(other.values[0] - same.values[0]) > 1.0


def test_the_tether_spreads_the_distribution_by_no_more_than_it_can_reach(
        curved, sites):
    """Every pair of tethered positions is within two reaches of the anchor
    separation, by the triangle inequality. A distribution straying outside
    that is not a distribution of this model."""
    (ra, ca_chain), (rb, cb_chain) = sites["a"], sites["b"]
    result = expected_distances(curved, ra, ca_chain, rb, cb_chain)
    assert not result.refusal, result.refusal
    reach = result.meta["reach_A"]
    assert reach > 0.0
    assert result.values.min() >= result.anchor_separation - 2 * reach - 1e-6
    assert result.values.max() <= result.anchor_separation + 2 * reach + 1e-6
    assert len(result) > 1000


def test_both_samples_are_binned_on_one_set_of_edges_each_summing_to_one():
    """The calibration of the binning itself, on a case computable by hand.

    The edges start at the smallest value in either sample, 1.0 A, and step
    by the 5 A bin asked for: 1, 6, 11, 16, so three bins centred 3.5, 8.5 and
    13.5 A. One set of edges is the whole claim — binning each sample on its
    own range would give both the same two-bin shape and an overlap of 1 for
    distributions 5 A apart.
    """
    expected = np.array([1.0, 2.0, 6.0, 7.0])          # 2 in 1-6, 2 in 6-11
    measured = np.array([6.0, 7.0, 11.0, 12.0])        # 2 in 6-11, 2 in 11-16
    centres, p, q = shared_histogram(expected, measured, bin_width=5.0)

    assert [round(float(c), 2) for c in centres] == [3.5, 8.5, 13.5]
    assert p.sum() == pytest.approx(1.0)
    assert q.sum() == pytest.approx(1.0)
    assert [round(float(v), 3) for v in p] == [0.5, 0.5, 0.0]
    assert [round(float(v), 3) for v in q] == [0.0, 0.5, 0.5]
    # and the overlap the window quotes is the minimum of these, 0.5
    assert histogram_overlap(expected, measured, bin_width=5.0) == \
        pytest.approx(0.5)


def test_an_empty_side_gives_empty_arrays_rather_than_a_row_of_zeros():
    """A histogram of nothing drawn against something reads as a measurement
    of nothing happening; three empty arrays say there is no comparison."""
    centres, p, q = shared_histogram(np.array([1.0, 2.0]), np.zeros(0))
    assert centres.size == 0 and p.size == 0 and q.size == 0


def test_the_overlap_is_one_against_itself_and_zero_against_a_disjoint_one():
    sample = np.random.default_rng(0).normal(50.0, 5.0, 4000)
    assert histogram_overlap(sample, sample) == pytest.approx(1.0)
    assert histogram_overlap(sample, sample + 200.0) == pytest.approx(0.0)
    partial = histogram_overlap(sample, sample + 5.0)
    assert 0.0 < partial < 1.0


def test_the_overlap_is_computed_on_one_set_of_bin_edges():
    """Two differently binned histograms have no overlap to report. A wider bin
    can only merge bins, so it cannot lower the overlap."""
    rng = np.random.default_rng(1)
    a, b = rng.normal(50.0, 5.0, 4000), rng.normal(56.0, 5.0, 4000)
    fine = histogram_overlap(a, b, bin_width=1.0)
    coarse = histogram_overlap(a, b, bin_width=8.0)
    assert coarse >= fine - 1e-9
    assert histogram_overlap(a, np.zeros(0)) != histogram_overlap(a, b)
    assert np.isnan(histogram_overlap(a, np.zeros(0)))


def test_the_register_names_tests_that_exist():
    record = calibration()
    assert record["tests"] == "tests/test_tag_distance.py"
    assert "C-alpha" in record["zero_length_tether"]


# ------------------------------------------------------------- the clouds


def test_a_zero_reach_cloud_is_the_attachment_point_itself(curved, sites):
    """Not a clash test against its own residue, which would reject the one
    position that is available by definition."""
    residue, chain = sites["a"]
    cloud = dye_cloud(curved, residue, chain, dye=ZERO, linker_residues=0)
    assert len(cloud) == 1
    assert np.allclose(cloud.points[0], _ca(curved, residue, chain))
    assert cloud.reach == 0.0


def test_a_tethered_cloud_is_thinned_deterministically_to_the_registered_cap(
        curved, sites):
    residue, chain = sites["a"]
    cap = int(_P.value("tagdist.max_cloud_points"))
    first = dye_cloud(curved, residue, chain)
    second = dye_cloud(curved, residue, chain)
    assert len(first) <= cap
    assert np.array_equal(first.points, second.points)
    assert first.thinned_from >= len(first)
    assert 0.0 <= first.occluded_fraction <= 1.0
    assert str(residue) in first.summary()


def test_a_residue_the_chain_does_not_model_is_refused_by_name(curved, sites):
    _, chain = sites["a"]
    with pytest.raises(ValueError) as exc:
        dye_cloud(curved, 1, chain)
    assert "not modelled" in str(exc.value)


def test_the_dye_body_is_the_registered_radius_and_reach():
    body = dye_body()
    assert body.radius_of_gyration == _P.value("tagplan.dye_radius")
    assert body.anchor_to_centre == _P.value("tagplan.tag_anchor_to_dye")
    assert dye_body(radius=1.0, anchor_to_dye=2.0).radius_of_gyration == 1.0


def test_a_cloud_with_no_clash_free_position_refuses_rather_than_returning_zero(
        curved, sites):
    """A dye the size of the whole tag on a 1 A tether fits nowhere. The result
    says so instead of reporting a distribution of nothing.

    The tether has to be non-zero: at zero reach the dye is AT its residue,
    which is not a clash however large the sphere is, and that case is the
    instrument's calibration rather than a failure.
    """
    (ra, ca_chain), (rb, cb_chain) = sites["a"], sites["b"]
    huge = TagBody(radius_of_gyration=40.0, anchor_to_centre=1.0)
    result = expected_distances(curved, ra, ca_chain, rb, cb_chain, dye=huge,
                                linker_residues=0)
    assert result.refusal
    assert len(result) == 0
    assert np.isnan(result.median)


# --------------------------------------------------------- the comparison


def test_the_comparison_reports_what_agrees_and_what_does_not(curved, sites):
    (ra, ca_chain), (rb, cb_chain) = sites["a"], sites["b"]
    expected = expected_distances(curved, ra, ca_chain, rb, cb_chain)
    shifted = np.random.default_rng(2).normal(expected.median + 10.0, 4.0, 500)
    comparison = compare_with_measured(expected, shifted)
    assert comparison is not None
    assert comparison.n_measured == 500
    assert comparison.median_shift == pytest.approx(
        comparison.measured_median - comparison.expected_median)
    assert comparison.spread_difference < 0.0, (
        "the equally weighted envelope must be the wider of the two here")
    assert "narrower" in comparison.what_does_not()
    assert "overlap" in comparison.what_agrees()
    assert "not a prediction of a measurement" in comparison.summary()


def test_an_empty_side_is_an_absence_and_not_a_zero_overlap(curved, sites):
    """0.0 would read as total disagreement; there is nothing to disagree with."""
    (ra, ca_chain), (rb, cb_chain) = sites["a"], sites["b"]
    expected = expected_distances(curved, ra, ca_chain, rb, cb_chain)
    assert compare_with_measured(expected, np.zeros(0)) is None
    assert compare_with_measured(expected, [np.nan, np.nan]) is None


def test_a_measurement_identical_to_the_expectation_overlaps_completely(
        curved, sites):
    (ra, ca_chain), (rb, cb_chain) = sites["a"], sites["b"]
    expected = expected_distances(curved, ra, ca_chain, rb, cb_chain)
    comparison = compare_with_measured(expected, expected.values)
    assert comparison.overlap == pytest.approx(1.0)
    assert comparison.ks_statistic == pytest.approx(0.0, abs=1e-12)
    assert comparison.median_shift == pytest.approx(0.0, abs=1e-9)


# ------------------------------------------------------- across the states


def test_every_state_is_reported_and_the_same_residue_pairs_across_protomers():
    if len(available_states()) < 2:
        pytest.skip("fewer than two catalogue states downloaded")
    result = distances_across_states(CYTOSOLIC, CYTOSOLIC)
    assert [r.entry for r in result["expected"]] == available_states()
    assert result["comparisons"] == []
    for row in result["expected"]:
        if row.refusal:
            continue
        assert row.cloud_a.chain != row.cloud_b.chain, (
            "the same residue number on a homotrimer is a cross-protomer pair")
        assert row.anchor_separation > 0.0


def test_two_different_residues_pair_within_one_protomer():
    if not available_states(["7WLT"]):
        pytest.skip("7WLT.cif not downloaded")
    result = distances_across_states(CYTOSOLIC, BLADE, entries=["7WLT"])
    row = result["expected"][0]
    assert row.cloud_a.chain == row.cloud_b.chain
    assert "two residues on one protomer" not in row.summary()
    assert result["residue_a"] == CYTOSOLIC and result["residue_b"] == BLADE


def test_a_measured_distribution_is_compared_in_every_state():
    if len(available_states()) < 2:
        pytest.skip("fewer than two catalogue states downloaded")
    measured = np.random.default_rng(3).normal(70.0, 8.0, 400)
    result = distances_across_states(CYTOSOLIC, CYTOSOLIC, measured=measured)
    usable = [r for r in result["expected"] if not r.refusal]
    assert len(result["comparisons"]) == len(usable)
    for comparison in result["comparisons"]:
        assert 0.0 <= comparison.overlap <= 1.0
        assert 0.0 <= comparison.measured_inside_expected <= 1.0


def test_the_cloud_dataclass_reports_nothing_when_it_counted_nothing():
    empty = DyeCloud(residue=1, chain="A", anchor=np.zeros(3),
                     points=np.zeros((0, 3)), reach=10.0)
    assert len(empty) == 0
    assert np.isnan(empty.occluded_fraction)
