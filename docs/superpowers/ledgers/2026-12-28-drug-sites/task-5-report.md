# Task 5 report: the positive control (commit 1c91531)

Environment: `source "$(conda info --base)/etc/profile.d/conda.sh" && conda activate piezo1`.

## Result (7WLT, mouse numbering, benchmark-chosen settings r_max 5.5, cluster 1.75, min_neighbours 30)
- Detection returned **566 pockets** (not 30-40); all 566 scored. 123 line more than one chain.
- Yoda1 anchors human 1718/2075/2078 -> mouse **1718/2091/2094** (via `locate_residue`, wild-type Ala checked; constant offset would fail).
- Nine pockets touch an anchor (3 C3 copies x 3). Best-scored: pocket 148, **score rank 86 of 566** (top 15%), **detector rank 3** (CORRECTION, fix round 1: originally reported as 4 from an off-by-one; Pocket.index is already 1-based), score 0.9195, volume 1128.6 A^3, single-chain.
- Jedi1/Jedi2 (mouse 1342/1345): score rank 270, detector rank 57 (unaudited here; same +1 bug applied, so true value is 56), score 0.828, volume 1023.
- Yoda2, Dooku1, GsMTx4: rank/score/volume None, note "no residue-level site".
- Null: volume-matched (+-25% of 1128.6) non-anchor pockets: median 0.781, p90 0.885; Yoda1 sits at the **96th percentile**. Unmatched (drug band) null: p90 0.940, Yoda1 at 85.5th percentile (fails the brief's >p90 test).
- Selection effect: Yoda1 is best of 9 looks. Best-of-9 random draws reach 0.9195 in ~30% of repeats (test pins 0.1-0.6). So the 96th percentile is **not** evidence against chance once selection is counted.
- The detector's own order (rank 3, corrected from 4) beats the score's (86), consistent with the earlier benchmark finding. Nothing retuned.

## Decisions
- Drug-sized band (200-3000 A^3) holds 556/566 pockets: matching to it is vacuous (measured, pinned in a test). Matching is instead to the anchor pocket's volume, tolerance registered as `sites.null_volume_tolerance` (0.25).
- Null draws without replacement; length = pool size if smaller than n; pool < `sites.null_min_pool` (20) raises ValueError. (Here the pool is 541, so the guard is exercised by an impossible volume window, 1e7.) Pool is C3-copy-correlated: scores repeat, so percentile is descriptive.
- Added optional `volume` arg to `random_pocket_null`, and extra fields (`detector_rank`, `pocket_index`, `n_pockets`, `cross_chain`) to `KnownSiteRecovery`.
- Test fixture: `curved_structure` for the cross-chain test; module-scoped `survey` fixture skips on missing data / settings.

## Steps
1/1a/1b. Tests written in `tests/test_site_controls.py` (9 tests). Brief's first test (score > p90 of null) holds only for the matched null; it is replaced by pinned measured values plus the selection test.
3. `piezo1/analysis/site_controls.py` (142 lines). Also: two params in `scripts/parameter_table_sites.py` (rebuilt: `python scripts/build_parameters.py`), `n_pockets` exemption, `tiers.py` (science), `calibration_register.py`, `test_calibration.py` module list, `INTERFACE.md` row.
4. `pytest tests/test_site_controls.py tests/test_calibration.py tests/test_tiers.py tests/test_parameters.py tests/test_site_survey.py tests/test_readme.py tests/test_architecture.py`: all pass (9 passed in 29 s for the new file). `python -m piezo1.parameter_audit`: clean, 190 parameters.

## Fix round 1
Run with `source "$(conda info --base)/etc/profile.d/conda.sh" && conda activate piezo1`.

- **F1 off-by-one.** Removed `+ 1`; best detector rank = min `Pocket.index` over hits. True value for Yoda1 is **3** (nine hits: 3,4,5,147,148,153,450,452,463), not 4; Jedi's 57 was also inflated, true 56. Corrected in the earlier Result section, test docstring, and here. Test: `test_the_yoda1_pocket_is_recovered_and_the_measured_standing_is_pinned` now asserts `best_detector_rank == min(h.pocket_index ...) == 3`.
- **F2 min_pool.** New `test_the_registered_min_pool_is_what_decides_acceptance`. Actual pool at `volume=3000` is **10**, not the reviewer's 13 (tolerance 0.25 -> 2250-3750 A^3). With `sites.null_min_pool` overridden to 5: accepted, len 10. At registered 20: `ValueError ... 10 distinct pockets (< 20)`. Override reset after.
- **F3 naming.** `detector_rank` -> `best_detector_rank`, plus `best_detector_pocket` (=3) distinct from `pocket_index` (=148); asserted unequal. INTERFACE.md updated.
- **F4 null.** `volume` is now keyword-only and required (`random_pocket_null(survey)` raises TypeError, test `test_volume_matching_cannot_be_omitted`). Unmatched comparison kept as `unmatched_drug_band_null` (registered in calibration_register; used by the pool-size test). INTERFACE.md wording fixed.
- **F6.** `n_lining >= len(p.residues)` replaces `>= len(p.chains)`.
- **F7.** `_anchors` raises ValueError on length mismatch; test `test_truncated_anchor_data_is_refused_not_read_as_no_pocket`.

Commands and output:
- `pytest tests/test_site_controls.py -v` -> `12 passed in 33.34s`
- `python -m piezo1.parameter_audit` -> `clean: ... (190 registered parameters)`
- `pytest tests/test_calibration.py tests/test_tiers.py tests/test_parameters.py -q` -> all passed (29 dots, no failures)
