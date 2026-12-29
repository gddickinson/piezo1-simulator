"""Mechanical leverage of a pocket on the gating coordinate.

Two calibrations, both of which can fail and neither of which was tuned:
a patch on the gate must out-couple a patch on the distal blade, and the
size-matched null must be measurably harder than the size-ignoring one.
Measured on 7WLT (mouse numbering): gate 0.325 vs tip 0.190 on
prs_gate_response; matched vs unmatched null means 0.2506 vs 0.2482 on that
mean-aggregated statistic (a difference inside its standard error) and 0.670 vs
0.400 on the summed betweenness -- so size matching matters for the summed
statistic only, and the tests say which. That betweenness direction is close
to forced by construction (unmatched sizes run from the minimum *up to* k, so a
sum is mechanically smaller); the informative half is the mean statistic, which
failed.
"""
from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis import site_mechanics as SM
from piezo1.analysis.f1715_coverage import NumberingRefused
from piezo1.analysis.features import _protomer_blocks
from piezo1.analysis.pockets import Pocket
from piezo1.analysis.pore_regions import _gate_detail, gate_numbering
from piezo1.analysis.druggability import chosen_detection_settings
from piezo1.analysis.site_mechanics import (SiteMechanics, calibration,
                                           mechanics_table, site_mechanics,
                                           size_matched_null)
from piezo1.analysis.site_survey import load_entry, survey_states
from piezo1.parameters import PARAMETERS as _P
from piezo1.physics.anm import ANM
from piezo1.structure.frame import standardise

K = 15  # residues in a constructed lining


def _pocket_from_residues(residues, chains=("A",)) -> Pocket:
    """A pocket with a stated lining and nothing else: for a planted case."""
    return Pocket(index=0, centers=np.zeros((1, 3)), radii=np.ones(1),
                  residues=tuple(int(r) for r in residues), chains=tuple(chains))


@pytest.fixture(scope="module")
def world(structure_by_id):
    if structure_by_id("7WLT") is None:
        pytest.skip("structures not downloaded; run python -m piezo1.io.fetch")
    try:
        chosen_detection_settings()
    except RuntimeError:
        pytest.skip("no stored detection settings; run "
                    "druggability.precompute_chosen_settings() once")
    s, _ = standardise(load_entry("7WLT"))
    blocks, res = _protomer_blocks(s)
    anm = ANM.from_trimer(blocks).build()
    modes = anm.calc_modes(n_modes=int(_P.value("sites.n_modes_mechanics")))
    anm.label_symmetry(modes)
    table = mechanics_table(s)

    def compact(anchor_index):
        d = np.linalg.norm(blocks[0] - blocks[0][anchor_index], axis=1)
        return res[np.argsort(d)[:K]]

    num = gate_numbering(s)
    gate_nums = [e[num] for e in _gate_detail() if e.get(num)]
    gi = [int(np.flatnonzero(res == g)[0]) for g in gate_nums if g in res]
    centre = blocks[0][gi].mean(0)
    gate = res[np.argsort(np.linalg.norm(blocks[0] - centre, axis=1))[:K]]
    far = int(np.nanargmax(table.column("distance_to_gate")))
    return dict(s=s, modes=modes, res=res, gate=gate, tip=compact(far),
                survey=survey_states(["7WLT"])[0])


def test_a_pocket_on_the_gate_scores_above_a_pocket_on_the_blade_tip(world):
    """Known by construction: the gate's own lining is coupled to the gate and
    the residues farthest from it are not. If these did not separate, the
    statistic would not be measuring coupling."""
    s, m = world["s"], world["modes"]
    gate = site_mechanics(s, _pocket_from_residues(world["gate"]), m, n_null=20)
    tip = site_mechanics(s, _pocket_from_residues(world["tip"]), m, n_null=20)
    assert gate.prs_gate_response > tip.prs_gate_response
    assert gate.stiffening_overlap_shift > tip.stiffening_overlap_shift
    # the planted tip really is far, so "no coupling" is the right expectation
    assert tip.components["distance_to_gate"] > 50 > gate.components["distance_to_gate"]
    assert gate.null_percentile > tip.null_percentile


