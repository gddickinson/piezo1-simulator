# Planning a tag at a named residue, and the distances it implies

Working notes for the two features added in this branch: a **tag site planner**
and a **dye-to-dye distance tool**. Written instead of editing `INTERFACE.md`,
`README.md`, `SESSION_LOG.md` or `docs/SCIENCE.md`, which this branch leaves
alone.

Everything here is generic. A tag is a sphere of a radius of gyration the
reader enters, at a residue the reader names. No construct, linker sequence or
insertion site belonging to anybody's unpublished work appears in this
repository.

---

## 1. There is no structure of any PIEZO1-tag fusion

Both features inherit that, and both say it on every result they produce. What
is measured is **where a sphere of a stated radius fits without overlapping the
channel, on a tether of a stated length** — not where a tag is. The accessible-
volume construction is the one `piezo1.structure.fusion` already uses for the
C-terminal HaloTag model; nothing about it was re-implemented.

Three approximations, all in the same direction — towards a **larger** envelope
and a **wider** distance distribution, so a site this calls roomy may not be:

1. The tag body is a sphere of its radius of gyration (17.59 Å for HaloTag), not
   its greatest extent (30.0 Å measured from 6U32), so a real tag in an
   unfavourable orientation clashes where this says it does not.
2. The tether is taken fully extended, which no flexible linker adopts.
3. **Only the tag body's position is clash-tested; the tether's path is not.**
   Human 2210 on 7WLT is 1 % exposed and still shows 9,449 clash-free positions,
   because the tether reaches 55 Å from a C-alpha that is buried. The exposure
   column is what rules that site out, and the summary line says so in words
   ("BURIED, so the volume below assumes a linker that could reach out through
   the protein, which is not tested"). This is a model-based planning aid, not a
   statement that a tag would work.

---

## 2. What was added

| File | Lines | What it is |
|---|---|---|
| `piezo1/analysis/tag_sites.py` | 466 | The planner: one named residue measured as a tag site in every state |
| `piezo1/analysis/tag_distance.py` | 444 | The dye-to-dye distance instrument and its comparison with a measurement |
| `piezo1/ui/exhibit_plots_tags.py` | 164 | The four charts the Explore button draws, from the result already shown |
| `piezo1/io/distance_list.py` | 162 | Reader for a plain list of measured distances |
| `piezo1/ui/tag_tools.py` | 312 | The two windows, the mixin that opens them, and the result tables |
| `scripts/parameter_table_tagplan.py` | 122 | The seven new registered parameters |
| `tests/test_tag_sites.py` | 250 | The planner, pinned to the coordinates (science tier) |
| `tests/test_tag_distance.py` | 308 | The distance instrument's calibrations (science tier) |
| `tests/test_distance_list.py` | 128 | The reader (quick tier) |
| `tests/test_ui_tag_tools.py` | 264 | Both windows driven in the real window (ui tier) |

Touched:

| File | Change |
|---|---|
| `scripts/parameter_table.py` | imports the new table; **and two pre-existing faults fixed, see §6** |
| `piezo1/resources/parameters.json` | rebuilt: 7 keys added, 1 restored, nothing else changed |
| `piezo1/parameter_audit_exemptions.py` | four zero-initialised counters, each with its reason |
| `piezo1/ui/main_window.py` | `TagToolsMixin` added to the window's bases |
| `piezo1/ui/menus_learn.py` | the two entries in the Tags & ligands menu |
| `piezo1/ui/feature_map.py`, `feature_keywords.py` | the two features and their search words |
| `piezo1/ui/tabular_analyses.py` | a caveat for each of the two result keys |
| `piezo1/ui/exhibit_catalogue.py`, `exhibit_plots.py` | the four exhibits, and the third builder table `build_chart` consults |
| `tests/test_exhibits.py` | `TAG_BUILDERS` in `ALL_BUILDERS`; the two GUI-built analysis keys |
| `tests/tiers.py` | the four new test files, one tier each |
| `tests/test_calibration.py`, `tests/calibration_register.py` | `analysis.tag_distance` as a checking module, with a calibrating test per callable |
| `piezo1/ui/feature_map.py` → new `piezo1/ui/feature_types.py` (65) | split at the 500-line limit: the shape (two dataclasses, `GROUPS`, `SEPARATOR`, the row builder) left the list, which is re-exported, so nothing else changed its import |
| `tests/calibration_register.py` → new `tests/calibration_register_family.py` (113) | split at the same limit, at the seam `CHECKING_MODULES` already had: the family subsystem's 40 entries, merged back into one `CALIBRATED` |

Nothing was re-implemented. The planner reuses `structure.fusion.accessible_volume`
(the tag envelope), `structure.planarity.planarity` (the transmembrane plane),
`structure.superpose.detect_c3_axis` (the axis), `analysis.measure.sasa`
(Shrake–Rupley), `analysis.features.MAX_ASA` (Gly-X-Gly maxima),
`analysis.f1715_coverage.locate_residue` and `side_chain_complete` (numbering and
completeness), `analysis.site_survey.STATES` (which entries the states are) and
`analysis.f1715_procedure.load_entry`. The distance reader imports
`io.residue_table`'s `_rows` and `_number` rather than sniffing CSV a second
time; `tests/test_distance_list.py` asserts that it contains no `csv.Sniffer`
of its own.

---

## 3. The tag site planner

Entry point: **Tags & ligands ▸ Plan a tag at a residue…**
(`tags.site_planner`). The reader types a residue number in **human** numbering;
each entry is located in its own numbering through `locate_residue`, never by an
offset. Human 2456 is mouse 2482 in the four mouse entries — a shift of 26.

For every downloaded catalogue state it reports: relative solvent accessibility
and its absolute Å², signed distance to the membrane mid-plane, distance to the
pore axis, whether the residue is resolved (and whether its side chain is), or
which gap it falls in, the tag's reach, the number of clash-free positions, the
envelope volume in nm³, the occluded fraction, and the clearance at the
envelope centroid.

Every state, never one, because the question a tag plan has to survive is
gating. `SitePlan.survives_gating()` is true only when every state that could
be measured leaves the tag a position, and false when none could be measured —
an unanswered question is not a pass.

### Measured output, human 2456 at the registry defaults

Tag radius of gyration 17.59 Å, linker 10 residues, reach 54.9 Å. Four states
downloaded, four measured:

| Entry | State | Residue | Relative SASA | Mid-plane | Pore axis | Envelope | Positions | Occluded |
|---|---|---|---|---|---|---|---|---|
| 7WLT | curved | ARG2482 | 0.124 | −33.4 Å | 10.1 Å | 13 nm³ | 1,632 | 98 % |
| 8IXN | intermediate | ARG2482 | 0.15 | −37 Å | 10 Å | 21 nm³ | 2,564 | 97 % |
| 8IXO | intermediate-open | ARG2482 | 0.22 | −19 Å | 12 Å | 23 nm³ | 2,832 | 97 % |
| 7WLU | flattened | ARG2482 | 0.37 | −10 Å | 9 Å | 15 nm³ | 1,852 | 98 % |

Read as a plan: the site has room in all four states (13–23 nm³), but 97–98 %
of the tether's reach is blocked in every one of them, the residue is below the
exposure cut in the curved and intermediate states (0.124 and 0.15 against the
registered 0.25), and it sits 10–37 Å below the membrane mid-plane on the
cytosolic side throughout — which is where this project's documents place
R2456, in the CTD on the inner-leaflet side of the pore. Nothing here says a
tag there would fold or label; it says the coordinates leave room for one.

Comparison sites on 7WLT, same settings: human 1300 (blade surface, 81.2 Å off
the axis) gives 21,639 positions, and human 2210 (extracellular cap, 1.3 %
exposed) gives 9,449 — the buried-envelope case of §1.3.

### The sign convention, and the trap it avoids

Distances from the mid-plane are **positive towards the extracellular side**.
The sign is taken from the canonical frame, where +z is extracellular by
construction, and not from the detected three-fold axis: on an already-framed
7WLT `detect_c3_axis` returns a direction of (≈0, ≈0, −1), the same trap
`structure.fusion._pore_exit` documents. `test_the_midplane_sign_puts_the_cap_above_and_the_ctd_below`
fails if the normal is flipped: human 2210 must come out +30.3 Å and human 2456
−33.4 Å on 7WLT.

---

## 4. The dye-to-dye distance tool

Entry point: **Tags & ligands ▸ Dye-to-dye distances…** (`tags.dye_distance`).
Two labelled sites, both in human numbering. When the two numbers are the same
the sites are put on **two protomers**, because a homotrimer labelled at one
position carries three copies of it; two different numbers pair within one
protomer.

Each dye is a sphere of `tagplan.dye_radius` on a tether reaching
`fusion.linker_residues × fusion.residue_extension + tagplan.tag_anchor_to_dye`
= 10 × 3.5 + 21.81 = **56.8 Å**. The expected distribution is every pair of
positions from the two clash-free clouds, **weighted equally** — which a real
flexible tether does not do, so the expected spread is an upper bound.

### Measured output, human 2456 against itself on 7WLT

C-alpha to C-alpha 17.6 Å across protomers; expected median 71.8 Å with a
5–95 % interval of 22.8–105.0 Å, from 3,972,049 position pairs (2,000 kept
positions per site, 1,993 × 1,993 after thinning). The envelope is far wider
than any measured smFRET distribution would be, which is the honest reading of
an equally-weighted fully-extended tether and is reported as such rather than
narrowed to look like a prediction.

### What is reported about the comparison

`compare_with_measured` gives the overlap of histogram area on one shared set
of bin edges, the largest gap between the two cumulative distributions (a
Kolmogorov–Smirnov statistic, which needs no bins), the expected and measured
medians and their difference, the two 5–95 % intervals and the difference in
their widths, and the fraction of measured values inside the expected interval.
Both halves are printed: `what_agrees()` and `what_does_not()`.

Every result carries the sentence **"An expected distribution from a model is
not a prediction of a measurement it was tuned against"**. Nothing here is
fitted to a measurement — the linker length, the tag geometry and the dye radius
are registry parameters set before any comparison — but a reader who adjusts one
until the overlap improves has stopped predicting, and the overlap statistic
cannot tell the difference.

**No Förster radius is used and no FRET efficiency is reported.** The comparison
is in Angstrom on both sides, so no dye-pair photophysics enters; a Förster
radius would have been a number with no source in this repository's
`references.json`, and inventing a citation for one is not allowed.

---

## 5. Every number, with its source

### Registered this round (`scripts/parameter_table_tagplan.py`)

| Key | Value | Kind / citation | Source |
|---|---|---|---|
| `tagplan.tag_radius_of_gyration` | 17.59 Å | empirical / `measured_here` | Radius of gyration of PDB **6U32**'s protein atoms, measured by `structure.fusion.load_halotag`. Stands for a HaloTag-sized tag only. |
| `tagplan.tag_anchor_to_centre` | 19.93 Å | empirical / `measured_here` | N-terminal C-alpha to protein centroid in **6U32**, same function. |
| `tagplan.tag_anchor_to_dye` | 21.81 Å | empirical / `measured_here` | N-terminal C-alpha to the centroid of 6U32's covalently bound TMR-HaloTag ligand, same function. |
| `tagplan.dye_radius` | 4.5 Å | method / **`unverified`** | **No source confirmed.** About half the longest dimension of a rhodamine or cyanine dye as a sphere. Filed as a method choice, not a physical quantity, for the reason `permeation.diffusion_scale` is. |
| `tagplan.exposed_relative_sasa` | 0.25 | convention / `convention` | The customary quarter-of-maximum buried/exposed cut. Labels the measured fraction and draws the line on the exposure chart; no measurement reads it. |
| `tagdist.bin_width` | 2.0 Å | method / `method_choice` | Shared bin width for both histograms. |
| `tagdist.max_cloud_points` | 2,000 | method / `method_choice` | Positions kept per site before pairing; bounds the pair count at 4 × 10⁶. |

### Reused, already registered

`fusion.linker_residues` (10 residues, **`unverified`**),
`fusion.residue_extension` (3.5 Å, convention), `fusion.grid_spacing` (2.0 Å),
`fusion.clash_clearance` (2.0 Å), `sasa.probe_radius` (1.4 Å),
`sasa.n_points` (256), `membrane.thickness`, `geometry.min_ca_per_protomer`.

Everything the planner and the distance tool compute by default reads the
registry, so the numbers above reproduce on a machine that has never downloaded
6U32. ``tag_sites.tag_body()`` is the separate helper that *re-measures* from
6U32 when it is present: its radius of gyration is 17.5923 Å against the
registry's 17.59, which moves the 7WLT envelope at human 2456 from 1,632
clash-free positions to 1,630, a difference of 0.1 %. The helper exists so the
registered value can be checked; nothing reported by default calls it.

`python -m piezo1.parameter_audit` is clean at 220 registered parameters.

### Unverified, and what depends on it

Two numbers have no source, and every claim that rests on them is marked here
and in the UI caveat:

* **`fusion.linker_residues` = 10** (pre-existing, `unverified`). It sets the
  tether's reach, so it drives every envelope volume, every position count and
  the whole width of every expected distance distribution. At 0 residues the
  same site (human 2456, 7WLT) has **no clash-free position at all**, against
  1,632 at 10 — the answer is not robust to it and must not be read as if it
  were.
* **`tagplan.dye_radius` = 4.5 Å** (new, `unverified`). It decides only which
  tethered dye positions are rejected as clashing, so it affects the expected
  distribution through the shape of the cloud.

The three 6U32-measured numbers are verified in the sense that the coordinates
are deposited and the measurement is in the code; they are **not** verified as
descriptions of any other tag.

---

## 6. Two pre-existing faults found while rebuilding the registry

`scripts/build_parameters.py` regenerates `piezo1/resources/parameters.json`,
which is what every calculation reads. At HEAD 8a3c534 the two disagreed, so a
rebuild — which adding any parameter requires — would have changed live science
silently. Both are fixed in `scripts/parameter_table.py`, and after the fix the
rebuilt resource differs from the committed one **only** by the seven added
keys:

1. **`hydration.lining_margin` (5.5 Å) was in the resource and missing from the
   table.** A rebuild dropped it, and `analysis.hydration.pore_facing_residues`
   then raised `KeyError: unknown parameter 'hydration.lining_margin'` —
   `tests/test_export.py` and `tests/test_tour.py` failed on exactly that.
   Restored with the values the resource held.
2. **`hydration.kernel_bandwidth` was 0.35 nm in the table and 0.45 nm in the
   resource.** `docs/SCIENCE.md` (line 749) and `docs/WETTING_METHOD.md` both
   document 0.45 nm as the width in use, so the resource was right and the table
   entry was stale. Restored to 0.45 nm with the `rao2019heuristic` citation.
   A rebuild would otherwise have moved every wetting score without anybody
   choosing it.

---

## 6a. What the Explore button shows

Four charts, two per window, in `piezo1/ui/exhibit_plots_tags.py` and the
catalogue in `piezo1/ui/exhibit_catalogue.py`. Each is drawn from the dict
already in the result window and recomputes nothing, which is that module's
standing rule:

* **tag_site** — the clash-free envelope in nm³ per state (bars), and the
  relative accessibility per state with `tagplan.exposed_relative_sasa` drawn
  as the line. The line comes from the registry, not from a literal in the
  plot.
* **dye_distance** — the expected and measured distributions on the bin edges
  the overlap statistic used, one expected curve per state; and the expected
  median with both ends of the 5–95 % interval per state, the bare C-alpha
  separation beside them, and the measured median as a line.

The second of those needed the histograms themselves in the result, so
`dye_distance_table` adds a `histogram, fraction per bin` block built by the
new `tag_distance.shared_histogram`. `histogram_overlap` now calls the same
function, so the picture and the overlap number cannot disagree about the
binning. Its calibration is a hand-computable case: expected {1, 2, 6, 7} Å
against measured {6, 7, 11, 12} Å on a 5 Å bin gives edges 1/6/11/16,
fractions 0.5/0.5/0.0 and 0.0/0.5/0.5, and an overlap of 0.5.

Three guards in `tests/test_exhibits.py` had to learn about the new builders:
`ALL_BUILDERS` now includes `TAG_BUILDERS`, and `tag_site` and `dye_distance`
join `variant_structures` as analyses built in the GUI rather than in
`analysis.report.ANALYSES`. `tests/test_ui_explore.py` enforces the other
direction — a result window with no exhibit fails the suite — which is how
this was found.

---

## 7. The tests, and what each one covers

`tests/test_tag_sites.py` — 15 tests, **science** tier.

* The axis distance is re-derived as `hypot(x, y)` in the canonical frame, by a
  different route from the `detect_c3_axis` the planner used; agreement to
  0.5 Å.
* The mid-plane sign puts the extracellular cap above the plane and the
  cytosolic CTD below; fails on a flipped normal.
* Relative accessibility is lower in the assembled trimer than for the same
  residue measured alone — the direction that proves the trimer is what is
  measured, which a site at a protomer interface needs.
* A blade-surface site has more room than a buried cytosolic one; a larger tag
  has less room than a smaller one at the same site.
* A buried site can still show an envelope, and the summary must say `BURIED` —
  the limitation of §1.3, asserted rather than assumed.
* A zero-length linker leaves the tag **no** position: the verdict can say no.
* A residue before the modelled region, and a residue in an internal gap (found
  from the coordinates, not hard-coded), are each named as such with the gap's
  flanks and length.
* The plan covers exactly the downloaded states; `survives_gating()` is driven
  to room-everywhere, room-nowhere and nothing-measured.
* The registry default tag and the 6U32 measurement agree to 0.05 Å.

`tests/test_tag_distance.py` — 18 tests, **science** tier. The calibrations:

* **Zero-length tether reproduces the C-alpha separation exactly** (`abs=1e-9`,
  measured 17.571220676979813 Å both ways).
* A different residue pair gives a different answer — catches an instrument
  that ignores its anchors and would pass the test above.
* Every expected distance lies within two reaches of the anchor separation
  (triangle inequality).
* The overlap statistic is 1.0 against itself, 0.0 against a distribution
  shifted 200 Å away, and strictly between for a 5 Å shift; a coarser bin
  cannot lower it; an empty side returns `nan`, not 0.
* A zero-reach cloud is the attachment point itself and is not clash-tested
  against its own residue; a tethered cloud is thinned deterministically to the
  registered cap and two runs are bit-identical.
* A dye of 40 Å on a 1 Å tether has no clash-free position and the result is a
  refusal, not a distribution of nothing.
* An empty measured side returns `None` — an absence, not a zero overlap.
* Across states: the same residue number pairs across protomers, two different
  numbers pair within one, and a measured distribution is compared in every
  state that could be measured.

`tests/test_distance_list.py` — 13 tests, **quick** tier. A named column, a TSV
read without being told, nanometres converted and the conversion recorded, a
column that names no unit saying so, a headerless column keeping its first
value, the only numeric column found, two numeric columns **refused rather than
guessed**, an explicitly named column winning, a column the file lacks refused
by name, unreadable rows counted, a file with no numbers refused, and the
assertion that the module contains no CSV sniffing of its own.

`tests/test_ui_tag_tools.py` — 8 tests, **ui** tier, on the real `MainWindow`
with a real OpenGL context (the fixture from `test_ui_find.py`). Both entries
present in the Tags & ligands menu and registered in `feature_map`; the status
tips carry the model caveat; the planner window opens from its menu entry with
registry defaults in its boxes; the residue box starts at the one selected
residue, carried to human numbering, and falls back when two are selected; a
measured site reaches a result window with its caveat; a measured-distance file
is read through `io.distance_list` with nm converted; a file that is not a
distance list is refused in the status bar; and the comparison reports both
sides.

---

## 8. What is not done

* **Nothing is drawn on the 3-D model.** The envelope is reported as a volume
  and a position count, not rendered; the existing *HaloTag fusion ▸ Show
  accessible volume* draws the C-terminal one only.
* **Not in the `ANALYSES` registry or the CLI.** Both take arguments no registry
  analysis takes (a residue number, a pair of them, a file), so neither is
  reachable from `python -m piezo1.cli`, and both are listed as GUI-built in
  `tests/test_exhibits.py`.
* **The tether path is not clash-tested** (§1.3). Doing it properly means
  sampling linker conformations, not a reach sphere.
* **Equal weighting of accessible positions** in the expected distribution. A
  real tether's occupancy is not uniform; the envelope is an upper bound on the
  spread and nothing here estimates the true one.
* **One protomer's envelope.** The planner solves the accessible volume at the
  first well-resolved chain only, as `structure.fusion.build_fusion` does, and
  reports whether the residue is resolved in all three. A site whose
  environment genuinely differs between copies is not covered.
* **`tagplan.dye_radius` has no source** (§5).
* **`make sizes` still fails on one file.** Every file this branch added or
  touched is under the project's 500-line limit, and the two that passed it
  were split (§2). `piezo1/ui/tour_controller.py` is 501 lines, was 501 at
  HEAD 8a3c534, and is untouched here.
