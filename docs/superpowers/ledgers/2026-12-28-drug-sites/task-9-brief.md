> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 9 section after the line of dashes.

# PIEZO1 Drug Sites Implementation Plan

**Goal:** Identify and assess candidate small-molecule binding sites on PIEZO1 by scoring existing pocket detection for druggability (shape, blind) and then for mechanical leverage on the gating coordinate, joined into one provenance-stamped registry.

**Architecture:** Three new `analysis/` modules layered on machinery that already exists. `druggability.py` scores the `Pocket` objects `find_pockets` returns, from geometry only, and is firewalled from `core.ligands` so that recovering the known Yoda1 pocket is not circular. `site_mechanics.py` applies the elastic network (`physics.anm`) and PRS (`analysis.allostery`) to a pocket's lining, against a size-matched null. `drug_sites.py` joins the two with state-dependence across the four deposited gating states, evolutionary constraint, PIEZO2 conservation, and an evidence level a candidate may never exceed.

**Tech Stack:** Python 3.11, numpy (structure-of-arrays), scipy (`cKDTree`, `Delaunay`), pytest. No new dependencies. No docking engine.

**Spec:** `docs/superpowers/specs/2026-12-28-drug-sites-design.md`

## Global Constraints

- **Environment:** `source "$(conda info --base)/etc/profile.d/conda.sh" && conda activate piezo1` before any command.
- **Every number a calculation depends on is a registered parameter.** Declared in a new `scripts/parameter_table_sites.py` with unit, bounds, kind (`physical`/`empirical`/`method`/`convention`), description and a citation that resolves in `references.json` or is one of the sentinels (`method_choice`, `measured_here`, `derived`, `convention`, `unverified`) **with a stated `source_note` reason**. Rebuild with `python scripts/build_parameters.py`. Consume as `_P.value("key")` resolved **at call time**, never as a literal or an import-time default.
- **`python -m piezo1.parameter_audit` must stay clean.** It scans `physics/`, `structure/` and `analysis/`.
- **Every public callable in a checking module is registered in `CALIBRATED`** in `tests/calibration_register.py`, mapped to a test that drives it against an independently known answer, and that calibration must be able to fail.
- **Files stay under 500 lines.** Split before exceeding.
- **Dependency arrow:** `io → core → structure → physics → analysis`; `render`/`ui` consume. Nothing in `analysis/` imports from `ui/` or `render/`.
- **Residue numbering:** mouse↔human only through `piezo1.core.sequence.mouse_to_human()` / `human_to_mouse()`; which numbering a file is in only through `piezo1.core.numbering_check.piezo1_numbering()`, which returns `None` as a **refusal, never a default to human**.
- **Units:** Angstrom for coordinates, Å³ for volumes, nm for reported dome geometry, k_BT for energies.
- **Every new test file is assigned a tier** in `tests/tiers.py`, or `tests/test_tiers.py` fails the suite.
- **Per-round checklist** (from `ROADMAP.md`): full suite green, GUI smoke test, no file over 500 lines, update `INTERFACE.md` / `SESSION_LOG.md` / `ROADMAP.md` / `docs/SCIENCE.md` if a parameter changed, commit with *why*.
- **Commit trailer:** `Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>`
- **Ceiling on every claim:** "candidate site". No row, figure, docstring or document may state that a pocket *is* a binding site.

## Review Focus

Input classes the spec implies that no task's own happy-path tests exercise. Each has its test added to the owning task.

