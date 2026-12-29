"""The state sweep, and what it may and may not be read as.

The sweep runs at the benchmark-chosen detection settings; the pre-registered
F1715 verdict is a different instrument (``test_f1715_procedure.py``) at
registry defaults on a matched residue set. Nothing here decides it.
"""
from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis import site_survey as SS
from piezo1.analysis.druggability import DruggabilityScore, chosen_detection_settings
from piezo1.analysis.f1715_coverage import locate_residue
from piezo1.analysis.pockets import Pocket
from piezo1.analysis.site_survey import (STATES, StateSurvey, measured_coverage,
                                         pockets_contacting, survey_states)


@pytest.fixture(scope="module")
def surveys(structure_by_id):
    if any(structure_by_id(k) is None for k in ("7WLT", "7WLU", "11ZC")):
        pytest.skip("structures not downloaded; run python -m piezo1.io.fetch")
    try:
        chosen_detection_settings()
    except RuntimeError:
        pytest.skip("no stored detection settings; run "
                    "druggability.precompute_chosen_settings() once")
    return {s.entry: s for s in survey_states(["7WLT", "7WLU", "11ZC"])}


def _f1715(entry, structure_by_id):
    return locate_residue(structure_by_id(entry), 1715, "PHE")


def test_the_four_states_are_the_plans_in_order():
    assert STATES == ("7WLT", "8IXN", "8IXO", "7WLU")
    assert [SS.STATE_LABELS[e] for e in STATES] == [
        "curved", "intermediate", "intermediate-open", "flattened"]


def test_the_sweep_sees_more_volume_at_f1715_when_flattened_at_the_chosen_settings(
        surveys, structure_by_id):
    """A sensitivity of the pre-registered question to the detector's settings,
    **not** its verdict -- and the curved entry is not empty there: detection
    finds ordinary-sized pockets at F1715 in 7WLT too, which is why 'absent
    in the curved state' is never the reading."""
    curved, flat = surveys["7WLT"], surveys["7WLU"]
    v_c = sum(p.volume for p in pockets_contacting(
        curved, [_f1715("7WLT", structure_by_id)]))
    v_f = sum(p.volume for p in pockets_contacting(
        flat, [_f1715("7WLU", structure_by_id)]))
    assert v_c > 0, "no pocket at F1715 in the curved entry at these settings"
    assert v_f > v_c


def test_the_coverage_control_is_reported_beside_the_result(surveys):
    a, b = surveys["7WLT"], surveys["7WLU"]
    assert a.coverage > 0 and b.coverage > 0
    assert abs(a.coverage - b.coverage) / a.coverage < 0.5
    assert b.coverage != a.coverage          # they differ: that is the confound


def test_side_chains_are_measured_from_atom_names_not_read_from_the_registry(
        surveys):
    assert surveys["7WLT"].has_side_chains and surveys["7WLU"].has_side_chains
    assert not surveys["11ZC"].has_side_chains
    assert surveys["11ZC"].side_chain_fraction < 0.01
    assert surveys["7WLT"].side_chain_fraction > 0.99


def test_the_detectors_own_rank_is_carried_beside_the_score(surveys, structure_by_id):
    """On the benchmark the score does not beat the detector's order, so both
    are reported. At F1715 on 7WLT they disagree, which is the point."""
    s = surveys["7WLT"]
    hit = pockets_contacting(s, [_f1715("7WLT", structure_by_id)])
    assert hit
    assert any(s.score_rank(h.pocket_index) != h.pocket_index for h in hit)
    assert s.score_rank(10 ** 9) is None


def test_absent_or_stale_settings_raise_and_never_scan(monkeypatch, tmp_path):
    from piezo1.analysis import druggability
    monkeypatch.setattr(druggability, "_settings_path", lambda: tmp_path / "none.json")
    scanned = []
    monkeypatch.setattr(druggability, "precompute_chosen_settings",
                        lambda: scanned.append(1))
    with pytest.raises(RuntimeError, match="precompute_chosen_settings"):
        survey_states(["7WLT"])
    assert not scanned


def _score(i):
    return DruggabilityScore(pocket_index=i, volume=100.0 * i, enclosure=0.5,
                             hydrophobic_fraction=0.5, charged_fraction=0.2,
                             polar_fraction=0.3, hull_depth=1.0, n_lining=3,
                             score=0.5)


def test_pockets_contacting_returns_exactly_the_pockets_lined_by_the_residue():
    pk = [Pocket(i, np.zeros((1, 3)), np.ones(1), residues=r)
          for i, r in ((1, (10, 11)), (2, (1715, 40)), (3, (1715,)), (4, (99,)))]
    sv = StateSurvey("X", "x", [_score(i) for i in (4, 3, 2, 1)], pk, 10, True, 1.0)
    assert [s.pocket_index for s in pockets_contacting(sv, [1715])] == [3, 2]
    assert pockets_contacting(sv, [2239]) == []          # a residue nothing lines
    assert [s.pocket_index for s in pockets_contacting(sv, [11, 99])] == [4, 1]


def test_measured_coverage_separates_a_backbone_only_entry(structure_by_id):
    full, bb = structure_by_id("7WLT"), structure_by_id("11ZC")
    if full is None or bb is None:
        pytest.skip("structures not downloaded")
    (n1, f1), (n2, f2) = measured_coverage(full), measured_coverage(bb)
    assert f1 > 0.99 and f2 < 0.01 and n1 > 0 and n2 > 0


def test_no_recovering_setting_raises_not_registry_defaults(monkeypatch):
    """chosen_detection_settings() returning None (scan ran, nothing recovers)
    is a different condition from absent/stale, and must not silently become a
    registry-default sweep."""
    from piezo1.analysis import site_survey
    monkeypatch.setattr(site_survey, "chosen_detection_settings", lambda: None)
    monkeypatch.setattr(site_survey, "load_entry",
                        lambda e: pytest.fail("ran detection on None settings"))
    with pytest.raises(RuntimeError, match="no setting that recovers"):
        survey_states(["7WLT"])
