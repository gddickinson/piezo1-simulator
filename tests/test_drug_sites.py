"""The candidate registry, and what it is not allowed to say.

The ordering is the detector's own: shape and mechanics each failed their
control (Tasks 3/5 and 6), so neither is allowed to reorder the table. Every
helper that decides a value is driven on a planted case first, and each has an
input that makes it say "no".
"""
from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import numpy as np
import pytest

from piezo1.analysis import drug_sites as DS
from piezo1.analysis.drug_sites import (EVIDENCE_CEILING, CandidateList,
                                        distinct_cavities, walk_scored, RANKING_BASIS,
                                        Candidate, Refusal, assess,
                                        mean_over_scored, not_this_for,
                                        paralogue_conservation, state_volume)
from piezo1.analysis.druggability import chosen_detection_settings
from piezo1.analysis.pockets import Pocket
from piezo1.analysis.site_survey import STATES, StateSurvey, survey_states
from piezo1.config import STRUCTURE_DIR

PKG = Path(DS.__file__).parent


def _need(*entries):
    missing = [e for e in entries if not (STRUCTURE_DIR / f"{e}.cif").exists()]
    if missing:
        pytest.skip(f"{missing} not downloaded; run python -m piezo1.io.fetch")
    try:
        chosen_detection_settings()
    except RuntimeError:
        pytest.skip("no stored detection settings; run "
                    "druggability.precompute_chosen_settings() once")


@pytest.fixture(scope="module")
def candidates():
    _need(*STATES)
    result = assess("7WLT", top=5)
    assert not isinstance(result, Refusal), result
    return result


# ------------------------------------------------ Review Focus 1: refusal

@pytest.mark.parametrize("entry", ["6KG7", "9W7X", "6LQI"])
def test_an_entry_whose_numbering_cannot_be_read_is_refused(entry):
    """PIEZO2, dPIEZO and 6LQI's splice numbering. Scoring these against
    PIEZO1's curated annotation would land on real, wrong residues -- the
    defect class this project keeps finding."""
    if not (STRUCTURE_DIR / f"{entry}.cif").exists():
        pytest.skip(f"{entry} not downloaded")
    result = assess(entry)
    assert isinstance(result, Refusal)
    assert "numbering" in result.reason and result.entry == entry


# ------------------------------------------------ the ceiling and the caveat

def test_no_candidate_may_exceed_the_geometric_evidence_level(candidates):
    """A pocket found from geometry alone is `geometric`, full stop."""
    assert EVIDENCE_CEILING == "geometric"
    assert candidates and all(c.site_evidence == EVIDENCE_CEILING
                              for c in candidates)


def test_every_candidate_carries_what_it_must_not_be_read_as(candidates):
    for c in candidates:
        assert c.not_this and len(c.not_this) > 40
        assert "candidate site" in c.not_this
        assert "detector" in c.not_this       # the ordering is stated per row


def test_an_unscored_residue_is_none_and_never_zero(candidates):
    for c in candidates:
        for v in (c.constraint, c.piezo2_conserved):
            assert v is None or 0.0 <= v <= 1.0


def test_mean_over_scored_keeps_zero_distinct_from_unscored():
    """A residue scored exactly 0.0 is a measurement; an absent or nan one is
    a hole. The two must not be conflated in either direction."""
    nan = float("nan")
    assert mean_over_scored({1: 0.0, 2: 0.0}, [1, 2], min_fraction=0.5) == 0.0
    assert mean_over_scored({1: nan, 2: nan}, [1, 2], min_fraction=0.5) is None
    assert mean_over_scored({}, [1, 2, 3], min_fraction=0.5) is None
    assert mean_over_scored({1: 0.4}, [], min_fraction=0.5) is None
    # one of four scored is a coverage hole, not a mean
    assert mean_over_scored({1: 0.9}, [1, 2, 3, 4], min_fraction=0.5) is None
    assert mean_over_scored({1: 0.9, 2: 0.7, 3: nan}, [1, 2, 3, 4],
                            min_fraction=0.5) == pytest.approx(0.8)


# ------------------------------------------------ paralogue conservation

def test_paralogue_conservation_has_a_positive_control_and_can_say_none():
    gate = (2470, 2473, 2476, 2480, 2454, 2447)        # human numbering
    assert paralogue_conservation(gate, target="human") == 1.0
    real = paralogue_conservation(gate)
    assert real is None or 0.0 <= real <= 1.0
    # nothing to map: not a zero
    assert paralogue_conservation((), target="human") is None
    assert paralogue_conservation((10 ** 6,), target="human") is None


