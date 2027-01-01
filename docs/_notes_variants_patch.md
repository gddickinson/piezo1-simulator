# Two things a reader brings with them: a variant list and a recording

Notes for the branch `upgrades`, covering the two features added here — a
variant report from a pasted or loaded mutation list, and a fit to the reader's
own patch-clamp summary beside the project's model and the literature.

---

## 1. The variant report places 9 of 12 and names the other 3

**A reader arrives with a list and the viewer could only take one at a time.**
*Find anything* resolves `R2456H` to a residue and selects it; a cohort is forty
of those, and forty lookups is forty chances to lose track of which positions
the entry could not answer for. The report takes the whole list at once and
comes back with one row per position and one row per refusal.

Each placed position carries five answers, each from something the project
already held:

| Answer | Where it comes from | Not re-derived here |
|---|---|---|
| Domain and named sub-elements | `Annotations.domain_at`, `sub_elements_at`, `residue_groups` | `domains.json`, `functional_residues.json` |
| Distance to the gate | closest heavy-atom approach to a resolved residue of the curated `hydrophobic_gate` group, located through `analysis/pore_regions.GATE_GROUP` and `gate_numbering` | the gate is human I2447/V2450/F2454, mouse I2473/V2476/F2480 |
| Resolved, in a gap, or outside the modelled range | the entry's own protein `res_seq` against its min/max | — |
| Conservation | `core.family.load_constraint("PIEZO1")`, deep JSD over **174** orthologues of Q92508 | the `piezo_genes` census's statistic, imported whole |
| Curated variants nearby | `Annotations.variants` within `variant_report.neighbour_radius_A` = **10.0 Å** | `variants.json` |

**Every row repeats the numbering it was read in.** It is the same value on
every row and it is still written on every row, because a CSV gets filtered,
sorted and pasted into another sheet, and the one column that has to survive
that is the one saying which protein's numbers these are. The numbering is
**measured** by `core.numbering_check.piezo1_numbering` rather than read off the
registry record: 6LQI is catalogued as human PIEZO1 and is deposited in the
Piezo1.1 isoform's own numbering, so a list read at those numbers lands on real,
wrong residues.

**Nothing the list names is dropped.** Measured on the list
`R2456H, E756del, p.Arg2456His, 99999, 2450, banana`: 2 placed, 4 returned as
unplaceable, and `test_nothing_the_list_named_is_missing_from_the_result`
asserts that the union of the two blocks contains all six tokens. The four
reasons are, verbatim:

- `E756del` — "a deletion removes residues rather than replacing one, so it has
  no single position to place on the structure";
- `p.Arg2456His` — "written in three-letter HGVS; this viewer reads the
  one-letter form, so write it as **R2456H** and the position will be placed"
  (the three-letter code is mapped through `AA3TO1`, so the hint is the string
  that would actually work);
- `99999` — "residue 99999 is past the end of the chain — human PIEZO1 is
  **2521** residues long, so this is a different numbering or a nucleotide
  coordinate" (2521 and mouse's 2547 come from the UniProt resources through
  `core.sequence`, never from a constant);
- `banana` — "not a residue number (2456) and not a one-letter substitution
  (R2456H), so there is no position to read out of it".

Measured on 8YEZ (human numbering), from `tests/test_variant_report.py`:

| Position | Domain | Distance to gate | Constraint (deep JSD) | Percentile |
|---|---|---|---|---|
| 2450 (a curated gate residue) | Inner helix (IH, pore-lining) | **0.00 Å** | 0.8076 | 77.4 |
| R2456 | C-terminal domain (CTD) | **3.22 Å** | 0.8506 | 87.9 |
| M2225 | Cap / CED | **52.38 Å** | 0.8508 | 88.0 |
| V598 | THU4 (TM13–TM16) | **107.46 Å** | 0.7867 | 71.2 |
| 1 | THU1, outside the modelled range (8YEZ models 570–2521) | not measurable | 0.6493 | 43.0 |

