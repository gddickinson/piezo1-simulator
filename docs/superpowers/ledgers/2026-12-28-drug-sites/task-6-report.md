# Task 6 report: site_mechanics

Commits: a4c1c66 (two preliminary corrections), 21a1c98 (the module).

## Preliminary corrections (a4c1c66)
- tests/test_site_controls.py docstring: "detector rank 4" -> 3 (the docstring wrapped across two lines, so a line-number sed missed it; fixed by string match).
- plan lines 552 and 565: signature now `random_pocket_null(survey, n=200, seed=0, *, volume)`; the call passes `volume=yoda1.volume`. Nothing else in the plan changed.

## Design decisions followed
- A: gate residues come from `pore_regions._gate_detail()` with numbering from `gate_numbering()`; None raises `NumberingRefused`. (`gate_mask` not used: it masks pore slices.)
- B: three of the four quantities are aggregated from `build_feature_table` (cached per structure, ~4.8 s, SASA and conservation off). Betweenness is SUMMED (fraction of paths through a residue), the others are means. Only the wedge is new, built on `physics.anm.build_hessian`: H' = H + (s-1) * H_lining is exact because springs are linear in k, so no spring law is reimplemented. Protomer-averaging caveat is in the module docstring and in `SiteMechanics` (`n_protomers_lined`, `protomer_averaged=True`).
- C: `size_matched_null(structure, pocket, modes, n=None, seed=0, match_size=True, statistic="prs_gate_response")`.
- D: `_pocket_from_residues` is a test helper.
- Wedge definition (mine, the brief did not define it): 1 - max_k |<g, g'_k>| over the 20 lowest perturbed modes, g = first A-symmetric baseline mode; applied to all three protomer copies at once.

## Timing (decision E), measured before running the null
Commands: scratch probes in the session scratchpad, 7WLT, ANM on 1353 residues x 3 chains (4059 C-alpha sites, not 120k atoms).
- Feature table: 4.8 s (once per structure). Survey of 7WLT: 19 s (566 pockets).
- One wedge draw (Hessian rebuild + 20-mode eigsh): 3.2 s. Three draws: 9.6 s.
- Table-statistic draws (prs_gate_response, betweenness, gating_amplitude): negligible.
Consequence: 100 draws of the wedge null is about 5.3 min per pocket, too dear to run per pocket. So `site_mechanics()` computes the cheap prs_gate_response null (n=100 default) and the wedge null is opt-in via `statistic="stiffening_overlap_shift"`. No wedge null has been run at scale; the draw count stayed 100 and the source_note records the cost.

## Calibration 1: gate vs blade tip. PASSED (not tuned)
Patches of 15 residues, 7WLT mouse numbering. Gate = 15 nearest C-alpha to the three curated gate residues (2473, 2476, 2480); tip = 15 nearest to the residue farthest from the gate (872, 101 A away).
| | prs_gate_response | wedge shift | betweenness | distance_to_gate |
|---|---|---|---|---|
| gate | 0.325 | 1.1e-6 | 3.75 | 3.9 A |
| tip | 0.190 | 3.5e-9 | 0.08 | 96.6 A |
Gate > tip on all, and by 300x on the wedge. Caveat: PRS gate response "falls off with distance to the gate by construction" (FEATURE_NOTES), so this separation shows the instrument is not inverted; it is not evidence that a pocket's coupling is more than its proximity.

## Calibration 2: size-matched null harder than unmatched. PARTLY FAILED, as the brief's premise is only half right
Pocket 0 of the 7WLT survey (23 lining residues), 200 draws each.
| statistic | matched mean (sd) | unmatched mean (sd) |
|---|---|---|
| prs_gate_response (mean-aggregated) | 0.2506 (0.048) | 0.2482 (0.049) |
| betweenness (summed) | 0.670 (1.00) | 0.400 (0.73) |
| gating_amplitude (mean) | 0.0134 | 0.0137 |
- For the mean statistics matching does NOT make the null harder: difference 0.0024 against a standard error of about 0.0049. The test `test_the_mean_statistic_is_not_made_harder_by_matching_and_that_is_pinned` pins that.
- For the summed betweenness it does (1.7x), asserted at >1.3x. Caveat: the unmatched draw sizes run from the registered minimum (3) up to the pocket's count, so for a sum that direction is close to forced by construction; it shows the sum is size-dependent, not that the matching is clever. "Unmatched" had no definition in the brief; this one is mine.
- The brief's test (default statistic, matched.mean() > unmatched.mean()) would be a coin flip on prs_gate_response, so it was split into the two tests above.

## Other tests (all in tests/test_site_mechanics.py)
Wedge with scale 1 gives shift < 1e-8 while scale 2 gives more (known answer); null seeded and reproducible; a 2-residue lining is refused; a PIEZO2 entry (6KG7) raises NumberingRefused; an A,C interface pocket reports n_protomers_lined=2 and protomer_averaged=True.

