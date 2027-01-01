# Three upgrades: two structures side by side, a storyboard, a project file

Working notes for upgrades 19, 21 and 22, built on branch `upgrades` from
`e2d6672`. `INTERFACE.md`, `README.md`, `SESSION_LOG.md` and `docs/SCIENCE.md`
were not touched.

---

## 1. Two structures side by side (upgrade 19)

### What it does

`[[Compare ▸ Two structures side by side]]` opens a second window holding two
viewports. The loaded entry is drawn in the left pane in blue; the reader picks
a second entry and a superposition mode, and the fitted copy is drawn in the
right pane in orange. Turning, panning or zooming either pane moves the other
(a checkbox turns that off). Below the panes is a difference table in three
tabs: by domain, by residue, and the pore profile of each entry beside the
other.

### Nothing scientific is computed here

The superposition, the RMSD, the protomer rematch and the per-residue deviation
all come from `OverlayWorker`, run as a black box through its own
`finished`/`failed` signals. `difference_table.py` receives an `OverlayResult`
and aggregates it; it never fits anything. The refusal that stops two entries in
different numbering being joined on residue number is
`OverlayController._numbering_refusal`, reused rather than restated. The two
pore profiles are `structure.pore.pore_profile` on each entry's own
`detect_c3_axis(protomer_blocks(...))`. The framing is `MainWindow._standardise`.
The right pane's coordinates are `(xyz − centroid) @ rotation.T + translation`,
the same expression `OverlayController` uses to place its overlay.

### Numbering is stated, never assumed

Each pane's header names its entry and the numbering it is read in — "LEFT —
7WLT, mouse numbering". The table repeats both and says which of three cases
applies:

1. **one numbering** (same species): residue numbers correspond;
2. **human ↔ mouse**: joined through `piezo1.core.sequence.load_numbering_map()`,
   the curated table, and the table says so in those words; the rows carry both
   residue numbers and a `converted` flag;
3. **no curated conversion** (e.g. mouse against mouse PIEZO2): the table is
   built with `comparable = False` and refuses to pair residues.

No offset is hard-coded anywhere in the new code. The test
`test_two_numberings_are_joined_by_the_curated_map_not_an_offset` asserts that
the offsets the curated map produces across the sampled positions are **not all
equal**, so a constant-offset implementation would fail it.

### Calibration of the difference table

The table is a measuring instrument, so it was calibrated on cases with known
answers before any of its numbers were believed. All four run on 7WLT
(mouse numbering, 4,086 residues, 3 protomers), in
`tests/test_ui_difference_table.py`:

| Case | Known answer | Read back |
|---|---|---|
| 7WLT against itself | 0 | RMSD 0.000000 Å, largest displacement 0.000000 Å over 1,353 residues in 13 domains |
| 7WLT against a copy turned 30° about z and carried 12.0 Å along x | 0 | RMSD 0.000007 Å, largest displacement 0.000016 Å |
| one domain planted at exactly 5.0 Å, the rest at 0.0 | 5.00 / 0.00 | mean 5.00 Å, median 5.00 Å, largest 5.00 Å for that domain; 0.00 Å mean for every other domain; that domain ranked first |
| one C-alpha of chain A carried exactly 7.0 Å along x | 7.0 Å at that residue | 6.989 Å at residue 1240; largest displacement anywhere else 0.0143 Å over the other 1,352 residues |

The last two matter in opposite directions: the first two show the instrument
reads zero when nothing moved, the last two show it can read something other
than zero and puts it in the right place.

### What it measures on 7WLT against 7WLU

Measured in the running window (driver run 2027-01-01, `protomer` mode):

- RMSD **12.28 Å** over **1,274** common C-alphas, protomers rematched
  (2, 1, 0). By chain label the same fit would have been **86.2 Å** — the
  rematch is doing most of the work, which is why the window says so under the
  headline.
- Largest single displacement **29.15 Å**, at residue **2420**, in the Cap /
  C-terminal extracellular domain (CED).
- Domains ranked by mean displacement: CED **18.16 Å** over 234 residues
  (median 18.01, largest 29.15 at 2420); THU5 (TM17–TM20) **17.88 Å** over 101;
  THU6 (TM21–TM24) **13.09 Å** over 106; outer helix **10.36 Å** over 21;
  anchor domain **10.35 Å** over 100; CTD **10.21 Å** over 69. Thirteen domain
  rows in all.
- Pore profiles: bottleneck **0.86 Å at z = 57.2 Å** (7WLT) against **0.99 Å at
  z = 65.9 Å** (7WLU), each on that entry's own three-fold axis, resampled onto
  80 shared slices over the overlapping z range.
- The drawn right-hand copy sits **24.4 Å** RMSD from the coordinates it
  arrived with (both already in the canonical frame), so a pane showing the
  unfitted coordinates would be obvious rather than plausible.