The 0.00 Å is the known-answer case — 2450 *is* the gate — and the 107.46 Å is
the control that makes it mean something. R2456's eight curated neighbours
within 10 Å (R2110W at 2.3 Å, E2117K/A/D/Q at 2.8 Å, F2458L at 3.0 Å, P2113A at
5.1 Å) are reported with their distances; V598's list is empty, which is the
control that "nearby" can come back with nothing.

**The cohort gets one chart: distance to the gate against constraint.** One
point per placed variant, both numbers read from the table unchanged, the gate
marked at 0 Å, and the note counting what could not be drawn — on
`R2456H, 2450, V598M, 1` it reads "3 of 4 placed variants are drawn; 1 could
not be, having no distance, no conservation score, or neither". Neither axis
predicts anything, and the exhibit's `not_this` says so: this project's own
variant score has failed three pre-registered tests, and the constraint is the
census's measurement over orthologues rather than a measurement of these
coordinates.

**A residue 8YEZ does not model reports differently depending on why.** Residue
1 reads "outside the modelled range (this entry models 570-2521)"; residue 645,
which is inside that span and unresolved, reads "in a gap (this entry models
570-2521)". Both report no distance to the gate rather than a zero, and both
still carry their conservation, because constraint is a property of the
sequence and not of the coordinates.

**A PIEZO2 entry is refused, not placed.** `place_variants` on 6KG7 returns a
refusal naming the reason and no rows at all.

---

## 2. The patch-clamp fit carries its standard error or is refused

**A fitted parameter without its error and its point count cannot answer the
question the reader came with.** A slope conductance of 30.4 pS from five points
prints identically to one from five hundred, so every value this window reports
is formatted as `30.4 +- 0.121 pS (n = 8)` by one function, `Fit.stated`, and a
refusal returns that sentence in place of a number rather than beside one.

Two protocols, read off the file's headers by `io/patch_table.py` rather than
chosen: voltage and current give a least-squares line whose slope is the
conductance in pS (`patch_fit.fit_line`), pressure and open probability give a
two-parameter Boltzmann with its midpoint and slope factor
(`patch_fit.fit_boltzmann`). Two unlabelled columns are **refused**, because
they could be either protocol and fitting the wrong one returns a midpoint in
millivolts.

### The fitter is calibrated on planted parameters and on three refusals

Registered in `tests/calibration_register_fits.py`, with
`analysis.patch_fit` added to `CHECKING_MODULES` in `tests/test_calibration.py`.

| Case | Planted | Recovered |
|---|---|---|
| A line of known slope | 29.6 pS | 29.6 pS to 1 part in 10⁶, r² = 1.000 |
| An offset line's reversal potential | +12.0 mV | +12.0 mV to 1e-6 |
| A Boltzmann of known midpoint | P50 36.4 mmHg, k 8.0 mmHg | 36.4 and 8.0 to 1e-4, r² = 1.000 |
| A midpoint the initial guess cannot reach | P50 43.7 mmHg | 43.7 mmHg, and **not** the 0.5-crossing guess |

The noise controls are the half that make the error meaningful rather than
decorative: on noiseless points the standard error is 0.0 and on scattered
points it is not, and the planted value lies within two of them in both fits.

The three refusals it must make, each asserted to carry **no** numbers at all
(`values`, `errors`, `r_squared` and `residual_sd` all empty or `None`):

- **two points** — "a line needs at least 3 before its slope has a standard
  error at all (at n = 2 the residual sum of squares is identically zero)";
  the Boltzmann refuses below 4, "two free parameters need at least 4 points
  before their covariance matrix means anything";
- **a flat series** — open probability spanning less than
  `patch.min_po_range` = **0.2** is refused because "the fit would place P50 by
  extrapolating past the data and return a standard error larger than the
  value". A 0.08 span is refused; the control is that a 0.90 span fits;
- **one x repeated** — "all 4 points are at the same x value (-40), so there is
  no slope to fit"; and a Po column running 3.56 to 98.5 is named as a
  percentage rather than squeezed into [0, 1].

Raising `min_points` from the registered 3 to 5 moves the refusal, which is the
test that the registered floor is not decorative.

