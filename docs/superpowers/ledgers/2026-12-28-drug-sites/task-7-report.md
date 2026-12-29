# Task 7 report: analysis/drug_sites.py (commit edac36f)

Built `piezo1/analysis/drug_sites.py` (351 lines): `Candidate`, `Refusal`, `assess()`, `EVIDENCE_CEILING`, `RANKING_BASIS`, plus helpers `mean_over_scored`, `paralogue_conservation`, `state_volume`, `not_this_for`. Four parameters registered (min_scored_fraction, state_match_min_overlap, annotation_min_shared, null_inside_percentile); parameter_audit clean (198 registered).

Resolutions followed: (1) detector order, no composite, RANKING_BASIS text on every row's not_this; (2) not_this clauses are conditional per row; (3) None for constraint and piezo2_conserved, nan for unmodelled state volume, 0.0 only for a modelled-but-absent cavity; (4) RuntimeError/NumberingRefused: RuntimeError propagates, NumberingRefused becomes Refusal with its reason.
Firewall: no import of core.ligands or site_controls (test enforces by regex on import lines). Overlap from core.annotations groups + pockets.ligand_contact_residues. Pocket.index used as is (1-based).

Added beyond the brief: `score_rank` (shape order, for contrast) and `same_cavity_as`. Reason: in 7WLT top 10, rows 4,5 repeat row 3; 8,10 repeat 6; 9 repeats 7 (identical lining and state volumes) -- six distinct cavities. Kept in detector order, flagged, not deduplicated.

Tests: tests/test_drug_sites.py 13 passed, 2 skipped (9W7X, 6LQI not downloaded; 6KG7 refusal runs). Also passing: test_calibration, test_tiers, test_parameters, test_imports, test_architecture, test_dead_code. Full suite not run. Slow: first assess ~108 s (4-state survey + wedge per pocket), cached after.

Measured 7WLT top 10 (rank, score_rank, controlled null pct, protomers lined, constraint, PIEZO2): 1: 298, 80, 3, 0.74, 0.43 | 2: 143, 79, 3, 0.69, 0.55 | 3: 261, 23, 1, 0.71, 0.50 (yoda1_pocket, PLX) | 6: 78, 79, 1, 0.84, 0.94 (anchor_brake) | 7: 239, 17, 1, 0.59, 0.54. Score ranks 78-298 against detector ranks 1-10 again show the score does not track the detector. No row reaches the 97.5th controlled percentile. Candidates 3/4/5 are absent (volume 0) in 8IXN, 8IXO, 7WLU.

Concerns: 1) lipid-contact overlap (any shared residue) is generous in the TM region; reported as a pointer only. 2) Mechanics is protomer-averaged, flagged per row. 3) Rows skipped when the scorer refused a pocket (documented in assess docstring, not surfaced in output). 4) I agree with all four resolutions.

## Concern fixes

**CORRECTION to my first report: the 7WLT top 10 are FIVE distinct cavities, not six.** I miscounted by hand (ranks 1; 2; 3,4,5; 6,8,10; 7,9). The new code counts it; the tests pin 5.

Changes: `assess` now returns `CandidateList` (a `list` subclass, so existing callers work) carrying `n_distinct_cavities`, `n_skipped_unscored`, `n_detected` and `summary()`. Repeat labelling is `distinct_cavities()` (pure; labels, removes nothing); the skip count comes from `walk_scored()`. Both registered in CALIBRATED. `annotation_overlap` field comment now says "pointer only" (behaviour unchanged).

Tests: planted `distinct_cavities` ([a,b,a-mostly,b-subset] -> [None,None,1,2]; two disjoint -> no merging; no chaining), planted `walk_scored` (exact skip counts incl. 0 and all-unscored), summary text, and real 7WLT: distinct == 5 and skipped/detected recomputed independently from the survey. (My first draft of two assertions was wrong and failed; corrected, not loosened.)

Real output, 7WLT top 10:
`10 rows = 5 distinct cavities (the detector splits one cavity into several pockets); 0 detector pocket(s) passed over because the scorer refused them, of 566 detected. Candidate sites, in the detector's order.`
So the skip count on 7WLT is 0 here; the mechanism is verified only on the planted case.
Commands: pytest tests/test_drug_sites.py tests/test_calibration.py tests/test_tiers.py -> all passed (2 skips: 9W7X, 6LQI not downloaded); parameter_audit clean (198); drug_sites.py 422 lines.
