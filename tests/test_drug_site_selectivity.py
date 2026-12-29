"""What a compound bound at a candidate site would meet in PIEZO2.

Selectivity here is a property of the lining's conservation, never of a
compound. Every instrument is driven on a case whose answer is known
independently of the code: identity against PIEZO1 itself, a lining with
nothing mappable, and the one ordering this project knows from the whole
sequence (the inner helix is conserved in PIEZO2, the blade is not).
"""
from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from piezo1.analysis import drug_site_selectivity as SEL
from piezo1.analysis import drug_sites as DS
from piezo1.analysis.drug_site_selectivity import (map_lining,
                                                   selectivity_report)
from piezo1.analysis.drug_sites import Refusal, assess
from piezo1.analysis.core_periphery import core_residues, periphery_residues
from piezo1.analysis.druggability import chosen_detection_settings
from piezo1.analysis.site_survey import STATES
from piezo1.config import STRUCTURE_DIR
from piezo1.core.annotations import load_annotations
from piezo1.core.numbering_check import reference_entry

PKG = Path(SEL.__file__).parent


def _need(*entries):
    missing = [e for e in entries if not (STRUCTURE_DIR / f"{e}.cif").exists()]
    if missing:
        pytest.skip(f"{missing} not downloaded; run python -m piezo1.io.fetch")
    try:
        chosen_detection_settings()
    except RuntimeError:
        pytest.skip("no stored detection settings")


def _domain(dom_id):
    d = next(d for d in load_annotations("human").domains if d.id == dom_id)
    return tuple(range(d.start, d.end + 1))


# ------------------------------------------------ the mapping instrument

def test_a_lining_against_itself_is_fully_identical():
    """Positive control: PIEZO1 against PIEZO1 is identity 1.0, nothing
    unreliable, nothing unaligned."""
    m = map_lining(_domain("inner_helix"), target="human")
    assert m.identity == 1.0 and m.n_different == 0 and m.n_unreliable == 0


def test_the_mapping_goes_through_the_alignment_and_not_the_residue_number():
    """No constant offset relates PIEZO1 to PIEZO2. Reading the paralogue at
    the same *number* gives chance-level identity on the inner helix, where the
    alignment gives the conserved answer; if the module ever indexed by
    number the two would agree, and this would fail."""
    helix = _domain("inner_helix")
    through_alignment = map_lining(helix).identity
    theirs = reference_entry("human_piezo2")["sequence"]
    ours = reference_entry("human")["sequence"]
    by_number = sum(ours[r - 1] == theirs[r - 1] for r in helix) / len(helix)
    assert through_alignment is not None and through_alignment > 0.7
    assert by_number < 0.3


def test_a_lining_with_nothing_readable_is_none_and_never_zero():
    for lining in ((), (10 ** 6,), (10 ** 6, 10 ** 6 + 1)):
        m = map_lining(lining)
        assert m.identity is None and m.fraction_different is None


def test_an_unreliable_window_is_unread_and_not_divergent():
    """Counts are exhaustive and unreliable positions are in neither the
    identical nor the different column."""
    blade = tuple(range(349, 395))      # THU2-THU3 linker: windows at chance
    m = map_lining(blade)
    assert (m.n_identical + m.n_different + m.n_unreliable + m.n_unaligned
            + m.n_out_of_range == m.n_lining == len(blade))
    reliable = m.n_identical + m.n_different
    assert m.n_unreliable > 0 and reliable < m.n_lining   # partly unread
    if m.identity is not None:
        assert m.identity == pytest.approx(m.n_identical / reliable)


def test_identity_agrees_with_the_registrys_own_number():
    """One route to the number: the registry's field is this function."""
    lining = _domain("inner_helix")[:12] + _domain("anchor")[:12]
    assert DS.paralogue_conservation(lining) == map_lining(lining).identity


def test_the_conserved_core_beats_the_blade_by_the_mapping_alone():
    """The independent ordering (no pocket involved): the inner helix is
    ~0.9 identical to PIEZO2 and the blade is not. A mapping that cannot
    reproduce it is not measuring conservation."""
    inner = map_lining(_domain("inner_helix")).identity
    blade = map_lining(sorted(periphery_residues("human"))).identity
    assert inner is not None and blade is not None
    assert inner > blade + 0.2


# ------------------------------------------------ the report

@pytest.fixture(scope="module")
def candidates():
    _need(*STATES)
    result = assess("7WLT", top=10)
    assert not isinstance(result, Refusal), result
    return result