### Three of the four comparisons cannot be made, and say which

Measured in the running window on the eight-point synthetic I-V
(`scratchpad/out/own2/iv.csv`, labelled synthetic), fitted slope
**30.07 ± 0.126 pS (n = 8)**, r² = 0.9999:

| Against | Value | Outcome |
|---|---|---|
| Coste et al. 2015, divalents present | 29.1 ± 0.4 pS | difference **+0.9667 pS**, combined standard error **0.419 pS**, **2.31** combined standard errors apart on 8 points |
| Shi et al. 2020, native endothelial | 30.0 pS, no error | **NOT COMPARED** — "no error is published with 30 pS" |
| Coste et al. 2012, reconstituted | 27.5 pS, no error | **NOT COMPARED** — same reason |
| This project's model on 8YEZ | 0.0 pS | **NOT COMPARED** — "the model returns no conductance for this entry: sterically occluded, the narrowest slice is 1.02 Å, below the 1.38 Å radius of the smallest permeant cation AND hydrophobic gate: the lining would dewet (wetting score 0.62 > cutoff)" |

For the pressure response, fitted midpoint **36.34 ± 0.0976 mmHg (n = 8)**,
r² = 0.9998, against Ridone et al. 2020's **36.4 ± 3 mmHg**: combined standard
error 3.00 mmHg, **0.02** combined standard errors apart. The
other two rows are refusals with their reasons:

- the **Boltzmann slope factor** has no published counterpart in this
  repository, stated as "MISSING FROM THIS REPOSITORY: no PIEZO1
  pressure-response slope factor is registered here, so the fitted slope has
  nothing published to stand beside and is reported alone";
- the **model's half-activation** is 4.991 mN/m, a *tension*, against a
  *pressure* in mmHg. Converting needs the patch radius (Laplace, T = P·r/2),
  which this project does not hold as a registered parameter, so no conversion
  is made. `test_a_pressure_midpoint_is_never_compared_with_a_tension` also
  asserts `"patch.radius" not in PARAMETERS`, so the refusal cannot quietly
  stop being true.

That 4.99 mN/m is `dome.delta_g0` = 9.7 k_BT over `dome.delta_area` = 8 nm²,
both from the registry, and the model block says in so many words that it is
**not a function of the coordinates on screen**. What *is* this entry's is
listed beside it — 8YEZ's measured dome radius of curvature 11.96 nm, excess
area 279.3 nm², 26 transmembrane residues resolved — and the conductance route,
which really is a measurement of these coordinates.

### The charts draw the fit, not a re-run of it

`patch_summary` carries a `drawable` block of the same numbers in machine form,
so the chart never parses `30.4 +- 0.121 pS (n = 8)` back into a number —
which is how a picture comes to disagree with the table beside it.
`test_the_drawable_block_holds_the_same_numbers_as_the_table` pins the two
together.

**One chart, not one per protocol.** The exhibit registry is keyed by analysis
and cannot know which protocol the file held, so two exhibits would both be
listed for every summary and a pressure series would open on an empty
current-voltage chart. `patch_fit_chart` reads `drawable["kind"]` and draws
whichever fit is there. For an I-V that is the reader's points, their fitted
line, the one published conductance carrying its own error drawn as a line of
that gradient, and the model's conductance when it returns one. For a pressure
series it is the points, the fitted Boltzmann, and Ridone's midpoint as **three
dashed lines** at 33.4, 36.4 and 39.4 mmHg: the chart widget shades only
horizontal ranges, so a `Reference` given `value - error` with
`high = value + error` drew a single line at 33.4 carrying the label "36.4
mmHg" — a marker 3 mmHg from where its own text said it was.
`test_the_explore_button_is_live_and_draws_the_fit` now asserts the labelled
reference sits at 36.4 and the two unlabelled edges at 33.4 and 39.4. Blue is
the reader's own data, orange is published, green is the model; the palette is
`exhibits.PALETTE`, one definition for every chart module.

---

## New files

