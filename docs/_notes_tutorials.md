# Learn the viewer, four doors, check-yourself and a glossary

What this branch adds, file by file, with every number it measured and
everything it could not verify. Written for the person merging it; the
user-facing prose lives in the modules themselves.

## What was added

**A tutorial that covers the viewer in ten chapters** (`Learn the viewer`,
key `viewer`, second in the chooser). Each chapter names one real control as
a `[[Group ▸ Label]]` marker, highlights it, and ends in a question the
viewer marks by reading its own state. The ten: turn the camera, select a
residue, colour, measure a distance, read the pore bottleneck, superpose a
second entry, label the structure, figure mode, open your own file, find the
rest. The ten chapters name 12 registered features across all six groups
(`Structure`, `Annotate`, `Measure`, `Compare`, `Tags & ligands`, `Learn`);
the five tutorials that existed before named 15 of 75 features between them.

**A start screen with four doors**, shown once on first run and reachable
afterwards from `Learn ▸ Where to start…`. Each door opens the thing that
answers it, not a page about it: *I am new to PIEZO1* → the introduction at
step 1; *I have a structure* → chapter 9, which is about opening one; *I have
a list of residues* → the find box with `2456` already typed, whose first hit
is the residue; *I am reading a paper* → the rebuilt published figures.
It is not modal, and "I will find my own way" closes it.

**Check-yourself questions** on all ten chapters of the new tutorial, of
three kinds: `do` (operate the control — the viewer reads the state it
changed), `pick` (select the part named — the answer is the selection), and
`read` (type a number off the measurement the step printed). No question is
answered by choosing from a list. Every verdict says why in one sentence
carrying the number behind it, right or wrong, and also goes to the status
bar. "Show me the control" selects the group and opens the section.

**A glossary of 24 terms**, each with one plain sentence, a source, and a
*Show me* that acts on the 3-D view: marks the residues (`gate` → 3 residues,
2447–2454, all three copies), draws the thing (`dome` → Dome surface),
recolours the model (`pLDDT`), or opens the control that measures it
(`RMSD` → `Compare ▸ Superpose a structure`). It is hovered in the tutorial
panel's prose, opened from `Learn ▸ Glossary…`, and filtered by typing.
The 20 terms the brief asked for are all present, plus anchor, footprint,
bottleneck and Yoda1.

## New files

| File | Lines | What it holds |
|---|---|---|
| `piezo1/named_residues.py` | 40 | `residues_matching()`: the one rule turning a part's name into residue numbers. Used by the tour highlight, the glossary's Show me and a `pick` question, so a chapter cannot highlight one set and accept another. |
| `piezo1/learn_checks.py` | 144 | `Check`, `Verdict`, and the marking for the three kinds. Qt-free. |
| `piezo1/glossary.py` | 246 | `Term`, the 24 terms, and the lookups: `terms_in()`, `term_at()`, longest match wins. Qt-free. |
| `piezo1/tutorials_viewer.py` | 203 | Chapters 1–5 and the tutorial's summary. |
| `piezo1/tutorials_viewer_more.py` | 194 | Chapters 6–10, and `_registered()`, which counts the registry live rather than printing last round's numbers. |
| `piezo1/ui/learn_state.py` | 60 | `read_state(window)`: the eleven readings a question can be marked against, each from the object the control changes. |
| `piezo1/ui/step_check.py` | 149 | The question strip under a step: question, answer box (numbers only), Check, Show me the control, verdict. |
| `piezo1/ui/reveal.py` | 65 | `reveal()` / `reveal_path()`: select the group, show the dock, open the section. Shared by Find anything, the glossary and Show me the control. |
| `piezo1/ui/glossary_show.py` | 78 | Carries out a term's Show me on the running window. |
| `piezo1/ui/glossary_window.py` | 128 | The glossary list, filter, sentence and Show me button. |
| `piezo1/ui/glossary_tips.py` | 100 | The hover: finds the term under the cursor in real text and shows its sentence. |
| `piezo1/ui/start_screen.py` | 139 | `Door`, the four doors, the dialog. |
| `piezo1/ui/learn_windows.py` | 102 | `LearnWindowsMixin`: the start screen, the four door handlers, the glossary window, installing the hover. |
| `piezo1/ui/menus_learn.py` | 30 | The two new Learn entries, in their own module so `menus_groups.py` stays at its size limit. |
| `tests/test_learn_the_viewer.py` | 156 | 24 tests, quick tier. |
| `tests/test_glossary.py` | 158 | 27 tests, quick tier. |
| `tests/test_ui_learn_viewer.py` | 300 | 16 tests, ui tier, real window. |
| `tests/test_ui_start_screen.py` | 185 | 11 tests, ui tier, real window. |
| `tests/test_ui_glossary.py` | 250 | 37 tests, ui tier, real window. |

## Existing files touched, and why

- `piezo1/tour.py` (480 → 485): `TourStep.check`, one optional field.
- `piezo1/tutorials.py` (498 → 500): the new tutorial registered second; the
  step cap in the module docstring raised from nine to ten.