def test_the_report_is_one_row_per_candidate_in_the_registry_order(candidates):
    rows = selectivity_report(candidates)
    assert [r["pocket_index"] for r in rows] == [c.pocket_index
                                                for c in candidates]
    for r, c in zip(rows, candidates):
        assert r["identity"] == c.piezo2_conserved       # one route
        assert r["same_cavity_as"] == c.same_cavity_as
        assert r["identity"] is None or 0.0 <= r["identity"] <= 1.0


def test_a_row_never_calls_a_site_selective_or_a_binding_site(candidates):
    for r in selectivity_report(candidates):
        text = r["caveat"].lower()
        assert "candidate site" in text
        assert "not a measured property of any compound" in text
        assert "is selective" not in text and "is a binding site" not in text


def test_a_candidate_with_too_little_readable_lining_gets_none(candidates):
    """Plant a candidate whose lining is entirely unmappable (human numbers
    beyond the sequence): None, not a low number that reads as selective."""
    planted = dataclasses.replace(candidates[0], residues=(10 ** 6 + 1,
                                                          10 ** 6 + 2),
                                  numbering="human")
    row = selectivity_report([planted])[0]
    assert row["identity"] is None and row["fraction_different"] is None


def test_a_refusal_is_passed_through_not_reported_on():
    refusal = Refusal("6KG7", "numbering cannot be read")
    assert selectivity_report(refusal) is refusal


@pytest.mark.parametrize("entry", ["6KG7", "9W7X", "6LQI"])
def test_unreadable_numbering_never_reaches_a_selectivity_row(entry):
    if not (STRUCTURE_DIR / f"{entry}.cif").exists():
        pytest.skip(f"{entry} not downloaded")
    result = assess(entry)
    assert isinstance(result, Refusal)
    assert selectivity_report(result) is result


def test_an_unreadable_candidate_numbering_is_refused(candidates):
    planted = dataclasses.replace(candidates[0], numbering="unknown")
    with pytest.raises(ValueError, match="numbering"):
        selectivity_report([planted])


def _exact_permutation_p(a, b):
    """P(mean difference >= observed) over every split of the pooled values."""
    import itertools
    pool, n = list(a) + list(b), len(a)
    obs = sum(a) / len(a) - sum(b) / len(b)
    hits = total = 0
    for idx in itertools.combinations(range(len(pool)), n):
        chosen = set(idx)
        x = [pool[i] for i in idx]
        y = [pool[i] for i in range(len(pool)) if i not in chosen]
        total += 1
        hits += (sum(x) / len(x) - sum(y) / len(y)) >= obs - 1e-12
    return hits / total


def test_exact_permutation_p_can_say_yes_and_no():
    """Calibration of the instrument used by the recorded result below."""
    assert _exact_permutation_p([1.0] * 4, [0.0] * 4) == pytest.approx(1 / 70)
    assert _exact_permutation_p([0.5, 0.5], [0.5, 0.5]) == 1.0


def test_core_versus_blade_over_candidates_is_a_recorded_null():
    """RECORDED RESULT, NOT A CALIBRATION. The mapping-only test above is what
    establishes that the instrument sees core-over-blade conservation. Over
    pocket candidates the ordering is NOT established: on 7WLT top=60 the 5
    distinct core-lined cavities average 0.668 identity to PIEZO2 and the 7
    blade-lined ones 0.597, difference +0.072, exact permutation p = 0.29.

    Why the groups look as they do (the grouping is left alone on purpose):
    the cap-lined cavities (ranks 1, 2, 42; the cap is PIEZO2's divergent
    exception, ~0.5) pull the core mean down, and the most conserved
    candidate, rank 6 (0.94), is labelled "mixed" because the anchor is not
    in CORE_DOMAINS.

    Self-revoking, in the manner of docs/NOT_PREREGISTERED_ROUND64.md: if the
    data ever separate (p <= 0.05) this FAILS, and the question reopens
    rather than a stale null standing. Empty groups fail loudly too."""
    _need(*STATES)
    rows = selectivity_report(assess("7WLT", top=ORDERING_TOP))
    groups = {"core": [], "blade": []}
    for r in rows:
        if r["same_cavity_as"] is None and r["identity"] is not None \
                and r["region"] in groups:
            groups[r["region"]].append(r["identity"])
    core, blade = groups["core"], groups["blade"]
    assert (len(core), len(blade)) == (5, 7), groups
    diff = sum(core) / len(core) - sum(blade) / len(blade)
    assert diff == pytest.approx(0.0716, abs=0.005)
    p = _exact_permutation_p(core, blade)
    assert p == pytest.approx(0.2917, abs=0.005)
    assert p > 0.05, ("the core-versus-blade ordering now separates over "
                      "candidates; the recorded null is revoked -- reopen it")


#: top 10 contains no blade-lined cavity, so the comparison would be empty;
#: 60 reaches 22 distinct cavities of both kinds.
ORDERING_TOP = 60
