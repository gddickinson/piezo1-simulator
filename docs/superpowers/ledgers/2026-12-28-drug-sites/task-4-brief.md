> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 4 section after the line of dashes.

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

### Task 4: The state sweep, and the pre-registered F1715 answer

**Amendment, 2026-12-28 — five things routed here from Tasks 2, 3a and 3.**
Items 1 and 2 happen **before any detection is run**, because this is the task
that answers a pre-registered question and the document must be correct before
its answer exists.

1. **Correct `docs/PREREGISTRATION_SITES.md` §6 first.** It calls "Not
   supported" the firmer direction on the grounds that no cavity appears even
   with the ring absent — but §5.2 also reaches Not supported through the
   control failing, pairing ambiguity, or too few evaluable protomers, and none
   of those says anything about a cavity. Qualify it: the firmness holds only
   when Not supported comes from **clause 1** failing. One sentence; change no
   frozen constant; add a mutation for it.
2. **Make the `confounded` tag executable.** §5.3's condition — a supported
   verdict takes `confounded` whenever the flattened entry does not model
   residue 1715's complete side chain in the protomers the verdict rests on —
   is currently pinned only by prose plus a separate coordinate test. Assert it
   **from coordinates** at the point the tag is applied. (7WLT models all 11
   atoms at 1715; 7WLU models 5 — N, CA, C, O, CB — in all three protomers.)
3. **Implement the control's three outcomes in their stated order**: `fail` on
   the permissive contact reading, then `uninformative` on a strict
   side-chain reading, then `pass` as the remainder, reporting **both readings**
   per entry and protomer. Computing `fail` and `uninformative` independently
   can contradict (a large permissive |d| with no strict contact), which is why
   the order exists — pin it with a test.
4. **Both controls must pass before the F1715 verdict is recorded**: the
   coverage control **and** a percolation control. At registry defaults every
   7WLT pocket is 3128–7168 Å³ with 19–58 lining residues, so a "cavity"
   there may be a percolating groove.
5. **Detection settings:** consume `pocket_calibration.chosen_settings()` via
   `druggability.chosen_detection_settings()`, which now reads a stored file
   and **raises** if absent. Call `precompute_chosen_settings()` explicitly, off
   any UI thread, or pass `settings` through. Do not let a default path scan.

Carry forward from Task 3: `rank_pockets` ranks **ordinary-sized pockets at
saturated enclosure** on 7WLT and does **not** beat the detector's own order,
so rank 1 is not a site. Use the detector's own rank as the shape baseline and
report the score beside it rather than in place of it.

**Files:**
- Create: `piezo1/analysis/site_survey.py`
- Create: `tests/test_site_survey.py`
- Modify: `docs/PREREGISTRATION_SITES.md` (append the Result section), `tests/tiers.py` (`science`)

**Interfaces:**
- Consumes: Task 3's `rank_pockets`, `piezo1.structure.frame.standardise()`, `piezo1.io.registry.load_registry()`
- Produces:
  - `STATES: tuple[str, ...]` = `("7WLT", "8IXN", "8IXO", "7WLU")` — curved, intermediate, intermediate-open, flattened
  - `@dataclass StateSurvey` with `entry: str`, `state: str`, `scores: list[DruggabilityScore]`, `coverage: int` (resolved residues), `has_side_chains: bool`
  - `survey_states(entries: Sequence[str] = STATES) -> list[StateSurvey]`
  - `pockets_contacting(survey: StateSurvey, residues: Sequence[int]) -> list[DruggabilityScore]`

- [ ] **Step 1: Write the failing test for the pre-registered expectation**

```python
def test_the_f1715_cavity_is_detected_in_the_flattened_state_and_not_the_curved():
    """The pre-registered test (docs/PREREGISTRATION_SITES.md). A failure is
    a limit of the detector and is reported as one."""
    curved, flat = survey_states(["7WLT"])[0], survey_states(["7WLU"])[0]
    resi = [_f1715_in(s) for s in (curved, flat)]
    v_curved = sum(p.volume for p in pockets_contacting(curved, [resi[0]]))
    v_flat = sum(p.volume for p in pockets_contacting(flat, [resi[1]]))
    assert v_flat > v_curved

def test_the_coverage_control_is_reported_beside_the_result():
    """A cavity can appear in a flattened structure because less is resolved
    there. The comparison is worthless without the coverage beside it."""
    s = survey_states(["7WLT", "7WLU"])
    assert all(x.coverage > 0 for x in s)
    assert abs(s[0].coverage - s[1].coverage) / s[0].coverage < 0.5
```

- [ ] **Step 2: Run to verify it fails**

Run: `pytest tests/test_site_survey.py -v`
Expected: FAIL — module missing.

- [ ] **Step 3: Implement `site_survey.py`**

Each entry loaded through the registry, **framed canonically** via `structure.frame.standardise()` so the four states are comparable, then `find_pockets` + `rank_pockets`. `has_side_chains` is measured from the atom names present, not read from the registry. F1715 is located by `piezo1_numbering()` then `core.sequence`, never assumed.

- [ ] **Step 4: Run, and record the answer in the pre-registration document whichever way it comes out**

Run: `pytest tests/test_site_survey.py -v`

Append a `## Result` section to `docs/PREREGISTRATION_SITES.md` with the measured volumes and the coverage beside them. **If the expectation fails, the test is changed to pin the failure** (`assert v_flat <= v_curved`, with the reason) and the document says the detector cannot resolve a transient cavity. Do not alter the detector to make the prediction come true.

- [ ] **Step 5: Commit**

```bash
git add piezo1/analysis/site_survey.py tests/test_site_survey.py \
        docs/PREREGISTRATION_SITES.md tests/tiers.py tests/calibration_register.py
git commit -m "Detect cavities across the four gating states; answer the F1715 test"
```

---

## Round 5 — Does the known site rank blind?

