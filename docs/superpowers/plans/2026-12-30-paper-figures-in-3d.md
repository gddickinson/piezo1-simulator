# Paper figures in 3-D Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Open the viewer on a view that matches a published figure, let the reader check the match against their own copy, label any view for tutorials and talks, and let Claude read a dropped paper into a library of machine-read figures that never claims more authority than it has.

**Architecture:** Five additions, each built on something already in the repo rather than beside it. Labels extend the QPainter overlay that already draws world-anchored measurement text and dashed lines. A figure's view becomes data on the existing `papers.base.Scene`, restored through the existing `Camera` dataclass. Paper view drives the existing panels rather than introducing a second renderer. The paper reader reuses `piezo1.assistant`'s `Backend`.

**Tech Stack:** Python 3.11, PyQt6, moderngl, numpy, pytest. Interpreter `/opt/anaconda3/envs/piezo1/bin/python`.

**Spec:** `docs/superpowers/specs/2026-12-30-paper-figures-in-3d-design.md`

## Global Constraints

- `piezo1-simulator` is a **public** repository: no paper PDFs, no published figure images, no unpublished lab material enters it.
- Every file under 500 lines; split before exceeding.
- Every new test file is registered in exactly one tier in `tests/tiers.py` (`quick|science|ui|records|render`); `test_tiers.py` fails on a file in none or two.
- `ui` tier runs under `QT_QPA_PLATFORM=offscreen`; `render` needs `cocoa`.
- Qt mnemonics: a single `&` in `QAction`/dock text is a mnemonic marker. Write `&&` to draw one; `piezo1.ui.menu_index.plain()` undoes it for tests.
- Qt tests use the repo's own `qt_app` fixture from `tests/conftest.py`, never pytest-qt's `qtbot`: `qtbot` builds a second `QApplication` without the GL surface format and segfaults.
- A generated record is `machine_read`, never `recreated`.
- Never invent a DOI, a measurement or a parameter. A PDB ID or residue number that does not resolve is a refusal with its reason, not a guess.
- The library lives under `piezo1.config.DATA_DIR`, which is gitignored. Dropped PDFs are read, never copied in.

## Review Focus

Five failure modes the spec implies that no task's happy path exercises. Each has its test added to the task that owns the code.

1. **A label whose residue is absent from the loaded structure** (switching 8YEZ → 6B3R) should vanish quietly, not crash or draw at the origin — Task 1.
2. **A figure's stored orientation applied to a different structure than it was authored against** should still frame something sensible rather than put the camera inside the model — Task 5.
3. **A reference image of a wildly different aspect ratio** (a tall multi-panel page over a wide viewport) should letterbox, not stretch or overflow the widget — Task 7.
4. **Claude returning prose, truncated JSON, or JSON missing required keys** must be one refusal with its reason, never a half-filled record — Task 8.
5. **A scanned PDF with no text layer, an encrypted PDF, and a file that is not a PDF at all** must each be refused with what is wrong, before anything is sent anywhere — Task 8.

---

## File Structure

| File | Responsibility |
|---|---|
| `piezo1/ui/labels.py` (new) | Qt-free label records, anchor resolution, the store. |
| `piezo1/ui/gl_widget.py` | Paints resolved labels and their leader lines. |
| `piezo1/ui/panels/label_panel.py` (new) | The Labels group in the Annotate panel. |
| `piezo1/ui/main_window.py` | Saves the labelled view as an image. |
| `piezo1/render/camera.py` | `to_dict` / `from_dict`. |
| `piezo1/papers/base.py` | `Scene` gains orientation, colours, labels, background, fidelity. |
| `piezo1/ui/paper_view.py` (new) | Applies a `Scene` to the live viewer and puts it back. |
| `piezo1/ui/reference_overlay.py` (new) | The user's own image over the viewport. |
| `piezo1/papers/reader.py` (new) | PDF text, the prompt, JSON validation, the verification guards. |
| `piezo1/papers/library.py` (new) | Machine-read papers on disk under `DATA_DIR`. |
| `piezo1/ui/panels/paper_drop_panel.py` (new) | Drop target, consent, progress, library list. |

---

