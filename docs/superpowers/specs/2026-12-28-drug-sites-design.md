# Design — drug-site identification and assessment for PIEZO1

**Date:** 2026-12-28
**Status:** approved by George, 2026-12-28
**Scope:** new `analysis/` modules, a CLI command, a report entry, Explore
exhibits, and a timed multi-round research project run through them.

---

## 1. Intent and the why

PIEZO1 is a mechanosensitive ion channel with real therapeutic interest and
almost no chemical matter: two activator chemotypes (Yoda/Dooku, Jedi), one
peptide inhibitor that is not even a pocket binder, and **no deposited
structure with any small-molecule modulator bound anywhere in the PDB**.

This project already measures the thing that makes a PIEZO1 site interesting:
not whether a cavity exists, but whether a cavity sits on the mechanical path
from the blade to the gate. The aim is therefore to take the pocket detection
that already exists and add the two assessments that do not — *can something
drug-like bind here*, and *would binding here change gating* — and then run a
research project that produces a ranked, provenance-stamped table of candidate
sites with the evidence level of each stated and not exceeded.

The output is **hypotheses for a bench group**, in the shape of CLAUDE.md's
variant-to-mechanism path with a ligand in place of a variant. It is not
validated drug discovery and the documents must say so.

### Why now

Three things converged:

1. `analysis/pockets.py` already detects cavities (alpha spheres, burial
   filter, Monte-Carlo union volumes, ray-cast buriedness). Nothing scores
   or ranks them.
2. Four gating states are deposited and in the catalogue (7WLT curved, 8IXN,
   8IXO intermediate-open, 7WLU flattened), with a working morph between them.
   State-dependent pocket detection is therefore available and has never been
   run.
3. The sibling project `medha_projects/snap-tag_sites` has already done the
   literature curation this would otherwise have to repeat, and it carries
   **a published, falsifiable prediction this project's own machinery can
   test** (§4.1).

### Success

- The known Yoda1 pocket is recovered by state-agnostic detection and ranks
  highly on both scorers *without either scorer having been told about it*.
- The F1715 modulation cavity is detected in flattened structures and not in
  curved ones, or its absence is reported as a failure of the detector.
- A ranked candidate table exists in which every row carries its evidence
  level, its state-dependence, its constraint, and what it must not be read
  as.
- Any of the above coming out negative is itself a recorded result.

---

## 2. Goals, non-goals, anti-goals

### Goals

- Score pocket **druggability** from geometry, calibrated against pockets
  whose answer is known independently.
- Score pocket **mechanical leverage** on the gating coordinate, using the
  elastic network and PRS machinery that already exists.
- Detect pockets **across the four gating states** and report which open,
  close or persist.
- Reproduce or refute the two published site claims that are residue-resolved.
- Report **selectivity over PIEZO2**, since a PIEZO1-selective site is worth
  far more than a conserved one, and PIEZO2 structures are in the catalogue.
- Keep the evidence grading honest, extending the existing
  `site_evidence_levels` vocabulary rather than inventing a second one.

### Non-goals

- Docking, pose prediction, or scoring a specific compound into a pocket. No
  docking engine is vendored and none will be. Where a pose is needed, the
  module reports what it would take and stops, in the idiom of
  `physics/martini.py`.
- Virtual screening or compound design.
- Free-energy calculation of binding.
- Any claim that a site *is* a binding site. The ceiling is "candidate".

### Anti-goals — ways this fails even if it runs

- **A ranked table with no negative control.** A druggability scorer that
  ranks every cavity on a 2500-residue trimer somewhere is useless; it must
  be shown to refuse things.
- **Recovering Yoda1 because it was told where Yoda1 is.** The geometric
  scorer must never read `ligands.json`. The comparison happens afterwards,
  in a separate module.
- **A beautiful 3-D pocket overlay that reads as a determined binding site.**
  Every drawn pocket already carries `pocket_controller`'s caveats; a drug
  site needs a stronger one.
