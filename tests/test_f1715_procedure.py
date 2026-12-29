"""The F1715 procedure's mechanism, calibrated on planted pockets.

Everything here uses a pocket *constructed* with chosen lining atoms, so the
answer to "which protomer is this attributed to" or "does this contact count"
is known without running a detector. The real run is tested last, against the
frozen rule, and not before the mechanism has been shown able to fail.
"""
from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis import f1715_procedure as P
from piezo1.analysis.f1715_procedure import (pairings, pocket_contacts,
                                             restrict, shell_evaluable,
                                             slot_volumes)
from piezo1.analysis.pockets import Pocket
from piezo1.structure.protomers import well_resolved_chains

TARGET = 1715


@pytest.fixture(scope="module")
def s(structure_by_id):
    out = {k: structure_by_id(k) for k in ("7WLT", "7WLU", "6KG7")}
    if any(v is None for v in out.values()):
        pytest.skip("structures not downloaded; run python -m piezo1.io.fetch")
    return out


@pytest.fixture(scope="module")
def sub(s):
    t = s["7WLT"]
    common = P.common_residues(t, s["7WLU"])
    return restrict(t, common), well_resolved_chains(t), common


def _atoms(sub_s, chain, res, backbone=None):
    m = (sub_s.chain == chain) & (sub_s.res_seq == res)
    if backbone is not None:
        m &= np.isin(sub_s.atom_name, ["N", "CA", "C", "O"]) == backbone
    return np.flatnonzero(m)


def _pocket(atoms, volume):
    return Pocket(1, np.zeros((1, 3)), np.ones(1), atom_indices=np.asarray(atoms),
                  meta={"volume": volume})


def test_the_restricted_structure_is_what_atom_indices_index(sub, s):
    """§1.1 step 5, Indexing: indices are into the *filtered* array. The same
    index read against the whole structure names a different residue."""
    ss, (a, _b, _c), _ = sub
    idx = _atoms(ss, a, TARGET)
    assert len(idx) == 11
    p = _pocket(idx, 100.0)
    assert pocket_contacts(p, ss, a, TARGET) == 11
    full = s["7WLT"]
    assert not (full.res_seq[idx] == TARGET).all(), (
        "restricted and full indices coincide: the indexing test cannot fail")


def test_permissive_counts_the_backbone_and_strict_does_not(sub):
    ss, (a, *_), _ = sub
    bb = _pocket(_atoms(ss, a, TARGET, backbone=True), 100.0)
    sc = _pocket(_atoms(ss, a, TARGET, backbone=False), 100.0)
    assert pocket_contacts(bb, ss, a, TARGET) == 4
    assert pocket_contacts(bb, ss, a, TARGET, side_chain_only=True) == 0
    assert pocket_contacts(sc, ss, a, TARGET, side_chain_only=True) == 7


def test_a_pocket_touching_two_protomers_is_attributed_once_to_the_larger(sub):
    ss, (a, b, c), _ = sub
    both = _pocket(np.concatenate([_atoms(ss, a, TARGET)[:3], _atoms(ss, b, TARGET)]), 900.0)
    v, who = slot_volumes([both], ss, [a, b, c], TARGET)
    assert v == [0.0, 900.0, 0.0] and who[1] is both and who[0] is None


def test_a_tie_goes_to_the_first_slot_and_the_larger_remaining_pocket_is_used(sub):
    ss, (a, b, c), _ = sub
    tie = _pocket(np.concatenate([_atoms(ss, a, TARGET)[:2], _atoms(ss, b, TARGET)[:2]]), 500.0)
    small = _pocket(_atoms(ss, b, TARGET), 120.0)
    big = _pocket(_atoms(ss, b, TARGET)[:5], 700.0)
    v, _ = slot_volumes([tie, small, big], ss, [a, b, c], TARGET)
    assert v == [500.0, 700.0, 0.0]      # tie -> a; b takes its largest remaining


def test_no_pocket_means_zero_not_missing(sub):
    ss, chains, _ = sub
    assert slot_volumes([], ss, chains, TARGET)[0] == [0.0, 0.0, 0.0]


def test_the_shell_check_passes_on_a_complete_pair_and_fails_on_a_planted_gap(s, sub):
    t, u = s["7WLT"], s["7WLU"]
    ss, (a, *_), common = sub
    ok, why = shell_evaluable(t, a, t, a, TARGET, common, 10.0)   # curved vs itself
    assert ok, why
    # remove every side-chain atom of one neighbour in the "flat" copy
    nb = next(r for r in range(TARGET + 1, TARGET + 6)
              if r in common and t.res_name[(t.chain == a) & (t.res_seq == r)][0] != "GLY")
    gap = (t.chain == a) & (t.res_seq == nb) & ~np.isin(t.atom_name, ["N", "CA", "C", "O"])
    assert gap.any()
    ok2, why2 = shell_evaluable(t, a, t.subset(~gap), a, TARGET, common, 10.0)
    assert not ok2 and str(nb) in why2


def test_a_shell_residue_outside_the_common_set_fails_it(s, sub):
    t = s["7WLT"]
    _, (a, *_), common = sub
    ok, _ = shell_evaluable(t, a, t, a, TARGET, common - {TARGET + 1}, 10.0)
    assert not ok


def test_the_pairing_recovers_a_planted_reordering(s, sub):
    """A copy of 7WLT whose chain blocks come in a different order: the
    correspondence must undo exactly that, at ~0 RMSD, while the by-position
    pairing (0, 1, 2) must be measurably worse."""
    t = s["7WLT"]
    _, (a, b, c), common = sub
    order = np.concatenate([np.flatnonzero(t.chain == x) for x in (b, a, c)])
    twin = t.subset(order)
    assert well_resolved_chains(twin) == [b, a, c]
    perms, info = pairings(t, twin, common, 1.25)
    assert perms[0] == (1, 0, 2)                 # t's slot 0 (a) is twin's index 1
    assert info["rmsd"][perms[0]] < 1e-3
    assert info["rmsd"][(0, 1, 2)] > 1.0         # the wrong pairing is not near-zero