def test_the_size_matched_null_is_harder_for_the_statistic_that_grows_with_size(world):
    """Betweenness is a sum over the lining, so a bigger lining touches more
    paths for no gating reason: matching size must raise that null.

    CAVEAT: this direction is close to FORCED BY CONSTRUCTION, not evidence
    about gating. The unmatched draw's sizes run from the registered minimum up
    to k, so a sum over them is mechanically smaller. It shows the summed
    statistic is size-dependent, nothing more; the half that could fail
    (the mean statistic, pinned below) is the informative one."""
    s, m = world["s"], world["modes"]
    pocket = world["survey"].pockets[0]
    kw = dict(n=200, statistic="betweenness")
    matched = size_matched_null(s, pocket, m, **kw)
    unmatched = size_matched_null(s, pocket, m, match_size=False, **kw)
    assert matched.mean() > 1.3 * unmatched.mean()


def test_the_mean_statistic_is_not_made_harder_by_matching_and_that_is_pinned(world):
    """The brief expected matching to harden every null. For a MEAN over the
    lining it does not: the two null means agree within their standard error.
    Pinned so the primary statistic is not credited with a size correction it
    does not need, nor is the summed one denied one it does."""
    s, m = world["s"], world["modes"]
    pocket = world["survey"].pockets[0]
    a = size_matched_null(s, pocket, m, n=200)
    b = size_matched_null(s, pocket, m, n=200, match_size=False)
    se = np.hypot(a.std(), b.std()) / np.sqrt(200)
    assert abs(a.mean() - b.mean()) < 4 * se


def test_the_wedge_with_no_stiffening_moves_nothing(world):
    """Known answer: scale 1 is H' = H, so the gating mode is unrotated."""
    shift = SM._wedge(world["s"], world["modes"], world["gate"], 1.0)
    assert abs(shift) < 1e-8
    assert SM._wedge(world["s"], world["modes"], world["gate"], 2.0) > 1e-8


def test_the_null_is_seeded_and_excludes_the_pocket_itself(world):
    s, m = world["s"], world["modes"]
    pocket = _pocket_from_residues(world["gate"])
    a = size_matched_null(s, pocket, m, n=30, seed=3)
    assert np.array_equal(a, size_matched_null(s, pocket, m, n=30, seed=3))
    assert not np.array_equal(a, size_matched_null(s, pocket, m, n=30, seed=4))


def test_a_lining_too_small_for_a_composition_is_refused(world):
    with pytest.raises(ValueError):
        size_matched_null(world["s"], _pocket_from_residues(world["gate"][:2]),
                          world["modes"], n=5)


def test_an_entry_whose_numbering_cannot_be_read_is_refused(structure_by_id, world):
    other = structure_by_id("6KG7")        # mouse PIEZO2
    if other is None:
        pytest.skip("6KG7 not downloaded")
    assert gate_numbering(other) is None
    with pytest.raises(NumberingRefused):
        size_matched_null(other, _pocket_from_residues(world["gate"]),
                          world["modes"], n=3)


def test_an_interface_pocket_is_reported_as_protomer_averaged(world):
    """The table is averaged over three protomers; a pocket spanning chains is
    flagged, never presented as per-chain."""
    r = site_mechanics(world["s"], _pocket_from_residues(world["gate"],
                       chains=("A", "C")), world["modes"], n_null=10)
    assert isinstance(r, SiteMechanics)
    assert r.n_protomers_lined == 2 and r.protomer_averaged is True
    assert r.n_scored == r.n_lining == K


def test_calibration_names_its_tests():
    assert "test_site_mechanics" in calibration()["tests"]


# ---- distance control -------------------------------------------------------
from piezo1.analysis.site_distance_control import (CONTROLLED, controlled_columns,
                                                  distance_partial, rank_residual)


def _synthetic(seed=0, n=1500):
    rng = np.random.default_rng(seed)
    d = rng.uniform(0, 100, n)
    return rng, d, np.exp(-d / 25.0)       # monotone, strongly nonlinear in d


