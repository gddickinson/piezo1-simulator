> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 7 section after the line of dashes.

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

### Task 7: `analysis/drug_sites.py`

**Files:**
- Create: `piezo1/analysis/drug_sites.py`
- Create: `tests/test_drug_sites.py`
- Modify: `tests/calibration_register.py`, `tests/tiers.py` (`science`)

**Interfaces:**
- Consumes: Tasks 3–6; `piezo1.analysis.family_constraint.constraint_on_structure()`, `piezo1.analysis.homology_sites.map_positions()`, `piezo1.core.annotations.load_annotations()`, `piezo1.analysis.pockets.ligand_contact_residues()`
- Produces:
  - `@dataclass Candidate` with `rank: int`, `pocket_index: int`, `entry: str`, `residues: tuple[int, ...]`, `numbering: str`, `druggability: DruggabilityScore`, `mechanics: SiteMechanics`, `state_volumes: dict[str, float]`, `constraint: float | None`, `piezo2_conserved: float | None`, `annotation_overlap: tuple[str, ...]`, `site_evidence: str`, `not_this: str`
  - `@dataclass Refusal` with `entry: str`, `reason: str`
  - `assess(entry: str = "7WLT", top: int = 10) -> list[Candidate] | Refusal`
  - `EVIDENCE_CEILING: str` = `"geometric"`

- [ ] **Step 1a: Write the failing test for an unreadable numbering (Review Focus #1)**

```python
@pytest.mark.parametrize("entry", ["6KG7", "9W7X", "6LQI"])
def test_an_entry_whose_numbering_cannot_be_read_is_refused(entry):
    """PIEZO2, dPIEZO and 6LQI's splice numbering. Scoring these against
    PIEZO1's curated annotation would land on real, wrong residues — the
    defect class this project keeps finding."""
    result = assess(entry)
    assert isinstance(result, Refusal)
    assert "numbering" in result.reason
```

- [ ] **Step 1: Write the failing tests for the ceiling and the required caveat**

```python
def test_no_candidate_may_exceed_the_geometric_evidence_level():
    """A pocket found from geometry alone is `geometric`, full stop. The
    ceiling is what stops a ranked table reading as a set of binding sites."""
    for c in assess("7WLT"):
        assert c.site_evidence == EVIDENCE_CEILING

def test_every_candidate_carries_what_it_must_not_be_read_as():
    """The rule exhibits.py already enforces: a picture is more persuasive
    than the number behind it."""
    for c in assess("7WLT"):
        assert c.not_this and len(c.not_this) > 40

def test_an_unscored_residue_is_none_and_never_zero():
    """Blade coverage is worst exactly where low constraint is the claim. A
    coverage hole must not be readable as a finding."""
    cs = [c.constraint for c in assess("7WLT")]
    assert all(c is None or 0.0 <= c <= 1.0 for c in cs)
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/test_drug_sites.py -v`
Expected: FAIL — module missing.

- [ ] **Step 3: Implement `drug_sites.py`**

`assess` asks `piezo1_numbering()` first and returns a `Refusal` on `None`. Joins the two scores, the state volumes from Task 4, constraint from `family_constraint`, PIEZO2 lining conservation through `homology_sites`'s alignment (never by residue number), and the overlap with curated functional groups and resolved lipids. `site_evidence` is hard-set to `EVIDENCE_CEILING`; `not_this` is per-candidate prose naming what that row must not be read as.

- [ ] **Step 4: Run, audit, register, commit**

Run: `pytest tests/test_drug_sites.py -v && python -m piezo1.parameter_audit`

```bash
git add piezo1/analysis/drug_sites.py tests/test_drug_sites.py \
        tests/calibration_register.py tests/tiers.py
git commit -m "Join shape, mechanics, state and constraint into a candidate registry"
```

---

## Round 8 — Selectivity, and what known chemistry constrains

