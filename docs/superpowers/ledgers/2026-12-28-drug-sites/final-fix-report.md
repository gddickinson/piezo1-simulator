# Final fix wave
C1: exhibit_catalogue.py "Draw the detector's cavities" retitled/reworded: states View->Pockets is the registry-default run (cluster_distance 2.0, ~30 pockets) and a different run from the registry rows, not index-comparable; not_this likewise. Renderer untouched. Pinned by test_exhibits.py::test_the_sites_pockets_exhibit_does_not_claim_to_draw_the_registry_rows. The exhibit is still marginally useful (shows cavities) so kept; offering it is the maintainer's call.
C2: DRUG_SITES s3 states overlap = as little as one shared residue, points to SCIENCE.md 7b; pinned in the guard (section 3).
C3: DRUG_SITES s5 now states one-off manual ChEMBL v34 query 2026-12-29, accessions listed; SESSION_LOG line corrected; pinned in section 5.
C4: chose adding a `sites_settings` step to scripts/reproduce.py (idiom match, optional) and documenting `python scripts/reproduce.py --only sites_settings` in DRUG_SITES line ~12 (also pinned). Not run end-to-end (minutes, may download).
C5: test_site_controls pins rank 86 (+-3) and pool 566 (+-15).
Tests: exhibits, document guard, site_controls (12 passed, ran not skipped), calibration pass; parameter_audit clean; only the known test_ui_explore disease_odds failure.