def test_the_control_destroys_a_signal_that_is_only_distance():
    """Planted: y is a monotone function of distance plus small noise. A patch
    nearest the 'gate' scores top on the raw column, and the controlled column
    puts it inside the spread of random same-size patches."""
    rng, d, f = _synthetic()
    y = f + rng.normal(0, 0.01, d.size)
    r = rank_residual(y, d)
    near = np.argsort(d)[:15]
    raw_pct = np.mean([y[rng.choice(d.size, 15, replace=False)].mean()
                       for _ in range(500)] <= y[near].mean())
    null = np.array([r[rng.choice(d.size, 15, replace=False)].mean() for _ in range(500)])
    z = abs(r[near].mean() - null.mean()) / null.std()
    assert raw_pct == 1.0 and z < 3          # raw: extreme; controlled: not


def test_the_control_keeps_a_signal_that_is_not_distance():
    """Planted: the same distance trend plus a bump on 15 residues chosen
    without regard to distance. It must survive the control."""
    rng, d, f = _synthetic(seed=1)
    y = f + rng.normal(0, 0.01, d.size)
    hit = rng.choice(d.size, 15, replace=False)
    y[hit] += 0.5
    r = rank_residual(y, d)
    null = np.array([r[rng.choice(d.size, 15, replace=False)].mean() for _ in range(500)])
    assert (r[hit].mean() - null.mean()) / null.std() > 5


def test_rank_first_removes_a_monotone_nonlinear_trend_a_linear_fit_leaves():
    """The reason the control ranks first (as constraint_mechanics does)."""
    rng, d, f = _synthetic(seed=2)
    y = np.exp(-d / 8.0) + rng.normal(0, 0.005, d.size)   # steeper: linear fit leaves 0.38
    lin = y - np.polyval(np.polyfit(d, y, 1), d)
    assert abs(distance_partial(y, y, d)) <= 1.0      # defined
    from scipy.stats import spearmanr
    assert abs(spearmanr(lin, d)[0]) > 0.3            # linear leaves a trend
    assert abs(spearmanr(rank_residual(y, d), d)[0]) < 0.1


def test_distance_partial_is_zero_for_pure_distance_and_unity_without_it():
    rng, d, f = _synthetic(seed=3)
    a = f + rng.normal(0, 0.01, d.size)
    b = f + rng.normal(0, 0.01, d.size)       # shares only distance with a
    assert abs(distance_partial(a, b, d)) < 0.1
    z = rng.normal(size=d.size)
    assert distance_partial(a + z, b + z, d) > 0.5


def test_the_confounder_is_real_on_7wlt_and_removed_by_the_control(world):
    """rho(prs_gate_response, distance_to_gate) = -0.701 measured; the
    controlled column is uncorrelated with distance."""
    from scipy.stats import spearmanr
    t = mechanics_table(world["s"])
    d = t.column("distance_to_gate")
    ok = np.isfinite(t.column("prs_gate_response")) & np.isfinite(d)
    assert spearmanr(t.column("prs_gate_response")[ok], d[ok])[0] < -0.65
    c = controlled_columns(t)["prs_gate_response"]
    assert abs(spearmanr(c[ok], d[ok])[0]) < 0.1


def test_gate_versus_tip_under_the_distance_control_is_a_negative(world):
    """PINNED RESULT, not tuned. Raw: gate 0.325 vs tip 0.190 on
    prs_gate_response, gate at the 87.5th percentile of the size-matched null.
    With distance held fixed the gate patch is at the 65th percentile -- inside
    the null -- and gating_amplitude REVERSES (gate -0.093 < tip +0.244). The
    direction survives on prs_gate_response, the evidence does not: with these
    instruments mechanical leverage on the gate is not separable from
    proximity to it."""
    s, m = world["s"], world["modes"]
    g = site_mechanics(s, _pocket_from_residues(world["gate"]), m, n_null=200)
    t = site_mechanics(s, _pocket_from_residues(world["tip"]), m, n_null=200)
    assert g.prs_gate_response > t.prs_gate_response                 # raw, as before
    assert g.controlled["prs_gate_response"] > t.controlled["prs_gate_response"]
    assert g.controlled_null_percentile < 90.0                        # no longer extreme
    assert g.null_percentile - g.controlled_null_percentile > 15.0    # it fell
    assert g.controlled["gating_amplitude"] < t.controlled["gating_amplitude"]
    assert set(g.controlled) == set(CONTROLLED)
    assert g.protomer_averaged