# ------------------------------------------------ state volumes

def _pk(index, residues, volume):
    return Pocket(index=index, centers=np.zeros((1, 3)), radii=np.ones(1),
                  residues=tuple(residues), chains=("A",),
                  meta={"volume": volume})


def _survey(pockets):
    return StateSurvey(entry="X", state="x", scores=[], pockets=pockets,
                       coverage=0, has_side_chains=True, side_chain_fraction=1.0)


def test_state_volume_distinguishes_absent_from_unmodelled():
    lining = tuple(range(100, 120))
    sv = _survey([_pk(1, range(100, 118), 321.0), _pk(2, range(500, 520), 99.0)])
    everything = set(range(100, 120))
    assert state_volume(lining, sv, everything) == 321.0     # matched
    assert state_volume(lining, sv, set(range(500, 520)) | set(range(100, 104))) \
        != state_volume(lining, sv, everything)               # sees the hole
    # modelled, but nothing there: a measured absence
    assert state_volume(lining, _survey([_pk(2, range(500, 520), 99.0)]),
                        everything) == 0.0
    # not modelled at all: unavailable, never a zero
    assert np.isnan(state_volume(lining, sv, set()))
    # a weak overlap is not the same cavity
    weak = _survey([_pk(3, list(range(100, 103)) + list(range(700, 740)), 77.0)])
    assert state_volume(lining, weak, everything) == 0.0


# ------------------------------------------------ the per-row caveat

_BASE = dict(unavailable=(), n_protomers_lined=1, controlled_percentile=99.0,
             constraint=0.5, piezo2_conserved=0.5,
             state_volumes={"7WLT": 300.0, "7WLU": 280.0}, n_lining=30)


def test_not_this_names_what_is_weak_about_this_row():
    """The row-specific clause is the point: a caveat that reads identically on
    every row is not doing the job. Each condition must change the text and
    its own clause must appear; the clean row must carry none of them."""
    clean = not_this_for(**_BASE)
    cases = {
        "split cavity": (dict(same_cavity_as=3), "ranked 3"),
        "unavailable": (dict(unavailable=("hydrophobic_fraction",)),
                        "hydrophobic_fraction"),
        "cross-protomer": (dict(n_protomers_lined=2), "protomer"),
        "inside null": (dict(controlled_percentile=65.0), "65"),
        "no constraint": (dict(constraint=None), "constraint"),
        "no piezo2": (dict(piezo2_conserved=None), "PIEZO2"),
        "state hole": (dict(state_volumes={"7WLT": 300.0, "7WLU": float("nan")}),
                       "7WLU"),
        "absent in a state": (dict(state_volumes={"7WLT": 300.0, "7WLU": 0.0}),
                              "7WLU"),
    }
    for name, (change, token) in cases.items():
        text = not_this_for(**{**_BASE, **change})
        assert text != clean, name
        assert token in text and token not in clean, name
        assert len(text) > 40 and "candidate site" in text
    assert "candidate site" in clean and "detector" in clean


def test_real_rows_state_their_own_weakness(candidates):
    for c in candidates:
        if c.druggability.unavailable:
            assert c.druggability.unavailable[0] in c.not_this
        if c.mechanics.n_protomers_lined > 1:
            assert "protomer" in c.not_this
        if c.constraint is None:
            assert "constraint" in c.not_this
        if c.same_cavity_as is not None:
            assert f"ranked {c.same_cavity_as}" in c.not_this
            earlier = next(r for r in candidates if r.rank == c.same_cavity_as)
            assert earlier.rank < c.rank
    assert len({c.not_this for c in candidates}) > 1 or len(candidates) == 1


# ------------------------------------------------ the ordering