- `piezo1/ui/feature_map.py` (475 → 487): `learn.start_screen` and
  `learn.glossary` registered, as `tests/test_ui_feature_map.py` requires of
  any new menu entry.
- `piezo1/ui/feature_keywords.py`: search words for those two.
- `piezo1/ui/find_anything.py`: its `activate()` now calls `reveal()` —
  the same six lines it had, moved so three callers share them.
- `piezo1/ui/main_window.py` (474 → 478): the mixin added; the first-run
  block now offers the doors instead of the tutorial dock, on the same
  `tutorials/offered` setting, so nobody who has used the viewer before is
  sent back to a welcome screen.
- `piezo1/ui/menus_groups.py` (500, unchanged): routes the Learn menu through
  `menus_learn.py`.
- `piezo1/ui/panels_build.py`: gives the question strip the window, and
  re-baselines the camera after the tour controller has applied a step.
- `piezo1/ui/tour_panel.py` (269 → 277): builds the strip and shows it.
- `piezo1/ui/tour_controller.py` (501 → 499): `_highlight_group` now calls
  `residues_matching`, which removed the duplicate and took the file back
  under the 500-line limit it was over on `e2d6672`.
- `tests/test_tutorials.py`: the expected tutorial keys and the step cap.
- `tests/test_prose_markers.py`, `tests/tiers.py`: the new surfaces and the
  five new test files.

## Numbers this branch measured

Measured on the structures in `ref/structures`, 8YEZ unless said otherwise.

- **Pore bottleneck, 8YEZ: 1.02 Å at z = −54.7 Å**, lined by residues 2509,
  2511 and 2514; 132 of 132 probe spheres; wetting score 0.62 against a
  cutoff of 0.55 → non-conductive (sterically occluded + hydrophobic gate).
  This is what chapter 5's `read` question is marked against: the reader's
  number has to be within 0.1 Å of it.
- **Gate**: 3 residues, 2447–2454, in all three copies.
- **Beam**: 66 residues, 1305–1370, in all three copies.
- **Yoda1 binding pocket**: 3 curated residues, 1718–2078.
- **Registry, counted live by chapter 10**: 77 features, 6 groups, 5
  families, 24 glossary terms.
- **Glossary coverage**: 24 terms; the brief's 20 plus anchor, footprint,
  bottleneck, Yoda1. Every `match:` term resolves to between 1 and 1500
  annotated residues on 8YEZ; every `feature:` term resolves in the registry;
  every `colour:` term is a real `ColorBy` value.
- **Tutorial prose**: ten chapter bodies of 75–88 words, under the 90-word
  cap `tests/test_tutorials.py` enforces.

Every sentence in the glossary that states a biological or methodological
number takes it from this repository's own docs or registry — the wetting
AUROCs (0.59 radius alone, 0.91 with hydrophobicity), Yoda1's EC50
(26.6 µM), the shape-only fit of 7WLT to 6KG7 (905 residues, 1.91 Å,
TM 0.65). No new measurement was invented and no new parameter was added to
the registry: the only numbers these modules compute are interface geometry
(a 0.1 Å answer tolerance, marked in `learn_checks.py` as slack on a typed
answer rather than a physical quantity).

## Two defects the driven window found, and the guard each one now has

The first build of the strip marked chapters 1 and 2 correct before the
reader had done anything, and only driving the real window showed it.

- The camera baseline was taken when the step's prose was shown, which is
  before the tour controller loads the structure and reframes the camera, so
  "you turned the model" was true of every reader on arrival. The baseline is
  now taken again after the controller has applied the step
  (`panels_build.py`, connected second to `step_requested`).
- Chapter 2 pre-selected the beam it then asked the reader to select. The
  pre-selection is gone and the prose no longer promises gold on arrival.

`test_no_chapter_is_already_answered_when_the_reader_arrives` walks all ten
chapters through the panel and fails if any question is already satisfied.

## What is not covered

- The clone this was built in had no `ref/`, so every real-window test
  skipped and `tests/test_tutorials.py` failed with "8IXO not downloaded".
  A symlink to the reference structures fixed both; the tests below were all
  run against the real files, and nothing in the code needed changing for
  it. A merge into a checkout that has `ref/` needs nothing.
- **`tests/calibration_register.py` is 501 lines**, pre-existing and
  untouched. `piezo1/tutorials.py` now sits at exactly 500.
- The hover is tested on the tutorial panel's three prose widgets, which are
  the ones it is installed on. Panel labels elsewhere in the viewer are not
  watched yet; `GlossaryTips.watch()` takes any widget, so adding them is one
  line each.
- `SNAP-tag`'s sentence says what the viewer has rather than what the fold
  is, because this repository holds no SNAP-tag coordinates: the fusion it
  draws is HaloTag from 6U32.
- The nine UI tests in `tests/test_ui_tutorials.py` that skip without a GL
  scene still skip here; they are skipped on `e2d6672` too.