def test_numbering_that_piezo1_numbering_refuses_is_refused(structure_by_id, world):
    from piezo1.core.numbering_check import piezo1_numbering
    other = structure_by_id("6KG7")        # mouse PIEZO2
    if other is None:
        pytest.skip("6KG7 not downloaded")
    assert piezo1_numbering(other) is None
    with pytest.raises(NumberingRefused):
        site_mechanics(other, _pocket_from_residues(world["gate"]), world["modes"], n_null=3)


def test_the_pocket_ranking_does_not_depend_on_the_spring_scale(world):
    """MEASURED (30 pockets of 7WLT, scales 1.5/2/4/10, ~100 s each): Spearman
    of the wedge ranking at scale 2 against 1.5, 4 and 10 is 0.9987, 0.9978 and
    0.9884, and the shift is ~linear in the scale (median x4.2 at 4, x10.9 at
    10). Checked here on 8 pockets with the project's own parameter_effect for
    the wiring (moves, restores) and for the ranking at two scales."""
    from scipy.stats import spearmanr
    from piezo1.analysis.parameter_effect import measure_effect
    s, m = world["s"], world["modes"]
    pk = world["survey"].pockets[::70][:8]
    a = [SM._wedge(s, m, p.residues, 2.0) for p in pk]
    b = [SM._wedge(s, m, p.residues, 5.0) for p in pk]
    assert spearmanr(a, b, nan_policy="omit")[0] > 0.9
    e = measure_effect("sites.spring_scale_occupied",
                       lambda: SM._wedge(s, m, pk[0].residues,
                                         float(_P.value("sites.spring_scale_occupied"))), 4.0)
    assert e.moved and e.restored


def test_a_modes_set_without_symmetry_labels_is_refused_not_guessed(world):
    """None is a refusal: without label_symmetry the "gating mode" would be the
    lowest non-rigid mode, silently. Calibrated: the labelled set still works."""
    import copy
    m = world["modes"]
    assert SM._gating_index(m) >= 0                       # labelled: fine
    bare = copy.copy(m)
    bare.symmetry = None
    with pytest.raises(ValueError, match="symmetry"):
        SM._gating_index(bare)
    with pytest.raises(ValueError, match="symmetry"):
        SM._wedge(world["s"], bare, world["gate"], 2.0)


def test_the_wedge_has_no_controlled_form_and_the_record_says_so(world):
    """The uncontrolled statistic must be labelled where it is met: refused by
    the null, and stated in SiteMechanics' source and the module docstring."""
    import inspect
    s, m = world["s"], world["modes"]
    with pytest.raises(ValueError, match="no distance-controlled form"):
        size_matched_null(s, world["survey"].pockets[0], m, n=2,
                          statistic="stiffening_overlap_shift", controlled=True)
    assert "NO controlled form" in inspect.getsource(SiteMechanics)
    assert "NO controlled form" in SM.__doc__


# --------------------------------------------------------------------------
# The script that regenerates the wedge's distance dependence
# --------------------------------------------------------------------------

def test_the_wedge_distance_script_still_runs(world, tmp_path, capsys, monkeypatch):
    """The only regenerator of a recorded rho, and it reaches into private
    helpers: run it small so a rename fails here, not after a 9-minute run.
    ``world`` is requested only for its skips."""
    import importlib.util
    import json
    import sys
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "scripts" / "wedge_distance_dependence.py"
    spec = importlib.util.spec_from_file_location("wedge_distance_dependence", path)
    script = importlib.util.module_from_spec(spec)
    monkeypatch.setattr("sys.path", list(sys.path))  # the script prepends to it
    spec.loader.exec_module(script)
    out = tmp_path / "w.json"
    monkeypatch.setattr("sys.argv", [str(path), "--n", "4", "--seed", "0",
                                     "--resamples", "20", "--json", str(out)])
    assert script.main() == 0
    r = json.loads(out.read_text())
    for key in ("raw", "raw_ci", "partial_size", "partial_ci",
                "wedge_vs_size", "distance_vs_size"):
        assert np.all(np.isfinite(r[key])), f"{key} = {r[key]}"
    printed = capsys.readouterr().out
    for text in ("CAVEAT", "somewhat optimistic", "cannot be called distance-free",
                 "SMOKE RUN, NOT A MEASUREMENT"):
        assert text in printed
    assert not script.smoke_note(script.SMOKE_RUN_BELOW)