## Verification
- `pytest tests/test_site_mechanics.py`: 9 passed.
- `python scripts/build_parameters.py` (194 registered), `python -m piezo1.parameter_audit`: clean. The first audit failed on `n_lining: int = 0` style zero defaults; fixed by making those fields required.
- `pytest tests/test_calibration.py tests/test_tiers.py tests/test_parameters.py tests/test_site_mechanics.py tests/test_imports.py tests/test_architecture.py`: all pass (1 skip).
- Full suite and GUI smoke test NOT run. SESSION_LOG.md, ROADMAP.md and SCIENCE.md not updated; INTERFACE.md was.

## Concerns
- The wedge shifts are tiny (1e-9 to 1e-6): doubling 15-23 springs barely rotates a collective mode. Fine as a ranking, meaningless as a magnitude.
- Four parameters registered: spring_scale_occupied 2.0 (round doubling, no measured value), null_draws 100, null_size_tolerance 0.1, n_modes_mechanics 20.
- Pocket.residues are assumed to be in the structure's own numbering (true for survey output); the module does not verify it.


## Distance control

Follow-up to the concern above. All numbers on 7WLT (mouse numbering), `piezo1` env. New module `piezo1/analysis/site_distance_control.py` (rank_residual, controlled_columns, distance_partial); `site_mechanics.py` now 241 lines.

### 1. The control (built)
Rank-first partial, following `constraint_mechanics.partial_spearman`: each per-residue column is replaced by the residual of its rank (/n) after the rank of `distance_to_gate` is regressed out; a pocket and its size-matched null are both aggregated over those residuals. `SiteMechanics.controlled` (gating_amplitude, prs_gate_response, betweenness) and `controlled_null_percentile` sit BESIDE the raw fields; `size_matched_null(..., controlled=True)`. The wedge has no per-residue column, so it is not residualised; across 30 pockets its raw rho with mean lining distance is -0.080 (not a distance proxy in that sample).
Confounder, raw vs controlled column rho against distance (Spearman, 1353 residues): prs_gate_response -0.701 -> -0.062; gating_amplitude +0.497 -> +0.074; betweenness +0.208 -> -0.333 (a Spearman artefact of heavy ties in rank space: the Pearson of the residual with distance rank is zero by construction; noted, not hidden).
Test: `test_the_confounder_is_real_on_7wlt_and_removed_by_the_control`.

### 2. Calibration that can fail both ways
- Destroys distance-only signal: `test_the_control_destroys_a_signal_that_is_only_distance` (raw patch at percentile 1.0, controlled z < 3).
- Keeps a non-distance signal: `test_the_control_keeps_a_signal_that_is_not_distance` (planted bump, z > 5).
- Rank-first vs linear: `test_rank_first_removes_a_monotone_nonlinear_trend_a_linear_fit_leaves` (linear residual rho 0.378 with distance; rank-first -0.081).
- `test_distance_partial_is_zero_for_pure_distance_and_unity_without_it`.
Registered in `tests/calibration_register.py`; `site_mechanics` and `site_distance_control` added to `CHECKING_MODULES` in `tests/test_calibration.py` (site_mechanics was not there before).

### 3. Gate versus blade tip under the control: A NEGATIVE, pinned
15-residue patches, n_null=200, seed 0. Test: `test_gate_versus_tip_under_the_distance_control_is_a_negative`.
| | raw prs | raw null pct | controlled prs | controlled null pct | controlled gating_amp | controlled betweenness (sum) |
|---|---|---|---|---|---|---|
| gate | 0.325 | 87.5 | +0.053 | 65.0 | -0.093 | 4.62 |
| tip  | 0.190 | 8.0  | -0.102 | 25.5 | +0.244 | 0.06 |
Plainly: with distance held fixed the gate patch is at the 65th percentile of the size-matched null, inside it; the 87.5th was already unremarkable and is largely proximity. gating_amplitude REVERSES (gate below tip). prs_gate_response keeps its direction (gate > tip) but not its evidence. Conclusion: with these instruments, mechanical leverage on PIEZO1's gate is not separable from proximity to it. Nothing was tuned; the earlier raw calibration is unchanged and still reported.

### 4. spring_scale_occupied: pocket ranking invariant? YES
30 evenly spaced pockets of the 7WLT survey, wedge at scales 1.5/2/4/10 (~100 s each). Spearman of scale-2 ranking vs 1.5: 0.9987; vs 4: 0.9978; vs 10: 0.9884. Shift is ~linear in scale (median x4.2 at 4, x10.9 at 10); range at 2: 6e-10 to 2.4e-4. `parameter_effect.measure_effect("sites.spring_scale_occupied", ...)` on pocket 0: 4.916e-07 -> 1.714e-06 at 4 (moves, restores). The arbitrary 2.0 changes magnitude only, which is not interpretable anyway; `source_note` updated, parameters rebuilt (194), audit clean. Test: `test_the_pocket_ranking_does_not_depend_on_the_spring_scale` (8-pocket, 2 vs 5, rho > 0.9, plus wiring).