def test_the_order_is_the_detectors_and_there_is_no_composite(candidates):
    """The detector's own rank is the only ordering that beat anything. The
    registry keeps its order and joins nothing into a weighted score."""
    assert [c.rank for c in candidates] == list(range(1, len(candidates) + 1))
    idx = [c.pocket_index for c in candidates]
    assert idx == sorted(idx) and len(set(idx)) == len(idx)
    survey = survey_states(["7WLT"])[0]
    scored = {s.pocket_index for s in survey.scores}
    expect = [p.index for p in survey.pockets if p.index in scored][:len(idx)]
    assert idx == expect
    names = {f.name for f in dataclasses.fields(Candidate)}
    assert not {n for n in names if re.search(r"composite|combined|weight|total",
                                              n)}
    assert "detector" in RANKING_BASIS and "did not" in RANKING_BASIS
    # Pocket.index is 1-based: the first detector pocket is index 1, not 0 or 2
    assert idx[0] == min(scored)


def test_state_volumes_cover_the_four_states_and_residues_are_real(candidates):
    for c in candidates:
        assert set(c.state_volumes) == set(STATES)
        assert c.numbering == "mouse" and c.residues
        assert c.mechanics.pocket_index == c.druggability.pocket_index \
            == c.pocket_index


# ------------------------------------------------ the firewall

def test_drug_sites_never_imports_the_curated_ligand_sites():
    """Recovering Yoda1 is only evidence if the scorer was never told where it
    is, and the registry must not smuggle that overlap back in."""
    src = (PKG / "drug_sites.py").read_text()
    assert not re.search(r"^\s*(from|import)\s+[\w.]*ligands\b", src, re.M)
    assert not re.search(r"^\s*(from|import)\s+[\w.]*site_controls\b", src, re.M)
    assert not re.search(r"^\s*(from|import)\s+[\w.]*\b(ui|render)\b", src, re.M)


def test_no_row_or_docstring_says_a_pocket_is_a_binding_site():
    src = (PKG / "drug_sites.py").read_text()
    assert not re.search(r"\bis a binding site\b|\bis the binding site\b", src)


# ------------------------------------------------ an entry without side chains

def test_an_entry_without_side_chains_reports_them_unavailable():
    _need("11ZC")
    result = assess("11ZC", top=3)
    if isinstance(result, Refusal):
        pytest.skip(f"11ZC refused: {result.reason}")
    assert result
    for c in result:
        assert c.druggability.unavailable
        assert c.druggability.unavailable[0] in c.not_this


# ------------------------------------------------ the counts a reader needs

def test_distinct_cavities_counts_repeats_and_can_say_all_distinct():
    a, b = list(range(100, 120)), list(range(300, 320))
    assert distinct_cavities([a, b, a[:15] + [900] * 5, b[:5]]) == [None, None, 1, 2]   # a subset of an earlier lining is a repeat too
    assert distinct_cavities([a, b]) == [None, None]       # nothing falsely merged
    assert distinct_cavities([a, a, a]) == [None, 1, 1]    # earliest, not chained
    assert distinct_cavities([]) == []


def test_walk_scored_counts_exactly_the_pockets_it_passed_over():
    pks = [_pk(i, [i], 1.0) for i in range(1, 8)]
    chosen, skipped = walk_scored(pks, {1, 3, 4, 7}, top=3)
    assert [p.index for p in chosen] == [1, 3, 4] and skipped == 1
    chosen, skipped = walk_scored(pks, {2, 5, 6, 7}, top=2)
    assert [p.index for p in chosen] == [2, 5] and skipped == 3  # 1, 3, 4 passed over
    assert walk_scored(pks, set(range(1, 8)), top=7)[1] == 0
    assert walk_scored(pks, set(), top=3) == ([], 7)


def test_the_summary_states_both_counts_and_they_follow_the_rows():
    rows = CandidateList([], n_skipped_unscored=4, n_detected=30)
    assert "4 detector pocket" in rows.summary() and "of 30" in rows.summary()
    assert rows.n_distinct_cavities == 0


def test_7wlt_top_ten_report_five_distinct_cavities(candidates):
    ten = assess("7WLT", top=10)
    assert isinstance(ten, CandidateList) and len(ten) == 10
    assert ten.n_distinct_cavities == 5 == sum(c.same_cavity_as is None for c in ten)
    assert ten.n_skipped_unscored >= 0 and ten.n_detected >= 10
    assert "5 distinct cavities" in ten.summary()
    # the skip count is the real one, recomputed from the survey
    survey = survey_states(["7WLT"])[0]
    scored = {s.pocket_index for s in survey.scores}
    _, skipped = walk_scored(survey.pockets, scored, 10)
    assert ten.n_skipped_unscored == skipped and ten.n_detected == len(survey.pockets)
