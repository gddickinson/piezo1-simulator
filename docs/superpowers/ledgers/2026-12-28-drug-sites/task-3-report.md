# Task 3 report: druggability scorer

## Built
- `piezo1/analysis/druggability.py` (~350 lines): `DruggabilityScore`, `druggability_score`, `rank_pockets`, `detect_and_rank`, `chosen_detection_settings` (consumes `pocket_calibration.chosen_settings`; full-grid scan once per process, cached; confirmed to return r_max 5.5, min_neighbours 30, cluster_distance 1.75), `calibration`.
- `piezo1/analysis/druggability_cases.py`: constructed cavity / convex patch under identical alpha spheres (volume matched exactly); builders take residue and atom names (so the side-chain-free case is buildable).
- `piezo1/analysis/druggability_benchmark.py` (new, not in the brief): `site_rank`, `benchmark_ranking`. Kept out of `druggability.py` so the scorer never touches any ligand code (firewall test reads the source).
- 5 registered parameters `sites.*` (weights, min lining, enclosure sample cap, side-chain fraction); `sites.weight_volume`, `volume_reference`, `depth_probe_radius` from the brief deliberately NOT created (Amendment; depth is hull-based).
- Exemptions for constructed-fixture geometry in `parameter_audit_exemptions.py`; register/tier/INTERFACE/SESSION_LOG updated.

## Scoring terms
- **enclosure** (weight 0.85): mean over up to 40 evenly spaced alpha spheres of `pockets._buriedness` ray cast. Shape of the cavity, not its walls.
- **hydrophobic fraction** (0.15): apolar share of lining residues (glycine excluded). Unavailable (nan, listed, score renormalised to enclosure alone) when <50% of non-Gly lining residues have side-chain atoms. Real 11ZC verified.
- Reported, not scored: volume (Amendment), charged/polar fraction, depth (distance of deepest sphere inside the protein's convex hull; a SASA-based depth would count a closed cavity's own lining as surface, and it largely restates enclosure).
- No burial-filter term. Linear (weighted mean) combination; geometric mean was tried: site ranks 3,4,9,7 vs linear 4,4,10,7, no better, and one near-zero term vetoes a polar-lined site.
- `components`: enclosure, hydrophobic, per-term `contrib_*`, `weight_total_applied`, `n_chains`, `det_*` settings, `settings_declared`, `enclosure_from_spheres`. Weights were set against the analytic cases (0.7/0.3 let an open apolar patch score 0.39 > 0.3), not the benchmark.

