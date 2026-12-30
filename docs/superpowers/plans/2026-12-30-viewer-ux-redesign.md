# Viewer navigation redesign — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Regroup every feature of the desktop viewer under six named tasks, reachable from a permanent rail and from menus that carry the same six names, with a registry that tests pin to reality so instructional prose can never again name a control that does not exist.

**Architecture:** A Qt-free registry (`feature_map.py`) is the single list of what the viewer can do; the rail, the menus, Find anything and the prose markers all read from it, and tests assert the registry and the real menu bar agree in both directions. A Qt-free marker renderer (`markers.py`) turns `[[Measure ▸ Pore profile]]` into bold HTML for the panels and plain text for Markdown, resolving each marker against the registry. The eight docks collapse into one dock holding one group panel at a time, selected by a toolbar rail; panels stack their sections in an accordion, never inner tabs.

**Tech Stack:** Python 3.12, PyQt6, pytest. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-30-viewer-ux-redesign-design.md`

## Global Constraints

- Every file under 500 lines. `piezo1/ui/menus.py` is 519 today and must end under the limit; `make sizes` enforces it.
- No analysis, measurement, number or computed result changes. Navigation only.
- Every existing keyboard shortcut keeps working and means the same thing. Ctrl+F is new and currently unbound.
- No feature and no route to a feature is removed.
- Every new test file registered in exactly one tier in `tests/tiers.py`; `test_tiers.py` fails otherwise.
- `python -m piezo1.parameter_audit` stays clean. Rail width, panel minimums and accordion spacing are interface geometry: they go in `parameter_audit_exemptions.py` with that reason, never in the parameter registry.
- `INTERFACE.md` updated in the same change.
- The six group names, in this order, everywhere: **Structure · Annotate · Measure · Compare · Tags & ligands · Learn**.
- `piezo1/ui/feature_map.py` and `piezo1/ui/markers.py` import no Qt, so the quick tier can test them.
- Out of scope: `medha_projects/piezo1_viewer/` run sheet, slides and 74 screenshots (a follow-up round).

## Review Focus

Failure modes the spec implies that no task's happy path would catch. Each has its test placed in the task that owns the code.

1. **A layout saved by the current version, restored onto the new arrangement** — eight dock names that no longer exist leave the window half-applied and looking corrupt. Expected: the old key is ignored and the shipped arrangement appears. (Task 5)
2. **A local tutorial pack whose marker names nothing** — pack prose is user data no test can see. Expected: the marker renders literally, the pack still loads, and the problem is listed in the panel's existing `problems` line. Never a crash, never a refused pack. (Task 2)
3. **A marker reaching a plain-text surface** — status bar messages and `setStatusTip` take no HTML. Expected: the control's name in plain text, never a literal `[[…]]`. (Task 2)
4. **A window too short for a panel's accordion** — the Measure panel has six sections. Expected: the panel scrolls and every section header stays reachable; no section is unreachable at the minimum window height. (Task 4)
5. **A rail panel torn off, then a different structure loaded** — the floating panel must keep working and keep receiving the model, or a user loses a feature by using it. (Task 5)

---

## File structure

| File | Responsibility |
|---|---|
| `piezo1/ui/feature_map.py` (new) | `Feature`, `FEATURES`, `GROUPS`, `FAMILIES`, lookups. Qt-free. The one list. |
| `piezo1/ui/markers.py` (new) | Parse and render `[[Group ▸ Label]]`. Qt-free. |
| `piezo1/ui/accordion.py` (new) | Collapsible section container, used by every group panel. |
| `piezo1/ui/panels/groups.py` (new) | The six group panels: which existing panels and launcher buttons each assembles. |
| `piezo1/ui/task_rail.py` (new) | The rail toolbar; one checked button at a time. |
| `piezo1/ui/find_anything.py` (new) | Ctrl+F filter over `FEATURES`. |
| `piezo1/ui/menus_groups.py` (new) | The six group menus, split out of `menus.py`. |
| `piezo1/ui/menus.py` | Keeps File, View (trimmed), Options, Help. Must end under 500 lines. |
| `piezo1/ui/panels_build.py` | Builds one dock holding the rail's current panel instead of eight docks. |
| `piezo1/ui/docks.py` | Versioned settings key; `view_actions()` returns the six rail entries. |
| `piezo1/tutorials*.py`, `piezo1/papers/*.py` | Prose converted to markers. |
| `piezo1/ui/help_content.py`, `help_topics_*.py` | Topics retitled off panel names; prose converted to markers. |

Tests: `test_feature_map.py` and `test_markers.py` (quick), `test_prose_markers.py` (quick), `test_ui_rail.py` and `test_ui_feature_map.py` (ui), amendments to `test_ui_shell.py` (ui) and `test_readme.py` (records).

---

### Task 1: The feature registry

**Files:**
- Create: `piezo1/ui/feature_map.py`
- Test: `tests/test_feature_map.py` (quick tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Produces: `GROUPS: tuple[str, ...]` (the six names in order); `Feature` frozen dataclass with fields `key: str`, `label: str`, `group: str`, `where: str` (`"panel"` | `"menu"` | `"window"`), `shortcut: str`, `summary: str`, `action_name: str` (the `MainWindow` attribute or menu label it resolves to, empty for a panel section); `FEATURES: tuple[Feature, ...]`; `FAMILIES: tuple[Family, ...]` with `Family(key, group, source, summary)` where `source` names what its members are drawn from (`"local_tutorials.all_tutorials"`, `"help_content.DOC_LINKS"`, `"structure.components"`, `"census.marks"`); `feature_by_path(path: str) -> Feature | None` taking `"Measure ▸ Pore profile"`; `features_in(group: str) -> tuple[Feature, ...]`; `HOUSEKEEPING: frozenset[str]` of menu labels exempt from the reverse check (Quit, About, Reset window size).

- [ ] **Step 1: Write the failing tests**

```python
def test_the_six_groups_are_named_in_order():
    assert GROUPS == ("Structure", "Annotate", "Measure", "Compare",
                      "Tags & ligands", "Learn")

def test_every_feature_belongs_to_a_named_group():
    for feature in FEATURES:
        assert feature.group in GROUPS, feature.key

def test_every_group_holds_at_least_one_feature():
    for group in GROUPS:
        assert features_in(group), group

def test_feature_keys_are_unique():
    keys = [f.key for f in FEATURES]
    assert len(keys) == len(set(keys))

def test_a_feature_is_found_by_its_path():
    assert feature_by_path("Measure ▸ Pore profile") is not None
    assert feature_by_path("Measure ▸ Nothing of the kind") is None

def test_every_feature_says_what_it_is_for():
    for feature in FEATURES:
        assert len(feature.summary) > 20, feature.key

def test_the_registry_imports_no_qt():
    import piezo1.ui.feature_map as module
    source = Path(module.__file__).read_text()
    assert "PyQt6" not in source

def test_every_family_names_what_its_members_come_from():
    for family in FAMILIES:
        assert family.source and family.group in GROUPS
```

- [ ] **Step 2: Run them and watch them fail**

Run: `pytest tests/test_feature_map.py -v` — Expected: FAIL, no module named `feature_map`.

- [ ] **Step 3: Write the registry**

Every panel section, every menu entry and every window from the design's group table gets a row. Work from the design's table and from `menus.py`, `menus_styles.py`, `menus_flux.py`, `menus_options.py`; the 16 Analysis entries go to the groups the table names. `SHOWS` in `tutorials.py` keeps working: re-express it as a lookup over `FEATURES` rather than its own dict, so the 12 display keys resolve through the registry.

- [ ] **Step 4: Run them and watch them pass**, then `python -m piezo1.parameter_audit` (clean) and register the test file in the quick tier.

- [ ] **Step 5: Commit** — `git add piezo1/ui/feature_map.py tests/test_feature_map.py tests/tiers.py && git commit -m "The feature registry: one list of what the viewer can do"`

---

### Task 2: The marker renderer

**Files:**
- Create: `piezo1/ui/markers.py`
- Test: `tests/test_markers.py` (quick tier)

**Interfaces:**
- Consumes: `feature_by_path` from Task 1.
- Produces: `markers_in(text: str) -> tuple[str, ...]` (the paths inside `[[…]]`); `render_html(text: str) -> str`; `render_text(text: str) -> str`; `unresolved(text: str) -> tuple[str, ...]`.

- [ ] **Step 1: Write the failing tests** — including Review Focus 2 and 3.

```python
def test_a_marker_renders_as_the_control_name_in_bold():
    assert render_html("Open [[Annotate ▸ Sequences]] now") == (
        "Open <b>Annotate ▸ Sequences</b> now")

def test_a_marker_renders_as_plain_text_without_brackets():
    assert render_text("Open [[Annotate ▸ Sequences]] now") == (
        "Open Annotate ▸ Sequences now")

def test_prose_without_markers_is_returned_unchanged():
    assert render_html("Drag across the sequence.") == "Drag across the sequence."

def test_markers_are_listed_by_path():
    assert markers_in("[[Measure ▸ Pore profile]] and [[Annotate ▸ Sequences]]") == (
        "Measure ▸ Pore profile", "Annotate ▸ Sequences")

def test_an_unresolvable_marker_is_reported():
    assert unresolved("[[Measure ▸ Nothing of the kind]]") == (
        "Measure ▸ Nothing of the kind",)
    assert unresolved("[[Annotate ▸ Sequences]]") == ()

def test_an_unresolvable_marker_still_renders_and_does_not_raise():
    # Review Focus 2: a lab's own tutorial pack is user data no test can see.
    assert render_html("[[Measure ▸ Nothing of the kind]]") == (
        "<b>Measure ▸ Nothing of the kind</b>")

def test_plain_text_rendering_never_leaks_brackets():
    # Review Focus 3: the status bar takes no HTML.
    assert "[[" not in render_text("[[Measure ▸ Pore profile]]")
    assert "<b>" not in render_text("[[Measure ▸ Pore profile]]")
```

- [ ] **Step 2: Run them and watch them fail.**

- [ ] **Step 3: Implement the four functions in `piezo1/ui/markers.py`.** Rendering never raises and never consults the registry — an unknown path renders the same as a known one, because pack prose must survive. Only `unresolved()` consults it, and only the tests and the panel's `problems` line call that.

- [ ] **Step 4: Run them and watch them pass.** Register in the quick tier.

- [ ] **Step 5: Commit** — "Markers: prose names a control through the registry"

---

### Task 3: The prose guard, and the sentence that started this

**Files:**
- Modify: `piezo1/tutorials_basics.py` (and the other `tutorials*.py`), `piezo1/papers/*.py`, `piezo1/ui/tour_panel.py`
- Test: `tests/test_prose_markers.py` (quick tier)

**Interfaces:**
- Consumes: `markers_in`, `unresolved`, `render_html` from Task 2; `FEATURES` from Task 1.

- [ ] **Step 1: Write the failing tests**

```python
def test_every_marker_in_shipped_prose_resolves():
    for tutorial in BUILT_IN_TUTORIALS:
        for step in tutorial.steps:
            for field in (step.body, step.try_this):
                assert not unresolved(field), f"{step.key}: {unresolved(field)}"

def test_shipped_prose_names_controls_through_markers_not_bare_words():
    # The Sequence-tab defect: prose that names a control in bare words cannot
    # be checked, so it is not allowed to.
    banned = ("tab on the right", "panel on the left", "the Sequence tab")
    for tutorial in BUILT_IN_TUTORIALS:
        for step in tutorial.steps:
            lowered = (step.body + step.try_this).lower()
            for phrase in banned:
                assert phrase not in lowered, f"{step.key} says {phrase!r}"

def test_the_sequence_step_points_at_a_control_that_exists():
    step = step_by_key("read_structure_chain")
    assert "[[Annotate ▸ Sequences]]" in step.try_this
    assert not unresolved(step.try_this)
```

- [ ] **Step 2: Run them and watch them fail** — the third fails on today's "Open the Sequence tab on the right".

- [ ] **Step 3: Convert the shipped prose to markers** and have `tour_panel` render through `render_html`. Add unresolvable markers found in a local pack to the panel's existing `problems` list (Review Focus 2) rather than raising.

- [ ] **Step 4: Run them and watch them pass**, plus `pytest tests/test_tutorials.py tests/test_papers.py`.

- [ ] **Step 5: Commit** — "Tutorial prose names controls through the registry"

---

### Task 4: The accordion and the six group panels

**Files:**
- Create: `piezo1/ui/accordion.py`, `piezo1/ui/panels/groups.py`
- Test: `tests/test_ui_rail.py` (ui tier) — the accordion half

**Interfaces:**
- Produces: `Accordion(QWidget)` with `add_section(title: str, widget: QWidget, *, open: bool = False)` and `section_titles() -> tuple[str, ...]`; `GroupPanel(QWidget)` with `group: str`, built by `build_group_panels(win) -> dict[str, GroupPanel]` keyed by the six group names.
- Consumes: `GROUPS`, `features_in` from Task 1.

- [ ] **Step 1: Write the failing tests** — including Review Focus 4.

```python
def test_a_collapsed_section_still_shows_its_name():
    accordion = Accordion()
    accordion.add_section("Pockets", QLabel("x"), open=False)
    assert accordion.section_titles() == ("Pockets",)

def test_every_group_has_a_panel_and_no_panel_has_inner_tabs():
    panels = build_group_panels(window)
    assert set(panels) == set(GROUPS)
    for panel in panels.values():
        assert not panel.findChildren(QTabWidget), panel.group

def test_every_section_header_is_reachable_at_the_minimum_window_height():
    # Review Focus 4: Measure has six sections.
    ...  # shrink the window to its minimum, assert each header is scrollable to
```

- [ ] **Step 2: Run them and watch them fail.**

- [ ] **Step 3: Build the accordion and assemble the six panels** from the existing panel widgets, following the design's group table. The three wide windows get a labelled launcher button in their group's panel (`Sequences`, `Topology diagram`, `Read a paper in 3-D`), not reflowed content. The 12 drawing toggles are built **from** the existing `QAction`s, never duplicated as fresh checkboxes.

- [ ] **Step 4: Run them and watch them pass.**

- [ ] **Step 5: Commit** — "Six group panels, sections in an accordion"

---

### Task 5: The task rail replaces the eight docks

**Files:**
- Create: `piezo1/ui/task_rail.py`
- Modify: `piezo1/ui/panels_build.py`, `piezo1/ui/docks.py`, `piezo1/ui/main_window.py`
- Test: `tests/test_ui_rail.py` (ui tier), amend `tests/test_ui_shell.py`

**Interfaces:**
- Produces: `TaskRail(QToolBar)` with `select(group: str)`, `current() -> str`, signal `group_selected = pyqtSignal(str)`; `MainWindow.rail`, `MainWindow.group_panels`.
- Consumes: `build_group_panels` from Task 4.

- [ ] **Step 1: Write the failing tests** — including Review Focus 1 and 5.

```python
def test_the_rail_has_one_button_per_group_in_order():
    assert [a.text() for a in window.rail.actions()] == list(GROUPS)

def test_the_rail_cannot_be_closed():
    assert not window.rail.isFloatable() and not window.rail.isMovable()

def test_selecting_a_group_shows_that_panel_and_only_that_panel():
    window.rail.select("Measure")
    assert window.group_panels["Measure"].isVisible()
    assert not window.group_panels["Compare"].isVisible()

def test_a_layout_saved_by_the_old_version_is_ignored(tmp_settings):
    # Review Focus 1: eight dock names that no longer exist.
    tmp_settings.setValue("layout/state", OLD_EIGHT_DOCK_STATE)
    window = MainWindow()
    assert window.rail.current() == "Structure"
    assert window.group_panels["Structure"].isVisible()

def test_a_torn_off_panel_still_receives_a_newly_loaded_structure():
    # Review Focus 5.
    window.rail.select("Annotate")
    window.docks.tear_off("Annotate")
    window._load_structure("7WLT")
    assert window.group_panels["Annotate"].isEnabled()

def test_hide_all_gives_the_whole_width_to_the_structure():
    window.docks.hide_all()
    assert not window.group_panels[window.rail.current()].isVisible()
```

- [ ] **Step 2: Run them and watch them fail.**

- [ ] **Step 3: Build the rail and rewire `panels_build.py`.** One dock holds the current group panel; the rail is a `QToolBar` on the right edge, not closable, not movable, text under icon, exclusive checked action. Bump the settings key to `layout/state_v2` so an old layout is ignored rather than half-applied, and leave the old key in place unread. `View ▸ Panels` entries become the six rail selections; Show all reveals the panel region, Hide all hides it, Float all tears off the current panel. Ctrl+R returns the rail to `Structure` and the dock to its shipped width. Rail geometry into `parameter_audit_exemptions.py`.

- [ ] **Step 4: Run them and watch them pass**, then `QT_QPA_PLATFORM=offscreen pytest --suite ui`.

- [ ] **Step 5: Commit** — "One panel at a time, chosen from a permanent rail"

---

### Task 6: Six group menus, and the registry pinned to them

**Files:**
- Create: `piezo1/ui/menus_groups.py`
- Modify: `piezo1/ui/menus.py` (must end under 500 lines)
- Test: `tests/test_ui_feature_map.py` (ui tier)

**Interfaces:**
- Produces: `build_group_menus(win, bar) -> None`.
- Consumes: `FEATURES`, `FAMILIES`, `HOUSEKEEPING` from Task 1.

- [ ] **Step 1: Write the failing tests** — the both-directions pinning, and Task 1's `FAMILIES` carrying the dynamic entries.

```python
def test_the_menu_bar_carries_the_six_groups_in_order():
    titles = [a.text().replace("&", "") for a in window.menuBar().actions()]
    assert titles == ["File", "View", "Structure", "Annotate", "Measure",
                      "Compare", "Tags & ligands", "Learn", "Options", "Help"]

def test_every_registry_row_resolves_to_something_real():
    for feature in FEATURES:
        assert resolves(window, feature), feature.key

def test_every_menu_action_is_in_a_row_or_a_family():
    # The reverse direction. Families cover the entries built at runtime:
    # local tutorial packs, DOC_LINKS, components, census marks.
    for action in walk(window.menuBar()):
        label = action.text().replace("&", "")
        assert (in_a_row(label) or in_a_family(action) or label in HOUSEKEEPING), label

def test_the_reverse_check_passes_with_a_local_pack_installed(tmp_path):
    # It must not fail on George's machine and pass in CI.
    with local_pack(tmp_path, titles=["a topic of our own"]):
        window = MainWindow()
        for action in walk(window.menuBar()):
            assert in_a_row(...) or in_a_family(action) or ... , action.text()

def test_every_existing_shortcut_still_means_what_it_meant():
    for sequence, label in SHORTCUTS_BEFORE.items():
        assert action_for(window, sequence).text().replace("&", "") == label
```

- [ ] **Step 2: Run them and watch them fail.**

- [ ] **Step 3: Regroup the menus.** Six group menus carrying the 30 Analysis entries and the 12 drawing toggles per the design's table; View keeps camera, layout, window size, presentation mode, isolate, clear highlight, remove extra structures; Options and Help unchanged but for Learn taking the tutorials, papers and Ask Claude. Every action keeps its text, tooltip and shortcut — only its parent changes. Capture `SHORTCUTS_BEFORE` from the current build before moving anything.

- [ ] **Step 4: Run them and watch them pass**, plus `pytest tests/test_ui_shell.py` and `make sizes`.

- [ ] **Step 5: Commit** — "Menus regrouped under the six task names, pinned to the registry"

---

### Task 7: Find anything

**Files:**
- Create: `piezo1/ui/find_anything.py`
- Modify: `piezo1/ui/menus.py` (View ▸ Find anything, Ctrl+F)
- Test: `tests/test_ui_rail.py` (ui tier)

**Interfaces:**
- Produces: `FindAnything(QDialog)` with `filter(text: str) -> tuple[Feature, ...]` and `activate(feature: Feature) -> None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_it_finds_a_feature_by_a_word_in_its_name():
    assert any(f.label == "Pore profile" for f in dialog.filter("pore"))

def test_each_result_says_where_the_feature_lives():
    assert dialog.row_text(dialog.filter("pore")[0]).startswith("Measure ▸ ")

def test_it_finds_a_feature_by_its_old_location():
    # "Where did it go?" for anyone who knew the old layout.
    assert dialog.filter("sequence")
```

- [ ] **Step 2–4: fail, implement, pass.** Matching is case-insensitive over label, group and summary; activating a feature selects its rail group (and presses its action when it has one).

- [ ] **Step 5: Commit** — "Find anything: every feature by name, with where it lives"

---

### Task 8: The hundred stale directions

**Files:**
- Modify: the 68 panel references and 34 menu paths across `piezo1/` (chiefly `menus*.py`, the controllers, `tabular_analyses.py`)
- Test: `tests/test_prose_markers.py` (quick tier)

- [ ] **Step 1: Write the failing test**

```python
def test_no_shipped_string_names_a_panel_or_menu_in_bare_words():
    stale = []
    for path in Path("piezo1").rglob("*.py"):
        for match in re.finditer(r'"[^"]*(?:panel|View >|Options →)[^"]*"',
                                 path.read_text()):
            stale.append(f"{path}: {match.group()}")
    assert not stale, stale
```

- [ ] **Step 2: Run it and watch it fail** — expect roughly 102 hits.

- [ ] **Step 3: Convert them to markers**, rendering through `render_text` for status tips and `render_html` for tooltips.

- [ ] **Step 4: Run it and watch it pass**, plus the ui tier.

- [ ] **Step 5: Commit** — "Every direction in the interface names a control that exists"

---

### Task 9: The guide, the README and the map

**Files:**
- Modify: `piezo1/ui/help_content.py`, `help_topics_*.py`, `README.md`, `INTERFACE.md`
- Test: amend `tests/test_ui_shell.py::test_help_dialog_covers_every_panel`, `tests/test_readme.py`

- [ ] **Step 1: Write the failing tests**

```python
def test_the_guide_has_a_topic_for_every_group():
    assert {g for g in GROUPS} <= set(TOPICS)

def test_no_topic_is_titled_after_a_panel_that_no_longer_exists():
    for title in TOPICS:
        assert "panel" not in title.lower(), title
```

- [ ] **Step 2–4: fail, retitle the five panel-named topics to the group names, convert the guide's directions to markers, update README's 26 mentions and INTERFACE.md's new rows; pass.** Then the whole suite: `pytest --suite quick`, `--suite science`, `QT_QPA_PLATFORM=offscreen pytest --suite ui`, `QT_QPA_PLATFORM=cocoa pytest --suite render`, `pytest --suite records`, `make sizes`, `python -m piezo1.parameter_audit`.

- [ ] **Step 5: Commit** — "The guide, the README and the map follow the six groups"

---

## Self-review

**Spec coverage.** Six groups → Task 1 and 4. Rail as a toolbar → 5. Accordion not tabs → 4. Two panels at once (tear-off) → 5. Find anything → 7. Ten menus → 6. One action two views → 4 and 6. Families → 1 and 6. Prose guard → 2, 3, 8, 9. Tolerant local packs → 2 and 3. Versioned settings key → 5. Guide and README → 9. Downstream material → out of scope, stated. No gap found.

**Type consistency.** `Feature`/`FEATURES`/`GROUPS`/`features_in`/`feature_by_path` from Task 1 are used under those names in 2, 4, 6 and 7; `render_html`/`render_text`/`unresolved`/`markers_in` from Task 2 in 3, 8 and 9; `build_group_panels` from 4 in 5; `TaskRail.select`/`current` in 5 and 7.

**Proportion.** The plan is shorter than the spec and carries no function bodies — only signatures, test names and the decisions an implementer cannot make alone.