### 5. Numbering guard
`_require_readable` now also calls `piezo1_numbering(structure)`; None raises `NumberingRefused` (no default to human). Test: `test_numbering_that_piezo1_numbering_refuses_is_refused` (6KG7, mouse PIEZO2; 6LQI is not downloaded here).

### Verification
Command: `python -m pytest tests/test_site_mechanics.py tests/test_calibration.py tests/test_tiers.py tests/test_parameters.py tests/test_imports.py tests/test_architecture.py -q` -> all passed (1 skip before the 6KG7 change); `python -m piezo1.parameter_audit` -> clean, 194 registered. Full suite not run.


## Fix round 1

### Finding 1 -- wedge distance dependence: MEASURED (not exempted). It IS distance-driven.
Script (scratchpad, not committed): `wedge_dist.py 150`, run as `PYTHONPATH=$PWD python -u wedge_dist.py 150` in the `piezo1` env.
- Budget: timed first 10 pockets at ~4 s; chose **150 pockets evenly spaced (`np.linspace`) over the 566-pocket 7WLT survey** (5x the old n = 30; CI half-width about 0.14 instead of 0.37), bounded to ~10 min. Actual: **516 s total, 3.44 s per pocket**, all 150 finite.
- Result: Spearman(wedge, mean lining distance_to_gate) = **-0.444, bootstrap 95% CI [-0.566, -0.293]** (2000 resamples of pockets). Partialling out lining size (n_scored; `distance_partial`): **-0.462, CI [-0.575, -0.324]**. Side: wedge vs lining size +0.300, distance vs size -0.011.
- Conclusion, plainly: the wedge is distance-dependent (nearer the gate, larger shift), consistent with the 323x gate-vs-tip calibration contrast. The earlier -0.080 (n = 30) was not estimable. The wedge cannot be controlled per residue, so **all four statistics fail the distance control and the negative is cleaner, not weaker.** No measured result or statistic was changed.
- Covering test: `test_the_wedge_has_no_controlled_form_and_the_record_says_so` (the null refuses `controlled=True` for the wedge; statement is in the source and module docstring). The 150-pocket measurement itself is ~9 min and is recorded here and in the docstring/INTERFACE rather than rerun in the suite.

### Findings 2, 3, 5 -- labelling where met
`piezo1/analysis/site_mechanics.py`: module docstring gains the confound (-0.701/+0.497/+0.208), the control, the negative (87.5th -> 65th, gating_amplitude reverses), the wedge's lack of a controlled form with its number, and Finding 5 (aggregated over 400 compact patches controlled prs vs distance is -0.186, raw -0.732; flatters the gate if anything, so the negative is understated). `SiteMechanics.controlled` comment states the wedge sits outside it. `INTERFACE.md` site_mechanics row carries all of this and now lists `controlled`/`controlled_null_percentile` in Key names. Covered by the same test (asserts "NO controlled form" in the class source and module docstring).

### Finding 4 -- caveat on betweenness hardening 1.7x
Added to `test_the_size_matched_null_is_harder_for_the_statistic_that_grows_with_size` docstring, the test-file module docstring, and the INTERFACE row: close to forced by construction (unmatched sizes run from the minimum up to k), shows size dependence, not gating. The failed half (0.2506 vs 0.2482) is untouched.

### Finding 6 -- `_gating_index` refusal
Raises `ValueError` when `modes.symmetry is None` (and when no A-symmetric mode exists), instead of defaulting to mode 0. Test: `test_a_modes_set_without_symmetry_labels_is_refused_not_guessed` (labelled passes; unlabelled raises in `_gating_index` and `_wedge`).

### Verification
- `pytest tests/test_site_mechanics.py -v` -> `19 passed in 107.92s`
- `python -m piezo1.parameter_audit` -> `clean: every number in piezo1/physics, piezo1/structure, piezo1/analysis is registered or explicitly exempt (194 registered parameters)`
- `pytest tests/test_calibration.py tests/test_tiers.py -q` -> `...........  [100%]` (all pass)
- `site_mechanics.py` now 282 lines. `docs/PREREGISTRATION_SITES.md` untouched.


## Fix round 2

**Correction to Fix round 1.** Fix round 1 said "all four statistics fail the distance control and the negative is cleaner, not weaker". That overstated. Correct position: three statistics (`prs_gate_response`, `gating_amplitude`, `betweenness`) fail the control (gate percentile 87.5 -> 65, `gating_amplitude` reverses). The wedge was never controlled; it has no controlled form and a measured distance dependence of rho ~ -0.45, which shows only that it cannot be called distance-free, not that it is purely proximity. The negative is not weakened.

