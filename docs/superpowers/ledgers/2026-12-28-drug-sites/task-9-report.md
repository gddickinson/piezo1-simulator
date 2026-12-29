# Task 9 report

Status: DONE. Commit: see `git log -1` on feat/drug-sites (message "Surface the candidate-site registry in the CLI, reports and Explore").

Built: piezo1/cli_sites.py (+2 lines cli.py), piezo1/analysis/report_sites.py (ANALYSES["sites"]), menu entry/show_sites/CAVEATS["sites"], two charts (exhibit_plots.py), 3 exhibits (exhibit_catalogue.py; the 3-D one presses existing "pockets" action), docs/DRUG_SITES.md, tests/test_drug_sites_surfaces.py (ui tier), INTERFACE/SESSION_LOG/ROADMAP. test_ui_shell tabular map gained "sites". No new parameters (chart line reads sites.null_inside_percentile).

Verification:
- test_drug_sites_surfaces.py: 56 passed (includes one real 7WLT run: 10 rows, 5 distinct, 0 skipped of 566, max controlled percentile 80).
- parameter_audit clean (199 params); make sizes: all within 500 lines; screenshot_app.py completed (regenerated docs/img reverted).
- make test: 14 failed, 2362 passed, 206 skipped (27 min). All 14 fail identically with my changes stashed (missing downloads: ref/structures has 23 of the expected entries) plus the known test_provenance_chain one. Names: annotation_coverage, ensemble x2, entities x2, fluctuations survey, homology_structure isoform, ion_flux x2, provenance_chain, ui_explore charts (disease_odds TypeError), ui_structure_panel x2, variant_structures.

Findings in document: 1 and 4 in section 1 (1.1, 1.4); 2 = 1.2; 3 = 1.3; 5 = 2.1/2.2; 6 = section 4; 7 = section 5; 8 = section 6; 9 = section 3. Test pins each by number and checks Yoda1 < F1715 < table order.

Concerns:
- "sites" in ANALYSES means `report` with no --analyses now takes ~2 more minutes.
- show_sites runs on the Qt main thread (like homology); roadmap item added.
- 3-D exhibit draws detector pockets (top 10), not registry rows as such; same indices.
- Doc statements beyond the nine findings (row table, state-volume remarks) come from my 7WLT run; the "may be open vestibule" remark on rows 1-2 is inference, hedged.
- Distinct-cavity: nothing slices CandidateList in my code, counts taken first.

## Fix round 1

Commit dd090cd. Changes: (1) the document test now pins verdict phrases, scoped to the owning section (sections parsed from headings, case-sensitive, emphasis/whitespace normalised; 66 pinned needles plus an overclaim-phrase ban list); (2) section 3 corrected: row 1 is 26%/36% of its 7WLT volume in 8IXN/8IXO, row 2 17%/25%, and both are essentially unchanged in 7WLU (6021 vs 6220, 4387 vs 4460), so they are stated as not shown to be state-dependent; (3) Yoda1's site is "proposed" in the opening, 1.1, 3 and 6 ("known sites" also changed to "proposed sites"). No measurement changed; nothing slow re-run.

Mutation transcript (each applied to docs/DRUG_SITES.md after commit dd090cd, tests run with the real-payload test deselected, then `git checkout docs`):
- M1 "does not recover it above chance" -> "recovers it well": FAILED test_the_document_leads_with_the_failed_controls; ...in_its_own_section[1.1:does not recover it above chance]; ...no_overclaim_phrase[recovers it well]
- M2 intro "did not recover the one proposed site" -> "recovered the one site that is known": FAILED ...in_its_own_section[0:did not recover the one proposed site]; ...no_overclaim_phrase[recovered the one site]
- M3 "best-of-nine corrected p ≈ 0.31" -> "significant; 0.31 aside": FAILED ...[1.1:best-of-nine corrected p ≈ 0.31]; ...no_overclaim_phrase[significant]
- M4 "No row in the registry reaches the 97.5th..." -> "Some rows reach the 97.5th...": FAILED ...[1.3:No row in the registry reaches the 97.5t]; ...no_overclaim_phrase[some rows reach]
After the last restore `git status --short` printed nothing.

Commands: python -m pytest tests/test_drug_sites_surfaces.py -q --deselect ...::test_the_real_payload_agrees_with_assess_itself (all pass before mutation); the four mutations via a small python replace + git checkout docs. Parameter audit and sizes unaffected (no code changed outside the test file; test file well under 500 lines).

## Fix round 2

