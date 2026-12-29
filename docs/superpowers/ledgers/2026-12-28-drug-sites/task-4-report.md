# Task 4 report — state sweep and the pre-registered F1715 answer

**Status: DONE_WITH_CONCERNS.**

## Commits, in order
1. `247b0ab` **document-first**: PREREGISTRATION_SITES.md §6 qualified (firmness of Not supported holds only when clause 1 fails because no flattened cavity is detected; other routes named; no constant changed); 4 mutations + 4 assertions added. No detection existed at this point.
2. `667abb3` rule as code (`f1715_rule.py`) and coordinate-computed confound tag (`f1715_coverage.py`), control states in order fail/uninformative/pass pinned on the contradicting case. No detector imported.
3. `6ddb83d` procedure (`f1715_procedure.py`), calibrated on planted pockets, a planted reordering, and 7WLT-vs-itself true null (d=0, Not supported). Real 7WLT/7WLU run not yet made.
4. `658df44` sweep (`site_survey.py`), result document, INTERFACE/SESSION_LOG, recorded-verdict tests.

No qualifier, constant, residue, contact definition or detector setting changed after the real run (run once, 22 s).

## Verdict
**Supported, confounded (ring unmodelled in 7WLU)** — tag computed from coordinates (7WLU: N CA C O CB in all three protomers). Same under all 3 pairings within 1.25x (19.703 A each; by-label 71.2). V(7WLT) 2178/2246/2236 A3 (20 lining); V(7WLU) 21537/23010/23802 A3 (176 lining); clause 1 in 3/3, matched runs decide (unmatched agree). Satisfied by a factor of ten.

## Controls
* Negative control F2239 (human F2223): **pass**, valid+evaluable 3/3. Both readings (permissive, strict side-chain) find a pocket in both entries in every protomer, so informative. Median |d_control| 6-35 A3 vs F1715 median d ~20.8k (line = half). Control pocket ~2000 A3, 19 lining in both states.
* Percolation control (plan amendment item 4; registered `calibration.drug_volume_max`=3000): **FAIL**. Flattened pocket is 7-8x the band and the largest pocket in the entry. It is not in the frozen document, can only weaken, and does not rename the verdict (§5.3 admits three names).

## Sweep (chosen settings, sensitivity only)
F1715 pockets: 7WLT 1103-1129 A3 (detector rank 147-153, score rank 86-106); 8IXN 298-1185; 8IXO 315-1973; 7WLU 4208-5064 (detector rank 2-12, score rank 38-157). Registry-default other entries: 8IXO ~2100 (like curved), 11ZC 4650-4770 (4 atoms modelled).

## Tests
`pytest` on the new/related files: all pass (rule 15+, coverage 10, procedure 17, survey 9, preregistration 200+ incl. new mutations, calibration, tiers). `parameter_audit` clean, `make sizes` ok. Full non-UI suite: 11 failures, all in files untouched here (missing structures in the shared ref/, plus the known provenance_chain one).

## Files
New: piezo1/analysis/{f1715_rule,f1715_coverage,f1715_procedure,site_survey}.py, scripts/run_f1715.py, docs/RESULT_SITES_F1715.md, tests/test_{f1715_rule,f1715_coverage,f1715_procedure,site_survey}.py. Modified: docs/PREREGISTRATION_SITES.md, tests/{preregistration_sites_checks,test_preregistration_sites,calibration_register,test_calibration,tiers}.py, INTERFACE.md, SESSION_LOG.md.

