# The viewer's navigation, redesigned around six tasks

**Status:** design, approved in conversation 2026-12-30. Implementation plan to follow.

---

## Intent, and why now

A lab member who has never opened the viewer should be able to find a feature
without being told where it is. Today they cannot, and the way we found out is
instructive: a tutorial step tells the reader to "Open the Sequence tab on the
right" (`piezo1/tutorials_basics.py:174`). There is no Sequence tab, and
nothing on the right. The sequence viewer is a separate top-level window on
Ctrl+Shift+S. A reader following the viewer's own instructions is sent to a
control that does not exist.

That single wrong sentence sits on top of three structural facts:

**Four panels out of five are invisible.** Eight panels are docked. Three are
on the left — Model, Physics, and Tutorials, the last of them tabbed *behind*
Physics. Five are on the right — Annotation, Analysis, Measure, Overlay and
Candidate sites — all tabified onto each other
(`piezo1/ui/panels_build.py:123-152`). At any moment four of those five are
hidden, and the only route to them is a thin tab strip along the panel's bottom
edge. Several of the panels then carry their *own* inner `QTabWidget`:
Annotation holds Domains / Sites / Variants, Analysis holds Pore / Pockets /
Residue maps. The viewer asks a user to find tabs inside tabs.

**There is no map of what the viewer can do.** The Analysis menu is **30
entries in one flat list**, separated by rules but not grouped or named; View
is **26**. Four more features live in windows of their own, reachable only by a
shortcut the user has to have read somewhere: Sequences (Ctrl+Shift+S),
Topology (Ctrl+Shift+T), Read a paper in 3-D (Ctrl+Shift+P), Ask Claude
(Ctrl+Shift+K), plus the Explore window behind a button. A feature is findable
only by someone who has already found it.

**Nothing ties what the viewer *says* to what the viewer *has*.** `test_tutorials.py:43`
asserts that every step gives the reader something to do. It cannot assert that
the something exists. The Sequence tab survived every suite in the project —
quick, science, ui, render and records all pass — because no test could see it.
That is the defect worth fixing permanently; the wrong sentence is only its
first symptom.

George's words: the panels "hide other panels with items exposed only when
something is resized or moved", and the features "are jumbled together and hard
to find". Both are accurate descriptions of the above.

---

## Goals

1. **Every feature reachable in at most two steps from a control that is
   visible** when the viewer opens, with no prior knowledge.
2. **One map, used everywhere.** The panel groups, the menu groups and the help
   topics use the same six names in the same order, so learning one teaches
   the others.
3. **Instructional prose cannot name a control that does not exist.** A test
   fails if it does — in tutorials, in the paper walk-throughs, and in the
   shipped guide.
4. **Nothing important hidden behind a tab strip**, and no tabs inside tabs.
5. **Usable on a laptop**, including Windows under Parallels: the lab's
   machines, not a 32-inch desktop monitor.

## Non-goals

- Changing any analysis, any measurement, any number, or what gets computed.
  This is navigation only. If a result changes, the work is wrong.
- Removing features, or removing any existing way of reaching one. Every
  current keyboard shortcut keeps working and means the same thing.
- The web interface, the CLI, or the render pipeline.
- Visual restyling for its own sake. The dark/light themes stay as they are.

## Anti-goals — what would make this a failure even if it ships

- **Stranding the people who already know the viewer.** If George or a lab
  member who learned the current layout has to re-learn where something is with
  no bridge, we have traded one discovery problem for another. The menus stay
  complete and the shortcuts stay fixed precisely so this cannot happen.
- **Losing side-by-side work.** Reading an annotation while taking a
  measurement is real use. One-panel-at-a-time must not make two-panel work
  impossible.
- **A second source of truth.** A feature registry that drifts out of step with
  the actual menus would be worse than no registry: it would let a test certify
  prose against a fiction. The registry is pinned to reality by tests in both
  directions or it is not worth building.
- **Hidden state.** This project's discipline is that what you see is what was
  computed. A navigation scheme that changes what a control *means* depending
  on an invisible mode works against that.

---

## Constraints

- Every file under 500 lines. `piezo1/ui/menus.py` is **519 lines today** and
  already over; splitting it is part of this work, not a side effect.