Commit bb2b30e. Test file plus wording: pinned (each in its owning section) the ceiling sentence ('carries site_evidence = "geometric" and no row may exceed it', section 0), "Nothing below says a pocket is a binding site" (0), "so they may be open vestibule" (3), "No claim is made that core pockets are less selective than blade ones" (4), and the row-3 cell, which now reads "proposed Yoda1 pocket (not observed), basic cluster 3, PLX". The ban list is split: ALWAYS_BANNED (plain substrings) and OVERCLAIMS ("significant", "are/is selective", "are/is less/more selective"), checked by `unnegated()`, which ignores occurrences with no/not/never/nor/cannot/without/n't in the 60 characters before. A calibration test shows it fires on "These candidates are selective" and "The result is significant" and stays silent on "not significant", "Candidates are not selective" and the document's own "No claim is made that core pockets are less selective".

Mutations (each applied after commit bb2b30e, tests run with the real-7WLT test deselected, then `git checkout docs`):
- N1 reverse the null ("Core pockets are less selective than blade ones."): FAILED ..._in_its_own_section[4:No claim is made that core pockets are l]; ...no_unnegated_selectivity_or_significance_claim[are less selective]. (First attempt did not apply because of line wrapping; the table above is from the regex re-run.)
- N2 insert "These candidates are selective.": FAILED ...no_unnegated_..._claim[are selective]
- N3 delete the ceiling sentence: FAILED ..._in_its_own_section[0:carries site_evidence = "geometric" and ...]
- N4 "may be open" -> "are open": FAILED ..._in_its_own_section[3:so they may be open vestibule]
- Original four: O1 FAILED leads_with_the_failed_controls, [1.1:does not recover it above chance], no_overclaim_phrase[recovers it well]; O2 FAILED [0:did not recover the one proposed site], no_overclaim_phrase[recovered the one site]; O3 FAILED [1.1:best-of-nine corrected p ≈ 0.31], no_unnegated_..._claim[significant]; O4 FAILED [1.3:No row in the registry reaches the 97.5t], no_overclaim_phrase[some rows reach].
After the last restore `git status --short` printed nothing.

## Fix round 3

Commit c52d515. Test files only (plus one INTERFACE.md row); docs/DRUG_SITES.md untouched, nothing slow re-run.

- The surfaces test file was at 484 lines, so the document guard moved to tests/test_drug_sites_document.py (266 lines; surfaces now 277), assigned to the `records` tier.
- Its docstring now states what green means and does not mean, and names the gap shapes: "Rows 1 and 2 are binding sites."; "This is not a caveat: these candidates are selective." (NOT caught, and now pinned as a known gap); edits to unpinned sentences (section 7 "weak" -> "strong", section 5 "never as validation", section 2.1 "cannot separate" -> "can separate").
- NEGATORS is now `\b(no|not|never|nor|none|neither|nothing|cannot|without)\b|n't\b`; "insignificant" and "non-significant" are not read as "significant".
- Calibration output (test_the_negation_aware_ban_catches_the_claim_and_spares_its_denial): fires on "These candidates are selective.", "Core pockets are less selective than blade ones.", "The result is significant."; silent on "not significant", "insignificant", "non-significant", "It isn't clear that this is significant." (exercises the n't branch), "Row 3 doesn't show that the cavity is selective.", "None of these pockets is selective.", "Neither of rows 1 and 2 is selective.", "Candidates are not selective.", and the document's own "No claim is made that ...". The n't branch was proven live: removing `|n't\b` from the regex makes this test FAIL by name; restored.
- Result: tests/test_drug_sites_document.py + test_tiers.py + surfaces (real-7WLT deselected) all pass; test_dead_code and test_imports pass; git status clean after commit.

## Fix round 4

Test docstring and INTERFACE.md only; no new check; docs/DRUG_SITES.md untouched.
- The headline now says what the site check does: no un-negated `is/are a/the (binding) site` (that copula form and nothing wider). The check was extracted unchanged into `site_claims()` so it can be probed; it still carries the same 40-character negator window.
- The docstring names the shapes that escape it ("becomes a", "forms the", "are binding sites", and the negator-window excuse), all pinned as known gaps in test_the_site_check_has_the_gaps_the_docstring_names (also asserts it still fires on "is a binding site" and spares "is not a binding site").
- INTERFACE.md row corrected 66 -> 70 (counted: len(PINNED) == 70).

Probe output:
'Pocket 3 is a binding site.'                       -> FLAGGED
'Pocket 3 becomes a binding site.'                  -> silent
'Pocket 3 forms the binding site.'                  -> silent
'Rows 1 and 2 are binding sites.'                   -> silent
'This does not change that row 3 is a binding site.' -> silent
'Pocket 3 is not a binding site.'                   -> silent (correct negation)
test_drug_sites_document.py + test_tiers.py pass (92 tests); test file 299 lines.
