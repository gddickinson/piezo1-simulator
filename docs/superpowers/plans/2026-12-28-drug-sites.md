# PIEZO1 Drug Sites Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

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

### Task 1: Resolve the curated Yoda1 site numbering and add the Jedi pivot

The whole validation rests on three residue numbers, and the spec (§4.2) records a suspected defect: `ligands.json` says Yoda1 site = `[1718, 2075, 2078]`, `"site_numbering": "human"`, cited `botellosmith2019`, while that paper's tryptophan scan is **A1718, A2091, A2094 in mouse**. Nothing else in this plan may be built until this is settled against the sequences.

**Files:**
- Create: `tests/test_drug_site_numbering.py`
- Modify: `piezo1/resources/ligands.json`, `scripts/ligand_table.py`, `scripts/build_ligands.py`
- Modify: `tests/tiers.py` (assign the new file to `quick`)

**Interfaces:**
- Consumes: `piezo1.core.ligands.load_ligands()`, `piezo1.core.sequence.human_sequence()`, `mouse_sequence()`, `mouse_to_human()`
- Produces: a verified `site_residues` / `site_numbering` pair for `yoda1`, and a new residue-level `site_residues` for `jedi1` and `jedi2`

- [ ] **Step 1: Write the failing test — every curated site residue must carry the identity its source states**

```python
def test_every_curated_site_residue_has_the_expected_wild_type():
    """A site residue number that does not carry its stated amino acid is
    either in the wrong numbering or from a different source than the
    citation says. Both have happened in this project."""
    human, mouse = human_sequence(), mouse_sequence()
    for lig in load_ligands().ligands:
        if not lig.site_residues:
            continue
        seq = human if lig.site_numbering == "human" else mouse
        for resi, expected in zip(lig.site_residues, lig.site_wild_type):
            assert seq[resi - 1] == expected, (
                f"{lig.name} {lig.site_numbering} {resi}: "
                f"source says {expected}, sequence has {seq[resi - 1]}")
```

```python
def test_the_yoda1_site_is_in_the_numbering_it_claims():
    """Botello-Smith 2019's tryptophan scan is mouse; Massa 2026's list is
    human. The curated set must match one of them, and say which."""
    yoda1 = {l.key: l for l in load_ligands().ligands}["yoda1"]
    seq = human_sequence() if yoda1.site_numbering == "human" else mouse_sequence()
    assert all(seq[r - 1] in "AVFR" for r in yoda1.site_residues)
    assert yoda1.site_citation in ("botellosmith2019", "massa2026")
```

```python
def test_the_jedi_pivot_is_converted_and_not_assumed():
    """Mouse L1342/L1345 are Ile/Lys in human. The assumed numbers are wrong,
    so the conversion must go through the alignment and land on Leu."""
    assert mouse_sequence()[1342 - 1] == "L"
    assert mouse_sequence()[1345 - 1] == "L"
    human_pivot = [mouse_to_human(1342), mouse_to_human(1345)]
    assert all(p is not None for p in human_pivot)
    assert [human_sequence()[p - 1] for p in human_pivot] == ["L", "L"]
    assert human_pivot != [1342, 1345], "no constant offset here"
    jedi = {l.key: l for l in load_ligands().ligands}["jedi1"]
    assert sorted(jedi.site_residues) == sorted(human_pivot)
    assert jedi.site_evidence == "mutagenesis"
```

- [ ] **Step 2: Run to verify it fails**

Run: `pytest tests/test_drug_site_numbering.py -v`
Expected: FAIL — `Ligand` has no attribute `site_wild_type`, and `jedi1.site_residues` is empty.

- [ ] **Step 3: Add `site_wild_type: tuple[str, ...]` to `Ligand` in `piezo1/core/ligands.py` and to the schema in `ligand_table.py`**

One letter per entry in `site_residues`, parallel to it — the identity the source states, so a numbering error is caught at load rather than becoming a measurement. Parallel lists have bitten this project before (`PoreSlice.lining`); assert equal length in `load_ligands`.

- [ ] **Step 4: Determine the true numbering of the Yoda1 set and correct `ligand_table.py`**

Check `[1718, 2075, 2078]` against both sequences. Record in `site_note` which source the set came from and what was verified. If the numbering label was wrong, correct it and **say so in `SESSION_LOG.md`** — a silently fixed number is the failure mode this project documents. Cite `massa2026` as a preprint, marked as such, if that is the source that matches.

- [ ] **Step 5: Add the Jedi pivot to `ligand_table.py`**

Mouse L1342/L1345 from Wang et al. 2018 (`wang2018jedi`, full text), converted with `mouse_to_human()`. `site_evidence` stays `mutagenesis`: all five pivot mutants lost both Jedi1- and Yoda1-evoked responses, which makes the pivot a shared node, not a Jedi binding pocket. Put that distinction in `site_note` — the spec (§4.3) is explicit that Wang et al. show the extracellular loops are *not* Jedi's binding site.

- [ ] **Step 6: Rebuild and verify**