- 8YEZ (human) against 7WLT (mouse) in `protomer` mode is refused with
  "different species, so residue numbers do not correspond and this overlay is
  refused". Driving the window showed the first version of the refusal leaving
  the previous pair's picture in the right pane, its header ("RIGHT — 7WLU …
  superposed by the protomer fit") and the tab reading "By residue (300 of
  1274 shown)" above an empty table — a refusal printed under a picture reads
  as a refusal about that picture. A refusal now empties the right pane, resets
  its header to "RIGHT — nothing loaded" and resets the tab label, and the test
  asserts all four.

---

## 2. The storyboard (upgrade 21)

`[[Learn ▸ Storyboard]]` is a panel. "Save this view" captures the current
window state through `SessionController._capture()` — the same `Session` the
save-session command writes — and stores it with the caption the reader typed.
Views can be moved up and down, removed, and returned to ("Go to this view"
replays the session through `SessionController.apply`). The panel writes and
reads a storyboard file, and exports one movie.

Frame plan and transitions:

- Each view holds for `hold_frames` frames (default 24) and may open on a title
  card.
- Between two views of the **same** structure the camera is interpolated over
  `move_frames` frames (default 18): rotation by normalised quaternion lerp
  with a sign flip, pivot linearly, distance **geometrically**
  (`d0·(d1/d0)^t`), because a linear distance ramp from 600 Å to 150 Å spends
  most of the move nearly stationary and then rushes.
- Between two **different** structures the transition is a cut, never a move:
  nothing lies between two different sets of coordinates. A title card also
  forces a cut.
- Every interpolated frame carries a band across the bottom reading
  **"INTERPOLATED CAMERA MOVE — not a trajectory"**, so a reader who scrubs to
  one frame in the middle of a move sees it on that frame.

The encoder is not new: `write_storyboard` chooses `write_gif` or `write_mp4`
by suffix and hands the frames to the project's existing writers. The scene is
`render.animation.Animator`.

### Two things found by driving it

The burned-in text is drawn with a TrueType face
(`/System/Library/Fonts/Supplemental/Arial Unicode.ttf` on this machine, with
matplotlib's DejaVu Sans as the fallback). Pillow's built-in bitmap font has no
em dash and no Å: the first movie rendered read "INTERPOLATED CAMERA MOVE ▯ not
a trajectory" at 11 px on a 640 px frame. `tests/test_storyboard.py` now asserts
the face has both glyphs, that the line height is at least 20 px at 900 px
wide, and that more than 200 pixels of text ink land in the band.

The `Animator` makes its own GL context current and leaves none current when it
is released, so the first buffer the viewport uploaded after an export failed
with `cannot create buffer` — the window went blank after writing a movie.
`StoryboardController._restore_context` puts the widget's own context back
(`QOpenGLWidget.makeCurrent()` when the widget is valid, the scene's standalone
context otherwise). `test_the_window_can_still_draw_after_an_export` covers it.

### Numbers from the real export

Three views of 7WLT, 7WLT and 7WLU, hold 6, move 8, 640 × 480 at 12 fps:
27 frames promised, 940,232 bytes written, 12 stored frames in the GIF. The two
counts differ because GIF stores a run of identical frames once and lengthens
that frame's duration; the test asserts the written file's **total duration**
equals the promised frame count times the frame interval, and that the stored
count equals the plan's count after identical held runs collapse.

---

## 3. The project file (upgrade 22)

`File ▸ Save project…` and `File ▸ Open project…` write and read one JSON file
holding five things, which the file itself labels:

| Part | Label written into the file |
|---|---|
| `session` | MEASURED STATE — what was on screen; re-derived from the structure on open, no coordinates stored |
| `measurements` | MEASURED BY THIS APPLICATION — frozen records, never recomputed on load and never applied to the model |
| `storyboard` | THE READER'S OWN — saved views and the captions the reader wrote |
| `notes` | THE READER'S OWN — prose the reader wrote |
| `files` | THE READER'S OWN — paths to the reader's data files; no contents copied |

The same split is in the interface twice: the save dialog has two columns
headed "Measured by this application" and "Yours", and opening a project shows
a record window whose caveat reads "The measured half is a RECORD of what was
computed when the project was saved, on the structure and parameter set each
row names. Nothing here was recomputed on opening, and nothing here has been
applied to the model."

Each measurement carries the structure it was measured on, the numbering that
structure is read in, whether the parameter registry was at its documented
defaults, any overrides, and the time. A project saved from the driver run
carried three: `pore` on 7WLT (bottleneck radius 0.8613 Å at z = 57.16 Å,
lining 1412/2537/2540), `wetting` on 7WLT (verdict "non-conductive (sterically
occluded + hydrophobic gate)"), and `side_by_side` on 7WLT (reference 7WLT,
mobile 7WLU, mode, RMSD). The reader's half carried three views and one note
("ask Ignasi about this one", about residue 2456) — the note arrives as a note,
not as a measurement.