- **Quietly inheriting a wrong residue number.** See §4.2 — there is already
  a suspected one.

---

## 3. Constraints

From `CLAUDE.md`, non-negotiable:

- **Every number registered.** New parameters go in
  `scripts/build_parameters.py` (likely a new `parameter_table_sites.py` at
  the length limit) with unit, bounds, kind, description and a citation that
  resolves in `references.json` or declares a sentinel *and says why*.
  `python -m piezo1.parameter_audit` stays clean.
- **Every checking instrument calibrated and registered.** Both scorers and
  the cross-check are public callables in `analysis/`, so each must appear in
  `CALIBRATED` in `tests/test_calibration.py` with a named test that drives it
  against a known answer, and the calibration must be able to fail.
- **Files under 500 lines**, structure-of-arrays, boolean-mask selections.
- **Dependency arrow:** `io → core → structure → physics → analysis`, with
  `render`/`ui` consuming. Nothing in `analysis/` may import from `ui/`.
- **Residue numbering never hard-coded across species.** Mouse↔human goes
  through `piezo1.core.sequence`; which numbering a file is in comes from
  `core.numbering_check.piezo1_numbering`, never from the registry.
- **Tiers:** every new test file assigned in `tests/tiers.py`, or
  `test_tiers.py` fails the suite.
- `docs/CONCLUSION.md`'s standing instruction bars a sixth variant GoF/LoF
  predictor on the 68-variant set. This project does not touch that question
  and must not be allowed to drift into it.

---

## 4. What the sibling project supplies

`medha_projects/snap-tag_sites/scripts/modulators.py` and its `CITATIONS.md`
are the literature baseline. Read before Round 1; imported as **facts with
citations**, never as code (that project depends on this one, not the
reverse — reversing it would make a cycle).

### 4.1 The falsifiable prediction

Verkest et al. 2025 (PMID 41402296) separate Yoda1's two actions and report
that **F1715 lines a cavity accessible only in the flattened conformation**.
Jiang et al. 2023 (PMID 38060566) independently report the Yoda1 site as
deeper with higher affinity in the open state.

This project detects pockets and holds all four states. So:

> **Pre-registered expectation:** a cavity contacting F1715 is detected in the
> flattened structure(s) and is absent or materially smaller in the curved
> one.

This is the best validation target available — a published structural claim,
made by somebody else, with a stated direction, testable by a detector that
knows nothing about it. It is written down **before** it is run (Round 2), and
a failure is reported as a limit of the detector, not quietly dropped.

### 4.2 The suspected numbering defect

`resources/ligands.json` records the Yoda1 site as residues **1718, 2075,
2078**, marked `"site_numbering": "human"`, cited to `botellosmith2019`.

The sibling project's reading of the same paper (CITATIONS ref 47) gives the
tryptophan-scan residues as **A1718, A2091, A2094 in mouse Piezo1**. Massa et
al. 2026 (preprint, human, built on 8YEZ) list the site as **V1714, F1715,
A1718, R1724, A2075, A2078, R2082**.

Two of our three numbers appear in the human list and one does not match the
mouse scan. Either the numbering label is wrong, the residue set is from a
different source than the citation says, or both are fine and the sources
differ. **Round 1 resolves this against the sequences before anything is built
on it** — this is exactly the class of defect the project keeps finding, and
the whole validation rests on these three numbers.

### 4.3 Jedi gets a residue anchor

`ligands.json` records Jedi1/2 with `mutagenesis` evidence and **no
residues**, noting none is specific enough. The sibling project's *full-text*
read of Wang et al. 2018 corrects its own earlier abstract-only reading: the
beam is **H1300–S1362** with **L1342/L1345** as the proposed pivot (mouse),
and all five pivot mutants lost **both** Jedi1- and Yoda1-evoked responses —
a shared node for chemical and mechanical activation.

That is a residue-level anchor and a second positive control. The mouse→human
conversion must go through `core.sequence`: the sibling project measured that
mouse L1342/L1345 are **Ile/Lys in human**, so the assumed numbers are wrong
and guessing them would place a site differently in each species and call it a
measurement.