Run: `python scripts/build_ligands.py && pytest tests/test_drug_site_numbering.py tests/test_ligands.py -v`
Expected: PASS, and the build's provenance gate still refuses a `bound_structure` claim.

- [ ] **Step 7: Assign the tier and run the quick suite**

Add `"test_drug_site_numbering.py"` to the `quick` tuple in `tests/tiers.py`.
Run: `make test-quick`
Expected: PASS, no file left out of the partition.

- [ ] **Step 8: Commit**

```bash
git add tests/test_drug_site_numbering.py tests/tiers.py piezo1/core/ligands.py \
        piezo1/resources/ligands.json scripts/ligand_table.py SESSION_LOG.md
git commit -m "Verify curated modulator site numbering against the sequences"
```

---

## Round 2 — Pre-register, before detection is run on the flattened states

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

## Round 3a — Does the detector find pockets at all? (amendment, 2026-12-28)

**Why this task exists.** The spec (§1, §6.1) asserts "Detection exists… Finding
cavities is solved. Assessing them is not." A controller probe measured that
claim and it is false at registry defaults. On 7WLT, `find_pockets` returns 30
pockets of volume **3128–7168 Å³** (median 4421) with **19–58 lining
residues**; **0 of 30** fall in the 300–1500 Å³ drug-sized band. On 7WLU the
top pockets reach 22,671 Å³. These are grooves and channels, not binding
sites.

A druggability score computed over such objects ranks surface topology — and
would still **pass** Task 3's calibration, because an analytic enclosed cavity
and a shallow patch separate on enclosure regardless. A sound calibration on a
useless instrument is exactly the failure `CLAUDE.md` warns of, so the
*detector* is calibrated here before the *scorer* is built on it.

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

### Task 3: `analysis/druggability.py`

**Amendment, 2026-12-28, from Task 3a's calibration.** Task 3a calibrated the
detector against four deposited complexes and measured three things this task
must obey:

- **Volume is reported, never scored.** At the two settings examined the
  200–3000 Å³ band separates nothing: at the chosen settings every pocket on
  every benchmark entry is inside it (15/15, 13/13, 32/32, 38/39), and at the
  registry default it rejects only oversized objects — including **two true
  binding sites**, 1HSG's at 4853 Å³ and 2RH1's at 3076 Å³. It is a blob
  filter, not a discriminator. `DruggabilityScore.volume` stays as a reported
  field; `components` must not contain a volume term.
- **Rank within the entry is a discriminator and may be used.** The true site
  ranks 1–2 of 13–39 on every benchmark entry.
- **The burial filter gets no credit.** Its value had no effect on recovery
  anywhere in 0–40, so this benchmark did not test it. No scoring term may rest
  on it, and no docstring may claim it contributes.
- **Detection settings travel with every score.** PIEZO1 is measured to
  fragment: 13.9 pockets per 100 residues against the benchmark's 5.9–8.8, and
  its median pocket volume is a property of `cluster_distance` rather than an
  independent cavity size. `components` carries the settings used, and the
  registry `cluster_distance` default is **not** changed (it feeds every
  existing pocket result and the claims registry).

Consume Task 3a's `chosen_settings()` rather than writing settings here.

**Files:**
- Create: `piezo1/analysis/druggability.py`
- Create: `tests/test_druggability.py`
- Create: `scripts/parameter_table_sites.py`
- Modify: `scripts/build_parameters.py`, `tests/calibration_register.py`, `tests/tiers.py` (`science`)

