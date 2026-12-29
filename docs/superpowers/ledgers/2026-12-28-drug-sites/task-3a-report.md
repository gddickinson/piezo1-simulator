# Task 3a report: calibrate the cavity detector

Status: DONE_WITH_CONCERNS. The detector recovers known sites, but the calibration shows its volume band is not a discriminator, which changes how Tasks 3-5 must read "drug-sized".

## Built
- `piezo1/analysis/pocket_calibration.py` (about 330 lines): `BENCHMARK`, `DetectorCalibration`, `ligand_overlap`, `calibrate_detector`, `settings_scan`, `default_grid`, `recovering_settings`, `chosen_settings`, `piezo1_pocket_sizes`. `pockets.py` is unchanged.
- `scripts/parameter_table_sites.py`: 15 registered `calibration.*` parameters (recovery thresholds, the 200-3000 A^3 band from the plan, the scan axes, a pocket cap). `parameter_audit` is clean at 183 parameters.
- `tests/test_pocket_calibration.py`: 17 tests, registered in `CALIBRATED`, tier `science`. I also added the module to `CHECKING_MODULES`, a `DetectorCalibration.n_pockets` exemption, and three `INTERFACE.md` rows.
- Benchmark files are cached in `ref/benchmark/` through `fetch_pdb(dest_dir=...)`. They are kept out of `ref/structures` because the registry and several tests glob that directory. Nothing is committed.

## Benchmark (none is a PIEZO)
| Entry | Ligand | Why | Ligand vdW volume |
|---|---|---|---|
| 1HSG | MK1 (indinavir) | soluble classic, buried tunnel site | 543 A^3 |
| 3PTB | BEN (benzamidine) | soluble fragment in a deep pocket, low end of the size range | 102 A^3 |
| 4EIY | ZMA (ZM241385) | **membrane** (A2A receptor), drug-like antagonist | 264 A^3 |
| 2RH1 | CAU (carazolol) | **membrane** (beta2-adrenergic receptor), second replicate | 241 A^3 |