## Benchmark result (settings r_max 5.5, min_neighbours 30, cluster_distance 1.75)
Rank of the pocket holding the bound ligand, by score (detector's own rank; chance):
| entry | score rank | detector rank | chance |
|---|---|---|---|
| 1HSG/indinavir | 4 of 15 | 1 | 8 |
| 3PTB/benzamidine | 4 of 13 | 2 | 7 |
| 4EIY/ZM241385 | 10 of 32 | 1 | 16.5 |
| 2RH1/carazolol | 7 of 39 | 2 | 20 |

Better than chance on all four (top third each), **not** better than the detector's own order on any, and only 2/4 inside the registered top-5 (`calibration.max_rank`). Honest reading: the scorer finds the site's neighbourhood, adds nothing over the detector's volume-x-burial order.
Ablation (descriptive, post hoc, 4 entries): enclosure alone gives identical ranks to the score; **apolar fraction does not discriminate** (rank 2, 8.5, 13, 20; ~chance) and at 0.15 is near-inert; enclosure saturates (site 0.90-0.98, pocket max 1.0, median 0.76-0.82) so scores are compressed; within-entry volume and lining count rank the site 1-3; hull depth ranks it 1, 1, 6, 5 (better than the score). Not adopted: volume is forbidden, and depth would be a choice made after seeing four entries (hull depth is also a poor fit for PIEZO1's concave dome). Spearman enc~depth 0.56-0.85, enc~volume -0.2..-0.4.

## PIEZO1 behaviour (chosen settings)
11ZC: 334 pockets scored, composition unavailable on all top pockets, 10 s. 7WLT: 566, 17 s, 123 of 566 span 2+ chains (reported via `n_chains`, not halved). **Concern:** top PIEZO1 scores are 9-residue pockets with enclosure ~1.0 (small interstitial voids): enclosure saturates on small buried fragments, so top-ranked PIEZO1 candidates by this score are fragments of a fragmenting detector, not sites.

## Tests (tests/test_druggability.py, 22 tests, all pass)
Cavity>0.6 and patch<0.3 (0.999 / 0.262); enclosure separates at matched volume; wall coverage removed stepwise lowers enclosure monotonically; volume x10 moves nothing; composition exact (0.5/0.25/0.25) on a constructed wall; side-chain-free refused on constructed wall and real 11ZC; no-lining / no-spheres / <3 lining refused; single sphere finite; cross-chain scored once (n_chains 2, score identical) plus real 7WLT; settings travel; chosen settings consume the calibration rule (monkeypatched); firewall; benchmark better-than-chance and pinned "does not beat detector"; `site_rank` responds to reversed order (rank -> n+1-rank).
Can fail: inverting the enclosure term makes 7 tests fail (including the benchmark one); verified then reverted.
Other: `parameter_audit` clean (188 registered); `make sizes` OK; test_calibration/tiers/parameters/imports/architecture pass; `make test-quick` 552 passed; `make test-records` 302 passed; `make test-science` 1365 passed, 9 failed. The 9 fail identically at the base commit (partial downloaded data set / the known provenance_chain one), none touch this code.

## Files
piezo1/analysis/{druggability,druggability_cases,druggability_benchmark}.py, tests/test_druggability.py, scripts/parameter_table_sites.py, piezo1/resources/parameters.json, piezo1/parameter_audit_exemptions.py, tests/{calibration_register,test_calibration,tiers}.py, INTERFACE.md, SESSION_LOG.md.

## Self-review
- Terms are not restatements of each other (enc~hyd 0.3-0.4), but enclosure is 100% of the observed ranking; hydrophobic is a priori-justified and benchmark-unsupported.
- No volume term; no burial-filter term; docstring says so.
- Brief deviations: depth via hull not SASA; benchmark module added; volume/depth weights omitted; weights 0.85/0.15 not an arbitrary 0.7/0.3 (reason recorded in the parameter note).
- Benchmark is also the sole evidence for the linear-vs-product choice, so that ranking is not independent for that one decision.

## Concerns
1. Scorer adds nothing over detector order; downstream tasks should not treat a high score as evidence beyond "enclosed".
2. Enclosure saturation on small PIEZO1 voids (see above); a lining-size or sphere-count floor was not added because it would reintroduce volume.
3. `chosen_detection_settings()` costs minutes on first call.

---
## Round 1 (fix round, on top of db77b1a)

All four Important items and the minors done; nothing re-fitted, no threshold raised, no constant touched. No item was wrong.

**Settled on the record: the benchmark ranks come from the full-scan chosen settings.** `precompute_chosen_settings()` (full 125-point registered scan) returned `{'cluster_distance': 1.75, 'min_neighbours': 30.0, 'r_max': 5.5}`, then `benchmark_ranking(chosen_detection_settings())`:
```
1HSG rank 4  n_scored 15 detector_rank 1 chance 8.0   site_score 0.886 (best 0.933, median 0.72)
3PTB rank 4  n_scored 13 detector_rank 2 chance 7.0   site_score 0.806 (best 0.900, median 0.718)
4EIY rank 10 n_scored 32 detector_rank 1 chance 16.5  site_score 0.883 (best 0.967, median 0.807)
2RH1 rank 7  n_scored 39 detector_rank 2 chance 20.0  site_score 0.899 (best 0.983, median 0.748)
```
Identical to the earlier numbers (4/15, 4/13, 10/32, 7/39).

1. **Cross-chain test** now builds a wall with res_seq repeated on chains A and B and asserts n_lining == lining atoms (> distinct res_seq). Mutation (lining keyed on res_seq only): it fails (and so does the real-7WLT cross-chain test).
2. **Limitations**: docstring section "Known limitations", `KNOWN_LIMITATIONS` exported, INTERFACE.md states 2 of 4 miss `calibration.max_rank` 5 and that rank 1 is not a site. Pinned by `test_the_top_piezo1_pockets_are_small_saturated_fragments` (7WLT top-5: n_lining < 15, enclosure > 0.95, no more lining than the median pocket) and `test_the_limitations_are_on_the_module_surface`. Measured while pinning: top-5 have 9-11 lining residues and the **median** pocket has 11, so the limitation is "top pockets are ordinary-sized fragments at saturated enclosure", not "smaller than typical"; docstring corrected from "9-residue".
3. **Settings are persisted, scan kept out of default paths.** Chose the store (not "pass settings explicitly") so later tasks can use the benchmark-chosen settings without each re-deriving them. `precompute_chosen_settings()` runs the scan and writes `data/derived/druggability_chosen_settings.json`; `chosen_detection_settings()` is a JSON read and **raises RuntimeError** (never scans) if the file is missing or its key is stale. Key = hash of the benchmark list plus every `calibration.*` and `pockets.*` registered value. Tests: nothing stored raises without calling the scan; rule applied via monkeypatched scan; changing `calibration.min_overlap` or the benchmark list makes the store stale. The file was written once under `data/derived` (a new file; nothing existing touched).
4. **Volume test** now also doubles radii and duplicates every sphere, and asserts score == weighted terms exactly. Mutations: score scaled by mean radius, or by sphere count: both fail it.
Minors: `min_lining_residues` note reworded (guard against undefined fractions; not a size filter); `weight_hydrophobic` note reworded as a prior, "no benchmark result informed it"; `depth` renamed `hull_depth` with caveat on field and in docs; wall-coverage test strict; context cache keyed on a blake2b fingerprint of the atom arrays and bounded to 4 (test: in-place `xyz` change changes the score; mutation dropping xyz from the fingerprint fails it). `_CACHE_SIZE` exempted in the audit; `precompute_chosen_settings` registered in CALIBRATED.

Verification: `pytest tests/test_druggability.py` (27 tests) pass; calibration/tiers/parameters/imports/architecture/pocket_calibration pass; `parameter_audit` clean; `make sizes` ok; `make test-quick` 552 passed; `make test-records` 302 passed. test-science not re-run in full (only this module changed since the round-0 run with the same 9 base-commit failures).
