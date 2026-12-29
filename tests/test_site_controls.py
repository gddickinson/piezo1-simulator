"""The positive control: the Yoda1 site against a scorer that never saw it.

The measured outcome is pinned either way. The scorer lost to the detector's
own ordering on every independent benchmark complex, so a middling rank here is
expected and is the result, not a defect; nothing is retuned.
"""
from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis import site_controls as SC
from piezo1.analysis.druggability import (chosen_detection_settings,
                                          druggability_score)
from piezo1.analysis.pockets import find_pockets
from piezo1.analysis.site_controls import (KnownSiteRecovery, random_pocket_null,
                                          unmatched_drug_band_null,
                                           recover_known_sites)
from piezo1.analysis.site_survey import survey_states
from piezo1.parameters import PARAMETERS as _P


@pytest.fixture(scope="module")
def survey(structure_by_id):
    if structure_by_id("7WLT") is None:
        pytest.skip("structures not downloaded; run python -m piezo1.io.fetch")
    try:
        chosen_detection_settings()
    except RuntimeError:
        pytest.skip("no stored detection settings; run "
                    "druggability.precompute_chosen_settings() once")
    return survey_states(["7WLT"])[0]


@pytest.fixture(scope="module")
def recovered(survey):
    return {r.agent: r for r in recover_known_sites(survey)}


def test_the_yoda1_pocket_is_recovered_and_the_measured_standing_is_pinned(
        survey, recovered):
    """Measured on 7WLT (mouse numbering 1718/2091/2094): best-scored of nine
    anchor-touching pockets is at score rank 86 of 566 (top 15%), detector
    rank 3, score 0.92. Against volume-matched non-anchor pockets that is the
    96th percentile -- but it is the best of nine looks (see next test)."""
    y = recovered["Yoda1"]
    assert y.rank is not None, "the curated site is in no detected pocket"
    assert y.anchor_residues == (1718, 2091, 2094), "not converted via the map"
    assert y.n_pockets == 9
    assert 0.80 < y.score < 0.95 and y.rank > 1
    # the document's headline "score rank 86 of 566" (DRUG_SITES 1.1)
    assert y.rank == pytest.approx(86, abs=3), y.rank
    assert len(survey.scores) == pytest.approx(566, abs=15), len(survey.scores)
    assert y.best_detector_rank is not None and y.best_detector_rank < y.rank, \
        "the detector's own order is the baseline and beats the score here"
    hits = SC.pockets_contacting(survey, y.anchor_residues)
    # Pocket.index is 1-based and already the detector's rank: no +1.
    assert y.best_detector_rank == min(h.pocket_index for h in hits) == 3
    assert y.best_detector_pocket == y.best_detector_rank
    assert y.best_detector_pocket != y.pocket_index, \
        "best-detector and best-scored are different pockets; keep them apart"
    null = random_pocket_null(survey, volume=y.volume)
    assert 0.9 <= (null < y.score).mean() <= 1.0
    assert y.score > np.percentile(null, 90)


def test_the_best_of_nine_looks_does_not_clear_a_null_of_the_same_selection(
        survey, recovered):
    """Yoda1's pockets were picked as the best of nine; a random pocket had one
    look. The same selection applied to the null (best of 9 random draws,
    repeated) makes the control weaker: ~30% of such maxima reach Yoda1's
    score. So it is consistent with chance once selection is counted."""
    y = recovered["Yoda1"]
    null = random_pocket_null(survey, volume=y.volume)
    rng = np.random.default_rng(1)
    k = y.n_pockets
    best = np.array([rng.choice(null, k, replace=False).max()
                     for _ in range(2000)])
    p = (best >= y.score).mean()
    assert 0.1 < p < 0.6, p


def test_an_agent_with_no_residue_anchor_reports_no_anchor_not_a_miss(recovered):
    """GsMTx4 acts on the bilayer. An empty residue set compared with the
    pockets scores a perfect miss, which reads as a finding."""
    for name in ("GsMTx4", "Yoda2", "Dooku1"):
        r = recovered[name]
        assert r.rank is None and r.score is None and r.volume is None
        assert "no residue-level site" in r.note
        assert r.anchor_residues == () and r.n_pockets == 0


