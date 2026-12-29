> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 5 section after the line of dashes.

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

### Task 5: The positive control

**Files:**
- Create: `piezo1/analysis/site_controls.py`
- Create: `tests/test_site_controls.py`
- Modify: `tests/tiers.py` (`science`), `tests/calibration_register.py`

**Interfaces:**
- Consumes: Task 4's `survey_states`, `pockets_contacting`; `piezo1.core.ligands.load_ligands()`
- Produces:
  - `@dataclass KnownSiteRecovery` with `agent: str`, `evidence: str`, `anchor_residues: tuple[int, ...]`, `rank: int | None`, `score: float | None`, `volume: float | None`, `note: str`
  - `recover_known_sites(survey: StateSurvey) -> list[KnownSiteRecovery]`
  - `random_pocket_null(survey: StateSurvey, n: int = 200, seed: int = 0) -> np.ndarray`

This is the module allowed to read `ligands.json`; Task 3's is not.

- [ ] **Step 1: Write the failing test for the positive control**

```python
def test_the_yoda1_pocket_is_recovered_and_ranks_above_the_null():
    """The control that makes the ranking mean anything. Scored by a module
    that never saw ligands.json."""
    rec = {r.agent: r for r in recover_known_sites(survey_states(["7WLT"])[0])}
    yoda1 = rec["Yoda1"]
    assert yoda1.rank is not None, "the curated site is in no detected pocket"
    null = random_pocket_null(survey_states(["7WLT"])[0])
    assert yoda1.score > np.percentile(null, 90)
```

- [ ] **Step 1a: Write the failing test for an agent with no anchor (Review Focus #5)**

```python
def test_an_agent_with_no_residue_anchor_reports_no_anchor_not_a_miss():
    """GsMTx4 partitions into the bilayer and has no pocket. An empty residue
    set compared against the pockets scores a perfect miss, which reads as a
    finding."""
    rec = {r.agent: r for r in recover_known_sites(survey_states(["7WLT"])[0])}
    g = rec["GsMTx4"]
    assert g.rank is None and g.score is None
    assert "no residue-level site" in g.note
```

- [ ] **Step 1b: Write the failing test for a cross-protomer lining (Review Focus #4)**

```python
def test_a_pocket_lining_two_protomers_is_scored_whole_not_halved(structure_7wlt):
    """PIEZO1's interesting cavities sit at protomer interfaces. A per-chain
    mean would halve the score of exactly the pockets that matter."""
    pockets = find_pockets(structure_7wlt, max_pockets=30)
    cross = [p for p in pockets if len(p.chains) > 1]
    assert cross, "no cross-chain pocket found — the test cannot fail"
    s = druggability_score(cross[0], structure_7wlt)
    assert s.n_lining == len(cross[0].residues) * len(cross[0].chains) or \
           s.components["n_chains"] == len(cross[0].chains)
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/test_site_controls.py -v`
Expected: FAIL — module missing.

- [ ] **Step 3: Implement `site_controls.py`**

`recover_known_sites` maps each curated agent's `site_residues` (converted to the entry's numbering through `core.sequence`, refused if `piezo1_numbering()` is `None`) onto the ranked pockets. An agent with no `site_residues` gets `rank=None` and the stated note. `random_pocket_null` draws volume-matched pockets from elsewhere on the structure, seeded.

- [ ] **Step 4: Run, and record the outcome either way**

Run: `pytest tests/test_site_controls.py -v`
Expected: PASS. **If Yoda1 does not rank, that is the result**: pin it with the measured rank and percentile, and `docs/DRUG_SITES.md` (Task 9) leads with it. Do not retune the weights to recover it — the weights were fixed in Task 3 against an independent calibration set, and refitting them here would make the recovery circular, which is the whole thing Task 3's firewall exists to prevent.

- [ ] **Step 5: Commit**

```bash
git add piezo1/analysis/site_controls.py tests/test_site_controls.py \
        tests/tiers.py tests/calibration_register.py
git commit -m "Test whether the known Yoda1 pocket ranks under a blind scorer"
```

---

## Round 6 — Does a pocket have mechanical leverage on the gate?