| File | Lines | What it is |
|---|---|---|
| `piezo1/analysis/variant_list.py` | 206 | A pasted or loaded list parsed into positions, or refused by name. Reuses `residue_table.parse_identifier` for the one-letter form and `read_residue_table` for files. |
| `piezo1/analysis/variant_report.py` | 312 | The placement: domain, distance to the gate, coverage, constraint, curated neighbours. |
| `piezo1/analysis/patch_fit.py` | 205 | The two fits, their standard errors, and the refusals. |
| `piezo1/analysis/patch_clamp.py` | 342 | The fit beside the model and the published values; the comparison and its refusals. |
| `piezo1/io/patch_table.py` | 160 | A two-column summary read by measuring its headers; the format handling is `residue_table`'s, reached through `read_table_rows`. |
| `piezo1/ui/variant_report_controller.py` | 180 | The paste-or-load dialog and the controller behind it. |
| `piezo1/ui/patch_clamp_controller.py` | 80 | Reads a summary, runs the fit and the model in the shared worker. |
| `piezo1/ui/menus_own_records.py` | 54 | The two menu entries, split out because `menus_groups.py` is at the length limit. |
| `piezo1/ui/feature_map_own.py` | 39 | The two registry rows, as data so `feature_map` can read them without a cycle. |
| `piezo1/ui/exhibit_plots_patch.py` | 186 | The two charts — the cohort scatter and the fit — split out because `exhibit_plots.py` passed 500 lines. |
| `scripts/parameter_table_patch.py` | 99 | The eight new registered parameters. |
| `tests/test_patch_fit.py` | 201 | The fitter's calibration (quick tier). |
| `tests/test_variant_report.py` | 252 | Parsing and placement on real coordinates (science tier). |
| `tests/test_patch_clamp.py` | 252 | Reading, the published side, and the comparison's refusals (science tier). |
| `tests/test_ui_own_records.py` | 341 | Both controls driven on a real window (ui tier). |
| `tests/calibration_register_fits.py` | 33 | The fitter's entries in the calibration register. |

## Touched files

| File | Change |
|---|---|
| `piezo1/io/residue_table.py` | `_identifier` promoted to the public `parse_identifier` (the old name kept as an alias), so the pasted list and the spreadsheet cell are parsed by one function. |
| `scripts/parameter_table.py` | imports `PATCH_PARAMETERS`; **and restores `hydration.lining_margin` and corrects `hydration.kernel_bandwidth`** — see the drift note below. |
| `piezo1/resources/parameters.json` | rebuilt: 213 → 221 entries, additive only. |
| `piezo1/ui/feature_map.py` | reads `OWN_ROWS` and appends `_OWN` to `FEATURES`. |
| `piezo1/ui/feature_keywords.py` | search words for the two new features. |
| `piezo1/ui/menus_groups.py` | one call each into Annotate and Measure. |
| `piezo1/ui/main_window.py` | constructs the two controllers. |
| `piezo1/ui/tabular_analyses.py` | `CAVEATS` entries for `variant_report` and `patch_clamp`. |
| `piezo1/ui/exhibit_catalogue.py` | the two chart exhibits. |
| `piezo1/ui/exhibits.py` | holds `PALETTE` now, so the two chart modules read one palette. |
| `piezo1/ui/exhibit_plots.py` | the two builders merged into `BUILDERS` from their own module; `PALETTE` moved to `exhibits.py` (one definition, re-exported here) rather than copied into a second chart module. |
| `tests/test_calibration.py` | merges `FIT_CALIBRATED`; adds `analysis.patch_fit` to `CHECKING_MODULES`. |
| `tests/test_exhibits.py` | `patch_clamp` added to the analyses built in the GUI rather than in `ANALYSES`. |
| `tests/tiers.py` | the four new test files, one tier each. |

## Registered parameters, with their sources