### Never half-load

`load_project` validates before anything is applied and raises
`ProjectFileError` otherwise; `ProjectController.open_path` returns `False` and
leaves the window exactly as it was. The refusals name what the file is:

- a **saved session** offered as a project: "this is a saved session, not a
  project file — open it with File ▸ Load session…. Nothing was loaded"
  (verified in the running window; the window kept showing 8YEZ);
- a **storyboard** file: named as such;
- a **newer format**: "newer than this build understands … Nothing was loaded";
- an **older unreadable format**: refused, on the grounds that a partly applied
  project looks exactly like a correct one.

`PROJECT_FORMAT` is 1 and `READABLE_FORMATS` is `(1,)`.

---

## Files

### New (13 modules, 6 test files; every file under 500 lines)

| File | Lines | What it holds |
|---|---|---|
| `piezo1/io/storyboard.py` | 233 | `StoryView`, `Storyboard`, ordering, `transition_kind`, `n_frames`, save/load. Qt-free and render-free |
| `piezo1/io/project_file.py` | 310 | `Measurement`, `ReaderNote`, `ReaderFile`, `ProjectFile`, `WHAT_IS_WHAT`, save/load and every refusal |
| `piezo1/render/storyboard_movie.py` | 259 | `frame_plan`, `camera_between`, `nlerp_quaternion`, `title_card_image`, `caption_frame`, the font loader, `write_storyboard` |
| `piezo1/ui/difference_table.py` | 320 | `build_difference_table`, per-residue and per-domain aggregation, the numbering route, `measure_pore_pair` |
| `piezo1/ui/camera_link.py` | 107 | `CameraLink`: one pane's camera copied to the others, with a re-entrancy guard |
| `piezo1/ui/side_by_side.py` | 173 | `SideBySideWindow`: the two panes, the headers, the controls |
| `piezo1/ui/side_by_side_table.py` | 131 | `DifferenceView`: headline, numbering statement, three tables |
| `piezo1/ui/side_by_side_controller.py` | 261 | `PairWorker` (fit + both pores off the GUI thread) and `SideBySideController` |
| `piezo1/ui/storyboard_controller.py` | 287 | Capture, reorder, restore, save/load, render and write the movie, restore the GL context |
| `piezo1/ui/project_controller.py` | 241 | `collect_measurements`, `collect_reader_notes`, save/open/apply/show records |
| `piezo1/ui/project_dialog.py` | 125 | `ProjectSummaryDialog`: the two columns, the title and the notes |
| `piezo1/ui/menus_compare.py` | 36 | The one Compare-menu entry. A separate module because `menus_groups.py` is exactly 500 lines |
| `piezo1/ui/panels/storyboard_panel.py` | 156 | The Learn-panel section |
| `tests/test_ui_difference_table.py` | 275 | ui tier |
| `tests/test_storyboard.py` | 268 | quick tier |
| `tests/test_project_file.py` | 184 | quick tier |
| `tests/test_ui_side_by_side.py` | 293 | render tier |
| `tests/test_ui_storyboard.py` | 282 | render tier |
| `tests/test_ui_project_file.py` | 259 | ui tier |

### Touched (tiny diffs)

| File | Lines after | Diff | Why |
|---|---|---|---|
| `piezo1/ui/gl_widget.py` | 448 | +10 | a `camera_moved` signal, emitted after each camera change |
| `piezo1/ui/menus.py` | 231 | +19/−1 | two File entries, and the call into `menus_compare` |
| `piezo1/ui/feature_map.py` | 492 | +17 | `compare.side_by_side`, `learn.storyboard` |
| `piezo1/ui/feature_keywords.py` | 79 | +8 | search words for both |
| `piezo1/ui/find_commands.py` | 147 | +12 | the two File entries in Find anything |
| `piezo1/ui/panels_build.py` | 197 | +27 | build the three controllers and the panel; wire the panel's signals |
| `piezo1/ui/panels/groups.py` | 224 | +3 | the Storyboard section in the Learn panel |
| `piezo1/ui/main_window.py` | 478 | +4 | `side_by_side.cleanup()` in `closeEvent` |
| `tests/tiers.py` | 309 | +6 | the six new test files |

One behaviour change outside the new modules: `Storyboard.n_frames()` counts a
title card, which `frame_plan` emits as a frame. Before the fix the panel
promised one frame fewer per title card than the movie contained.

---

## What each test covers

**`tests/test_ui_difference_table.py` (10 tests, ui tier).** The four
calibration cases above; the one-numbering statement; the curated-map
conversion with the non-constant-offset assertion; the refusal for a pair with
no curated conversion; an unmatched position rendering as an em dash; the
domain ranking; the headline's contents.

