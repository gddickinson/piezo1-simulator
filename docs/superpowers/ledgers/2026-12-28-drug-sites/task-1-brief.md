> **From the plan header.** Its Global Constraints bind this task. The
> rest is context for the whole plan, not work for this task: your
> requirements are the Task 1 section after the line of dashes.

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