| Key | Value | Kind | Citation | Why |
|---|---|---|---|---|
| `variant_report.neighbour_radius_A` | 10.0 Å | method | `method_choice` | the same 10 Å the correlation network uses for a contact (`allostery.contact_cutoff`), so "nearby" means "could touch the same side chains" |
| `patch.min_points_line` | 3 | method | `method_choice` | a two-point line has zero residual degrees of freedom and therefore no standard error |
| `patch.min_points_boltzmann` | 4 | method | `method_choice` | two free parameters need two more points than parameters before the covariance matrix means anything |
| `patch.min_po_range` | 0.2 | method | `method_choice` | below this the midpoint is extrapolation and its standard error exceeds its value |
| `patch.published_conductance_divalent_pS` | 29.1 pS | empirical | `coste2015` | Coste et al. 2015, *Nat Commun*, PMID 26008989; recorded in `docs/SCIENCE.md` §5 |
| `patch.published_conductance_divalent_sem_pS` | 0.4 pS | empirical | `coste2015` | the ± the same paper quotes, carried so the comparison has an error on both sides |
| `patch.published_p50_mmHg` | 36.4 mmHg | empirical | `ridone2020` | Ridone et al. 2020, *J Gen Physiol*, PMID 32582958; recorded in `docs/SCIENCE.md` §5 |
| `patch.published_p50_sd_mmHg` | 3.0 mmHg | empirical | `ridone2020` | the ± the same paper quotes, so the published midpoint draws as a band |

No published value was invented. The three conductances already in the registry
(`permeation.published_conductance` 27.5 pS, `kinetics.conductance_pS` 30.0 pS)
are reused rather than duplicated.

## What each new test covers

- **`tests/test_patch_fit.py`** (14 tests) — planted slope and planted midpoint
  recovered; the standard error widens with scatter and covers the truth; the
  midpoint is not the initial guess; two points, a flat Po series, one repeated
  voltage and a percentage column all refused; a refusal carries no numbers;
  every stated parameter carries `+-` and `n =`; the registered floors move the
  refusal when changed.
- **`tests/test_variant_report.py`** (23 tests) — the one-letter forms; every
  separator; a deletion, three-letter HGVS, a number past the chain, a bad
  letter and an unreadable token each refused *with* a reason; the chain length
  is the numbering's, not a constant; a file read by the same reader; 0.00 Å at
  a gate residue against 107 Å at a blade residue; the wrong wild-type letter
  reported not believed; a gap and an unmodelled residue distinguished; an
  unresolved residue still carrying its conservation; nearby variants inside the
  registered radius and sorted, and empty where there are none; every row
  carrying its numbering; nothing named by the list missing from the result; the
  result writable by the shared CSV writer; a PIEZO2 entry refused.
- **`tests/test_patch_clamp.py`** (19 tests) — the protocol measured off the
  headers and unlabelled columns refused; a percentage divided and said so while
  nothing else is rescaled; blank cells skipped and counted; every published
  value matching the registry and naming its citation; the missing slope factor
  said to be missing; exactly one conductance comparison with a combined error
  and at least two refusals; a compared row giving the difference, the combined
  error and n; a refused fit comparing against nothing; a pressure never
  compared with a tension; the model's conductance and half-activation blocks;
  the `drawable` block agreeing with the table.
- **`tests/test_ui_own_records.py`** (24 tests) — both entries present and
  enabled in their own group menu; both registered in the feature map; nine
  search phrases each finding something; a pasted list opening one result window
  with the entry and the numbering in its provenance; the unplaceable block
  visible in the rendered text; the CSV carrying `# numbering: human`,
  `# structure: 8YEZ` and a numbering on every row; a loaded file reaching the
  same window; an empty list and an unreadable file reported in the status bar
  with no window opened; the dialog naming its numbering and offering a file
  button; an I-V fitted through the worker and shown; the Explore button live on both windows,
  the cohort chart drawing 3 of 4 and counting the fourth, the cohort chart
  coming back empty with its count when nothing is drawable, and the Po chart
  drawn with Ridone's three dashed lines; a two-point file arriving as a
  refusal; an unlabelled summary refused in the status bar.

## A pre-existing registry drift, fixed on the way past