1. **A structure whose numbering cannot be read** (PIEZO2, PEZO-1, dPIEZO, 6LQI) reaching `drug_sites.assess()` — must be **refused** with the reason, never scored against whatever sits at PIEZO1's numbers. *(Task 7, Step 1a)*
2. **A pocket with zero lining residues or a single alpha sphere** — degenerate output of `find_pockets` on a sparse or low-resolution entry; scorers must return a defined value or refuse, never divide by zero into a plausible number. *(Task 3, Step 1c)*
3. **An entry deposited without side chains** — 11ZC, the only open structure, carries N, CA, C, O only. Hydrophobic fraction and side-chain reach are undefined there; must be reported as unavailable, not computed from backbone atoms. *(Task 3, Step 1a)*
4. **A pocket lining spanning two protomers** — PIEZO1's interesting cavities are at interfaces, and a per-protomer mean would halve the score. Must be handled explicitly and tested on a real cross-chain pocket. *(Task 5, Step 1a)*
5. **`ligands.json` with no residue-level site for an agent** (Jedi1/2 today, Yoda2, GsMTx4) — the positive-control comparison must report "no anchor" rather than silently comparing against an empty residue set and scoring a perfect miss. *(Task 6, Step 1a)*

---

## Round 1 — Settle the numbering before anything is built on it

---

### Task 9: CLI, report entry, exhibits, and `docs/DRUG_SITES.md`

**Files:**
- Create: `piezo1/cli_sites.py`, `piezo1/analysis/report_sites.py`, `docs/DRUG_SITES.md`
- Modify: `piezo1/cli.py` (register the subparser), `piezo1/analysis/report.py` (`ANALYSES["sites"]`), `piezo1/ui/exhibit_catalogue.py`, `piezo1/ui/menus.py`, `piezo1/ui/exhibit_plots.py`
- Create: `tests/test_drug_sites_surfaces.py`
- Modify: `tests/tiers.py` (`ui`), `INTERFACE.md`, `SESSION_LOG.md`, `ROADMAP.md`

**Interfaces:**
- Consumes: Task 7's `assess()`
- Produces: `cmd_sites()`, `add_sites_parser()`, `analysis_sites()`

- [ ] **Step 1: Write the failing tests**

```python
def test_every_analysis_in_the_registry_has_a_gui_entry_point():
    """The existing guard in test_ui_shell, which `sites` must satisfy."""
    assert "sites" in ANALYSES

def test_the_sites_analysis_carries_its_caveat_in_the_first_sentence():
    """A ranked table of drug sites is the most over-readable thing this
    project can produce."""
    assert "candidate" in CAVEATS["sites"].lower()
    assert "no bound structure" in CAVEATS["sites"].lower()

def test_the_document_states_the_refusals_and_the_ceiling():
    text = (DOCS / "DRUG_SITES.md").read_text().lower()
    assert "no piezo structure with" in text
    assert "candidate" in text
    assert "docking" in text          # the refusal, stated
```

- [ ] **Step 2: Run to verify they fail, then implement all three surfaces**

`cli_sites.py` in the idiom of `cli_homology.py`, printing the cost before it starts. `report_sites.py` in the idiom of `report_tags.py`, carrying the caveat. Exhibits draw **from the result already in the window** and press the existing `pocket_controller` control rather than adding a second drawing path (spec §6.4).

- [ ] **Step 3: Write `docs/DRUG_SITES.md`**

In the idiom of `docs/FAMILY.md`: what was asked, what the numbers are, **what was refused and why** (no docking, no pose, no bound structure anywhere, GsMTx4 is not a pocket, Jedi has a shared node and not a binding site), and the ceiling on every claim. Lead with whichever control came out worst.

- [ ] **Step 4: Run the full suite, the GUI smoke test, and the size check**

Run: `make test && python scripts/screenshot_app.py && make sizes`
Expected: PASS; no file over 500 lines.

- [ ] **Step 5: Update the standing documents and commit**

```bash
git add piezo1/cli_sites.py piezo1/cli.py piezo1/analysis/report_sites.py \
        piezo1/analysis/report.py piezo1/ui/ docs/DRUG_SITES.md \
        tests/test_drug_sites_surfaces.py tests/tiers.py \
        INTERFACE.md SESSION_LOG.md ROADMAP.md
git commit -m "Surface the candidate-site registry in the CLI, reports and Explore"
```

---