**`tests/test_storyboard.py` (21 tests, quick tier).** Ordering and clamping;
`transition_kind` for every case (first view, title card, zero move frames,
different structures); the frame plan's counts and flags; the quaternion lerp
including the sign flip; the geometric distance ramp; the label on every
interpolated frame; the title card; the file round trip and all four refusals;
the font and band legibility check.

**`tests/test_project_file.py` (14 tests, quick tier).** The five parts round
trip; `what_is_what` is written into the file; a measurement keeps its
structure, numbering, parameter state and time; each refusal by name; nothing
is applied when a load fails.

**`tests/test_ui_side_by_side.py` (13 tests, render tier).** The real window
with a real GL context per pane. Headers name each entry and its numbering; the
left pane draws; the loaded entry is not offered against itself; a real mouse
drag on the left pane turns the right one and the two cameras agree afterwards;
zoom and pan carry too; with the link off the other pane does not move, and it
re-syncs when the link is turned back on; a real 7WLT/7WLU comparison fills all
three tables; the right pane holds the fitted copy and not the coordinates it
arrived with; the headline names the domain that moved most; both pore profiles
reach the window; an entry that is not downloaded and a cross-numbering pair are
each refused with the reason.

**`tests/test_ui_storyboard.py` (10 tests, render tier).** Saving a view keeps
the caption and the state on screen; the panel marks cuts against moves and
updates on reorder and removal; "Go to this view" puts the window back into it;
**the movie is asserted on the written file** — it is reopened, its total
duration must equal the promised frame count at the chosen frame rate, its
stored frame count must equal the plan after identical held runs collapse, its
size must be right, at least one frame must have real image variance (a movie
of an empty background passes a frame count alone), and the bottom band of an
interpolated frame must be brighter in red than that of a held frame, which is
the interpolation warning reaching the pixels; the window can still draw after
an export; an empty storyboard writes nothing and says so; a storyboard file
from a newer build is refused and changes nothing.

**`tests/test_ui_project_file.py` (9 tests, ui tier).** On the real window: the
measured half comes from the analyses that actually ran (the stored bottleneck
radius equals the live one); the reader's labels arrive as notes and appear in
no measurement; the storyboard travels with the project; a save/open round trip
puts the view back; a **tampered** stored value (99.0) is shown in the record
window and is *not* written into the live analysis; a session file and a
newer-format file are each refused with the window unchanged; the save dialog
lists both halves and cancelling writes nothing; both File entries exist,
are enabled and carry tooltips.

---

## Parameters

No new registered parameter was needed, and none was added.
`python -m piezo1.parameter_audit` reports clean (213 registered parameters).
The difference table introduces no threshold — it reports full distributions,
not a count above a cut-off. Every number the new code contains is **interface
geometry** and is commented as such at its definition: frame counts
(`DEFAULT_HOLD_FRAMES` 24, `DEFAULT_MOVE_FRAMES` 18), movie size and frame rate
(900 × 700 at 20 fps), text insets and the text size fraction, the 80-point
resampling grid for plotting two pore profiles against each other, the 300-row
cap on the residue table, and the camera-agreement tolerance of 1e-6.

---

## Not done, and not verified

- **Two files were already over the 500-line limit at `e2d6672` and still are:**
  `tests/calibration_register.py` (501) and `piezo1/ui/tour_controller.py`
  (501). Both were 501 lines at HEAD before this work; `make sizes` therefore
  fails for reasons that predate it. Nothing new crosses the limit.
- **MP4 was not exercised.** `write_storyboard` routes `.mp4` to the project's
  `write_mp4`, which was not run here; every movie assertion in the tests is on
  a GIF. `write_mp4`'s own fallback behaviour when imageio is absent is
  untested by this work.
- **The curated human↔mouse conversion path is tested but has not been used on
  a real cross-species pair end to end in the window**, because `protomer` and
  `chain` modes refuse such pairs by design. Reaching it in the window needs
  `structural` mode (shape-only), which was not driven.
- **The `structural` and `core` superposition modes were not driven in the
  side-by-side window**; only `protomer` was. The mode selector offers all
  four.
- **The storyboard stores a session per view, not coordinates.** A view whose
  structure is no longer available renders as a title card saying the structure
  could not be drawn. That path is in the code and is not covered by a test.
- **Reference data had to be copied into the clone to run anything.** The clone
  had no `ref/structures`, so every structural and GL test skipped. `ref/` and
  `data/` were copied from the sibling `sim/` checkout (39 `.cif` entries,
  134 MB in `ref/`, 6.0 MB in `data/`). Both directories are git-ignored and
  nothing from them is committed.
- **The Storyboard section of the Learn panel is collapsed by default**, which
  is the panel's normal behaviour for a non-first section but means the feature
  is one click from invisible on first run.