## Concerns
1. Result went to docs/RESULT_SITES_F1715.md, not appended to the registration: `check_no_result` forbids a result in it, and appending would have meant weakening that guard. Deviation from the brief's Files list.
2. The plan says both controls must pass before the verdict is recorded; the percolation control failed. I recorded the rule's output and flagged it; whether the supported verdict "stands" is the caller's call. My reading: it does not stand as a cavity finding.
3. Frozen-rule defects, applied anyway: ratio clause is satisfiable by a percolating blob (7WLT already has a 2.2k, 20-residue pocket at F1715); control fail test is trivially met at d<=0 (flagged `degenerate`, not triggered); §2 says 11ZC is human but `piezo1_numbering` says mouse (unedited).
4. Interpretations the document leaves open (shell residue must be in common set; F1715 median d over F1715-evaluable protomers; percolation reads the flat pocket) are listed in f1715_procedure's docstring; none changes the outcome.
5. Sweep and registry-default detections both measured; the verdict is the registry-default one only.

## Fix round 1

**Finding 1.** `scripts/run_f1715.py`: new `summary_line()`, used by `main()`, now prints `| percolation: <state>` beside the control state. Tests (`tests/test_run_f1715_output.py`): `test_percolation_state_reaches_printed_line`, `test_line_changes_with_percolation_state` (fails if the state were dropped), `test_main_prints_summary_line` (captures real stdout).

**Finding 2.** `site_survey.survey_states` now raises `RuntimeError` when `chosen_detection_settings()` returns `None` (scan ran, nothing recovers the benchmark), distinct from the absent/stale raise. Docstring and INTERFACE.md updated. Test: `test_no_recovering_setting_raises_not_registry_defaults` (monkeypatches `None`; detection must not run).

Command: `pytest tests/test_site_survey.py tests/test_f1715_procedure.py tests/test_run_f1715_output.py tests/test_tiers.py -q`
Output tail: `.................................                                        [100%] `
Command: `python -m piezo1.parameter_audit`
Output: `clean: every number in piezo1/physics, piezo1/structure, piezo1/analysis is registered or explicitly exempt (188 registered parameters)`
Commit: 7b4e5c7. PREREGISTRATION_SITES.md untouched; no change needed.

## Fix round 2

Repository hygiene: 7b4e5c7 committed `data` and `ref` as symlinks (mode 120000) to absolute paths in the main checkout. Cause: `.gitignore` had `ref/` and `data/`, which match directories only. Fixed in follow-up commit 272b6d8 (7b4e5c7 not amended).

### Changes
* `git rm --cached data ref` (links kept on disk).
* `.gitignore`: added root-anchored `/data` and `/ref`, with a comment; existing lines unchanged.
* `tests/test_reproducibility.py`: new `test_no_tracked_symlink_escapes_the_repository`. Reads `git ls-files -s` and each link's blob, so it assumes no names; its helper is checked on an absolute target, an escaping relative one and an internal one. Skips outside a git checkout.

### Before
`git check-ignore -v data ref` printed nothing (exit 1). `pytest tests/test_reproducibility.py -q -k symlink`:

    E   AssertionError: tracked symlinks leave the repository: ['data -> /Users/george/claude_test/piezo1-simulator/data', 'ref -> /Users/george/claude_test/piezo1-simulator/ref']
    FAILED tests/test_reproducibility.py::test_no_tracked_symlink_escapes_the_repository

### After
`git check-ignore -v data ref` (exit 0):

    .gitignore:8:/data	data
    .gitignore:9:/ref	ref

`git ls-files -i -c --exclude-standard`: empty. `git ls-files | diff before.txt -`: only `data` and `ref` removed. `ls -l data ref`: both links still point into the main checkout.

    pytest tests/test_reproducibility.py -q -k symlink  ->  .                [100%]
    pytest tests/test_reproducibility.py -q             ->  ...............  [100%]
    pytest tests/test_site_survey.py -q                 ->  .........        [100%]
    python -m piezo1.parameter_audit  ->  clean: every number in piezo1/physics, piezo1/structure, piezo1/analysis is registered or explicitly exempt (188 registered parameters)

`tests/test_reproducibility.py` is 208 lines.

### Concern
7b4e5c7 stays in history with the links in its tree. Checking it out (bisect, rebase) in the main checkout, where `data/` and `ref/` are real ignored directories, could let git replace them with the links, losing downloads (not tested). A squash merge would keep that commit out of main.