- `INTERFACE.md` is updated in the same change.
- Every new test file goes in exactly one tier (`tests/tiers.py`);
  `test_tiers.py` fails otherwise.
- `python -m piezo1.parameter_audit` stays clean. Layout dimensions (rail
  width, panel minimums) are interface geometry, not scientific parameters —
  they belong in the audit's exemptions with a reason, not in the registry.
- Saved layouts from the current version must not be restored onto the new
  arrangement: the settings key is versioned so an old `layout/state` is
  ignored rather than half-applied.
- Downstream, in `medha_projects/piezo1_viewer/`: the run sheet, the slides and
  74 rehearsal screenshots are keyed to the present layout and all regenerate
  after this lands. George has accepted that cost ("we can quickly redesign the
  presentation"), and the 13 January meeting is explicitly not a reason to
  hurry this.

---

## Approaches

**A. Regroup the menus only.** Split Analysis's 30 entries into named
submenus, fix the wrong sentence, add the registry and its tests. Cheap, and it
genuinely helps the menu problem. Rejected as the whole answer: it leaves four
of five panels behind a tab strip, which is the half George actually reported.

**B. A task rail, one panel at a time.** A permanent rail of named
buttons down the right edge; clicking one shows that panel full-height. The
stray windows become panels in the rail. Menus regrouped under the same
names. A registry that the rail, the menus and a find-anything box all read,
and that tests pin to reality. **Chosen.**

**C. Whole-workspace modes.** The viewer switches entire layouts — a Teach
mode, a Measure mode, a Compare mode — each with its own panels and camera.
Most discoverable of the three for a newcomer. Rejected: a mode is hidden state
that changes what the interface means, which cuts against the project's
standing rule that what you see is what was computed, and it is the arrangement
most likely to leave an expert user unable to find a control they could
previously reach. It also multiplies the rehearsal screenshots by the number of
modes.

**Why B.** It fixes the reported defect — hidden panels, no map — without
introducing hidden state, and it keeps every existing route working, so nobody
is stranded. It is also the only one of the three in which the find-anything
box and the prose guard fall out naturally, because both need the same
registry.

---

## The design

### The six groups

Every panel, every stray window and every Analysis entry lands in exactly one
group. Nothing is dropped and nothing is duplicated. George chose the sixth
group and the home of the variant entries on 2026-12-30.

| Group | Holds | From |
|---|---|---|
| **Structure** | Choose an entry, completeness, style, colouring, which components are drawn, what is drawn on top of the protein, the full-length model's numbers | `structure_panel`, the View menu's 12 drawing toggles, Full-length model numbers |
| **Annotate** | Domains, functional sites, curated variants, the sequence, the membrane topology, and all three variant tools | `annotation_panel`, `sequence_window`, `topology_window`, Variant prediction record, R2456H vs wild type, Variant structures |
| **Measure** | Distances and angles, the dome and its modes, the pore profile, pockets, residue maps, ion permeation, fluctuation against B-factor, the calcium nanodomain | `measure_panel`, `physics_panel`, `analysis_panel`, Ion permeation, Fluctuation vs B-factor, Calcium nanodomain |
| **Compare** | Superpose a second structure (by numbering or by shape), PIEZO2, the family and its census, evolutionary constraint, where disease sits, core and periphery, piezo3 | `overlay_panel`, the Analysis menu's seven comparison entries |
| **Tags & ligands** | The modelled HaloTag's geometry, labelling in time, modulators, ranked candidate drug sites, the contact inventory | `site_panel`, HaloTag geometry, HaloTag labelling, Modulators, Candidate drug sites, Interactions |
| **Learn** | Tutorials and the guided tour, reading a paper in 3-D, the reproduced figure sets, asking Claude, the guide | `tour_panel`, `paper_window`, `assistant_window`, `help_dialog`, Liu 2025 figures, Guo & MacKinnon 2017 figures |

**Why six and not five.** The five tag and ligand entries fit none of the other
names, and they are the closest of anything here to what this lab actually
does. Folding them into Measure would have made that group seven sections deep
and hidden the tag work inside a name that does not mention it; splitting them
between Measure and Structure would have scattered one workflow across two
places. Variants go to Annotate because a variant is an annotation on a
residue and the Annotation panel already carries a Variants tab beside Domains
and Sites — keeping all variant work in one place, at the cost of R2456H vs
wild type sitting outside Compare.

### What the user sees

```
┌───────────────────────────────────────┬──────────────────┬────┐
│                                       │  MEASURE         │ 👁 │ Structure
│                                       │                  │ 🏷 │ Annotate
│          ███  structure  ███          │ ▸ Distances      │ 📏 │ Measure ◀
│                                       │ ▾ Pore           │ ⇄  │ Compare
│                                       │   profile ...    │ 🎓 │ Learn
│                                       │ ▸ Pockets        │ 🧪 │ Tags & ligands
│                                       │ ▸ Dome           │ 🔍 │ Find
└───────────────────────────────────────┴──────────────────┴────┘
```

- **The rail is a toolbar, not a dock.** A dock can be closed, and a closed
  rail would put us back exactly where we started with no way out. The rail is
  always present, on the right edge, text beneath icon, one button checked at a
  time.
- **One panel region.** The left dock area goes away; the 3-D view keeps the
  rest of the width. Model moves into **Structure**.
- **Sections inside a panel are a vertical accordion, never inner tabs.** A
  collapsed section still shows its name, so a user scrolling the Measure panel
  can see that pockets exist. Tabs inside tabs are the thing being removed; they
  must not reappear one level down.
- **Two panels at once stays possible.** Any rail panel can be torn off into a
  floating window (its title bar carries the control), which is how someone
  reads an annotation while measuring. The rail button then shows it as
  floating rather than hiding the feature.
- **Find anything (Ctrl+F)** opens a filter box listing every feature by name,
  each with where it lives — "Measure ▸ Pore profile", "Structure ▸
  Completeness" — and activates the chosen one. This is the answer to "where
  did it go?" for anyone who knew the old layout.

### The menus

Every existing action stays, with its existing shortcut and its existing
tooltip. What changes is grouping: Analysis's 30 flat entries and View's 26 are
regrouped into menus carrying **the same six names in the same order** as
the rail, so the menu bar and the rail teach one map. `menus.py` splits along
that seam, which also takes it back under the 500-line limit.

### The feature registry

A new `piezo1/ui/feature_map.py`: one row per feature, carrying its key,
its user-facing label, its group, where it lives (which rail panel, or which
menu path), its shortcut if it has one, and a one-line description. The rail,
the regrouped menus, Find anything and the help topics all read from it.

It is pinned to reality by tests in **both** directions, which is the only
thing that makes it trustworthy:

- every row resolves to a real rail panel or a real `QAction` on the menu bar;
- every `QAction` on the menu bar appears in a row.

This is not a new pattern here. `model_action_table.py` already carries 53 rows
paired against `model_actions.py` by a test, and `SHOWS` in `tutorials.py`
already maps 12 display keys to menu labels. `SHOWS` collapses into the
registry; the registry is what it was always becoming.

### The prose guard — the part that stops this recurring

Free prose cannot be checked: a test cannot tell "open the sequence tab" from a
sentence about sequences. So instructional prose names a control through a
marker the test can resolve — written `[[Annotate ▸ Sequences]]`, rendered to
the reader as the control's name in bold, and resolved by the test against a
registry row. A marker naming a row that does not exist fails the suite.

Every tutorial step's "Try this", every paper walk-through step, and the
shipped guide's directions move to markers. The wrong sentence becomes
`[[Annotate ▸ Sequences]]` — correct by construction, and it stays correct
when a control is next renamed, because renaming a row the prose points at
breaks the build rather than the user.

---

## What is left to the builder

- Icon source and the six glyphs (the sketch's emoji are placeholders).
- Rail width, panel minimum width, accordion section spacing — interface
  geometry, exempted from the parameter audit with that reason.
- How Find anything ranks matches, and whether it also searches tooltips.
- Accordion section open/closed defaults per panel, and whether those persist.
- The exact wording of each rail tooltip, following the existing habit that a
  tooltip says what the thing computes and what it must not be read as.

---

## Decisions taken after the builder check (2026-12-30)

A fresh engineer was asked what they would still have to guess. Ten questions
came back; nine are settled here, and each one that changes the shape of the
work is marked as a call rather than as something George asked for. The tenth —
which group each remaining Analysis entry belongs to — is his, and is open
below.

### The wide windows stay windows, launched from their panel

Sequences is 1100 px wide, Topology 1180, Read a paper 1000, Ask Claude 900,
the guide 920. Reflowing a sequence grid or a 38-helix topology diagram into a
panel column of roughly 350 px is days of work and would most likely be
unusable on the laptop this design targets. So a rail panel carries the
controls *and* a labelled button that opens the big window. `[[Annotate ▸
Sequences]]` resolves to that button; Ctrl+Shift+S still opens the same window
and still means the same thing, as the non-goals require.

### The menu bar becomes ten named menus

File · View · **Structure · Annotate · Measure · Compare · Tags & ligands ·
Learn** · Options · Help. The six group menus match the six rail buttons one for one, so there is
exactly one "Measure" in the interface rather than one under View and another
under Analysis. View keeps only what belongs to no group and is not remembered
across sessions — camera, layout, window size, presentation mode, isolate,
clear highlight, remove extra structures — which preserves the project's own
standing rule that *Options holds what is remembered, View holds what is shown
right now*. Help keeps the guide and the shortcut table, because the platform
gives that menu special treatment; Learn holds the tutorials, the papers and
Ask Claude.

### One action, two views — never two widgets in sync

The twelve checkable drawing toggles move into the Structure panel while
staying in the menu. The panel builds its controls **from** the `QAction`s
rather than owning checkboxes wired alongside them. This is the codebase's
existing rule, stated in `explore_window.py`: otherwise an overlay is on while
its menu entry says it is off, and there are two answers to what is being
drawn.

### The registry pins families, not fixed lists

`build_tutorial_menu` adds one action per tutorial from `all_tutorials()`,
which includes the lab's git-ignored local packs; `DOC_LINKS` adds twelve more;
the component, style and census submenus are built from the loaded structure.
A reverse test asserting that every `QAction` appears in a registry row would
therefore fail on George's machine and pass in CI — the worst kind of test.
So the registry carries **row-generating families**: a family declares what
its members are drawn from, and the reverse test asserts every action belongs
to a row *or* to a family, never that a count matches. A short named list
covers true housekeeping (Quit, About, Reset window size).

### The prose guard covers tooltips and status messages too

Counted in this tree: **68** places name a panel ("Pick a row in the Sites
panel first") and **34** give a menu path ("Draw it with View > Full-length
model"). Every one of them is wrong the moment the groups land, and a guard
scoped only to tutorials would not see any of them — the Sequence-tab defect
arriving by a second route. They are in scope. This is the largest single
addition the builder check produced, and it is a deliberate scope increase:
leaving it out would ship about a hundred fresh wrong directions.

### The panel region stays a dock

Qt gives tear-off, floating and layout persistence free from `QDockWidget`, so
`docks.py` largely survives. Ctrl+R keeps its job: it returns the rail and the
panel to the shipped arrangement. Under `View ▸ Panels`, each of the six
entries selects its rail panel; Show all reveals the panel region, Hide all
hides it — giving the whole width to the structure, which is real use — and
Float all tears off the current panel. Nothing is removed.

### The guide is in scope; the downstream material is a follow-up round

In scope: `help_content.py` and the seven `help_topics_*.py` modules, including
retitling the five topics currently named after panels (Model, Annotation,
Physics, Analysis, Measure), and README.md's 26
mentions of "panel" (the records tier guards it). The marker renderer therefore
needs two outputs, in-app HTML and plain Markdown.

Out of scope, as a follow-up round in `medha_projects/piezo1_viewer/`: the run
sheet, the slides and the 74 rehearsal screenshots. That repository runs its own
round protocol and its pushes are approved separately.

### A local pack's markers are tolerant, never fatal

Pack prose is user data from a git-ignored folder and no test can see it. An
unresolvable marker there renders literally and is reported in the panel's
existing `problems` list. It never crashes and never causes the pack to be
refused.

### Answered by George, 2026-12-30

The sixteen unplaced Analysis entries are now in the group table above. He
chose a sixth group, **Tags & ligands**, for the five that fit none of the
others, and **Annotate** as the home of all three variant tools. Nothing in
this design is open.