### 4.4 Things that are not pockets

- **GsMTx4** partitions into the outer leaflet beside the channel rather than
  binding a pocket. It is a useful true negative for "is this agent's site a
  pocket at all".
- **Pore blockers** (ruthenium red, Gd³⁺) act on the axis and the
  extracellular cap — geometric, needing no residue.

---

## 5. Approaches considered

**(A) Geometry only — rank cavities by druggability and stop.**
The standard approach, cheap, easy to calibrate against known druggable sites.
Rejected as the whole answer: it is what fpocket already does, it would say
nothing a generic tool could not, and PIEZO1's interest is mechanical. Kept
as the *first* component, because it must rank blind.

**(B) Mechanics only — perturb the network and find leverage.**
The thing only this project can do. Rejected alone: a residue set with high
gating leverage need not be a cavity at all, and "leverage" with no pocket is
not a drug site. It would also have no independent calibration — every number
would come from the same elastic network.

**(C) Both, shape first, then mechanics, joined in a registry. — chosen.**
Shape ranks blind; mechanics is applied to what shape returns; the join
carries both plus state-dependence, constraint and evidence level. Chosen
because the two scorers fail independently, which is the only reason to
believe an agreement between them, and because the ordering is what keeps the
Yoda1 recovery from being circular.

**(D) Dock a compound library.** Rejected: no redistributable docking engine,
no bound structure to validate a pose against, and a pose this project cannot
check is precisely the confident-wrong-number failure mode its own
`hazards.py` is built around.

George chose (C) as stated, with shape first.

---

## 6. The design

### 6.1 `analysis/druggability.py` — can something bind here

Takes the `Pocket` objects `find_pockets` already returns; adds no detection.
Per pocket, from geometry alone:

- volume (the existing Monte-Carlo union, not the sphere sum),
- enclosure / buriedness (the existing ray cast),
- hydrophobic fraction of the lining,
- polar and charged balance,
- depth below the molecular surface,
- lining residue count.

Combined into one score whose weighting is **registered parameters**, not
literals. Reports the components beside the score, always, because a single
number hides which term carried it.

**Must not import `core.ligands` or read `ligands.json`.** A test enforces it,
in the idiom of `test_martini.py` counting its single construction site.

**Calibration** (must be able to fail): run on inputs whose answer is known
without any code here — an enclosed cavity of known volume constructed
analytically, a shallow convex surface patch as the true negative, and a
real enzyme active site from a downloaded entry as the positive. If no input
makes it say "no", it is not calibrated.

### 6.2 `analysis/site_mechanics.py` — would binding here do anything

For a pocket's lining residues, the elastic-network consequence of occupying
it. Reuses `physics/anm.py` and `analysis/allostery.py`; implements no
network of its own.

- **Gating-mode amplitude** at the lining residues, from the existing mode set.
- **PRS response at the gate** when the lining is perturbed — the statistic
  `constraint_mechanics.py` already uses, so it inherits that module's
  controls.
- **Position on the blade-to-gate route** — betweenness, and whether the
  lining lies on the path `path_controller` draws.
- **Stiffening response:** scale the springs among lining residues (the
  mechanical analogue of a wedge occupying the cavity) and measure the shift
  in the gating mode's overlap and in the predicted ΔA. This is the
  Botello-Smith "molecular wedge" model expressed in the machinery this
  project has.

**Controls, both required:**

- *Positive:* the Yoda1 pocket must score high.
- *Negative:* size-matched random surface pockets must not. Drawn as a
  distribution, not a single comparator, because one comparator is not a null.

A size-matched null is mandatory: larger pockets touch more residues and will
score higher on every graph statistic for reasons that have nothing to do with
gating.

### 6.3 `analysis/drug_sites.py` — the joint registry

One record per candidate, carrying:

- both scores with their components,
- **state-dependence**: detected / not detected / volume, in each of the four
  states, independently framed via `structure.frame`,