def test_7wlu_onto_7wlt_pairs_by_shape_not_by_label(s, sub):
    _, _, common = sub
    perms, info = pairings(s["7WLT"], s["7WLU"], common, 1.25)
    assert info["rmsd"][perms[0]] < 25.0            # the paper's 12.3 Å regime
    assert max(info["rmsd"].values()) > 60.0        # a wrong pairing is far off


def test_overrides_and_unreadable_numbering_are_refused(s):
    from piezo1.parameters import PARAMETERS
    PARAMETERS.set_value("pockets.r_max", 6.0)
    try:
        with pytest.raises(RuntimeError, match="overrides"):
            P.run_f1715("7WLT", "7WLU", TARGET, 2223)
    finally:
        PARAMETERS.reset()
    from piezo1.analysis.f1715_coverage import NumberingRefused
    with pytest.raises(NumberingRefused):
        P.run_f1715("7WLT", "6KG7", TARGET, 2223)


def test_a_true_null_gives_no_difference_and_is_not_supported(s):
    """7WLT against itself: every d is exactly 0 by construction, so whatever
    the detector finds at F1715 the verdict must be Not supported, and the
    control's 'fail' must be flagged as the trivial one it is."""
    r = P.run_f1715("7WLT", "7WLT", TARGET, 2223)
    assert r["verdict"] == "Not supported"
    for pp in r["per_pairing"]:
        assert all(p["v_curved"] == p["v_flat"] for p in pp["f1715"])
        assert all(c["v_curved"] == c["v_flat"] for c in pp["control"])
        assert pp["verdict"]["control"]["degenerate"]


def test_the_residue_numbers_the_script_holds_are_the_documents():
    import importlib.util
    import re
    from pathlib import Path
    from preregistration_sites_checks import _text
    spec = importlib.util.spec_from_file_location(
        "run_f1715", Path(__file__).resolve().parent.parent / "scripts" / "run_f1715.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    doc = " ".join(_text().split())
    assert f"mouse **F1715** is human **F{mod.TARGET_HUMAN}**" in doc
    assert f"(human F{mod.CONTROL_HUMAN}**" in doc or f"human F{mod.CONTROL_HUMAN}" in doc
    assert (mod.CURVED, mod.FLAT) == ("7WLT", "7WLU")
    assert re.search(r"V\(7WLU\) against V\(7WLT\)", doc)


def test_other_entries_are_reported_unpaired_and_never_decide(s):
    r = P.other_entry_report("7WLU", TARGET)
    assert r["paired"] is False and r["decides_the_verdict"] is False
    assert set(r["atoms_modelled"].values()) == {5}        # N CA C O CB


@pytest.fixture(scope="module")
def real(s):
    return P.run_f1715("7WLT", "7WLU", TARGET, 2223)


def test_the_frozen_rule_on_the_real_entries_gives_the_recorded_verdict(real):
    """The recorded outcome of applying §5 once. If a change to the detector
    or the procedure moves it, this fails and the Result document has to be
    re-derived -- it is not edited to match."""
    from piezo1.analysis.f1715_rule import VERDICT_SUPPORTED
    assert real["verdict"] == VERDICT_SUPPORTED
    assert real["control_state"] == "pass" and not real["firm_null"]
    assert real["pairing"]["ambiguous"]                 # 3 pairings within 1.25x
    assert len(real["per_pairing"]) == 3
    for pp in real["per_pairing"]:
        assert pp["tag"] == "confounded"                # from coordinates
        assert pp["verdict"]["name"] == VERDICT_SUPPORTED
        # both contact readings reported for every protomer and both entries
        for c in pp["control"]:
            assert c["valid"] and c["evaluable"]
            assert c["strict_curved"] and c["strict_flat"]
            assert c["permissive_curved"] and c["permissive_flat"]
        assert all(f["evaluable"] for f in pp["f1715"])


def test_the_percolation_control_fails_on_the_real_pocket(real):
    """The cavity the rule is satisfied by is a groove: 21-24 thousand cubic
    Angstrom and 176 lining residues, against a drug-sized band ending at 3000
    and a curved-state pocket of ~2200. The control exists to say exactly this."""
    assert real["percolation"]["state"] == "fail"
    for pp in real["per_pairing"]:
        assert pp["percolation"]["state"] == "fail"
        for row in pp["f1715_pockets_flat"]:
            assert row["volume"] > 10 * 3000 / 3 and row["n_lining"] > 100
        for row in pp["f1715_pockets_curved"]:
            assert row["volume"] < 3000


def test_the_control_could_have_failed_and_did_not(real):
    """|d_control| is 6-35 A^3 against F1715's ~20,800: a thousandth, where
    the fail line is one half."""
    for pp in real["per_pairing"]:
        out = pp["verdict"]["control"]
        assert out["median_abs_d_control"] < 0.01 * out["median_d_f1715"]
        assert not out["degenerate"]


def test_the_result_document_states_the_tagged_name_and_the_failed_control(real):
    from pathlib import Path
    doc = (Path(__file__).resolve().parent.parent / "docs"
           / "RESULT_SITES_F1715.md").read_text()
    flat = " ".join(doc.split())
    assert "Supported, confounded (ring unmodelled in 7WLU)" in flat
    assert "Percolation control: FAIL" in flat
    assert "not evidence that the cavity is conformation-dependent" in flat
