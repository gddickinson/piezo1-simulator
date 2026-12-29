# Candidate drug-site viewer — design

**Date:** 2026-12-29 · **Status:** approved (approach and surfaces chosen by
the user, 2026-12-29)

## Intent and the why

The drug-site registry can be *read* and cannot be *looked at*. `docs/
DRUG_SITES.md` ranks ten candidate cavities on 7WLT and the application can
show that table, but nothing puts a row on the structure. The existing
View → Pockets overlay says so in its own words:

> Pocket numbers are not comparable between the two: the button does not
> draw row 3.

It runs the detector at the parameter registry's default
`pockets.cluster_distance = 2.0` (~30 pockets) — the setting that *failed* the
detector benchmark — while the registry rows come from the stored
benchmark-chosen settings (566 pockets). Index 1 in one run is not index 1 in
the other.

This matters more here than for most results, because the project's whole
claim is that PIEZO1's shape is its mechanism. A candidate cavity that can
only be read as a row of numbers is doing half its job, and a bench group
deciding whether row 3 is worth a mutagenesis experiment needs to see where
it is and what lines it.

## Goals

- Select a registry row and see **where it is** on the trimer, immediately.
- See **what shape it is**, on demand, drawn from the same detector run the
  row came from.
- Investigate a row: its own caveat, its volume across the four gating
  states, the curated annotation it overlaps, and re-sorting by any reported
  quantity.

## Non-goals

- No new science. The panel reports `drug_sites.assess` and computes no
  ranking of its own.
- No docking, no pose, no affinity. The evidence ceiling stays `geometric`.
- Not a replacement for View → Pockets, which answers a different question
  (what does the detector find at its registered defaults).

## Anti-goals — what would make this a failure even if it worked

- **A picture that reads as a binding site.** A drawn cavity is the most
  persuasive thing this application can produce and the easiest to over-read.
  No path may put one on screen without the ceiling and the row's own
  `not_this` visible.
- **A second ranking.** Two orderings in one application that can disagree is
  a defect with no symptom. The panel reads the analysis result; it never
  calls `assess` a second time to redraw.
- **A sort that hides the basis.** The registry is in the *detector's* order
  because the shape score lost to it. Re-sorting is useful and must never
  make the detector's order unrecoverable.
- **A frozen window.** `assess` takes about two minutes. Anything that long
  runs in a worker.

## Constraints

- `physics` and below never import from `ui` (`test_architecture`).
- Files stay under 500 lines; `INTERFACE.md` updated in the same commit.
- Every number from the parameter registry, resolved at call time.
- Residue numbers are in the entry's own numbering, via `piezo1_numbering`;
  an entry whose numbering cannot be read is **refused**, not marked at
  whatever sits at those numbers.
- New test file assigned a tier in `tests/tiers.py` or the suite fails.

## Approaches considered

1. **Store the cavity geometry in the analysis payload.** Any row draws
   instantly. Rejected: it enlarges a payload that `test_drug_sites_surfaces`
   and the document guard pin, so it reopens merged, reviewed work for a
   convenience.
2. **Cavity spheres only, always recomputed.** Shows shape, but every
   selection costs two minutes and the first click looks broken.
3. **Lining residues now, cavity on demand** — chosen. The lining residues
   are already in `Candidate.residues`, so marking is exact and free; the
   cavity is a worker job the user asks for when they want it.

## The design

**`piezo1/ui/site_panel.py` — `SitePanel`.** The rows as a table: rank,
pocket index, whether it is a distinct cavity, lining size, volume, shape-score
rank, controlled null percentile, constraint, PIEZO2 conservation. Sort by any
column with the detector's order always one click away, and a filter for
distinct cavities only. Selecting a row emits it. Below the table: that row's
`not_this` and the evidence ceiling, always visible; its volume in each of the
four states with a button to load another state beside this one; and a button
per overlapping curated group.

**`piezo1/ui/site_controller.py` — `DrugSiteController`.** Owns what reaches
the screen. `mark_row` highlights the lining residues through the window's
existing highlight path. `show_cavity` starts a worker that re-detects at
`druggability.chosen_detection_settings()` — the stored choice the rows
themselves used — and draws that pocket's alpha spheres. The status line
carries the ceiling and the row's caveat on every draw.

**Worker.** `AnalysisWorker` already dispatches on `getattr(self, f"_{kind}")`;
`sites` and `site_cavity` join it rather than growing a second thread class.

**Menu.** View → Candidate drug sites, beside Pockets, because it is a thing
shown now rather than a remembered preference (`menus_options.py`'s rule).

## Left to the builder

Column widths, the exact palette (reusing `POCKET_COLORS`), and whether the
state-volume block is a small table or labels.
