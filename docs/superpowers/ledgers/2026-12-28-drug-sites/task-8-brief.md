> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 8 section after the line of dashes.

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

### Task 8: PIEZO2 selectivity and the ChEMBL check

Folded into one task: both are reads against the registry Task 7 produces, and neither is independently rejectable.

**Files:**
- Modify: `piezo1/analysis/drug_sites.py` (add `selectivity_report()`)
- Create: `tests/test_drug_site_selectivity.py`
- Modify: `tests/tiers.py` (`science`)

**Interfaces:**
- Produces: `selectivity_report(candidates: list[Candidate]) -> list[dict]` — per candidate, lining identity in PIEZO2 through the alignment, and the fraction of lining positions that differ

- [ ] **Step 1: Write the failing test**

```python
def test_a_candidate_in_the_pore_module_is_less_selective_than_one_in_the_blade():
    """The pore module is the conserved core (inner helix 0.905 identity to
    PIEZO2); the blade is not. A selectivity measure that does not reproduce
    that ordering is not measuring selectivity."""
    rep = {r["pocket_index"]: r for r in selectivity_report(assess("7WLT"))}
    ...
    assert pore_identity > blade_identity

def test_selectivity_is_mapped_through_an_alignment_and_not_by_residue_number():
    src = (PKG / "analysis" / "drug_sites.py").read_text()
    assert "homology_sites" in src or "map_positions" in src
```

- [ ] **Step 2: Run to verify it fails, implement, run to verify it passes**

Run: `pytest tests/test_drug_site_selectivity.py -v`

- [ ] **Step 3: Pull the modulator chemistry from ChEMBL and record what it constrains**

For each agent in `ligands.json` with a `chembl_id`, fetch the measured activities. Write the comparison into `docs/DRUG_SITES.md` (Task 9) as **context, not validation**: with two chemotypes and no bound structure, measured potency cannot discriminate between ranked pockets, and the document must say that rather than implying a correlation. If nothing is constrained, record that as the finding.

- [ ] **Step 4: Commit**

```bash
git add piezo1/analysis/drug_sites.py tests/test_drug_site_selectivity.py tests/tiers.py
git commit -m "Report candidate-site selectivity over PIEZO2 through the alignment"
```

---

## Round 9 — Surfaces and the write-up

