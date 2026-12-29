> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 2 section after the line of dashes.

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

### Task 2: The F1715 pre-registration, and the degenerate-pocket guard

Verkest et al. 2025 report that F1715 lines a cavity **accessible only in the flattened conformation**. This project detects pockets and holds all four states. The expectation is written down and committed on its own, before Task 4 runs detection — this project's history (`test_homology_structure.py`) is that an unregistered expectation becomes a cherry-pick.

**Files:**
- Create: `docs/PREREGISTRATION_SITES.md`
- Create: `tests/test_preregistration_sites.py`
- Modify: `tests/tiers.py` (`records` tier)

**Interfaces:**
- Produces: the frozen statement Task 4 is tested against; no code.

- [ ] **Step 1: Write `docs/PREREGISTRATION_SITES.md`**

In the idiom of `docs/PREREGISTRATION_ROUND48.md`. Must state, before any result:
- **The hypothesis:** a cavity contacting F1715 (human numbering, converted from the source via `core.sequence`) is detected in the flattened structure(s) 7WLU/11ZC and is absent or materially smaller in curved 7WLT.
- **The statistic:** detected volume in Å³ contacting the residue, by `find_pockets` at registry defaults.
- **The decision rule, fixed in advance:** what counts as "materially smaller", chosen now and not after seeing the numbers.
- **The confound, stated first:** 11ZC has no side chains and both flattened entries are lower resolution. A cavity can appear in a flattened structure because less is resolved there. The control is 7WLU vs 7WLT at matched coverage.
- **What a failure means:** that the detector cannot resolve a transient cavity, reported as a limit of the detector — *not* as a refutation of Verkest et al., which this project has no map to test.

- [ ] **Step 2: Write the test that the document cannot be softened**

```python
def test_the_preregistration_states_the_confound_before_the_hypothesis():
    text = (DOCS / "PREREGISTRATION_SITES.md").read_text()
    assert "11ZC" in text and "side chain" in text.lower()
    assert text.index("coverage") < text.index("## Result") if "## Result" in text else True

def test_the_preregistration_names_a_decision_rule_and_a_failure_meaning():
    text = (DOCS / "PREREGISTRATION_SITES.md").read_text().lower()
    assert "decision rule" in text
    assert "limit of the detector" in text
    assert "f1715" in text
```

- [ ] **Step 3: Run to verify they fail**

Run: `pytest tests/test_preregistration_sites.py -v`
Expected: FAIL — the document assertions are unmet until Step 1 is written. This task depends on no later module, so it passes on its own once the document exists.

- [ ] **Step 4: Assign tier, run, commit the document in its own commit**

Add to the `records` tuple in `tests/tiers.py`.

```bash
git add docs/PREREGISTRATION_SITES.md tests/test_preregistration_sites.py tests/tiers.py
git commit -m "Pre-register the F1715 flattening-dependent cavity test"
```

The commit is its own, before Task 4, so the registration provably precedes the result.

---

## Round 3 — Can a cavity be scored, and can the scorer say no?

