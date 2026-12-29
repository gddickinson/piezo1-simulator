> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 6 section after the line of dashes.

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

### Task 6: `analysis/site_mechanics.py`

**Files:**
- Create: `piezo1/analysis/site_mechanics.py`
- Create: `tests/test_site_mechanics.py`
- Modify: `scripts/parameter_table_sites.py`, `tests/calibration_register.py`, `tests/tiers.py` (`science`)

**Interfaces:**
- Consumes: `piezo1.physics.anm.ANM`, `ModeSet`; `piezo1.analysis.allostery.perturbation_response()`, `build_network()`, `path_betweenness()`; `piezo1.analysis.pore_regions.gate_mask()`
- Produces:
  - `@dataclass SiteMechanics` with `pocket_index: int`, `gating_amplitude: float`, `prs_gate_response: float`, `path_betweenness: float`, `stiffening_overlap_shift: float`, `null_percentile: float`, `components: dict[str, float]`
  - `site_mechanics(structure: Structure, pocket: Pocket, modes: ModeSet) -> SiteMechanics`
  - `size_matched_null(structure: Structure, pocket: Pocket, modes: ModeSet, n: int = 100, seed: int = 0) -> np.ndarray`
  - `calibration() -> dict`

- [ ] **Step 1: Write the calibration test — a planted lever and a true null**

```python
def test_a_pocket_on_the_gate_scores_above_a_pocket_on_the_blade_tip():
    """Known by construction: the gate's own lining is maximally coupled to
    the gate, the distal blade tip minimally. If these do not separate, the
    statistic is not measuring coupling."""
    gate = _pocket_from_residues(structure, gate_residues)
    tip = _pocket_from_residues(structure, blade_tip_residues)
    assert site_mechanics(structure, gate, modes).prs_gate_response > \
           site_mechanics(structure, tip, modes).prs_gate_response

def test_the_null_is_size_matched_because_bigger_pockets_touch_more_residues():
    """Every graph statistic grows with the number of residues touched, for
    reasons that have nothing to do with gating. An unmatched null is
    measured here to be the easier one, which is why it is not used."""
    pocket = find_pockets(structure, max_pockets=5)[0]
    matched = size_matched_null(structure, pocket, modes)
    unmatched = size_matched_null(structure, pocket, modes, match_size=False)
    assert matched.mean() > unmatched.mean()
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/test_site_mechanics.py -v`
Expected: FAIL — module missing.

- [ ] **Step 3: Register the mechanics parameters**

`sites.spring_scale_occupied` (the wedge's stiffening factor, `kind="method"`, `method_choice` with a `source_note` citing Botello-Smith's wedge model as the reason for the *form*, not the value), `sites.null_draws`, `sites.null_size_tolerance`, `sites.n_modes_mechanics`.

- [ ] **Step 4: Implement `site_mechanics.py`**

Reuses `physics.anm` and `analysis.allostery`; implements no network of its own. `stiffening_overlap_shift` scales the springs among lining residues by the registered factor, rebuilds the Hessian, and reports the change in the gating mode's overlap — the wedge model in this project's machinery. `size_matched_null` draws pockets of matched lining count, seeded, with `match_size=False` available so the test above can measure that the matched null is harder.

- [ ] **Step 5: Run and verify the register**

Run: `pytest tests/test_site_mechanics.py -v && python -m piezo1.parameter_audit && pytest tests/test_calibration.py -v`
Expected: PASS, audit clean.

- [ ] **Step 6: Commit**

```bash
git add piezo1/analysis/site_mechanics.py tests/test_site_mechanics.py \
        scripts/parameter_table_sites.py piezo1/resources/parameters.json \
        tests/calibration_register.py tests/tiers.py
git commit -m "Measure a pocket's mechanical leverage on the gating coordinate"
```

---

## Round 7 — The joint registry

