> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 3 section after the line of dashes.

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