- **evolutionary constraint** over the lining, from `family_constraint`,
- **PIEZO2 comparison**: is the lining conserved in PIEZO2, mapped through a
  real alignment (`homology_sites`), never by residue number,
- **overlap with curated annotation**: functional residue groups, resolved
  lipids, known modulator sites,
- **`site_evidence`**, from the existing vocabulary, which a candidate may
  never exceed: a pocket found from geometry alone is `geometric`, full stop,
- **`not_this`**: what the row must not be read as, in the idiom
  `ui/exhibits.py` enforces.

A candidate whose numbering cannot be read is **refused**, not scored at
whatever sits at those numbers.

### 6.4 Surfaces

- **CLI `sites`** command (new `cli_sites.py` if `cli.py` is at the limit),
  dispatching through the shared `ANALYSES` registry like everything else.
- **Report entry** in a new `report_sites.py`, carrying the caveat.
- **Explore exhibits** in `exhibit_catalogue_structure.py` / its own module:
  the ranked table as a chart, the pocket drawn on the model through the
  existing `pocket_controller` control, the state-dependence as a grouped bar.
- **No new GUI controller unless a round proves one is needed** — pockets are
  already drawable, and a second drawing path would be a second answer.

### 6.5 Documentation

`docs/DRUG_SITES.md`, written in the idiom of `docs/FAMILY.md`: what was
asked, what was found, **what was refused and why**, and the ceiling on every
claim. Plus the standing updates — `INTERFACE.md`, `SESSION_LOG.md`,
`ROADMAP.md`, `docs/SCIENCE.md` if a parameter changed.

---

## 7. The research rounds

~20 minutes each, the repo's own cadence, each ending in a commit. Timed and
reported.

| Round | Question | Deliverable |
|---|---|---|
| **1** | Is the curated Yoda1 site numbering right? Does Jedi have an anchor? | Numbering resolved against sequences; `ligands.json` corrected or confirmed; Jedi pivot added with its citation. **Nothing built until this is settled.** |
| **2** | Pre-register the F1715 expectation (§4.1) | `docs/PREREGISTRATION_SITES.md`, committed on its own, before detection is run on the flattened states |
| **3** | Can a cavity be scored for druggability, and can the scorer say no? | `druggability.py` + calibration tests |
| **4** | Where are the cavities, in all four states? | Detection sweep; the F1715 test answered |
| **5** | Does the known site rank blind? | The positive control. If Yoda1 does not rank, that is the result |
| **6** | Does a pocket have mechanical leverage on the gate? | `site_mechanics.py` + size-matched null |
| **7** | Which pockets are state-dependent, and which way? | A pocket open only in the flattened/open state is a stabiliser candidate; closed-state-only is a blocker candidate |
| **8** | Is any candidate PIEZO1-selective? | Lining conservation vs PIEZO2 through alignment |
| **9** | Does known chemistry constrain anything? | ChEMBL pull on the modulators; measured potencies vs predicted leverage |
| **10** | The ranked table | `drug_sites.py`, CLI, report, exhibits |
| **11** | Write-up | `docs/DRUG_SITES.md` with the refusals in it |

Rounds may be reordered or cut; 1 and 2 may not be skipped or run after 4.

---

## 8. Left to the builder

- Whether the druggability terms combine linearly or as a product — decide on
  the calibration set, report which was chosen and why.
- The exact null construction for §6.2 (random surface pockets vs shuffled
  lining assignment) — whichever is shown to be the harder null.
- Whether `cli.py` has room for `sites` or needs a split.
- Figure set — follow `make_family_figures.py`'s rule that each panel carries
  the thing its number would otherwise be read without.

## 9. Calls made here, not by George

- Shape before mechanics, and the blind-ranking firewall between them (§6.1).
- Pre-registering the F1715 test rather than running it first (§4.1) — this
  project's own history is that an unregistered expectation becomes a
  cherry-pick.
- Using the sibling project as literature only, never as a dependency (§4).
- No docking (§5D).
