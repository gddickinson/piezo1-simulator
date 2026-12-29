# Task 8 (code half) report

Built `piezo1/analysis/drug_site_selectivity.py` (142 lines): `LiningMapping`, `map_lining`, `selectivity_report`. `drug_sites.paralogue_conservation` now delegates to `map_lining(...).identity`, so the registry's `piezo2_conserved` and the report's `identity` are one route (test asserts equality). New parameter `sites.region_majority` (0.5, method; labels core/blade/mixed only). `drug_sites.py` shrank to 405 lines. Tests: `tests/test_drug_site_selectivity.py` (tier science, CALIBRATED entries for both public callables). Written first; failed at import, then implemented.

Verification: 64 passed across test_drug_site_selectivity, test_drug_sites, test_tiers, test_calibration, test_parameters; test_architecture/imports/dead_code pass; `python -m piezo1.parameter_audit` clean (199 params).

## Pore vs blade calibration: held, but narrowly
- Mapping alone (no pockets): inner helix identity > blade identity + 0.2 (passes).
- Over candidates: top=10 contains NO blade-majority cavity, so the comparison is empty; I used top=60 (22 distinct cavities). Distinct cavities only (same_cavity_as None): core n=5 (0.43, 0.55, 1.00, 0.81, 0.55; mean 0.668), blade n=7 (0.80, 0.81, 0.57, 0.74, 0.32, 0.31, 0.625; mean 0.597). Difference +0.07; exact permutation p = 0.29. Direction right, but not distinguishable from chance at this n. Core group includes cap-lined cavities (ranks 1, 2, 42; cap is the PIEZO2-divergent exception, ~0.5). Most conserved candidate (rank 6, 0.94, anchor/inner-helix-lined) is labelled "mixed" because the anchor is not in CORE_DOMAINS. I did not tune the grouping.
- Top-10 rows (distinct): ranks 1,2,3,6,7 identity 0.43, 0.55, 0.50, 0.94, 0.54; all lining positions were readable (0 unreliable).

## Notes
- All four resolutions followed. Resolution 1 grep pointed at the new module plus a behavioural test (same residue number gives chance identity on the inner helix, alignment gives >0.7).
- `selectivity_report` passes a Refusal through unchanged; numbering other than human/mouse raises ValueError. 6KG7/9W7X/6LQI refused via assess (ran for real).
- Unreliable-position test uses residues 349-394 (windows at chance), not THU4 as first guessed (my assumption was wrong; THU4 is fully readable).
- ORDERING test needs top=60 (~5+ min first run). Not done: ChEMBL step, docs/DRUG_SITES.md.

## Fix round 1
- Pocket-level test rewritten as a recorded null (`test_core_versus_blade_over_candidates_is_a_recorded_null`): pins group sizes 5/7, diff +0.0716, exact permutation p 0.2917, and FAILS if p <= 0.05 (self-revoking). Added a calibration for the permutation helper (can say 1/70 and 1.0). Cap/anchor explanation in its docstring. Grouping unchanged; mapping-only test unchanged.
- Wording corrected in the module docstring, INTERFACE.md, SESSION_LOG.md and the `sites.region_majority` source_note (parameters rebuilt).
- Removed `_fake_candidates` and the two source-greps.
- Commands: `pytest tests/test_drug_site_selectivity.py tests/test_parameters.py tests/test_calibration.py -q` -> 100%, all dots, no F/E; `python -m piezo1.parameter_audit` clean (199 params).