## Task 1: Label records and anchor resolution

**Files:**
- Create: `piezo1/ui/labels.py`
- Test: `tests/test_labels.py` (quick tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Consumes: `piezo1.core.structure.Structure` (`res_seq`, `chain`, `name`, `xyz`, `n_atoms`).
- Produces:
  - `ResidueAnchor(res_seq: int, chain: str = "", atom: str = "")`
  - `PointAnchor(xyz: tuple[float, float, float])`
  - `Label(text: str, anchor, offset: tuple[float, float] = (0.0, -28.0), style: str = "plain", colour: tuple[int, int, int] = (235, 240, 248), key: str = "")` — `style` in `LABEL_STYLES = ("plain", "boxed", "arrow")`; `offset` is in screen pixels from the anchor.
  - `LabelSet(name: str, labels: list[Label], visible: bool = True)`
  - `LabelStore()` with `add(set_name: str, label: Label) -> None`, `sets() -> list[LabelSet]`, `get(name) -> LabelSet`, `remove(set_name: str, key: str) -> None`, `set_visible(name: str, on: bool) -> None`, `clear(name: str = "") -> None`
  - `resolve(anchor, structure) -> np.ndarray | None` — world point, or `None` when the anchor names nothing in this structure.
  - `DrawnLabel(xyz, text, colour, offset, style)` — what the painter consumes.
  - `LabelStore.drawn(structure) -> list[DrawnLabel]` — visible sets only, unresolvable anchors dropped.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_residue_anchor_resolves_to_that_residue_s_centre(structure_8yez):
    xyz = resolve(ResidueAnchor(2496, "A"), structure_8yez)
    mask = (structure_8yez.res_seq == 2496) & (structure_8yez.chain == "A")
    assert np.allclose(xyz, structure_8yez.xyz[mask].mean(axis=0))

def test_an_atom_name_narrows_the_anchor_to_one_atom(structure_8yez):
    whole = resolve(ResidueAnchor(2496, "A"), structure_8yez)
    ca = resolve(ResidueAnchor(2496, "A", "CA"), structure_8yez)
    assert not np.allclose(whole, ca)

def test_a_point_anchor_is_its_own_coordinates(structure_8yez):
    assert tuple(resolve(PointAnchor((1.0, 2.0, 3.0)), structure_8yez)) == (1.0, 2.0, 3.0)

def test_a_residue_the_structure_does_not_have_resolves_to_none(structure_8yez):
    assert resolve(ResidueAnchor(999999, "A"), structure_8yez) is None

def test_a_chain_the_structure_does_not_have_resolves_to_none(structure_8yez):
    assert resolve(ResidueAnchor(2496, "Z"), structure_8yez) is None

def test_an_anchor_with_no_chain_takes_the_residue_in_every_chain(structure_8yez):
    # One label at the mean of the matches, not three labels.
    assert resolve(ResidueAnchor(2496), structure_8yez) is not None

def test_labels_whose_residue_is_missing_are_dropped_not_drawn(structure_8yez):
    # Review Focus 1: switching structures must not crash or draw at the origin.
    store = LabelStore()
    store.add("Gate", Label("here", ResidueAnchor(2496, "A")))
    store.add("Gate", Label("gone", ResidueAnchor(999999, "A")))
    drawn = store.drawn(structure_8yez)
    assert [d.text for d in drawn] == ["here"]

def test_a_hidden_set_draws_nothing(structure_8yez):
    store = LabelStore()
    store.add("Gate", Label("here", ResidueAnchor(2496, "A")))
    store.set_visible("Gate", False)
    assert store.drawn(structure_8yez) == []

def test_a_label_gets_a_key_so_it_can_be_removed(structure_8yez):
    store = LabelStore()
    store.add("Gate", Label("here", ResidueAnchor(2496, "A")))
    key = store.get("Gate").labels[0].key
    assert key
    store.remove("Gate", key)
    assert store.get("Gate").labels == []

def test_an_unknown_style_is_refused_when_the_label_is_made():
    with pytest.raises(ValueError):
        Label("x", PointAnchor((0.0, 0.0, 0.0)), style="neon")
```

- [ ] **Step 2: Run them and watch them fail**

Run: `/opt/anaconda3/envs/piezo1/bin/python -m pytest tests/test_labels.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'piezo1.ui.labels'`

- [ ] **Step 3: Implement `piezo1/ui/labels.py`**

Dataclasses as in Interfaces. `Label.__post_init__` raises `ValueError` on a style outside `LABEL_STYLES` and fills `key` from `uuid4().hex[:8]` when empty. `resolve` builds the mask from `res_seq`, narrowing by `chain` and by `name` only when each is non-empty, and returns `structure.xyz[mask].mean(axis=0)` or `None` when the mask is empty. Qt-free: no PyQt import in this module.

- [ ] **Step 4: Run them and watch them pass**

Run: `/opt/anaconda3/envs/piezo1/bin/python -m pytest tests/test_labels.py -q`
Expected: PASS, 10 tests.

- [ ] **Step 5: Register the file in the quick tier in `tests/tiers.py`, then run `pytest tests/test_tiers.py -q`**

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add piezo1/ui/labels.py tests/test_labels.py tests/tiers.py
git commit -m "Labels: records and anchor resolution"
```

---

## Task 2: Paint labels and their leader lines

**Files:**
- Modify: `piezo1/ui/gl_widget.py`
- Test: `tests/test_ui_label_painting.py` (ui tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Consumes: `DrawnLabel` and `LabelStore.drawn()` from Task 1; `_LabelOverlay.project(xyz)`, which returns widget pixels or `None` off-screen; the existing `viewport.overlay_lines` dashed painter.
- Produces: `ViewportWidget.set_overlay_annotations(labels: list[DrawnLabel]) -> None`, `ViewportWidget.overlay_annotations: list`, and `_LabelOverlay._draw_annotations(painter, labels) -> None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_viewport_starts_with_no_annotations(window)
def test_set_overlay_annotations_stores_them(window)
def test_an_annotation_off_screen_is_skipped_not_drawn(window)
    # project() returns None behind the camera; painting must not raise.
def test_a_boxed_label_paints_without_raising(window)
def test_an_arrow_label_paints_without_raising(window)
def test_the_leader_line_runs_from_the_offset_text_to_the_anchor(window)
    # The drawn segment's endpoints are the projected anchor and anchor+offset.
def test_annotations_paint_over_the_measurement_lines(window)
    # _draw_annotations is called after _draw_lines in paintEvent.
```

Drive painting with `widget.grab()`, which forces a real paint; assert on geometry through a recorded-painter double or by checking `_draw_annotations` inputs, not on pixels.

- [ ] **Step 2: Run them and watch them fail**

Run: `QT_QPA_PLATFORM=offscreen /opt/anaconda3/envs/piezo1/bin/python -m pytest tests/test_ui_label_painting.py -q`
Expected: FAIL — `AttributeError: ... has no attribute 'set_overlay_annotations'`

- [ ] **Step 3: Implement in `piezo1/ui/gl_widget.py`**

`overlay_annotations` beside `overlay_lines`, its setter calling `self.overlay.update()`. `_draw_annotations` projects each anchor, skips `None`, draws the leader line from anchor to anchor+offset, then the text at the offset with the existing dark halo; `boxed` adds a filled rounded rect behind the text, `arrow` draws a filled triangle at the anchor end. Call it from `paintEvent` after `_draw_lines`, and include annotations in the early-return guard so a viewport with only annotations still paints.

- [ ] **Step 4: Run them and watch them pass**

Expected: PASS, 7 tests.

- [ ] **Step 5: Register in the ui tier; run `pytest tests/test_tiers.py -q`**

- [ ] **Step 6: Verify on screen.** Render a label set on 8YEZ under `QT_QPA_PLATFORM=cocoa`, save a PNG to the scratchpad, and **view the image**. Confirm the text is legible over both the dark background and a pale cartoon, and the leader line reaches its atom. Asserting attributes is not verification.

- [ ] **Step 7: Commit**

```bash
git add piezo1/ui/gl_widget.py tests/test_ui_label_painting.py tests/tiers.py
git commit -m "Labels: paint them, with leader lines, over the viewport"
```

---

## Task 3: The Labels group in the Annotate panel

**Files:**
- Create: `piezo1/ui/panels/label_panel.py`
- Modify: `piezo1/ui/panels_build.py`, `piezo1/ui/feature_map.py`
- Test: `tests/test_ui_label_panel.py` (ui tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Consumes: Task 1's `LabelStore`, `Label`, `ResidueAnchor`; Task 2's `set_overlay_annotations`; `window.selected_residues`.
- Produces: `LabelPanel(QWidget)` with `label_added = pyqtSignal()`, `labels_changed = pyqtSignal()`, and `add_from_selection() -> None`, `set_list` (QListWidget), `text_edit` (QLineEdit), `style_combo` (QComboBox), `visible_check` (QCheckBox), `clear_button`. `MainWindow.label_store: LabelStore` and `MainWindow.refresh_labels() -> None`.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_panel_adds_a_label_on_the_selected_residue(window)
def test_adding_with_nothing_selected_says_so_and_adds_nothing(window)
def test_the_text_box_renames_the_selected_label(window)
def test_hiding_a_set_stops_it_reaching_the_viewport(window)
def test_clearing_a_set_empties_it(window)
def test_the_style_combo_offers_exactly_the_three_styles(window)
def test_the_feature_registry_lists_the_labels_group_under_annotate(window)
    # feature_by_path("Annotate ▸ Labels") is not None, and the group is "Annotate".
```

- [ ] **Step 2: Run them and watch them fail**

- [ ] **Step 3: Implement the panel and wire it**

`LabelPanel` builds the controls above; `add_from_selection` reads `window().selected_residues`, makes one `Label` per residue anchored by `ResidueAnchor(res_seq, chain)` with the residue's name as default text, and sets a status when the selection is empty. `panels_build.py` creates `self.label_store`, puts the panel in the Annotate group, and connects both signals to `refresh_labels`, which calls `viewport.set_overlay_annotations(self.label_store.drawn(self.structure))`. Add one `Feature` to `feature_map.py` with group `"Annotate"`, `where="panel"`, label `"Labels"`.

- [ ] **Step 4: Run them and watch them pass**

- [ ] **Step 5: Register in the ui tier; run `pytest tests/test_tiers.py tests/test_ui_rail.py tests/test_ui_menus.py -q`**

Expected: PASS — the registry is pinned to the menu bar in both directions, so a new feature that is not reachable fails these.

- [ ] **Step 6: Commit**

---

## Task 4: A camera that can be written down

**Files:**
- Modify: `piezo1/render/camera.py`
- Test: `tests/test_camera_serialisation.py` (quick tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Produces: `Camera.to_dict() -> dict` and `Camera.from_dict(data: dict) -> Camera` (classmethod), covering `pivot`, `distance`, `rotation`, `fov`, `orthographic`, `pan`. Lists, not arrays, so the result is JSON-serialisable.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_camera_survives_a_round_trip()
    # Orbit and zoom a camera, round-trip it, assert matrices() matches elementwise.
def test_the_dict_is_json_serialisable()
    # json.dumps(cam.to_dict()) does not raise.
def test_from_dict_ignores_keys_it_does_not_know()
    # A figure written by a later version must not crash this one.
def test_from_dict_fills_missing_keys_with_the_defaults()
def test_a_round_trip_does_not_accumulate_rotation()
    # Round-tripping five times leaves matrices() unchanged, unlike orbit().
```

- [ ] **Step 2: Run them and watch them fail**

- [ ] **Step 3: Implement `to_dict`/`from_dict`**

`to_dict` converts the three arrays with `.tolist()`. `from_dict` reads only known keys and falls back to the dataclass defaults, converting lists back with `np.asarray(..., dtype=float)`.

- [ ] **Step 4: Run them and watch them pass**

- [ ] **Step 5: Register in the quick tier**

- [ ] **Step 6: Commit**

---

## Task 5: A figure's view becomes data

**Files:**
- Modify: `piezo1/papers/base.py`
- Test: `tests/test_paper_scene_fields.py` (quick tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Consumes: Task 4's `Camera.from_dict`; Task 1's `Label`.
- Produces: `Scene` gains, all defaulted so existing figures are untouched:
  - `orientation: dict = field(default_factory=dict)` — a `Camera.to_dict()`.
  - `colours: tuple[tuple[str, str], ...] = ()` — `(selector, "#rrggbb")` pairs.
  - `labels: tuple[Label, ...] = ()`
  - `background: tuple[float, float, float, float] | None = None`
  - `fidelity: str = ""` — what differs from the published panel, in our words.
  - `Scene.camera(scene_radius: float = 0.0) -> Camera | None`
- `PaperFigure.__post_init__` additionally raises `ValueError` when `status == "recreated"` and `scene.fidelity` is empty.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_scene_with_no_orientation_has_no_camera()
def test_a_scene_s_orientation_round_trips_to_a_camera()
def test_a_recreated_figure_must_say_how_faithful_it_is()
    # PaperFigure(status="recreated", scene=Scene(...fidelity="")) raises ValueError.
def test_every_catalogued_figure_still_builds()
    # Import PAPERS and touch every figure: the new fields must not break them.
def test_colours_are_hex_strings_this_project_can_parse()
def test_an_orientation_authored_against_another_structure_still_frames_something(structure_6b3r)
    # Review Focus 2: apply an 8YEZ orientation to 6B3R; the camera's distance
    # must stay greater than the scene radius, so it is not inside the model.
```

- [ ] **Step 2: Run them and watch them fail**

- [ ] **Step 3: Add the fields, `Scene.camera()`, and the `fidelity` check**

`camera()` returns `None` on an empty `orientation`, else `Camera.from_dict(self.orientation)`. For Review Focus 2, when `scene_radius` is given it raises the returned camera's `distance` to at least that radius, so an orientation authored against a smaller entry never puts the camera inside a bigger one.

- [ ] **Step 4: Run them and watch them pass**

- [ ] **Step 5: Register in the quick tier; run the whole quick suite**

Run: `/opt/anaconda3/envs/piezo1/bin/python -m pytest --suite quick -q`
Expected: exit 0 — every existing paper test still passes.

- [ ] **Step 6: Commit**

---

## Task 6: Paper view — apply a figure, and put it back

**Files:**
- Create: `piezo1/ui/paper_view.py`
- Modify: `piezo1/ui/panels_build.py`, `piezo1/ui/feature_map.py`
- Test: `tests/test_ui_paper_view.py` (ui tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Consumes: Task 5's `Scene` fields and `Scene.camera()`; the existing `structure_panel.set_state(style=, color_by=, announce=)`; `window.selection_groups.set_rest_opacity`; `scene.settings.background`.
- Produces: `PaperViewController(win)` with `apply(figure: PaperFigure) -> None`, `restore() -> None`, `current: PaperFigure | None`, and `fidelity_note() -> str`.

- [ ] **Step 1: Write the failing tests**

```python
def test_applying_a_figure_sets_the_style_and_colour_the_scene_asks_for(window)
def test_applying_a_figure_puts_the_camera_where_the_scene_says(window)
def test_applying_a_figure_sets_its_background(window)
def test_restore_puts_the_viewer_back_as_it_was(window)
    # Style, colour_by, background and camera all return to their pre-apply values.
def test_the_fidelity_note_is_shown_and_names_the_entry(window)
def test_applying_a_figure_with_no_scene_is_refused_not_half_applied(window)
    # A not_recreatable figure has scene None; apply() leaves the viewer untouched.
def test_the_viewer_is_still_interactive_after_applying(window)
    # Style can be changed afterwards and the change takes: paper view is not a mode.
```

- [ ] **Step 2: Run them and watch them fail**

- [ ] **Step 3: Implement `PaperViewController`**

`apply` snapshots the current style, colour, background and `camera.to_dict()` into `self._before`, then sets each from the scene, skipping fields the scene leaves empty. `restore` writes `self._before` back and clears `current`. Both go through the existing panel setters, not the renderer, so every control stays live. Add one `Feature` in the `Learn` group.

- [ ] **Step 4: Run them and watch them pass**

- [ ] **Step 5: Register in the ui tier; run `pytest tests/test_tiers.py tests/test_ui_rail.py tests/test_ui_menus.py -q`**

- [ ] **Step 6: Verify on screen.** Apply one catalogued figure under `cocoa`, save a PNG, and **view it**: the view must look like a deliberate figure, and the fidelity note must be on screen.

- [ ] **Step 7: Commit**

---

## Task 7: The reference overlay

**Files:**
- Create: `piezo1/ui/reference_overlay.py`
- Modify: `piezo1/ui/gl_widget.py`, `piezo1/ui/feature_map.py`
- Test: `tests/test_ui_reference_overlay.py` (ui tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Produces: `ReferenceOverlay(QWidget)` child of the viewport, with `load(path: str) -> bool`, `set_opacity(value: float)`, `set_scale(value: float)`, `nudge(dx: int, dy: int)`, `flip()`, `clear()`, `fitted_rect() -> QRect`, and `loaded_path: str`.
- `fitted_rect` letterboxes: the image keeps its aspect ratio inside the viewport.

- [ ] **Step 1: Write the failing tests**

```python
def test_loading_an_image_reports_success_and_remembers_the_path(tmp_path)
def test_loading_something_that_is_not_an_image_returns_false(tmp_path)
def test_a_tall_image_is_letterboxed_not_stretched(window, tmp_path)
    # Review Focus 3: a 400x2000 image in an 800x600 viewport keeps its ratio
    # and fits inside: fitted_rect() is no taller than the viewport and the
    # width:height ratio matches the image's to within a pixel.
def test_a_wide_image_is_letterboxed_too(window, tmp_path)
def test_opacity_is_clamped_to_zero_and_one(window, tmp_path)
def test_nudging_moves_the_image_and_clear_forgets_it(window, tmp_path)
def test_nothing_is_copied_into_the_project(tmp_path)
    # After load(), no new file exists under DATA_DIR or the package directory.
```

Build the test images with `QImage` and save them to `tmp_path`.

- [ ] **Step 2: Run them and watch them fail**

- [ ] **Step 3: Implement `ReferenceOverlay`**

A transparent, mouse-transparent child of the viewport, painting the `QPixmap` at `fitted_rect()` offset by the nudge, through `painter.setOpacity`. `load` returns `False` when `QPixmap` cannot read the file. PDFs are out of scope for this task — the panel in Task 9's sibling UI tells the user to export a page as an image.

- [ ] **Step 4: Run them and watch them pass**

- [ ] **Step 5: Register in the ui tier**

- [ ] **Step 6: Verify on screen.** Load a figure-like PNG over a rendered structure under `cocoa` at 50 % and **view the PNG**: both must be visible at once and the image must not be stretched.

- [ ] **Step 7: Commit**

---

## Task 8: Reading a paper, and refusing to guess

**Files:**
- Create: `piezo1/papers/reader.py`
- Test: `tests/test_paper_reader.py` (quick tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Consumes: `piezo1.assistant.base.Backend` (`send(question, briefing) -> Reply`, `Reply.text`, `Reply.ok`); `piezo1.structure` entry catalogue for ID checking; `Structure` for residue checking.
- Produces:
  - `extract_text(path: str) -> str` — raises `PaperReadError` with the reason on a non-PDF, an encrypted PDF, or one with no text layer.
  - `PaperReadError(Exception)`
  - `READER_PROMPT: str` and `build_question(text: str) -> str`
  - `parse_reply(reply_text: str) -> dict` — raises `PaperReadError` on prose, truncated JSON, or missing required keys.
  - `verify(record: dict, known_ids: set[str], structure_for) -> tuple[dict, list[str]]` — returns the record with unverifiable parts removed, and the list of what was dropped and why.
  - `read_paper(path, backend, known_ids, structure_for) -> MachineReadPaper`
  - `MachineReadPaper(title, doi, figures, dropped, source_text_chars, status="machine_read")`

- [ ] **Step 1: Write the failing tests**

```python
# Review Focus 5 — refuse before sending anything
def test_a_file_that_is_not_a_pdf_is_refused_with_the_reason(tmp_path)
def test_an_encrypted_pdf_is_refused_with_the_reason(tmp_path)
def test_a_pdf_with_no_text_layer_is_refused_as_scanned(tmp_path)
def test_nothing_is_sent_to_the_backend_when_extraction_fails(tmp_path)
    # A recording backend must see zero calls.

# Review Focus 4 — a bad reply is one refusal, never a half record
def test_prose_instead_of_json_is_refused()
def test_truncated_json_is_refused()
def test_json_missing_a_required_key_is_refused()
def test_a_refusal_names_what_was_wrong()

# The guards that stop a library of fabrications
def test_a_pdb_id_the_app_does_not_hold_is_dropped_with_its_reason()
def test_a_residue_absent_from_that_structure_is_dropped_with_its_reason()
def test_a_doi_that_does_not_verify_is_left_out_not_invented()
def test_a_verified_record_keeps_the_passage_it_came_from()
def test_the_status_is_machine_read_never_recreated()
def test_a_number_the_paper_states_is_attributed_to_the_paper()
    # The record's wording names the paper as the source, not this project.
```

Use a stub `Backend` returning canned text; no network in this tier.

- [ ] **Step 2: Run them and watch them fail**

- [ ] **Step 3: Implement `piezo1/papers/reader.py`**

`extract_text` uses `pypdf` and raises `PaperReadError` with the specific reason for each of the three refusals, checking all of them **before** any backend call. `READER_PROMPT` asks for a single JSON object and names the required keys (`title`, `doi`, `figures[]` with `label`, `shows`, `pdb_id`, `residues`, `passage`). `parse_reply` finds the outermost JSON object, `json.loads` it, and raises `PaperReadError` naming the missing key or parse failure. `verify` drops any figure whose `pdb_id` is not in `known_ids`, drops residues absent from `structure_for(pdb_id)`, and clears a `doi` that does not match the DOI regex — each drop appended to the returned list with its reason. No DOI is ever constructed.

- [ ] **Step 4: Run them and watch them pass**

- [ ] **Step 5: Add `pypdf` to the project's dependency list and register the test file in the quick tier**

- [ ] **Step 6: Commit**

---

## Task 9: The drop panel and the library

**Files:**
- Create: `piezo1/papers/library.py`, `piezo1/ui/panels/paper_drop_panel.py`
- Modify: `piezo1/ui/panels_build.py`, `piezo1/ui/feature_map.py`
- Test: `tests/test_paper_library.py` (quick tier), `tests/test_ui_paper_drop.py` (ui tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Consumes: Task 8's `read_paper`, `MachineReadPaper`, `PaperReadError`; `piezo1.config.DATA_DIR`.
- Produces:
  - `Library(root: Path | None = None)` with `add(paper: MachineReadPaper) -> str`, `papers() -> list[MachineReadPaper]`, `get(key) -> MachineReadPaper`, `remove(key) -> None`; default root `DATA_DIR / "paper_library"`.
  - `PaperDropPanel(QWidget)` with `paper_added = pyqtSignal(str)`, `consent_check` (QCheckBox), `send_button`, `text_preview` (QPlainTextEdit), `library_list` (QListWidget), `warning_label`, and `accept_path(path: str) -> None`.

- [ ] **Step 1: Write the failing tests**

```python
# library
def test_a_paper_round_trips_through_the_library(tmp_path)
def test_the_library_defaults_under_data_dir_which_is_gitignored()
def test_two_papers_keep_separate_entries(tmp_path)
def test_removing_a_paper_removes_its_file(tmp_path)
def test_a_machine_read_paper_is_stored_as_machine_read(tmp_path)

# panel
def test_dropping_a_file_shows_the_text_before_sending_anything(window, tmp_path)
    # The backend must not have been called; text_preview is non-empty.
def test_nothing_is_sent_until_the_consent_box_is_ticked(window, tmp_path)
    # send_button is disabled while consent_check is unchecked.
def test_the_panel_warns_about_unpublished_and_confidential_material(window)
    # warning_label names manuscripts under review and grant applications.
def test_the_panel_says_the_text_goes_to_anthropic(window)
def test_a_refused_pdf_shows_its_reason_and_sends_nothing(window, tmp_path)
def test_a_dropped_pdf_is_not_copied_into_the_project(window, tmp_path)
def test_a_read_paper_appears_in_the_library_list(window, tmp_path)
```

- [ ] **Step 2: Run them and watch them fail**

- [ ] **Step 3: Implement the library and the panel**

`Library` writes one JSON file per paper under its root, named from a slug of the title plus a short hash; it creates the root on first write. The panel accepts a drop, calls `extract_text`, shows the text and the character count, and keeps `send_button` disabled until `consent_check` is ticked. `warning_label` carries the two statements the spec fixes: that the text goes to Anthropic's API, and that manuscripts under review, grant applications and collaborators' drafts do not belong here. A `PaperReadError` becomes a visible reason and no call.

- [ ] **Step 4: Run them and watch them pass**

- [ ] **Step 5: Register both files in their tiers; run `pytest tests/test_tiers.py tests/test_ui_rail.py tests/test_ui_menus.py -q`**

- [ ] **Step 6: Commit**

---

## Task 3b: Save the labelled view as an image

The spec's fifth goal — label a view and export the image for a talk —
has no home otherwise: the viewer has no save-image feature at all, only
a developer script. Labels are painted by a child widget of the
viewport, so `viewport.grab()` includes them while a GL framebuffer read
would not; that is the whole reason this is a task and not a one-liner.

**Files:**
- Modify: `piezo1/ui/main_window.py`, `piezo1/ui/feature_map.py`
- Test: `tests/test_ui_save_image.py` (ui tier)
- Modify: `tests/tiers.py`

**Interfaces:**
- Consumes: Task 2's painted annotations; `window.viewport`.
- Produces: `MainWindow.save_view_image(path: str, scale: int = 1) -> bool`.

- [ ] **Step 1: Write the failing tests**

```python
def test_it_writes_a_png_the_size_of_the_viewport(window, tmp_path)
def test_a_scale_of_two_writes_twice_the_pixels(window, tmp_path)
    # A talk slide needs more than screen resolution.
def test_the_labels_are_in_the_saved_image(window, tmp_path)
    # Save with no labels, save with a label set, and assert the two images
    # differ: a framebuffer grab would make them identical.
def test_an_unwritable_path_returns_false_rather_than_raising(window, tmp_path)
def test_the_feature_registry_lists_it(window)
```

- [ ] **Step 2: Run them and watch them fail**

- [ ] **Step 3: Implement `save_view_image`**

`viewport.grab()` for scale 1; for a larger scale, resize the pixmap with
`Qt.TransformationMode.SmoothTransformation` after grabbing. Return the
result of `QPixmap.save`. Add one `Feature` in the `Learn` group with
`where="menu"`.

- [ ] **Step 4: Run them and watch them pass**

- [ ] **Step 5: Register in the ui tier; run `pytest tests/test_tiers.py tests/test_ui_rail.py tests/test_ui_menus.py -q`**

- [ ] **Step 6: Commit**

---

## Closing checks

- [ ] Run `/opt/anaconda3/envs/piezo1/bin/python -m pytest --suite quick -q` — Expected: exit 0.
- [ ] Run `QT_QPA_PLATFORM=offscreen /opt/anaconda3/envs/piezo1/bin/python -m pytest --suite ui -q` — Expected: exit 0.
- [ ] Run `QT_QPA_PLATFORM=cocoa /opt/anaconda3/envs/piezo1/bin/python -m pytest --suite render -q` — Expected: exit 0.
- [ ] Run `/opt/anaconda3/envs/piezo1/bin/python -m ruff check piezo1/ui/labels.py piezo1/ui/paper_view.py piezo1/ui/reference_overlay.py piezo1/papers/reader.py piezo1/papers/library.py piezo1/ui/panels/label_panel.py piezo1/ui/panels/paper_drop_panel.py` — Expected: no errors in the new files.
- [ ] Confirm every new file is under 500 lines: `wc -l` on the list above.
- [ ] Update `INTERFACE.md` (or the repo's equivalent navigation map) with the new modules.
- [ ] Confirm `git status` shows no PDF, no figure image and no library file staged.