`piezo1/resources/parameters.json` at `8a3c534` was **not** reproducible from
`scripts/parameter_table*.py`. Rebuilding it, which this work had to do, would
silently have:

- **dropped `hydration.lining_margin`** (5.5 Å, `klesse2019chap`), which
  `analysis/hydration.pore_facing_residues` reads — so every wetting verdict,
  and with it `analysis_permeation`, raised `KeyError` on the rebuilt resource;
- **changed `hydration.kernel_bandwidth`** from the committed 0.45 nm
  (`rao2019heuristic`) to 0.35 nm (`klesse2019chap`), which indexes the CHAP
  grid with a different coordinate.

Both were repaired by bringing the builder into step with the **committed
resource**, which is the state the documented numbers were produced at; the
rebuilt file now differs from `8a3c534` only by the eight additions above, and a
key-by-key and value-by-value diff is clean. The two values themselves were not
re-decided here.

## Driven in the running window

The viewer was opened on 8YEZ and both controls driven end to end
(`scratchpad/h/own2.py`, log `scratchpad/logs/own2.log`, screenshots
`scratchpad/out/own2/`): no exception, no unexpected dialog. What the
screenshots show:

- the paste box, reading in **human** numbering, with its file button and the
  sentence that a deletion or three-letter HGVS name comes back with a reason;
- the variant window for a ten-entry list: "6 of 10 entries in the list were
  placed on 8YEZ in human numbering, 4 were not; 4 of 6 are resolved in these
  coordinates and 4 could be measured to the gate", the gate's 2447/2450/2454
  all resolved, and R2456H at 3.22 Å with deep JSD 0.8506 (87.9th percentile);
- the CSV it writes, headed `# structure: 8YEZ`, `# numbering: human`,
  `# parameters: DOCUMENTED DEFAULTS`, with `numbering` repeated on every row;
- the I-V window: 30.07 ± 0.126 pS (n = 8) against Coste's 29.1 ± 0.4 pS,
  2.31 combined standard errors apart, and three rows reading NOT COMPARED;
- its chart, the reader's points and fitted line in blue against the one
  published conductance in orange;
- the pressure window and its chart, the fitted Boltzmann against the three
  dashed orange lines at 33.4, 36.4 and 39.4 mmHg;
- the two-point refusal: no fitted number anywhere in the window, the reason
  repeated in the summary, in `your fit`, and as the only comparison row.

All test data used here is synthetic and says so; no recording, patient datum
or unpublished lab value is in this branch.

## Left undone

- **One science-tier test fails, and failed before this work**:
  `test_guo2017.py::test_every_surface_quoting_the_coverage_agrees_with_the_registry`
  asserts that `piezo1/ui/menus_groups.py` states the 16 replicated panels,
  and that file contains neither "16" nor "Sixteen" — at this branch's base
  commit `8a3c534` as well as after it, verified by running the test in a
  worktree of that commit. The test's own comment says the entry moved to the
  Learn menu in Round 95; the assertion still reads the file it moved out of.
  Not fixed here: it is nothing to do with either upgrade, and the fix is a
  choice between moving the assertion and restating the count, which is the
  Guo-replication work's to make.
- **Two files remain over the 500-line budget, both pre-existing**:
  `piezo1/ui/tour_controller.py` (501) and `tests/calibration_register.py`
  (501). `make sizes` failed on exactly these two before this work and fails on
  exactly these two after it. The new register entries went into
  `tests/calibration_register_fits.py` rather than making the second one worse.
- **No Boltzmann slope factor is registered** for PIEZO1, so a reader's fitted
  slope has nothing to stand beside. Adding one needs a paper read rather than
  a number chosen, and nothing here depends on it.
- **No patch radius is registered**, so a pressure midpoint and a tension
  half-activation are never compared. The conversion is one line of Laplace and
  the radius is the missing half; it varies with pipette and is not a constant
  this project can assert.
- **`INTERFACE.md`, `README.md`, `SESSION_LOG.md` and `docs/SCIENCE.md` were
  not edited** (they were out of scope for this branch), so the navigation map
  does not yet list the ten new modules.
