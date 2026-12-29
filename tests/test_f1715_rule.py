"""The frozen F1715 rule, driven on constructed inputs whose verdict is known.

No structure and no detector: the arithmetic of §4-§5 is checked here against
cases built so that each clause can say yes and no, and the *order* of the
control's three states is pinned on the case where evaluating them
independently would contradict itself.
"""
from __future__ import annotations

import pytest

from piezo1.analysis import f1715_rule as R
from piezo1.analysis.f1715_rule import (ControlProtomer, ProtomerVolumes,
                                        control_outcome, decide, load_rule,
                                        verdict_name, weakest)

from preregistration_sites_checks import DOC, FROZEN, _text

RULE = load_rule()


def pv(slot, vc, vf, ev=True):
    return ProtomerVolumes(slot, ev, vc, vf)


def cp(slot, vc=0.0, vf=0.0, valid=True, ev=True, strict=False):  # noqa: D103
    return ControlProtomer(slot, valid, ev, vc, vf, strict, strict,
                           strict, strict)


FLAT3 = [pv(0, 0, 300), pv(1, 0, 250), pv(2, 0, 0)]       # clause 1 holds (2 of 3)
MOVED = lambda: [pv(0, 0, 300), pv(1, 0, 250), pv(2, 0, 280)]  # median d 280


def test_the_rule_is_read_from_the_document_and_equals_the_frozen_constants():
    assert load_rule() == FROZEN


def test_a_rule_block_with_a_missing_key_is_refused(tmp_path):
    bad = _text().replace("control_min_separation_A = 20\n", "")
    p = tmp_path / "doc.md"
    p.write_text(bad)
    with pytest.raises(ValueError):
        load_rule(p)
    p.write_text(_text().replace("```\nRULE\n", "```\nNOT\n"))
    with pytest.raises(ValueError):
        load_rule(p)


# ---------------------------------------------------------------- the control

def test_the_control_states_are_evaluated_fail_then_uninformative_then_pass():
    """Case where the two tests contradict if run independently: a large
    permissive |d| (so *fail*) with no strict side-chain contact anywhere (so
    *uninformative*). The stated order resolves it to fail."""
    big = [cp(0, 0, 400), cp(1, 0, 380), cp(2, 0, 390)]    # no strict contact
    out = control_outcome(MOVED(), big, RULE)
    assert out.state == "fail"
    assert not out.strict_contact_seen          # the 2nd test would say uninformative
    # the same protomers with the change removed are uninformative, not a pass
    quiet = [cp(i) for i in range(3)]
    assert control_outcome(MOVED(), quiet, RULE).state == "uninformative"
    # and with a strict contact and no change they pass
    ok = [cp(i, strict=True) for i in range(3)]
    assert control_outcome(MOVED(), ok, RULE).state == "pass"


def test_the_fail_threshold_is_inclusive_at_the_stated_fraction():
    f = MOVED()                                          # median d = 280
    half = RULE["control_max_fraction_of_f1715_change"] * 280
    at = [cp(i, 0, half, strict=True) for i in range(3)]
    under = [cp(i, 0, half - 1, strict=True) for i in range(3)]
    assert control_outcome(f, at, RULE).state == "fail"
    assert control_outcome(f, under, RULE).state == "pass"


def test_the_control_is_judged_by_absolute_change():
    """A control that *loses* volume on flattening still fails."""
    losing = [cp(i, 400, 0, strict=True) for i in range(3)]
    assert control_outcome(MOVED(), losing, RULE).state == "fail"


def test_invalid_or_unevaluable_protomers_leave_the_control_uninformative():
    ok = [cp(0, strict=True), cp(1, strict=True, valid=False),
          cp(2, strict=True, ev=False)]
    out = control_outcome(MOVED(), ok, RULE)
    assert out.state == "uninformative" and out.n_valid_evaluable == 1
    # ...and an invalidated protomer's change cannot make it fail either
    huge = [cp(0, 0, 0, strict=True), cp(1, 0, 900, strict=True, valid=False),
            cp(2, 0, 900, strict=True, valid=False)]
    assert control_outcome(MOVED(), huge, RULE).state == "uninformative"


def test_strict_contact_in_an_invalid_protomer_does_not_count():
    c = [cp(0), cp(1, strict=True, valid=False), cp(2)]
    assert control_outcome(MOVED(), c, RULE).state == "uninformative"


# ----------------------------------------------------------------- the rule

PASS3 = [cp(i, strict=True) for i in range(3)]


def test_two_of_three_supports_and_one_of_three_does_not():
    assert decide(FLAT3, PASS3, "confounded", RULE).name == R.VERDICT_SUPPORTED
    one = [pv(0, 0, 300), pv(1, 0, 20), pv(2, 0, 0)]
    v = decide(one, PASS3, "confounded", RULE)
    assert v.name == R.VERDICT_NOT and v.firm_null


