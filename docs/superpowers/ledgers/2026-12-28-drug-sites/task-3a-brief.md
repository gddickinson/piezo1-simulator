> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 3a section after the line of dashes.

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

### Task 3a: Calibrate the detector against a known ligand site

**Files:**
- Create: `piezo1/analysis/pocket_calibration.py`
- Create: `tests/test_pocket_calibration.py`
- Modify: `scripts/parameter_table_sites.py` (or create it here if Task 3 has not run), `tests/calibration_register.py`, `tests/tiers.py` (`science`)

**Interfaces:**
- Consumes: `piezo1.analysis.pockets.find_pockets`, `ligand_contact_residues`; `piezo1.io.fetch.fetch_pdb`
- Produces:
  - `BENCHMARK: tuple[tuple[str, str], ...]` — (PDB id, ligand chem-comp id) pairs, deposited complexes whose bound ligand marks a known drug-sized site
  - `@dataclass DetectorCalibration` with `entry: str`, `ligand: str`, `recovered: bool`, `rank: int | None`, `volume: float | None`, `ligand_volume: float`, `overlap: float`, `settings: dict`
  - `calibrate_detector(entry: str, ligand: str, **settings) -> DetectorCalibration`
  - `settings_scan(entry: str, ligand: str) -> list[DetectorCalibration]`
  - `piezo1_pocket_sizes(entries: Sequence[str]) -> dict[str, dict]` — the volume distribution per entry at chosen settings

- [ ] **Step 1: Write the failing test — the detector must recover a known ligand site at a plausible volume**

```python
def test_the_detector_recovers_a_known_ligand_pocket():
    """Known answer, independent of this project: a deposited complex whose
    ligand occupies a real drug-binding site. Detection run with the ligand
    excluded must return a pocket at the ligand's position."""
    cal = calibrate_detector(*BENCHMARK[0])
    assert cal.recovered, cal
    assert cal.rank is not None and cal.rank <= 5
    assert 200 <= cal.volume <= 3000, cal.volume

def test_the_recovered_pocket_actually_contains_the_ligand():
    """Rank alone is not recovery: the pocket must overlap the ligand's own
    atoms, or a pocket elsewhere on the protein would count."""
    cal = calibrate_detector(*BENCHMARK[0])
    assert cal.overlap >= 0.5, cal.overlap
```

- [ ] **Step 1a: Write the failing test that the calibration can say no**

```python
def test_absurd_settings_fail_to_recover_the_site():
    """A calibration with no failing input asserts nothing. Settings that
    cannot work must be reported as not recovering, not silently rescored."""
    cal = calibrate_detector(*BENCHMARK[0], r_min=0.5, r_max=0.9)
    assert not cal.recovered
```

- [ ] **Step 1b: Write the measurement test for PIEZO1 itself**

```python
def test_piezo1_pocket_sizes_are_reported_against_the_drug_sized_band(curved_structure):
    """The finding, whichever way it falls: how many PIEZO1 cavities are
    drug-sized at settings the detector was shown to work at."""
    sizes = piezo1_pocket_sizes(["7WLT"])["7WLT"]
    assert "n_drug_sized" in sizes and "median_volume" in sizes
    assert sizes["settings"]  # the settings used are recorded with the result
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/test_pocket_calibration.py -v`
Expected: FAIL with `ModuleNotFoundError: piezo1.analysis.pocket_calibration`

- [ ] **Step 3: Choose and fetch the benchmark complexes**

Pick 2–3 deposited protein–ligand complexes with unambiguous drug-sized sites,
fetched through `piezo1.io.fetch.fetch_pdb` so they land in the normal cache
and are regenerable. State in the module docstring **why each was chosen** and
that none is a PIEZO — the point is an answer this project cannot influence.
Record the ligand chem-comp ids in `BENCHMARK`.

- [ ] **Step 4: Implement `pocket_calibration.py`**

`calibrate_detector` runs `find_pockets` with the ligand excluded (it already
excludes HETATM by default), then measures overlap between the top pockets and
the ligand's own atom positions. `overlap` is the fraction of ligand heavy
atoms falling inside any alpha sphere of the pocket. Any setting the scan
varies must be a **registered parameter** or an explicit argument — no literals.

- [ ] **Step 5: Run the scan, and report what PIEZO1 needs**

Run: `pytest tests/test_pocket_calibration.py -v`

Record in the report: the settings at which the benchmark recovers, and the
PIEZO1 volume distribution at those same settings. **If PIEZO1 still yields no
drug-sized cavity, that is the result** — it goes in `docs/DRUG_SITES.md` as a
finding about PIEZO1 rather than a failure of the task, and Tasks 3–5 proceed
on the largest-pocket objects with that caveat attached to every score.

- [ ] **Step 6: Register in `CALIBRATED`, assign the tier, commit**

```bash
git add piezo1/analysis/pocket_calibration.py tests/test_pocket_calibration.py         scripts/parameter_table_sites.py piezo1/resources/parameters.json         tests/calibration_register.py tests/tiers.py
git commit -m "Calibrate the cavity detector against a known ligand site"
```

---

## Round 3 — Can a cavity be scored, and can the scorer say no?