def test_the_anchor_conversion_is_the_alignment_not_an_offset(recovered):
    """Human 1718 -> mouse 1718 but 2075 -> 2091: a constant offset fails."""
    a = recovered["Yoda1"].anchor_residues
    assert a[0] == 1718 and a[1] - 2075 == 16 and a[2] - 2078 == 16
    assert recovered["Jedi1"].anchor_residues == (1342, 1345)


def test_the_detector_rank_is_reported_beside_the_score_rank(recovered):
    for n in ("Yoda1", "Jedi1"):
        r = recovered[n]
        assert isinstance(r, KnownSiteRecovery)
        assert r.best_detector_rank is not None and r.rank is not None


def test_a_pocket_lining_two_protomers_is_scored_whole_not_halved(
        curved_structure, survey):
    """Cross-protomer cavities exist at the chosen settings, and the scorer
    counts lining across every chain (n_chains) rather than averaging per chain."""
    pockets = find_pockets(curved_structure, max_pockets=200, **{
        k: v for k, v in survey.settings.items()})
    cross = [p for p in pockets if len(p.chains) > 1]
    assert cross, "no cross-chain pocket found; the test cannot fail"
    for p in cross[:5]:
        try:
            s = druggability_score(p, curved_structure, survey.settings)
        except ValueError:
            continue
        assert s.components["n_chains"] == len(p.chains) > 1
        assert s.n_lining >= len(p.residues), "lining halved per chain"
        return
    pytest.fail("no cross-chain pocket was scorable")


def test_a_pool_too_small_for_the_draw_is_refused_not_resampled(survey):
    """A volume window holding almost nothing must raise; and a draw larger
    than a legitimate pool returns the distinct pockets, never repeats."""
    with pytest.raises(ValueError, match="refusing a percentile"):
        random_pocket_null(survey, volume=1e7)
    need = int(_P.value("sites.null_min_pool"))
    big = unmatched_drug_band_null(survey, n=10_000)
    assert need <= len(big) < 10_000
    # every eligible pocket exactly once: the drug-sized pockets touching no curated anchor
    assert len(big) == 541
    again = unmatched_drug_band_null(survey, n=10_000)
    assert np.array_equal(np.sort(big), np.sort(again))


def test_the_null_excludes_every_anchored_pocket_and_is_seeded(survey, recovered):
    y = recovered["Yoda1"]
    a = random_pocket_null(survey, 50, seed=3, volume=y.volume)
    b = random_pocket_null(survey, 50, seed=3, volume=y.volume)
    assert np.array_equal(a, b)
    anchored = {s.score for s in SC.pockets_contacting(survey, y.anchor_residues)}
    assert not anchored & set(a.tolist())


def test_the_drug_sized_band_is_nearly_vacuous_so_matching_uses_the_anchor_volume(
        survey):
    """Measured: the registered band holds 556 of 566 pockets."""
    lo = _P.value("calibration.drug_volume_min")
    hi = _P.value("calibration.drug_volume_max")
    inside = sum(lo <= s.volume <= hi for s in survey.scores)
    assert inside / len(survey.scores) > 0.95


def test_the_registered_min_pool_is_what_decides_acceptance(survey):
    """volume=3000 gives a pool of 10 (the reviewer quoted 13; measured here is 10): accepted at min_pool 5, refused at the
    registered 20. An empty pool refuses at any threshold, so only this case
    shows the parameter doing work."""
    _P.set_value("sites.null_min_pool", 5)
    try:
        got = random_pocket_null(survey, n=10_000, volume=3000)
        assert len(got) == 10
    finally:
        _P.reset("sites.null_min_pool")
    assert int(_P.value("sites.null_min_pool")) == 20
    with pytest.raises(ValueError, match=r"10 distinct pockets \(< 20\)"):
        random_pocket_null(survey, n=10_000, volume=3000)


def test_volume_matching_cannot_be_omitted(survey):
    with pytest.raises(TypeError):
        random_pocket_null(survey)


def test_truncated_anchor_data_is_refused_not_read_as_no_pocket(survey):
    from types import SimpleNamespace
    lig = SimpleNamespace(name="X", site_residues=[1718, 2075], site_wild_type=["A"])
    with pytest.raises(ValueError, match="truncated anchor set"):
        SC._anchors(survey, lig)