All four download and resolve their ligand. Recovery needs overlap >= 0.5 (fraction of ligand heavy atoms inside a pocket's alpha spheres), rank <= 5, and volume inside the band.

## Where the benchmark recovers
Full registered grid: 125 settings per entry (r_max 4.5-6.5, min_neighbours 0-40, cluster_distance 1.0-2.0). Settings recovering each entry: 1HSG 85, 3PTB 125, 4EIY 92, 2RH1 55. **45 settings recover all four.**
- **cluster_distance is the setting that matters.** The recovering region is cluster_distance 1.5 or 1.75 (with r_max 5.0-6.5 and any min_neighbours), plus cluster_distance 2.0 only at r_max 4.5.
- **The registry default (r_max 5.5, min_neighbours 30, cluster_distance 2.0) fails 1HSG.** Overlap is 1.0 and rank 1, but the pocket is a 4853 A^3 blob, above the band. 2RH1 also fails there, narrowly (3076 A^3).
- **min_neighbours, the burial filter, has no effect on recovery anywhere in 0-40.** The benchmark cannot validate it, and the membrane entries do not change that.
- Rule fixed in advance for picking one setting: the recovering setting nearest the defaults. That gives **r_max 5.5, min_neighbours 30, cluster_distance 1.75**, so only cluster_distance moves, from 2.0 to 1.75.

## Headline: PIEZO1 (7WLT, 4059 protein residues) at those settings
- 566 pockets, **556 inside the 200-3000 A^3 band**. Median 891 A^3, range 291-6035. Lining residues 4-35.
- **This is not evidence that PIEZO1 has 556 drug-sized cavities.** At the shipped defaults, 7WLT gave 30 pockets of 3128-7168 A^3 because the clustering was gluing the surface together. At 1.75 A it fragments the same surface into ligand-sized pieces, and 566 pockets is the size of the whole surface.
- **The band does not discriminate on the benchmark either.** At the same settings every benchmark pocket falls inside it: 15/15, 13/13, 32/32 and 38/39. Pockets are 5.9-8.8 per 100 residues on the benchmark and 13.9 per 100 on PIEZO1. The benchmark's true-site pockets are 1198-2660 A^3, which is 4.9-11.7x the ligand volume, and they rank 1-2 among 13-39 pockets.
- Across the recovering region (corners, 7WLT, run once): 443-567 pockets, 11-14 per 100 residues, all or nearly all in band, medians 660-816 A^3. Pockets of 2300 A^3 or more: 0 at cluster_distance 1.5 with r_max 5.0, 3 at r_max 6.5, 18 at the cluster_distance 2.0 corner. The count depends on where in the recovering region you sit.

**Plain statement:** the settings at which the detector works give PIEZO1 hundreds of ligand-sized fragments and no demonstrated distinction between a pocket and a patch of surface. A volume band alone cannot make Task 3's score meaningful. Whatever the scorer uses, it must rank or filter on something that separates the benchmark's true sites from its other pockets (enclosure, and the rank or relative volume of the site among all pockets, which here is 1-2 of 13-39). That is a design question for Task 3. I did not change any settings to improve the PIEZO1 outcome.

## Tests run
- `pytest tests/test_pocket_calibration.py`: 17 passed, about 100 s.
- Also pass: `test_calibration`, `test_tiers`, `test_parameters`, `test_parameter_effect`, `test_pockets`, `test_dead_code`, `test_imports`, `test_architecture`, `test_conclusion`, `test_readme`, `test_entry_points`, `test_methods_note`, `test_reproducibility`, `test_ui_shell`.
- `python -m piezo1.parameter_audit`: clean. `make sizes`: all files within 500 lines.
- **Pre-existing failure, not mine:** `test_provenance_chain.py::test_the_incomplete_chains_are_incomplete_for_benign_reasons` fails identically with my changes stashed.
- I did not run the full suite.

## Calibration can fail (checked)
- Absurd settings (r_min 0.5, r_max 0.9): not recovered, with a reason.
- Default settings on 1HSG: overlap passes and the volume fails, so the criterion rejects real data.
- The 3PTB ligand moved 60 A off the protein: overlap 0.0.
- A scan must return both True and False across the grid.
- `ligand_overlap` is checked on constructed geometry with exact answers (1.0, 0.0, 3/5, 1/2).
- No test asserts a number I wrote down from PIEZO1. Test expectations come from the code, and the recovering setting is derived in a fixture on a small grid.

## Concerns
1. The 200-3000 band is the plan's, fixed before measurement and registered as a convention. It is empirically non-discriminating, as above.
2. The burial filter is unvalidated. If Task 3 relies on enclosure, it needs its own discriminating benchmark.
3. The benchmark is n=4 with generously sized, well-enclosed pockets. It shows recovery of an obvious site, not discrimination or sensitivity to shallow sites, which PIEZO1's drug sites may be.
4. `chosen_settings` takes the nearest-to-defaults rule, which is arbitrary among 45 equally valid settings. PIEZO1's pocket count varies a little across the region, so the Task 3 caveat should cite the region, not one point.
5. `cluster_distance` was changed in the spirit of `find_pockets` arguments, not its algorithm. The registry default (2.0) is left alone. Whether to move it is for the controller.
6. The corner sweep was a one-off script (output pasted above), not a committed test. The full-grid scan takes about 1 minute and the 7WLT run about 70 s. The unit tests use a 3-point grid to stay fast.

## Round 1 (review fixes)

**Important 1.** Added `band_discrimination(settings)`, which returns per entry the in-band count against all pockets, the true site's rank, its volume and its volume-to-ligand ratio. The counts are now computed, not hand-pasted:

| Settings | 1HSG | 3PTB | 4EIY | 2RH1 |
|---|---|---|---|---|
| chosen (cd 1.75): in-band / all | 15/15 | 13/13 | 32/32 | 38/39 |
| chosen: site rank | 1 | 2 | 1 | 2 |
| chosen: site volume (A^3) | 2660 | 1198 | 2462 | 2341 |
| chosen: ratio to ligand | 4.9 | 11.7 | 9.3 | 9.7 |
| default (cd 2.0): in-band / all | 14/15 | 21/21 | 37/38 | 40/42 |
| default: site rank, volume (A^3) | 1, 4853 (fails) | 2, 1198 | 2, 2485 | 2, 3076 (fails) |

Two new tests pin the structure. `test_the_true_site_ranks_within_max_rank_in_every_entry` checks rank <= `max_rank`, that the site is in band and recovered, and that ratio > 1, with no pocket-count constants. `test_the_band_rejects_a_blob_at_the_default_but_not_the_other_pockets` checks the default-settings case. `piezo1_pocket_sizes` is now registered against the first of these, and `band_discrimination` against the second.

**Important 2.** I agree with the qualification. I also made it a little more specific than "the band doesn't discriminate". At the registry default the band does work on 2 of 4 entries (1HSG and 2RH1), but only as a blob rejector: all other pockets there are in band too (14/15, 37/38, 40/42). At the chosen settings it separates nothing, because fragmenting clustering puts every pocket in band. So at no setting tested does the band separate a true site from other pockets. What it does at the default is reject percolated objects. The chosen settings are selected so the site passes the band, so "the band is uninformative there" is partly circular. PIEZO1's median of 891 A^3 is a property of cluster_distance 1.75, not an independent cavity size. This is now in the module docstring and in `band_discrimination`'s docstring. The headline reading is: "PIEZO1 fragments into 566 ligand-sized pieces at settings where the benchmark passes"; it is not "PIEZO1 has 556 drug-sized cavities".

**Important 3.** Recovery and every size count now use one pocket set, with cap `calibration.max_pockets_reported` (1000), via the same `find_pockets` call. The benchmark counts are unchanged from round 0 because no benchmark entry has more than 42 pockets, so the old 30-cap was not truncating the true-site search. Ranking is volume x burial and is cap-independent.

**Minors.** Minor 4 is done (register re-pointed, see above). Minor 5 is done (comment added above the default-settings test).

**Checks run** (`pytest tests/test_pocket_calibration.py tests/test_calibration.py tests/test_tiers.py tests/test_parameter_effect.py tests/test_dead_code.py tests/test_parameters.py`): all pass. `python -m piezo1.parameter_audit` is clean (183 parameters), and `make sizes` is OK.

## Round 2

1. **Scope of the band claim.** The round-1 sentence "at no setting tested does the band separate a site from other pockets" overreached. Corrected: **at the two settings examined** (the registry default and the chosen one, not the 125-point grid), the band is a blob rejector and not a site-versus-patch discriminator. At the default it discards two true sites (1HSG at 4853 A^3 and 2RH1 at 3076 A^3) above the upper edge. Nothing is claimed about the rest of the grid.
2. **Default-regime numbers pinned.** `test_the_default_regime_rejects_true_sites_at_the_upper_band_edge` asserts that 1HSG and 2RH1 fail on a site volume above the band, that 3PTB and 4EIY recover, and that at most 2 pockets per entry fall outside the band, with at least one outside for 2RH1 and 4EIY. It asserts bounds, not the counts 40/42 and 37/38, so it survives small count drift. I **dropped** the `0 < n_in_band <= n_pockets` assertion from the rank test: it is true of any list containing the in-band site, which the neighbouring `site_in_band` assertion already covers.
3. **Cap rationale corrected.** My round-1 sentence ("no entry exceeds 42 pockets, so the 30-cap never bound") was wrong: 4EIY (32), 2RH1 (39 at the chosen settings, 42 at the default) all exceed 30, so the old cap did truncate. Recovery is unchanged because the pocket list is a **ranked prefix**: the top 30 are identical under both caps, and the true sites rank 1-2, so the best-overlap pick could change only if a pocket ranked below 30 overlapped the ligand more than the true site does. `test_the_pocket_list_is_a_ranked_prefix_so_the_cap_cannot_change_recovery` asserts the prefix property on 2RH1 (more than 30 pockets).
4. **Minor.** `band_discrimination`'s second `find_pockets` call is now guarded against `ValueError`, like `calibrate_detector`. The double run is left in place; it costs under a second per entry.

Checks: `pytest tests/test_pocket_calibration.py tests/test_calibration.py tests/test_dead_code.py tests/test_tiers.py` all pass; the parameter audit is clean.