def test_the_ratio_clause_is_what_rejects_a_cavity_the_curved_entry_has_too():
    both = [pv(0, 200, 300), pv(1, 190, 250), pv(2, 210, 280)]
    v = decide(both, PASS3, "confounded", RULE)
    assert v.name == R.VERDICT_NOT
    assert v.route == "curved_state_has_it_too" and not v.firm_null
    # exactly half is allowed (<=), just over is not
    edge = [pv(0, 150, 300), pv(1, 125, 250), pv(2, 0, 0)]
    assert decide(edge, PASS3, "confounded", RULE).clause1
    over = [pv(0, 150.1, 300), pv(1, 125.1, 250), pv(2, 0, 0)]
    assert not decide(over, PASS3, "confounded", RULE).clause1


def test_the_floor_is_inclusive_at_100():
    at = [pv(0, 0, 100), pv(1, 0, 100), pv(2, 0, 0)]
    assert decide(at, PASS3, "confounded", RULE).clause1
    under = [pv(0, 0, 99.9), pv(1, 0, 99.9), pv(2, 0, 0)]
    assert not decide(under, PASS3, "confounded", RULE).clause1


def test_too_few_evaluable_protomers_is_not_a_firm_null():
    f = [pv(0, 0, 300), pv(1, 0, 0, ev=False), pv(2, 0, 0, ev=False)]
    v = decide(f, PASS3, "confounded", RULE)
    assert v.name == R.VERDICT_NOT and v.route == "too_few_evaluable_protomers"
    assert not v.firm_null            # §6: says nothing about a cavity


def test_a_failed_control_is_not_a_firm_null_either():
    fail = [cp(i, 0, 400, strict=True) for i in range(3)]
    v = decide(FLAT3, fail, "confounded", RULE)
    assert v.name == R.VERDICT_NOT and v.route == "control_failed"
    assert v.clause1 and not v.firm_null


def test_an_uninformative_control_gives_the_weaker_supported_name():
    quiet = [cp(i) for i in range(3)]
    assert decide(FLAT3, quiet, "confounded", RULE).name == R.VERDICT_UNTESTED


def test_an_untagged_supported_verdict_does_not_exist():
    with pytest.raises(ValueError, match="untagged"):
        decide(FLAT3, PASS3, None, RULE)
    # but a null needs no tag: nothing is being supported
    assert verdict_name(False, "pass", False) == R.VERDICT_NOT
    one = [pv(0, 0, 300), pv(1, 0, 20), pv(2, 0, 0)]
    assert decide(one, PASS3, None, RULE).name == R.VERDICT_NOT


def test_the_three_names_are_exactly_the_documents():
    t = " ".join(_text().split())
    for name in (R.VERDICT_SUPPORTED, R.VERDICT_UNTESTED, R.VERDICT_NOT):
        assert name in t.replace("**", "")


def test_the_weakest_pairing_decides():
    strong = decide(FLAT3, PASS3, "confounded", RULE)
    mid = decide(FLAT3, [cp(i) for i in range(3)], "confounded", RULE)
    none = decide([pv(0, 0, 0)] * 3, PASS3, "confounded", RULE)
    assert weakest([strong, mid]).name == R.VERDICT_UNTESTED
    assert weakest([strong, mid, none]).name == R.VERDICT_NOT
    assert weakest([strong, strong]).name == R.VERDICT_SUPPORTED
    with pytest.raises(ValueError):
        weakest([])


def test_the_percolation_control_can_say_no_and_yes_and_nothing():
    from piezo1.analysis.f1715_rule import percolation_control
    assert percolation_control([(0, 900.0), (1, 450.0)], 3000.0)["state"] == "pass"
    out = percolation_control([(0, 900.0), (1, 3000.5)], 3000.0)
    assert out["state"] == "fail" and out["over_limit"] == [(1, 3000.5)]
    assert percolation_control([(0, 3000.0)], 3000.0)["state"] == "pass"   # edge inclusive
    assert percolation_control([], 3000.0)["state"] == "not_applicable"


def test_a_non_positive_f1715_change_marks_the_control_degenerate():
    """On a true null (d = 0 everywhere) |d_control| = 0 meets 'at least half
    of zero', so the literal rule says fail. Clause 1 fails anyway; the flag is
    what stops that being read as a control that detected something."""
    null = [pv(i, 100, 100) for i in range(3)]
    out = control_outcome(null, [cp(i, 100, 100, strict=True) for i in range(3)], RULE)
    assert out.state == "fail" and out.degenerate
    assert not control_outcome(MOVED(), [cp(i, strict=True) for i in range(3)],
                               RULE).degenerate