### Finding A -- reproducible script
`scripts/wedge_distance_dependence.py` (invoke `python scripts/wedge_distance_dependence.py [--n 150] [--seed 0] [--resamples 2000] [--json out.json]` in the piezo1 env). Sampling: `np.linspace(0, len-1, n)` indices into the 566-pocket 7WLT survey, evenly spaced, deterministic. Bootstrap: 2000 resamples, seed 0, percentile 95%. Runtime ~3.4 s/pocket (~9 min at 150). Interval caveat (pockets not independent; optimistic) is in the file docstring, its output, `site_mechanics.py` docstring and `INTERFACE.md`; the INTERFACE `scripts/` table has a row. Verified only on a small sample, `--n 8 --resamples 100` (24 s): rho -0.738, CI [-1.0, +0.03] -- smoke test only, not a measurement. The 150-pocket run was not repeated.

### Wording corrected
- `piezo1/analysis/site_mechanics.py` module docstring (removed "all four ... cleaner"; added the does/does-not-establish paragraph).
- `INTERFACE.md` site_mechanics row (same).
- Fix round 1 section of this report: marked above as a correction (original text left in place).
- Test docstrings: grep found no "all four"/"cleaner" claims in tests/test_site_mechanics.py; nothing to change.

## Fix round 3

**Guard chosen: the real run**, not the import-only fallback. An import check would catch a
renamed helper but not a changed signature or return shape. Cost: about 34 s in-suite (most
of it rebuilding the network and survey, not the pockets), against 58 s for the slowest
existing test in the file.

**Test:** `tests/test_site_mechanics.py::test_the_wedge_distance_script_still_runs`
(existing file, tier unchanged). It runs `main()` at `--n 4 --seed 0 --resamples 20`, asserts
the six correlation values and intervals are finite, the caveat strings and the smoke-run
line are printed, and `smoke_note(30)` is empty. `--n 4` rather than 2: at n=2 the resampled
input is constant (`ConstantInputWarning`) and every value is a degenerate +/-1.

**Small-n line:** printed when finite pockets < `SMOKE_RUN_BELOW = 30`. A presentation
threshold only (no number depends on it), so a commented module constant, not a registered
parameter. `parameter_audit` does not scan `scripts/`, and stays clean.

No recorded number changed; the 150-pocket run was not repeated.

```
$ python scripts/wedge_distance_dependence.py --n 4 --seed 0 --resamples 20
4 finite of 4 sampled (survey 566), 12 s
  SMOKE RUN, NOT A MEASUREMENT: 4 finite pockets (below 30); do not quote the values below.
  Spearman(wedge, mean lining distance)       = -0.400  95% CI [-1.000, +1.000]
  ... with lining size partialled out         = -0.408  95% CI [-1.000, +1.000]
  wedge vs size +0.800; distance vs size -0.200
  CAVEAT: the bootstrap treats pockets as independent; they share lining residues, so these intervals are somewhat optimistic.
  This shows the wedge cannot be called distance-free; it does not show it is purely proximity.

$ pytest tests/test_site_mechanics.py -q
....................                                                     [100%]

$ python -m piezo1.parameter_audit
clean: every number in piezo1/physics, piezo1/structure, piezo1/analysis is registered or explicitly exempt (194 registered parameters)
```

## Fix round 4

This report was tracked by git (committed in 2d792f5, 055a290, 772c637, 417d673) despite
`.superpowers/sdd/.gitignore`, because an ignore rule cannot untrack a file already in the index.
It is now untracked with `git rm --cached`; history is not rewritten.

**Guard:** `tests/test_reproducibility.py::test_no_plan_workspace_file_is_tracked`. Reads
`git ls-files`, asserts no path lies in a `.superpowers/` directory, and first asserts the index
was actually read.

Before untracking:

```
F                                                                        [100%]
E   AssertionError: plan workspace files are tracked: ['.superpowers/sdd/2026-12-28-drug-sites/task-6-report.md']; untrack with `git rm --cached`
FAILED tests/test_reproducibility.py::test_no_plan_workspace_file_is_tracked
```

After `git rm --cached`:

```
$ pytest tests/test_reproducibility.py -q -k plan_workspace
.                                                                        [100%]
$ pytest tests/test_reproducibility.py -q
................                                                         [100%]
$ python -m piezo1.parameter_audit
clean: every number in piezo1/physics, piezo1/structure, piezo1/analysis is registered or explicitly exempt (194 registered parameters)
```

The file is still on disk (checksum unchanged by the untracking; this section appended after).
No other path under `.superpowers/` is tracked or ever was; `progress.md` has no history.