**Interfaces:**
- Consumes: `piezo1.analysis.pockets.Pocket`, `piezo1.core.structure.Structure`, `piezo1.analysis.measure.sasa()`
- Produces:
  - `@dataclass DruggabilityScore` with fields `pocket_index: int`, `volume: float`, `enclosure: float`, `hydrophobic_fraction: float`, `charged_fraction: float`, `polar_fraction: float`, `depth: float`, `n_lining: int`, `score: float`, `components: dict[str, float]`, `unavailable: tuple[str, ...]`
    — `components` carries one entry per scoring term plus `n_chains`, so a cross-protomer lining is visible in the output (Review Focus #4)
  - `druggability_score(pocket: Pocket, structure: Structure | None) -> DruggabilityScore`
  - `rank_pockets(pockets: list[Pocket], structure: Structure) -> list[DruggabilityScore]` — sorted descending by `score`
  - `calibration() -> dict` — the known-answer cases and what each returned

- [ ] **Step 1: Write the calibration test first — it must be able to say no**

```python
def test_an_analytic_enclosed_cavity_scores_high_and_a_surface_patch_does_not():
    """Known answers without any code here: a cavity of constructed volume
    fully enclosed by a shell, and a convex patch with nothing over it.
    If no input makes this say no, it is not a calibration."""
    cavity = _analytic_cavity(radius=6.0)      # built in the test, not imported
    patch = _analytic_surface_patch(radius=6.0)
    assert druggability_score(*cavity).score > 0.6
    assert druggability_score(*patch).score < 0.3

def test_enclosure_is_the_term_that_separates_them():
    """A single score hides which term carried it. The components must show
    that the separation is enclosure and not volume, since the two inputs
    were constructed at matched volume."""
    c, p = druggability_score(*_analytic_cavity(6.0)), druggability_score(*_analytic_surface_patch(6.0))
    assert abs(c.volume - p.volume) / c.volume < 0.25
    assert c.components["enclosure"] > 2 * p.components["enclosure"]
```

- [ ] **Step 1a: Write the failing test for a side-chain-free entry (Review Focus #3)**

```python
def test_hydrophobic_fraction_is_unavailable_without_side_chains(structure_11zc):
    """11ZC is the only open structure and carries N, CA, C, O only. A
    hydrophobic fraction computed from backbone atoms would be a number
    about the backbone dressed as one about the lining."""
    pockets = find_pockets(structure_11zc, max_pockets=3)
    s = druggability_score(pockets[0], structure_11zc)
    assert "hydrophobic_fraction" in s.unavailable
    assert s.hydrophobic_fraction != s.hydrophobic_fraction  # nan, not 0.0
```

- [ ] **Step 1c: Write the failing test for the degenerate pocket (Review Focus #2)**

```python
def test_a_pocket_with_no_lining_residues_is_refused_not_scored():
    """find_pockets can return a cluster whose lining is empty on a sparse
    entry. A scorer that divides by len(residues) returns a plausible number
    from nothing."""
    empty = Pocket(index=1, centers=np.zeros((1, 3)), radii=np.array([3.5]))
    with pytest.raises(ValueError, match="no lining"):
        druggability_score(empty, structure=None)
```

- [ ] **Step 1b: Write the firewall test**

```python
def test_the_geometric_scorer_cannot_read_the_curated_ligand_sites():
    """Recovering the Yoda1 pocket is only evidence if the scorer was never
    told where it is. Enforced in the source, the way test_martini counts its
    single construction site."""
    src = (PKG / "analysis" / "druggability.py").read_text()
    assert "ligands" not in src
    assert "yoda" not in src.lower()
    assert "1718" not in src
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/test_druggability.py -v`
Expected: FAIL with `ModuleNotFoundError: piezo1.analysis.druggability`

- [ ] **Step 3: Register the parameters in `scripts/parameter_table_sites.py`**

One entry per weighting term and threshold, each with unit, bounds, `kind="method"`, and citation `method_choice` with a `source_note` stating why that weight. Keys under a `sites.` prefix: `sites.weight_enclosure`, `sites.weight_volume`, `sites.weight_hydrophobic`, `sites.volume_reference`, `sites.min_lining_residues`, `sites.depth_probe_radius`. Import the table from `scripts/build_parameters.py` beside `parameter_table_tags.py`.

- [ ] **Step 4: Implement `druggability.py`**

Terms from the `Pocket` object and the structure's atoms only. `enclosure` reuses `pockets._buriedness`'s ray cast rather than a second implementation; `hydrophobic_fraction` uses the lining residue identities against a registered apolar set; `depth` is the distance from the pocket centre to the nearest point of the molecular surface. Combine with the registered weights, resolved at call time. Raise `ValueError("... no lining residues ...")` for the degenerate case. Record every term in `components` and every unavailable term in `unavailable`, carrying `nan` rather than a substituted zero.

Decide linear vs product combination **on the calibration set** and record which was chosen and why in the module docstring (spec §8).

- [ ] **Step 5: Run the tests, the audit and the calibration register**

Run: `pytest tests/test_druggability.py -v && python -m piezo1.parameter_audit && pytest tests/test_calibration.py -v`
Expected: PASS; audit clean; `test_every_checking_instrument_has_a_calibration` passes once `druggability.druggability_score`, `rank_pockets` and `calibration` are in `CALIBRATED`.

- [ ] **Step 6: Commit**

```bash
git add piezo1/analysis/druggability.py tests/test_druggability.py \
        scripts/parameter_table_sites.py scripts/build_parameters.py \
        piezo1/resources/parameters.json tests/calibration_register.py tests/tiers.py
git commit -m "Score pocket druggability from geometry, blind to the known sites"
```

---

## Round 4 — Where are the cavities, in all four states?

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
  - `random_pocket_null(survey: StateSurvey, n: int = 200, seed: int = 0, *, volume: float) -> np.ndarray`

This is the module allowed to read `ligands.json`; Task 3's is not.

- [ ] **Step 1: Write the failing test for the positive control**

```python
def test_the_yoda1_pocket_is_recovered_and_ranks_above_the_null():
    """The control that makes the ranking mean anything. Scored by a module
    that never saw ligands.json."""
    rec = {r.agent: r for r in recover_known_sites(survey_states(["7WLT"])[0])}
    yoda1 = rec["Yoda1"]
    assert yoda1.rank is not None, "the curated site is in no detected pocket"
    null = random_pocket_null(survey_states(["7WLT"])[0], volume=yoda1.volume)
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

## Notes on ordering

Tasks 1 and 2 may not be skipped or run after Task 4: the numbering must be settled before anything is built on it, and the pre-registration must provably precede the result it governs. Tasks 3 and 6 are independent of each other once 1 is done. Task 5 depends on 3 and 4. Tasks 7–9 depend on everything before them.
