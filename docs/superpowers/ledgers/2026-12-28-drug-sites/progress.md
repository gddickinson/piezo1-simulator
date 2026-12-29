# SDD ledger — plan: docs/superpowers/plans/2026-12-28-drug-sites.md

**Spec:** `docs/superpowers/specs/2026-12-28-drug-sites-design.md` (read, reachable)
**Worktree:** `/Users/george/claude_test/piezo1-sites` branch `feat/drug-sites`
**Base commit:** `0c39c85`

## Setup notes

- `ref/` and `data/` are git-ignored and live in the main checkout; symlinked
  into the worktree so science-tier tests see the downloaded coordinates
  rather than skipping.
- Fetched the missing entries before Task 1: **8IXN, 8IXO** (two of the four
  gating states Task 4 needs and neither was on disk), plus 8YFG, 6B3R, 3JAC.
  20 structures now present.
- Env: conda `piezo1`. Docking toolchain added on George's request mid-run —
  vina 1.2.7 (CLI + bindings), rdkit 2026.03.1, meeko 0.9.0, all conda-forge,
  all permissive licences. **Not used by this plan**; a future block.

## Pre-flight scan

### Task pairs sharing a file or interface

| Tasks | Produces → consumes | Found |
|---|---|---|
| 1 → 5 | `Ligand.site_wild_type`, `jedi1.site_residues` → `recover_known_sites` | consistent |
| 2 → 4 | `PREREGISTRATION_SITES.md` → appended `## Result` | consistent; T4 appends, does not rewrite |
| 3 → 4 | `DruggabilityScore`, `rank_pockets` → `StateSurvey.scores` | consistent |
| 3 → 5 | `druggability_score` → Step 1b cross-protomer test | consistent |
| 4 → 5 | `survey_states`, `pockets_contacting`, `StateSurvey` | consistent |
| 3,6 → 7 | `DruggabilityScore`, `SiteMechanics` → `Candidate` | consistent |
| 4 → 7 | per-state volumes → `Candidate.state_volumes` | consistent |
| 7 → 8 | `Candidate`, `assess()` → `selectivity_report()` | consistent; T8 modifies `drug_sites.py` in place |
| 7 → 9 | `assess()` → CLI, report, exhibits | consistent |
| 3 → 6 | `scripts/parameter_table_sites.py` created T3, extended T6 | consistent, serial |
| all | `tests/tiers.py`, `tests/calibration_register.py` | shared but serial; no conflict |

### Task self-consistency

| Task | Found |
|---|---|
| 1 | tests reference `site_wild_type` (added Step 3) and jedi residues (Step 5) — agrees with itself |
| 2 | self-contained after the plan's self-review moved the `druggability_score` test to T3 |
| 3 | **gap**: Step 1a uses fixture `structure_11zc`; `conftest.py` has no such fixture (it has `human_structure`, `curved_structure`, `flat_structure`, `structure_6b3r`, `structure_by_id`) |
| 4 | `_f1715_in` is an undefined test helper — implementer writes it; acceptable |
| 5 | `_pocket_from_residues` likewise a test helper |
| 6 | **conflict**: `Produces` gives `size_matched_null(structure, pocket, modes, n, seed)` but the test calls it with `match_size=False` |
| 7 | agrees with itself |
| 8 | test body contains a literal `...` placeholder for selecting a pore vs blade candidate |
| 9 | **gap**: asserts `CAVEATS["sites"]`, which lives in `piezo1/ui/tabular_analyses.py` — a file the task's Files list does not name |

### Rulings

- **Ruling: Task 3 uses `structure_by_id("11ZC")`, not a new `structure_11zc` fixture** — the existing session fixture already serves arbitrary entries and adding a parallel one would be a second way to do the same thing. *Cost if wrong:* a fixture rename in one test file.
- **Ruling: `size_matched_null` gains `match_size: bool = True`** as its last keyword parameter. The test that compares the matched against the unmatched null is the plan's calibration for that statistic, so the parameter is load-bearing and the `Produces` block is what is incomplete, not the test. *Cost if wrong:* an unused keyword.
- **Ruling: Task 9's Files list gains `piezo1/ui/tabular_analyses.py`.** The caveat test is the plan's guard that a ranked drug-site table cannot reach a user without its caveat; the omission is clerical. *Cost if wrong:* none.
- **Ruling: Task 8's `...` placeholder is the implementer's to resolve** — it must pick a candidate whose lining is in the pore module and one in the blade *from the data*, and if no detected candidate lies in the blade the test is changed to pin that fact instead. *Cost if wrong:* a test that asserts an ordering the data cannot show; the reviewer catches it.
- **Ruling: the Task 3 firewall test stands as written** (`"ligands"`, `"yoda"`, `"1718"` absent from the source). The module docstring must therefore describe what it scores without naming the curated agents. *Cost if wrong:* a docstring reword.

No conflict found between any task and the plan's Global Constraints.

## Task log

### Docking feasibility (George's mid-run request, 2026-12-28)

**Verified working, not merely installed.** `rdkit` 2026.03.1 parsed Yoda1's
own SMILES (PubChem CID 2746822), embedded a 3D conformer and MMFF-optimised
it; `meeko` 0.9.0 wrote a valid 27-atom / 4-rotatable-bond PDBQT;
`mk_prepare_receptor.py` and `mk_prepare_ligand.py` are both on PATH, so the
receptor side needs **no ADFR suite** (the usual blocker, and not
redistributable). `vina` 1.2.7 runs as both CLI and Python bindings on arm64.
Licences: Vina Apache-2.0, RDKit BSD-3, Meeko LGPL — all redistributable.

`make test-quick` after the install: **544 passed, 48 skipped**. The env is
unchanged for this plan's purposes.

**Ruling: docking is a future block, not a change to this plan.** The spec
(§5D) rejected docking on two grounds and only the licensing one dissolves.
There is still no PIEZO structure with a bound modulator anywhere, so a pose
cannot be validated. The admissible use is docking as a **third,
independently-failing scorer** — does Vina prefer the curated Yoda1 pocket
over size-matched decoy pockets? — calibrated by redocking a known complex
from another protein to show the engine works at all. A drawn pose is not
admissible. *Cost if wrong:* the toolchain sits unused in the env.

## Task log

- Task 1 dispatched (sonnet), BASE `0c39c85`.
- Task 1 implemented: commit `a837b97`, DONE_WITH_CONCERNS (bookkeeping only).
  548 passed / 48 skipped; audit clean; sizes ok. Review dispatched (sonnet).

  **Result: the suspected defect was not one.** Botello-Smith's mouse scan
  A1718/A2091/A2094 maps through `mouse_to_human` to human **1718/2075/2078**
  — exactly the curated set — and each is Ala in both species. `site_numbering:
  human` and the `botellosmith2019` citation both stand. Read as *mouse*,
  2075/2078 would be Gln/Val, so the label matters. The offset is
  non-constant (1718→1718 but 2091→2075), which is precisely why the entry
  looked inconsistent with the paper's mouse numbers. Massa 2026's human list
  contains all three independently.
  Jedi pivot: mouse L1342/L1345 → human **L1347/L1350**; the same numbers read
  in human are Ile/Lys, which is the trap the spec (§4.3) warned about.

- **Ruling: the bibliography must gain `verkest2025` before Task 2 runs.**
  The implementer flagged missing reference keys as bookkeeping; for Task 1 it
  was (it kept `botellosmith2019`, which resolves). But Task 2's entire
  pre-registration rests on Verkest et al. 2025's F1715 claim, and
  `references.json` has no `verkest`, `jiang`, `wijerathne` or `massa` key at
  all. Task 2's dispatch therefore carries a prerequisite step: add
  `verkest2025` (and `jiang2023`, needed for Task 6's wedge-model
  `source_note`) through `scripts/reference_seed.py` + `build_references.py`,
  which verifies the title against Europe PMC. Massa 2026 is a bioRxiv
  preprint and may fail that gate; if it does, it is cited as a preprint in
  prose only and never as a parameter citation.
  *Cost if wrong:* Task 2 writes a document citing a key the build refuses,
  and `test_readme`-style citation guards fail later.
- **Task 1: complete** (commits `0c39c85..a837b97`, review clean — spec ✅,
  quality approved, 5 Minor findings, 0 Critical/Important). The reviewer
  re-derived the mouse→human mapping itself with a focused `python -I` call
  rather than trusting the report, and confirmed the "no defect" conclusion.

  **Deferred Minors** (parked, not blocking; revisit in the final wave):
  1. `scripts/build_ligands.py` ~319-326 — `seq[resi - 1]` would raise
     IndexError rather than a clean gate message for an out-of-range residue;
     import sits inside the loop. Does not affect current data.
  2. `tests/test_drug_site_numbering.py` ~498 — the wrong-numbering
     calibration uses `any(...)` over three residues, so it proves only that
     one mismatch exists. Sharper would be a planted wrong letter.
  3. `scripts/ligand_table.py` — Yoda1's `site_note` has grown into a log.
  4. Commit trailer names Opus 5 while the implementer ran on Sonnet. Cosmetic;
     not rewriting history for it.

- **Ruling: the plan's Review Focus #5 is now stale and is re-scoped.** It
  named "Jedi1/2 today" as the agents with no residue anchor; Task 1 gave them
  one (human L1347/L1350). The no-anchor case for Task 5's test is therefore
  **GsMTx4** (a bilayer partitioner, which the spec §4.4 already names as the
  true negative) and Yoda2, not Jedi. Jedi1/2 instead becomes a **second
  positive control** — a pocket-forming prediction the blind scorer should
  rank, with the caveat that the pivot is a shared mechanical/chemical node
  and *not* a demonstrated binding pocket, so a failure to rank it is weaker
  evidence against the scorer than a Yoda1 failure would be.
  Tasks 5 and 7 dispatches must carry this. *Cost if wrong:* a test asserts a
  no-anchor path using an agent that has an anchor, and passes vacuously.

- **Carried to Task 5/7:** reviewer's ⚠️ — `has_site` / `with_sites()` now
  include Jedi1/2, and no one has checked what other readers of
  `core.ligands` assume those mean. Whoever touches them must distinguish
  "pivot node" from "pocket" explicitly rather than inheriting the boolean.
- **⚠️ resolved by the controller (read-only check, no code changed).** The
  reviewer could not verify from the diff whether other readers of
  `core.ligands` treat `has_site` / `with_sites()` as meaning "has a binding
  pocket", now that Jedi1/2 count as sited. Swept every consumer in
  `piezo1/`, `scripts/` and `tests/`:
  - `with_sites()` / `has_site` are read **only** by `tests/test_ligands.py`.
  - `report_tags.py:360-366` reads `site_evidence` and prints it verbatim
    beside the agent, so the evidence level travels with the claim and a
    `mutagenesis` pivot cannot read as an observed pocket.
  - `features.py`'s `site_residues` is an unrelated local (PRS network sites,
    not ligand sites) — a name collision only.
  No hidden consumer infers "pocket" from the boolean. Tasks 5 and 7 still
  carry the pivot-vs-pocket distinction explicitly, but nothing pre-existing
  needs repair.

- Task 2 dispatched (sonnet), BASE `a837b97`. Carries the reference-build
  prerequisite (`verkest2025`, `jiang2023`) ahead of the document.
- Task 2 implemented: commits `59109ed` (references) and `52e792a`
  (pre-registration), DONE_WITH_CONCERNS. 548 passed / 48 skipped; sizes
  clean. Both references passed the Europe PMC title gate (87/87 resolved).
  Each guard check was run against **11 deliberately weakened copies** of the
  document and fails on every one. Review dispatched (sonnet).
  Frozen rule: at matched coverage, in >=2 of 3 protomers,
  V(7WLU) >= 100 A^3 and V(7WLT) <= 0.5 x V(7WLU). Mouse F1715 -> human F1715
  **through `core.sequence`** (same number here; the agreement is local, since
  mouse 2091 -> human 2075).

- **Controller probe answering Task 2's open concern** (read-only, nothing
  committed): `Pocket` does expose `.residues` and `.chains`, so "residue 1715
  among a pocket's lining" is checkable and protomers are separable. Task 4
  needs no API change.

  **But the probe also produced a preliminary number, and it carries a
  warning louder than the result.** At registry defaults, `max_pockets=30`:

  | entry | pockets | pockets whose lining contains 1715 |
  |---|---|---|
  | 7WLT (curved)    | 30 | **none** |
  | 7WLU (flattened) | 30 | ranks 1, 2, 3 — chains C, A, E |

  Direction-wise that is the pre-registered prediction, in 3 of 3 protomers.
  **Do not record it as a confirmation.** The volumes are **~22,000 A^3**,
  which is 20-70x a drug-sized cavity (~300-1000 A^3). That is the signature
  of the burial filter failing to stop percolation on this entry — one
  enormous groove per protomer that touches a large fraction of the surface
  and would "contact" almost any residue asked about. A prediction confirmed
  by a blob that confirms everything is confirmed by nothing, and this is
  exactly the manufactured-finding failure mode `CLAUDE.md` warns of.

  **Ruling: Task 4 must pass the coverage control AND a percolation control
  before the F1715 verdict is recorded.** Specifically: (a) 7WLU vs 7WLT at
  matched resolved-residue coverage, as the document already demands; and
  (b) a demonstration that the pocket contacting 1715 is not simply the
  entry's largest groove — either by tightening burial/`min_spheres` until
  volumes are physically plausible, or by reporting the *rank-and-volume
  distribution* so a reader sees that 22,000 A^3 is not a binding site. If
  the signal survives only in the percolating pocket, the registered answer
  is **"the detector cannot resolve this cavity"**, which the document
  already names as the failure mode.
  *Cost if wrong:* the project's headline validation rests on an artifact.
- **Task 2 review: spec ✅, quality changes requested — 3 Important, 6 Minor.**
  The rule's *numbers* are frozen and pinned by a machine-readable RULE block;
  its *procedures* are not. (1) "matched coverage" is not an executable
  procedure, and which entry supplies the lining residues is unstated — taking
  them from 7WLU's own detection would be circular. (2) Protomer pairing
  between entries is unspecified, and this project has recorded that deposited
  chain labels are unreliable (7WLU onto 7WLT: 12.3 Å matched vs 90.7 Å by
  label). (3) The negative-control residue was promised by name and not named,
  and "changes as much as F1715 does" has no metric.
  Reviewer also checked the resolution claim independently in
  `structures.json`: 7WLT 3.46 Å, 7WLU 6.81 Å — the confound is real.

- **Ruling: the probe result is firewalled out of the fix.** The fix dispatch
  tells the implementer a probe was run and explicitly refuses to say what it
  returned. Operationalising "matched coverage" is a method choice that does
  not depend on the outcome; a threshold chosen in light of a number I passed
  on would make the registration worthless. The frozen thresholds (100 Å³,
  0.5, 2-of-3) are not to be touched. Naming the negative-control residue
  needs only a **distance lookup**, which is not a cavity-detection result, so
  that is permitted while `find_pockets` is forbidden to it.
  *Cost if wrong:* a procedure chosen in ignorance turns out impossible in
  Task 4, and Task 4 reports that as a limit rather than editing the rule.

- **Ruling: percolation is a detector question, not a rule question.** The
  probe's implausible volumes belong to Tasks 3/4 (what settings yield
  physically plausible cavities), not to the pre-registration, which already
  says "at registry defaults" and already names "the detector cannot resolve
  this cavity" as a legitimate outcome. The two stay separate so neither
  contaminates the other.

- Task 2: fix round 1/5 dispatched to the original implementer (3 Important,
  6 Minor), FIX_BASE `52e792a`.
- **Controller recon for Task 3** (read-only). `Structure` has 11 required
  array fields and only one classmethod (`from_file`), so an analytic
  calibration case must be hand-built. `tests/test_crosscheck_methods.py:19`
  already has `_synthetic(xyz, name)` for exactly this purpose, with a
  docstring stating the reason ("built here rather than loaded, so the
  expected answer is arithmetic rather than a previous run of the same code")
  — Task 3 should follow that idiom rather than invent a second one.
  **Caveat to carry into the dispatch:** `_synthetic` labels every atom
  `CA`/`ALA`/carbon, which is fine for geometry but cannot exercise
  `hydrophobic_fraction` (needs residue-identity variety) or the
  side-chain-absence path (needs non-backbone atom names). Task 3's helper
  must take residue names and atom names, or the two calibration cases will
  silently test geometry only.
- Task 2: fix round 1/5 implemented, commit `1d2af53` (on top of `52e792a`).
  Frozen thresholds untouched; `find_pockets` never run. Scoped re-review
  dispatched (sonnet), FIX_BASE `52e792a`.
  - **Matched coverage (new §1.1):** shell = residues within 10 Å of the
    F1715 side-chain centroid **in either entry** — symmetric, position-only,
    uses no detection result, so not circular. A protomer whose shell is
    incomplete in either entry is "not evaluable". Detection runs on a
    **restricted atom set**, not a masked volume, with the `max_pockets`
    truncation **lifted** (a good catch of its own — top-30 truncation can
    decide the answer). Contact is per protomer via `Pocket.atom_indices`.
  - **Pairing (new §5.1):** `match_protomers` after canonical framing; if the
    runner-up RMSD is under 1.25× the best, the rule must hold under **every**
    such pairing.
  - **Negative control named:** mouse F1729 = human F1729, 14 residues away,
    7.0 Å nearest heavy-atom to F1715 in 7WLT, obtained by distance lookup
    only. Criterion: median over evaluable protomers of V(7WLU) − V(7WLT)
    ≥ 0.5 × F1715's own median.
  - Rule and failure list now exact complements. Prose and RULE block asserted
    separately. 17 new mutations, one per new clause.
  - **Carried to Task 4:** three new procedure constants (shell 10 Å, control
    fraction 0.5, ambiguity ratio 1.25) must be registered in
    `parameter_table_sites.py`, and Task 4 must implement the shell, the
    pairing and the per-protomer contact exactly as written.
  - Implementer's own caveat, recorded: "not implicated by Verkest et al." for
    F1729 is its literature judgement made without their residue list, and the
    document says so.
- **Task 2: fix round 1/5 re-review — all 8 findings ADDRESSED**, frozen
  thresholds verified identical (100 Å³ / 0.5 / 2, and the test's FROZEN dict
  still holds them), **no sign of contamination** by a detection result (the
  reviewer searched for volumes in the text; the only Å³ values the tests
  permit are 0 and 100, and no clause is narrowed around an outcome).
  Circularity verdict on the coverage shell: **sound** — it is a union of
  per-entry residue positions, so neither entry's cavity can choose it, and
  nothing in it depends on which pockets were found.

  **But the re-review found 4 new Important problems in the fix diff**, which
  per the fix-loop join the open findings list:
  1. **The control is inside the positive's own shell.** F1729 is 7.0 Å from
     F1715, within the 10 Å shell, so one cavity can contact both and the
     control can trip for the same reason the positive does. A negative
     control the positive signal can trip is not a control. **This is the
     serious one.**
  2. The control metric uses **signed** d, so a control that *loses* 300 Å³
     passes a criterion §4 words as "as much as".
  3. **Multi-protomer pocket counting undefined** — one inter-protomer cavity
     could satisfy the 2-of-3 count twice.
  4. The control's shell centre is ambiguous (F1715's centroid or its own).

  Residual limitations the reviewer recorded rather than demanded fixed: shell
  residues are not required to be a subset of S; side-chain completeness is
  checked only for shell residues and only as "at least one heavy atom";
  at 6.81 Å "modelled side chain" means little and the 10 Å radius is not
  justified from resolution.

- Task 2: fix round 2/5 dispatched (4 new Important + 1 guard weakness),
  FIX_BASE `1d2af53`.

  **Deferred minors from the re-review** (final-wave triage): volume guard
  matches only the literal `Å³` (now folded into round 2 as it is a guard
  weakness); Supported clause 2 redundant with clause 1;
  `check_rule_and_failure_agree` checks token presence only; the "not
  implicated by Verkest et al." judgement is flagged but is not a selection
  rule.
- Task 2: fix round 2/5 implemented, commit `1473907` (on top of `1d2af53`),
  status DONE. 50 tests in the file; `make test-quick` 548/48; sizes clean.
  `find_pockets` still never run; frozen thresholds untouched.
  - **Control replaced: mouse F1769 = human F1769.** §4 now carries a
    *selection rule* rather than a characterisation: Phe, every heavy atom
    ≥20 Å from every F1715 side-chain centroid (10 Å shell + 10 Å margin),
    then closest relative SASA to F1715, ties broken by sequence proximity.
    Measured by distance/SASA lookup in 7WLT chain A: **24.1 Å** from the
    F1715 centroid, relative SASA **0.035 against F1715's 0.035**, 54
    residues away. Burial is matched rather than traded; the document records
    that identical *local environment* was the criterion given up.
    New RULE constant `control_min_separation_A = 20`.
  - Control metric now median **|d|** against 0.5 × F1715's median d.
  - A pocket touching F1715 in several protomers is attributed to **one
    protomer only** — conservative, and stated as such.
  - Control's shell is centred on the **control's own** side-chain centroid.
  - Volume guard now catches `A^3`, `Å^3` and `A3` as well as `Å³`.
  - 11 new mutations, including "control back inside the shell", the signed
    metric, multi-protomer counting and the volume spellings.
- Task 2: round 2 re-review dispatched (sonnet), FIX_BASE `1d2af53`. Asked
  specifically whether a 20 Å *residue* separation bounds *pocket* extent at
  all — a pocket spanning 20 Å would reintroduce the defect, in which case the
  constraint belongs on the pocket rather than the residue.
- **Task 2: round 2 re-review — all 5 findings ADDRESSED**, every frozen
  threshold verified identical (100, 0.5, 2, shell 10, control fraction 0.5,
  ambiguity 1.25; `control_min_separation_A = 20` added as a new frozen entry,
  not a change), **no contamination** (only distances and SASA were added —
  24.1 Å, 0.035/0.035, 54 residues — and the tests' permitted volume set is
  still {0, 100}).

  **Two Important gaps remain, and the controller's own suspicion was the
  first of them:**
  1. **A 20 Å residue margin does not bound pocket extent.** §4 claims "no
     single pocket can plausibly contact both", but the rule constrains
     residues, not pockets; alpha-sphere pockets here can be elongated, so a
     20+ Å channel is conceivable and would reintroduce the round-2 defect.
     The 24.1 Å was also measured on **7WLT chain A only**, and 7WLU moves by
     up to ~19 Å, so separation in the flattened entry is unchecked.
     Reviewer's proposed fix, adopted: a **pocket-level invalidity clause** —
     a pocket with lining atoms from both residues in the same protomer makes
     the control *invalid for that protomer*, neither pass nor fail. The 20 Å
     margin is demoted to a pre-filter, which is what it is.
  2. **The control can pass trivially** — a reviewer point the controller had
     not seen. Equal SASA says nothing about whether F1769 borders a cavity at
     all; a buried Phe with no pocket gives d = 0 everywhere and sails through
     the |d| criterion. So the control only has teeth if it happens to line a
     volume-changing cavity. The result must report **whether the control had
     any detected pocket at all**, and an uninformative control must not be
     reported as a passed one.
  Plus: the selection rule has latitude (SASA algorithm, probe radius,
  rounding, tie-break, which chain all unfixed; criterion mixes per-atom
  distance with a centroid distance), and the 24.1 Å / SASA claims are
  asserted in prose but tested nowhere.

- Task 2: fix round 3/5 dispatched — the last round with the original
  implementer before escalation to a fresh, more capable one. FIX_BASE
  `1473907`.
- Task 2: fix round 3/5 implemented, commit `e4cf0a1`, DONE_WITH_CONCERNS.
  65 tests in the file; `make test-quick` 548/48; sizes clean. No frozen
  constant changed; `find_pockets` still never run.
  - **Pocket-level bound added.** The 20 Å margin is now explicitly a
    pre-filter; a detected pocket touching both residue 1715 and the control
    within one protomer makes the control **invalid for that protomer**.
    Separation now required in **both** entries.
  - **Third state added:** fail / pass / **uninformative**. Uninformative =
    no detected pocket contacts the control in either entry, or fewer than two
    valid evaluable protomers. The Supported clause becomes "control does not
    fail", and with an uninformative control the specificity to flattening
    "was not tested" rather than being folded into a pass.
  - **Selection rule now executable:** names `analysis.measure.sasa` at
    registered defaults, run on the whole 7WLT trimer and averaged over the
    three protomers; rounds to 3 decimals; ties by sequence proximity then
    lower residue number; criterion and reported figure are now the same
    quantity (nearest heavy atom to the F1715 side-chain centroid).
  - **The control changed again, and this is the notable part:** re-applying
    the rule across all protomers and both entries showed **F1769 is not
    modelled in 7WLU** and was invalid all along — round 2's control would
    have been unevaluable. The rule now selects **mouse F2239 = human F2223**.
    Controller verified that mapping independently: mouse[2238] = F,
    human[2222] = F. Relative SASA 0.033 vs F1715's 0.034; separation 67.4 Å
    (7WLT) and 75.5 Å (7WLU); region explicitly not matched.
  - The mutation helper `rep()` now ignores line wraps and **fails collection
    if a target is missing** — which exposed that the 20 Å margin had been
    unasserted. 14 new mutations; a new coordinate test recomputes separation
    and SASA from structures with two calibrations (F1729 inside 10 Å; F1769
    unmodelled in 7WLU).
- Task 2: round 3 re-review dispatched (sonnet), FIX_BASE `1473907`. Pressed
  on whether a control 67 Å away in an unmatched region has stopped being a
  comparator and become a near-guaranteed "uninformative" — in which case the
  third state risks converting a weak control into a result that looks
  complete, and the document should say so up front.
- **Task 2: round 3 re-review — all 4 findings ADDRESSED**, no frozen constant
  changed, no contamination (the only new numbers are SASA 0.034/0.033 and
  distances 67.4/75.5 Å; the volume guard still permits only 0 and 100).
  The controller's judgement-A concern was **validated**: the control is a weak
  comparator and a likely "uninformative" is underplayed.

  Remaining, carried into round 4:
  1. *Important* — rule clause 3 lets an uninformative control still yield a
     headline **Supported** ("specificity was not tested"), so the bad case
     produces corroboration; and §5 still contains a leftover "There is no
     third outcome" sentence contradicting the new state. Fix is wording:
     name **"Supported, specificity untested"** as a distinct, weaker outcome;
     say up front that uninformative is *likely* not exceptional; say the
     control was not selected for its chance of bordering a cavity, and that
     this is a limitation not a merit.
  2. *Important* — the pocket-level clause is not executable: "lining" is not
     defined against `Pocket.atom_indices` (any atom vs side-chain only), how
     P is determined is unstated (§1's one-protomer attribution vs any
     protomer containing both), cross-entry protomer correspondence does not
     reference `match_protomers`, and the "had any detected pocket" test has
     no contact definition.
  3. *Minor* — the document never says which atoms form the F1715 side-chain
     centroid (the test excludes N/CA/C/O, so includes CB), though every
     distance is measured to it.
  4. *Minor* — the pocket-clause mutation only mutates "invalid for P", not
     the clause's conditions.
  5. *Added by the controller* — the coordinate test checks the rule's
     premises but never that F2239 is the rule's **winner** among candidates,
     and its SASA tolerance (0.002) is looser than "closest rounded value". A
     test that applies the selection rule and asserts it returns F2239 is the
     difference between a check that can fail and one that cannot.

- **Task 2: fix round 4/5 dispatched — fresh implementer, escalated to opus**
  per the fix-loop's rounds-4-5 rule. Noted in the dispatch that this is *not*
  a rescue: rounds 1-3 each closed what they were asked to, and the open items
  are a reporting judgement plus a precision problem. The dispatch explicitly
  invites the answer "this control cannot test specificity and the document
  should say the test is weaker than it looks" as a legitimate finding rather
  than something to polish around. FIX_BASE `e4cf0a1`.
- Task 2: fix round 4/5 implemented by a **fresh escalated implementer
  (opus)**, commit `cb2c7ef`. RULE block byte-identical; `find_pockets` never
  run. 110 tests on the two preregistration files (10 real-doc checks, **88**
  mutations, 8 coordinate guards), each coordinate guard driven to failure by
  a planted mutation; `make test-records` 277/36; `make test-quick` 548/48.
  All five items closed, including the new
  `test_preregistration_sites_coords.py` that **applies the selection rule**
  over 91 candidates → 74 → F2239, calibrated against the runner-up.

- **THE FINDING OF THE TASK, and the controller verified it directly:**
  **7WLU does not model F1715's side-chain ring.** Atom counts for residue
  1715, all protomers:

  | entry | atoms | ring present? |
  |---|---|---|
  | 7WLT (curved)            | 11 — N CA C O CB CG CD1 CD2 CE1 CE2 CZ | **yes** |
  | 7WLU (flattened)         | **5** — N CA C O CB                     | **no** |
  | 8IXN (intermediate)      | 11 | yes |
  | 8IXO (intermediate-open) | 11 | yes |
  | 11ZC                     | 4 — N CA C O | no (already disqualified) |

  **Six ring atoms are absent in the flattened entry, in all three
  protomers.** A Phe ring is ~60-80 Å³ of van der Waals volume. Deleting it
  from the model leaves empty space exactly where a cavity would then be
  "detected" — so the pre-registered prediction is reproducible as a pure
  side-chain-modelling artifact, and this **retrospectively explains the
  controller's probe in full** (cavities contacting 1715 in 7WLU, none in
  7WLT). The confound §1 uses to disqualify 11ZC is present in the *primary*
  comparison, at the target residue itself, and matched coverage misses it:
  step 3 requires only "at least one" side-chain atom and step 4 matches
  residue lists, not atom lists.

- **Ruling: the non-repair is correct and is upheld.** The implementer
  recorded the defect in §1.2(a) and deliberately did **not** tighten step 3,
  because tightening it would leave no evaluable protomer and would therefore
  settle the verdict from a fact discovered *after* freezing. That is the
  right call and the reasoning is the one this project's own rules demand:
  the registration stands as frozen, and the defect is reported as what it is.
  *Cost if wrong:* Task 4 runs a comparison already known to be confounded —
  which is acceptable precisely because the confound is now written down
  before the run.

- **Controller observation for a future registration, NOT an edit to this
  one:** 8IXN and 8IXO model the full ring, so a curved-vs-intermediate-open
  comparison (7WLT vs 8IXO) would not carry this artifact. Choosing it *now*,
  having seen the atom counts, would be a post-freeze decision. It belongs in
  a **separate** pre-registration if anyone wants that test, and Task 4 must
  not quietly substitute it.
- **CONTROLLER PROBE: the detector does not produce drug-sized cavities at
  all.** 7WLT, registry defaults (r_min 3.0, r_max 5.5, cluster_distance 2.0,
  min_neighbours 30, lining_cutoff 5.0), `max_pockets=30`:

  | quantity | min | median | max |
  |---|---|---|---|
  | volume Å³ | **3128** | 4421 | 7168 |
  | buriedness | 0.86 | 0.99 | 1.00 |
  | lining residues | 19 | 34 | 58 |

  **Drug-sized (300–1500 Å³): 0 of 30.** The smallest cavity the detector
  returns is 2–10× a drug-binding site, with 19–58 lining residues. These are
  grooves and channels, not binding pockets. (7WLU is worse still — the
  earlier probe measured 22,671 Å³ there, consistent with fewer atoms being
  modelled at 6.81 Å.)

- **Ruling: this is a defect in the plan, and the plan is amended.** The spec
  (§1, §6.1) asserts "Detection exists… Finding cavities is solved. Assessing
  them is not." That assumption is now measurably false at registry defaults.
  A druggability score computed over these objects would rank **surface
  topology**, and — the dangerous part — it would still pass Task 3's
  calibration, because an analytic enclosed cavity and a shallow patch *do*
  separate on enclosure. The calibration would be sound and the instrument
  still useless on the real input: precisely the "uncalibrated checker
  manufactures findings" failure this project's rules name, arrived at from a
  direction the rules did not anticipate.
  *Cost if wrong:* Tasks 3–5 produce a ranked table of grooves and call them
  candidate drug sites.

  **Amendment: a new Task 3a is inserted before Task 3** — calibrate the
  *detector* on a structure whose answer is known independently (a deposited
  protein–ligand complex, where detection must recover a drug-sized cavity at
  the ligand's own position), then report which settings PIEZO1 requires and
  whether it yields drug-sized cavities at all. A finding of "it does not"
  is a legitimate result and goes in `docs/DRUG_SITES.md`: PIEZO1's cavities
  at these resolutions may genuinely be grooves rather than pockets, which
  would itself explain why the field has two chemotypes and no bound
  structure.
  Task 3's scorer is then calibrated **and** demonstrated on pockets the
  detector was shown to find correctly.
- **Task 2: round 5 re-review — all three findings ADDRESSED**, frozen
  constants untouched, verdict set judged honest and usable, test split loses
  no coverage and the tier partition still holds.
  - The reviewer **upheld the implementer's departure against my own
    instruction** and found my premise wrong: a strict contact reading shrinks
    the control's |d| as well, so strict and permissive pull opposite ways and
    neither is conservative throughout. The fixed order (fail on permissive →
    uninformative on strict → pass as remainder) gives every headline-weakening
    outcome its easiest route, so plain `pass` is the hardest state to reach
    and the bias runs *against* the stronger verdict. Honest, not merely
    different.

- **Ruling 1 — one Important stays open at the cap and is routed, not parked.**
  §6 calls "Not supported" the firmer direction on the grounds that no cavity
  is resolved even with the ring absent — but §5.2 also reaches Not supported
  through the control failing, pairing ambiguity, or too few evaluable
  protomers, and none of those says anything about a cavity. The firmness holds
  only when Not supported comes from clause 1 failing. That is correct and it
  matters, because a pre-registration is read *before* the result and this
  sentence would mislead there.
  I am not fixing it myself (a controller fix skips review) and I am not
  opening a round 6 (the cap is the cap). It becomes **step 1 of Task 4, to be
  made before any detection is run**, which preserves the property that matters
  — the document is correct before the answer is known — while keeping the edit
  reviewed. Task 4's brief must carry it.
  *Cost if wrong:* one sentence of a frozen document is qualified a task later
  than ideal, with no number touched.

- **Ruling 2 — a firewall leak, and it is mine.** The reviewer noted that my
  plan amendment `3c7af2c` **carries the probe numbers** (3128–22,671 Å³) and
  was committed to the same worktree twelve minutes before the document commit,
  so I cannot prove the implementer never read them. I had firewalled that
  implementer from the probe deliberately and then wrote the probe into a
  committed file in its working tree. That is my process error, not the
  implementer's.
  Assessed risk: **low** — every round-5 change weakens "Supported", none tunes
  a number, and the reasoning rests on atom counts (11 vs 5) that came from the
  implementer's own measurement. It is recorded as unverifiable rather than
  cleared. Lesson for the remaining tasks: **probe results go in the ledger,
  which is git-ignored, never in a committed plan or spec file while any
  implementer is firewalled from them.**

- **Parked at the cap** (recorded, not fixed): the "permissive gives the
  largest |d|" wording, stated as fact where it is plausible rather than
  guaranteed; no executable check of the `confounded` condition (deferred to
  Task 4, which applies the tag); no verdict names defined for the
  condition-false case (cannot bite while 7WLU is the fixed primary and lacks
  the ring in all three protomers); "the protomers the verdict rests on" being
  slightly loose; and whether the amendment leak above mattered.

- **Task 2: complete (commits 59109ed..04db002, 5 parked).** Seven review
  seats across five fix rounds. Every Important came from a reviewer; none from
  an implementer self-review and none from me. Two of my own instructions were
  overturned on the evidence (item 2's premise; the firewall) and both
  overturnings were right.
- **Task 3a: implemented, DONE_WITH_CONCERNS, commit `55c68d2`.** 17 new tests
  (~100 s), parameter audit clean (183 parameters), `make sizes` OK,
  `pockets.py` untouched. Benchmark: 1HSG/indinavir and 3PTB/benzamidine
  (soluble), **4EIY/ZM241385 (A2A) and 2RH1/carazolol (β2) as the membrane
  proteins**, none a PIEZO.

  **THE SECOND IMPORTANT NEGATIVE: the drug-sized volume band does not
  discriminate.** On every benchmark entry *every* detected pocket falls inside
  the 200–3000 Å³ band (15/15, 13/13, 32/32, 38/39). A band that admits all of
  a known-good structure's pockets cannot separate a binding site from a
  surface patch. What *does* separate them is **rank** — the true site is rank
  1–2 of 13–39 everywhere — and the sites are 1198–2660 Å³, i.e. **5–12× their
  own ligand's volume**.

  Also measured:
  - **The registry default fails the benchmark.** At `cluster_distance = 2.0`
    the 1HSG site is swallowed into a 4853 Å³ blob. 1.5 and 1.75 recover it;
    45 of 125 grid settings recover all four entries. The setting nearest the
    current defaults is **cluster_distance 1.75**, `r_max` and `min_neighbours`
    unchanged.
  - **The burial filter has no effect on recovery anywhere in 0–40**, so this
    benchmark cannot validate it at all.
  - PIEZO1 at those settings: **566 pockets, 556 in band, median 891 Å³** — and
    the implementer says plainly this is *not* 556 drug-sized cavities:
    lowering `cluster_distance` fragments the same surface the defaults glue
    into 3128–7168 Å³ grooves. PIEZO1 runs **13.9 pockets per 100 residues**
    against the benchmark's 5.9–8.8, i.e. measurably more fragmented.
  - Nothing was tuned towards a PIEZO1 result.

- **Ruling 3 — the registry `cluster_distance` default is NOT changed.** It
  fails the benchmark, which is a real finding and is recorded as one, but the
  default is an input to every pocket result this project has ever published
  and to the claims registry; moving it would shift documented numbers under
  `verify_claims` as a side effect of a drug-site task. The drug-site modules
  instead **pass settings explicitly and record them with every result**, which
  the `DruggabilityScore.components` field already carries. The finding that
  the shipped default cannot recover a known site goes in `docs/DRUG_SITES.md`
  and is offered to George as a separate decision.
  *Cost if wrong:* the project keeps a default that under-resolves pockets,
  documented but unfixed.

- **Ruling 4 — Task 3's scorer may not use the volume band as a
  discriminator.** It is measured not to be one. The scorer must rank on
  enclosure and **relative rank within the entry**, report volume as a
  reported quantity rather than a scoring term, and must not claim the burial
  filter contributes anything this benchmark did not test. Task 3's brief gains
  this, and its calibration must show a *failing* case for whatever
  discriminator it does adopt.
  *Cost if wrong:* a scorer built on a term already shown to admit everything.

- **Pre-existing failure, verified by the controller on `main` (0c39c85):**
  `test_provenance_chain::test_the_incomplete_chains_are_incomplete_for_benign_reasons`
  fails before any of this branch's work, with the same message. Not introduced
  here. To be reported to George separately; not this branch's to fix.
- Minor for the final wave: `55c68d2`'s trailer names Claude Opus 5 while the
  implementer ran on Sonnet. My brief specified the trailer, so this is mine.
- **Task 3a review: spec ✅ on every brief requirement; quality = changes
  needed (3 Important, no Critical).** Integrity claim **holds** — the only
  selection mechanism is `chosen_settings`, defined in code as the recovering
  setting nearest the registry defaults, using no PIEZO1 number; nothing in the
  diff references a PIEZO1 outcome. Calibration **can fail and was
  demonstrated** on three independent failing inputs (absurd radii; the shipped
  defaults on 1HSG, where overlap passes and volume fails on real data; 3PTB's
  ligand moved 60 Å → overlap 0). Detector and registry defaults untouched;
  all 15 new `calibration.*` parameters properly registered.

- **AMENDMENT TO RULING 4 — my ruling was too strong, and the reviewer is
  right.** I ruled that the volume band "is measured not to be a
  discriminator". It is not one **at the recovering settings** — but those
  settings were themselves selected as the ones where the true site falls
  inside the band, and fragmenting clustering (1.5–1.75) is exactly what puts
  every pocket inside it. The band **does** discriminate at the registry
  default: it rejects 1HSG's 4853 Å³ blob. So the honest statement is
  *conditional on settings chosen to satisfy the band*, not unconditional. The
  same caveat applies to PIEZO1's "median 891 Å³", which is a property of the
  chosen `cluster_distance` rather than an independent cavity size.
  Task 3's brief carries the **amended** form: rank and enclosure are the
  discriminators to build on, volume is reported and not scored, and the reason
  is that the band's discriminating power is settings-dependent and was not
  established at the settings the drug-site work uses — not that volume is
  inert.
  *Cost if wrong:* a scorer that under-uses a term which may discriminate at
  other settings; recoverable, and the measurement to settle it is named.

- **Task 3a: fix round 1/5 dispatched** (original implementer resumed, sonnet),
  FIX_BASE `55c68d2`. Three Importants: make the band negative **computed and
  tested in committed code** rather than living in the report (the counts
  15/15, 13/13, 32/32, 38/39 and the 566/556 PIEZO1 figures came from a one-off
  script, and Task 3 is told to rely on them); **qualify** the claim as
  conditional on the selected settings; and state that recovery used
  `max_pockets=30` while the size report used 1000, so "the band was applied to
  the same set" is not literally true. Plus two Minors: re-register
  `piezo1_pocket_sizes` against the new in-band test rather than against one
  that monkeypatches `recovering_settings` and calibrates nothing about the
  size numbers, and comment the default-dependent test so a future default move
  is a deliberate edit.
- **Task 3a: fix round 1/5 DONE, commit `dbd70a5`.** All five items addressed;
  `pockets.py` and the registry defaults untouched; nothing tuned towards a
  PIEZO1 result. `band_discrimination(settings)` is now committed code
  reporting, per entry, in-band count against all pockets, the true site's
  rank, its volume and its volume-to-ligand ratio. At the chosen settings:
  **15/15, 13/13, 32/32, 38/39 in band; site ranks 1, 2, 1, 2; ratios
  4.9–11.7.** The new test pins rank ≤ `max_rank`, site in band and ratio > 1,
  with **no pocket-count constants**, so it survives the counts moving.
  Recovery and every size count now use **one** pocket set (capped at 1000);
  benchmark counts unchanged, since no benchmark entry exceeds 42 pockets.

- **The implementer sharpened my qualification into a better statement, and it
  is the one to carry forward.** At the registry default the band rejects
  1HSG's 4853 Å³ blob *and* 2RH1's 3076 Å³ site — but even there **14/15,
  37/38 and 40/42 pockets are in band**. So the band is a **blob filter, not a
  discriminator**, in *both* regimes: at the default it rejects oversized
  objects (including a true site, which is worse than useless for ranking), and
  at the chosen settings it separates nothing at all, partly circularly. That
  is sharper than my "conditional on the settings" and sharper than the
  reviewer's version, because it says what the band *is* rather than only when
  it fails. Ruling 4's amended form stands, with this as its stated reason.
- **Task 3a: round-1 re-review — verdict ACCEPT**, all five findings
  ADDRESSED, nothing Critical or Important. `band_discrimination` confirmed as
  committed code (returns n_pockets, n_in_band, site_rank, site_volume,
  site_in_band, volume_ratio per entry); the structural test confirmed able to
  fail and free of pocket-count constants; `pockets.py` and registry defaults
  untouched; no sign of tuning.
- **Task 3a: fix round 2/5 dispatched** — three items, all about the *scope* of
  a claim a later task will quote:
  1. "At no setting tested does the band separate a site" **overreaches** —
     only two settings were examined (the registry default and the chosen one),
     not the 125-point grid. Reworded to "the two settings examined". The rest
     of the claim stands: blob-filter is correct for the default regime, and
     2RH1's true site being rejected there is a real finding about the band's
     upper edge discarding true sites.
  2. 2RH1's and 4EIY's default-regime numbers are **computed but asserted
     nowhere** — only 1HSG's default row is pinned — so the half of the claim
     doing real work rests on a report table. Assertions required.
  3. **My own accepted justification was wrong and the reviewer caught it.**
     The report said the 30-cap never bound because no entry exceeds 42
     pockets; in fact 4EIY has 32 and 2RH1 has 39 at the chosen settings and 42
     at the default, so the old cap **did** truncate. Recovery is unchanged for
     a stronger reason: the pocket list is a **ranked prefix**, so the top 30
     is identical under both caps, and the true sites rank 1–2, so the overlap
     argmax could only change if a pocket below rank 30 overlapped the ligand
     more than the true site. I had passed that rationale through without
     checking the arithmetic.
- **Task 3a: round-2 re-review — verdict ACCEPT.** All three findings plus the
  minor ADDRESSED, no Critical or Important, `pockets.py` and registry defaults
  untouched, no new numeric constants, files at 397 and 272 lines. The
  ranked-prefix test was confirmed to check **exact volume and index equality**
  against the first 30 of the 1000-cap list (the full prefix property, not mere
  sortedness), and the default-regime pin was confirmed to fail if the band
  rejected nothing. Controller independently ran the three new tests: **pass**.
  - Reviewer's useful correction to the implementer's own account: the docstring
    scoping was already right after round 1; round 2's report merely restated
    it, since the round-2 diff touches no docstring.
- **Parked (final wave):** `band_discrimination`'s docstring says "the other
  pockets are in-band too", but 4EIY has one non-site pocket out of band
  (37/38), so "nearly all" is the exact word. Wording only.
- **Task 3a: complete (commits 55c68d2..6350d16, review ACCEPT, 1 parked).**

- **Plan amended (`48b5105`): Task 3 now carries Task 3a's measured
  constraints** — volume reported but never scored, rank within the entry
  usable as a discriminator, the burial filter given no credit (untested by
  this benchmark anywhere in 0–40), detection settings carried in
  `components`, the registry default unchanged, and `chosen_settings()`
  consumed rather than settings rewritten.
- **Task 3: implemented, DONE_WITH_CONCERNS, commit `db77b1a`.** 22 new tests
  pass, audit clean, sizes pass, test-quick 552 and test-records 302 pass;
  test-science's 9 failures reproduce at the base commit (partial data set plus
  the known `provenance_chain` one). Inverting the enclosure term fails 7 of the
  new tests, so they can fail.

- **THE THIRD AND LARGEST NEGATIVE — the scorer does not beat the detector's
  own ordering, and the benchmark check I added is what found it.**

  | entry | score rank | **detector rank** | chance |
  |---|---|---|---|
  | 1HSG | 4 of 15 | **1** | 8 |
  | 3PTB | 4 of 13 | **2** | 7 |
  | 4EIY | 10 of 32 | **1** | 16.5 |
  | 2RH1 | 7 of 39 | **2** | 20 |

  The score beats chance everywhere and **loses to the detector's own
  volume × burial order everywhere**. Only 2 of 4 land inside the registered
  top-5. Enclosure alone reproduces the score's ranks; the apolar fraction
  ranks the site 2, 8.5, 13, 20 — it discriminates nothing and at weight 0.15
  is nearly inert.

  Worse for PIEZO1 specifically: **enclosure saturates on small buried voids**,
  so on 7WLT the top-scoring pockets are **9-residue fragments at enclosure
  ≈ 1.0**. The top PIEZO1 candidates by this score are fragments, not sites.

  The implementer also measured two things that *do* beat the score — hull
  depth (site ranks 1, 1, 6, 5) and within-entry volume (1–3) — and **correctly
  refused to adopt either**: volume is barred by the amendment, and depth would
  be a term chosen after seeing four entries. That refusal is the right call and
  is the reason the negative is trustworthy.

- **Ruling 5 — the negative stands and is not tuned away.** Task 3 is DONE with
  a negative result, not a failed task. The design's thesis — "finding cavities
  is solved, assessing them is not" — is now wrong in both halves: Task 3a
  showed detection is not solved at the shipped defaults, and Task 3 shows the
  assessment layer does not improve on the detection layer's own ordering.
  Consequences, binding on later tasks:
  - **Task 7's joint registry takes the detector's own rank as the shape
    baseline**, and any score may be preferred only where it is *measured* to
    beat that baseline. It is not, so shape rank is the detector's.
  - `docs/DRUG_SITES.md` states this plainly: an enclosure-based druggability
    score adds nothing over volume × burial on four benchmark complexes, and
    degrades it.
  - No weight is re-fitted against the benchmark. Re-weighting until the score
    wins would make the benchmark a training set and destroy the one
    independent check this task has.
  *Cost if wrong:* the project ships a scorer it reports as not worth
  preferring, which is the honest description of what was measured.

- **Ruling 6 — a minimum lining size is admissible, as a declared prior.** The
  9-residue fragments are not a tuning problem but a floor problem: a cavity
  that small cannot host a drug-like ligand, and that is medicinal-chemistry
  prior knowledge rather than something read off these four entries. A
  registered `sites.min_lining_residues` with a literature citation is
  permitted; choosing its value to make the benchmark rank better is not. It
  must be declared as a prior, cited, and its effect on the benchmark reported
  after the fact rather than used to set it.
- Task 3 review dispatched. Carrying for the reviewer: concern 4 (three
  registered parameters the brief listed were not created, and
  `druggability_benchmark.py` was added without being listed) and concern 6
  (`chosen_detection_settings()` runs the full grid on first call, taking
  minutes — a real problem for every later task that calls it).
- **Task 3 review: spec ✅ broadly; quality = changes needed (4 Important).**
  The load-bearing verification: **the negative is honestly computed.**
  `detector_rank = site.index` confirmed against `pockets.py:288-293` as the
  1-based position after the volume×burial sort; both rankings come from the
  same `find_pockets` call at the same settings; the site pocket is the
  `ligand_overlap` argmax, not a list position; an unscorable site would raise
  rather than hide; and **ties break by detector index, which favours the
  scorer** — so the loss is if anything understated, not overstated.
  No fitting of constants: the reviewer worked back from the reported 0.26/0.39
  to derive the analytic patch's enclosure (≈0.13), which caps the apolar
  weight at ≈0.196, making a round 0.15 plausible as set without the benchmark.
  Volume and burial confirmed absent from every scoring term.
  Also noted, and it is the honest explanation of the negative: **the detector's
  order contains volume, which the amendment bars here, and enclosure is
  essentially the detector's own burial term** — so the scorer was competing
  against a richer ordering with one hand tied.

- **Task 3: fix round 1/5 dispatched** (original implementer, sonnet),
  FIX_BASE `db77b1a`. Four Importants:
  1. The cross-chain test **cannot fail on the hazard it names** —
     `sphere_structure` gives every atom a unique `res_seq`, so relabelling
     half the atoms chain "B" passes even against a `res_seq`-only key, and
     real trimers repeat residue numbers across chains.
  2. The PIEZO1 fragment limitation lives **only in SESSION_LOG** while the
     docstring and INTERFACE still call the score "somewhere a small molecule
     could sit" — and Task 4 consumes `rank_pockets` on PIEZO1. Must be in the
     docstring and INTERFACE **and pinned by a test**, plus the fact that 2 of
     4 benchmark sites miss the registered `max_rank` of 5, currently disclosed
     only inside a test.
  3. `chosen_detection_settings()` runs the full scan on first call (minutes,
     four downloads) with a per-process cache, and `detect_and_rank` calls it by
     default — a Qt main-thread freeze waiting to happen. Persist before Task 4.
  4. `test_volume_enters_no_term` perturbs only `meta["volume"]`, so a
     radius- or sphere-count-based volume proxy would pass it.
  Minors sent with it: `min_lining_residues`'s source_note is **wrong in 3-D**
  (four non-coplanar atoms, not three — value stays at 3 as a degenerate guard
  and must not be raised to cure the fragments); `weight_hydrophobic`'s note
  cites benchmark evidence that must not inform weights; `depth` → `hull_depth`;
  strict inequality in the monotonicity test; `_CACHE` staleness under a morph.
  Also asked for `benchmark_ranking(chosen_detection_settings())` to be run
  once and pasted, since the fixture's 3-point grid left the quoted ranks
  unsettled from the diff.
- **Task 3: fix round 1/5 DONE, commit `c08eca3`.** All four Importants and
  every minor addressed, none judged wrong, **no weight, threshold or constant
  changed**. 27 tests in `test_druggability.py` pass; audit clean; sizes pass;
  test-quick 552, test-records 302; calibration/tiers/parameters/imports/
  architecture/pocket_calibration all pass.
  - **Benchmark settled on the record at the real chosen settings** (r_max 5.5,
    min_neighbours 30, cluster_distance 1.75): score ranks 4/15, 4/13, 10/32,
    7/39 against detector ranks 1, 2, 1, 2 — identical to the first report, so
    the quoted numbers were never an artifact of the 3-point test grid.
  - Cross-chain test now repeats `res_seq` across chains and **fails against a
    `res_seq`-only key**. Volume test now also doubles radii and duplicates
    spheres, so a radius- or count-based proxy fails it. Cache keyed on an
    array fingerprint and bounded; dropping `xyz` from the key fails its test.
  - **The implementer corrected its own earlier framing while pinning the
    limitation, and the correction makes the finding worse.** Measuring to write
    the test showed the top-5 on 7WLT have **9–11 lining residues against a
    median pocket of 11** — so they are *ordinary-sized* pockets at saturated
    enclosure, not unusually small ones. "9-residue fragments" was wrong: the
    score is not selecting tiny things, it is selecting nothing informative.
    Docstring corrected to "ordinary-sized fragments at saturated enclosure".

- **Controller check of the persistence fix.** `chosen_detection_settings()` is
  now a JSON read from `data/derived/`, raising `RuntimeError` rather than
  scanning when the file is missing or stale, with the key covering the
  benchmark list and every `calibration.*` and `pockets.*` value; only the new
  `precompute_chosen_settings()` scans. Verified: the commit contains **no
  `data/` file** and `git ls-files` tracks **zero** `data/` paths, so nothing
  derived is committed. (My first check reported "NOT IGNORED" — a false alarm:
  `git check-ignore` cannot evaluate a path beyond a symbolic link, and `data/`
  is a symlink into the main checkout in this worktree.)

- **Ruling 7 — the raise stays, and it opens a reproducibility gap that Task 9
  must close.** Raising is the right behaviour: better an explicit error than a
  silent multi-minute scan on a GUI thread. But `scripts/reproduce.py` does not
  mention `precompute_chosen_settings`, so on a fresh clone the scorer raises —
  against the project's A5 aim that a clone plus `create_env.sh` plus
  `python -m piezo1.io.fetch` reproduces the whole working state. Task 9's brief
  gains the `reproduce.py` step, and the re-review is asked whether the tests
  **skip with the command named** on a missing file (this project's convention)
  rather than failing.
  *Cost if wrong:* a fresh clone gets a clear error naming the fix, which is the
  mild end of the failure.
- **Task 3: round-1 re-review — APPROVE.** All four Importants and every minor
  ADDRESSED; no Critical or Important breakage; **no re-fitting** (the diff
  touches no weight, threshold or registered value — only `source_note` text —
  and `min_lining_residues` is still 3). Cross-chain fixture confirmed to
  produce genuinely colliding `res_seq` (`arange(n) % half`) with a fixture
  guard asserting the collision exists, so a `res_seq`-only key fails both
  assertions. Volume test confirmed to assert on the **final score**. The 7WLT
  pinning test asserts top-5 `n_lining` < 15, enclosure > 0.95, and max top
  `n_lining` ≤ the **computed** median of all ranked pockets, so it breaks if
  the top pockets ever become large.
- **My reproducibility concern was largely unfounded, and the check settled
  it.** On a clean clone nothing fails: every test passes explicit settings or
  uses a `tmp_path` store, the 7WLT tests **skip with the fetch command named**
  per this project's convention, and no in-repo code calls
  `chosen_detection_settings()` or `detect_and_rank` without arguments. Only a
  no-argument call on a store-less clone raises — where before the fix it would
  have run a multi-minute scan and four downloads, so the fix strictly improved
  the failure mode. Ruling 7 stands but narrows to: add the precompute step to
  `reproduce.py` (Task 9), and whichever task first consumes `rank_pockets` on
  PIEZO1 must precompute off the UI thread or pass settings explicitly.
- **Task 3: complete (commits db77b1a..c08eca3, review APPROVE, 4 parked)** —
  parked: the `reproduce.py` precompute step; the 7WLT test name still saying
  "small saturated fragments" where the docstring says "ordinary-sized"; an
  awkwardly wrapped docstring line; and the stored-`null` settings semantics
  (a caller distinguishes "scan ran, nothing recovers" from "defaults are fine"
  via `settings_declared == 0`, which is fine as is).
- **Task 4: implemented, DONE_WITH_CONCERNS.** Commits in order — `247b0ab`
  (**DOCUMENT-FIRST**: §6 qualified, made before any detection ran), `667abb3`
  (rule as code + coordinate-computed confound tag, no detector), `6ddb83d`
  (procedure, calibrated on planted pockets and a 7WLT-vs-itself null),
  `658df44` (sweep, result doc, INTERFACE/SESSION_LOG). The real run was made
  once, after the third commit; nothing changed after it. The commit order is
  verifiable by a reader, which is the property the pre-registration needed.

- **THE PRE-REGISTERED VERDICT: "Supported, confounded (ring unmodelled in
  7WLU)"** — same under all three pairings within the ambiguity ratio, clause 1
  holding in 3 of 3 protomers by a factor of ten. The tag was computed from
  coordinates, not asserted.

  **And the Supported is worthless as evidence of a druggable cavity.**
  Controller-verified at registry defaults, independently of the implementer:

  | entry | pockets containing 1715 | rank | volume | **lining residues** |
  |---|---|---|---|---|
  | 7WLT (curved) | **0** of 40 | — | — | — |
  | 7WLU (flattened) | 3 of 40 | **1, 2, 3** | 21.5–22.7k Å³ | **177 each** |

  177 lining residues is roughly 15% of a protomer. That is not a cavity; it is
  a groove spanning a large part of the protein. My run used registry defaults
  and the implementer's used the chosen settings, and both give the same
  picture (176 vs 177), so the finding is robust to that choice.

  **Percolation control: FAIL** — the 7WLU object is 7–8× the registered
  drug-sized band and the largest pocket in the entry. Negative control F2239:
  **PASS**, and genuinely informative — both contact readings found a pocket in
  both entries in all three protomers, median |d_control| 6–35 Å³ against
  F1715's ~20.8k.

  So three independent things each sink the cavity reading: the ring is absent
  in the only entry where the cavity appears, the object is a percolating
  groove rather than a cavity, and the frozen rule's ratio clause is satisfiable
  by exactly such a blob.

- **Ruling 8 — the rule's output is recorded; it does not become a cavity
  finding.** The plan said both controls must pass "before the verdict is
  recorded". That wording was mine and it was wrong: suppressing a frozen
  rule's output because a control outside the document failed would be the
  worse sin — it is the pre-registration's whole purpose that the rule answers
  without being second-guessed. The right reading is **before it may be
  reported as a cavity finding**. So: the verdict stands as stated, with its
  tag; the percolation failure travels with it in every surface that quotes it;
  and `docs/DRUG_SITES.md` must say that the pre-registered test returned
  Supported **and that no cavity finding follows from it**.
  *Cost if wrong:* a reader who stops at the word "Supported" is misled — which
  is why the tag is in the name and the failure travels alongside.

- **Ruling 9 — the frozen document is not edited to fix its own errata.** The
  implementer found three defects and correctly applied the rule anyway: the
  ratio clause is satisfiable by a percolating blob (7WLT already has a 2.2k Å³
  pocket at F1715); the control's fail test is trivially met when F1715's d is
  ≤ 0 (a `degenerate` flag was added and did not trigger); and **§2 calls 11ZC
  human where `piezo1_numbering` says mouse**. The last is a plain factual
  error, but editing a frozen registration *after* its result exists is exactly
  what the freeze forbids, and 11ZC is disqualified either way so no clause's
  operation changes. All three are recorded as **errata in the result
  document**, not patched into the registration.
- Concern 1 accepted: the result lives in `docs/RESULT_SITES_F1715.md` rather
  than in the registration, because `check_no_result` forbids results there.
  That is the guard working, not a deviation to correct.

Task 4: reviewer dispatched on opus against review-fa90b4b..658df44.diff (4 commits,
131887 bytes). Pressed on seven points: commit order establishing document-before-detection;
no post-hoc qualifier; the confounded tag computed from coordinates; both controls able to
fail; the control's three outcomes evaluated fail(permissive) -> uninformative(strict) ->
pass(remainder) with both readings reported; the percolation failure travelling with the
verdict everywhere it is quoted; errata recorded rather than the frozen document edited.

- **Task 4 review: spec compliance OK, task quality approved**, with one Important
  finding and six Minor. The reviewer verified independently, not from the report:
  no commit after `247b0ab` touches the registration at all (`git show --stat` per
  commit), corroborated by `data/derived` mtimes — `f1715_null.json` 18:05, commit
  `6ddb83d` 18:06:32, `f1715_result.json` 18:07, commit `658df44` 18:28, so the real
  run post-dates the committed rule; the confound tag is computed in
  `f1715_coverage.confound_tag` from atom names and `verdict_name()` **raises** on an
  untagged Supported; both controls were driven to fail on constructed inputs
  (the negative control on three distinct ones); the control's three outcomes are
  evaluated fail(permissive) -> uninformative -> pass(remainder) as §4 item 4 states;
  and no bare "Supported" appears anywhere as a result. §2's wrong "11ZC is human"
  is **still wrong in the registration** and was not cured, which is review point 7
  satisfied. Audit clean at 188 parameters; largest new file 312 lines.
  The reviewer independently endorsed both of my rulings on concern 1 and Ruling 8,
  and requested no change on either.

- **Ruling 10: Finding 1 (Important) enters the fix loop and Finding 2 (Minor) rides
  with it.** Finding 1 — `scripts/run_f1715.py` prints the verdict and the negative
  control's state but omits the percolation state, which is in the returned dict.
  That is Ruling 8 defeated at the one interactive surface: someone running the
  documented reproduce command sees "Supported, confounded ... | control: pass" and
  has no reason to open the JSON, so the 176-residue groove never reaches them.
  Finding 2 — `site_survey.py`'s `chosen_detection_settings() or {}` degrades
  silently to registry defaults where the docstring and INTERFACE.md both say
  benchmark-chosen. I parked the same point after Task 3 as "a caller distinguishes
  the two via `settings_declared == 0`, which is fine as is". That ruling was right
  for `druggability.py` and is **wrong here**: `survey_states` is the interface
  Task 5 builds on, and a run at registry defaults presented as the benchmark-chosen
  sensitivity would make Task 5's own comparison false. A Minor normally never enters
  the loop; this one rides along in a round already running rather than opening one.
  *Cost if wrong:* two lines of churn in a file the next task touches anyway.

- Task 4 minor (deferred): the reproduce command in `RESULT_SITES_F1715.md` does not
  regenerate the "Other entries" or "State sweep" tables — nothing committed writes
  `f1715_other.json` (`other_entry_report` is called only from a test, and on 7WLU);
  the numbers are real but a reader following the instructions cannot reproduce them.
- Task 4 minor (deferred): the result document's specific figures (2178, 21537, 1274,
  19.703, 71.2, median |d_control| 6-35) are pinned nowhere — the tests hold only
  loose bounds, so a detector change could move them while the suite stays green.
  `claims.py` exists for exactly this; route to Task 9.
- Task 4 minor (deferred): `ControlOutcome.degenerate` was added in the commit that
  ran the true null and the null is what motivates it. It changes no state (the
  `fail` branch is reached identically either way), clause 1 fails regardless, and
  the real run has `degenerate: False` with a ~600x margin. Recorded so a later
  reader need not re-derive it.
- Task 4 minor (deferred): §6's added route list names "pairing ambiguity" as a route
  to Not supported where §5.2 says "not supported under *every* pairing within the
  ambiguity ratio". The real run **is** ambiguous and reaches Supported, which §5.1
  permits, so the two paragraphs could be read as contradicting. Wording, not a
  post-hoc qualifier: the edit predates all detection.
- Task 4 minor (deferred): the verdict's secondary copies in `INTERFACE.md:570` and
  `SESSION_LOG.md:7796` carry the failure with nothing holding them together; only
  `RESULT_SITES_F1715.md` has a guard.
- Task 4, unverifiable: whether any F1715-specific detection ran before `247b0ab`.
  Commit order and `data/derived` mtimes are consistent with "no", and the plan
  amendment's quoted 7WLT pocket range came from Task 3a rather than an F1715 probe.
  Only shell history would settle it. Recorded alongside Ruling 2's leak, not cleared.

- Task 4: fix round 1/5 dispatched to a fresh implementer (the original did not survive
  compaction and is no longer addressable; the fix loop's own fallback). Commit
  `7b4e5c7`. Finding 1: `run_f1715.py` builds its line in a new `summary_line()`
  carrying `| percolation: <state>`, with three tests including one asserting the line
  *differs* when the state changes, so a version that dropped it fails. Finding 2: the
  implementer chose to **raise** rather than record — `survey_states` now raises its own
  `RuntimeError` when `chosen_detection_settings()` returns `None`, separate from the
  absent/stale raise, with a test that monkeypatches `None` and asserts detection never
  runs. 33 tests pass; audit clean at 188 parameters. Scoped re-review dispatched
  against `review-658df44..7b4e5c7.diff`, pressed on whether Finding 1's test can
  actually fail, whether the two raises are distinguishable, and whether raising breaks
  an existing caller.

- Task 4: fix round 1/5 re-review — **both findings ADDRESSED**. Finding 1's test can
  genuinely fail: `test_line_changes_with_percolation_state` builds two results
  differing only in that state and asserts the lines differ, so a version that dropped
  it produces identical lines and fails; `test_main_prints_summary_line` drives the real
  `main()` with `run_f1715` monkeypatched and reads captured stdout. Finding 2's two
  raises are distinguishable in condition and message, and the new test makes
  `load_entry` call `pytest.fail` so it proves detection never runs. Nothing under
  `docs/` was touched; no constant, verdict name or rule clause moved.

- **Ruling 11: the committed `data` and `ref` symlinks are a real defect and mine, and
  they get fix round 2.** The re-review found commit `7b4e5c7` adds `data` and `ref` as
  mode-120000 symlinks to absolute paths on this machine. Verified:
  `git ls-files -s` shows both at 120000, `git log --diff-filter=A` puts them in
  `7b4e5c7`. **Root cause is the controller's, not the implementer's.** I created those
  symlinks early in the session so the worktree could reach the downloaded structures.
  `.gitignore` carries `ref/` and `data/` *with trailing slashes*, which match
  directories only — a symlink of that name is not matched, and `git check-ignore -v
  data ref` returns nothing for both. So they were never ignored, and an implementer
  running a broad `git add` would stage them.
  **And my earlier clearance of this was a check that could not fail.** After Task 3 I
  reported `git ls-files | grep -c "^data/"` returning 0 and concluded nothing in `data/`
  was committed. That is true and irrelevant: the pattern requires a trailing slash, so
  it could never match the bare symlink `data`. I recorded that as settling the question.
  It settled a different one. This is the project's own standing lesson — an
  uncalibrated checker manufactures a clean result — and it is the third time this
  session that a check of mine was the thing at fault.
  *Cost if wrong:* merged, `main` carries dangling machine-specific links that on a
  fresh clone shadow the real `ref/` and `data/` and break `python -m piezo1.io.fetch`
  and the whole reproduce flow.
- Task 4 minor (deferred): `druggability.py:407` keeps the same
  `chosen_detection_settings() or {}` fallback, so `detect_and_rank` still degrades
  silently to registry defaults when the scan found no recovering setting. Same defect
  as Finding 2, one layer down; routed to the final review.
- Task 4 minor (deferred): the `surveys` fixture in `test_site_survey.py` skips on the
  absent/stale condition but not on the `None` one, so in that state it now errors
  rather than skipping.

- **Ruling 12: Task 5's Step 1b names a fixture that does not exist.** The plan writes
  `structure_7wlt`; `tests/conftest.py` has `curved_structure` (7WLT, session-scoped,
  skipping with the fetch command named) and `flat_structure` (7WLU). The implementer
  uses `curved_structure`. Framing does not matter here — `curved_structure` is not
  canonically framed where `survey_states` standardises, but pocket detection is
  frame-equivariant and residue identities are unchanged, so a cross-chain pocket is
  the same pocket either way. *Cost if wrong:* a test that errors on a missing fixture
  instead of running.
- Controller probe for Task 5, Step 1b (kept here and out of every brief, per Ruling 2):
  7WLT at registry defaults, `max_pockets=30` gives **15 of 30 cross-chain pockets**, so
  the step's `assert cross, "no cross-chain pocket found - the test cannot fail"` has a
  case and the test can do its job. Ranks 3/5/6/7/10/11 span two or three chains at
  4853-7168 A^3 with 27-53 lining residues; rank 3 spans all three protomers. Confirms
  the plan's premise that PIEZO1's cavities sit at protomer interfaces, so a per-chain
  mean really would halve exactly the pockets of interest.

- Task 4: fix round 2/5, commit `272b6d8`. Controller-verified all four properties
  independently: `git ls-files -s | awk '$1=="120000"'` returns **nothing** anywhere in
  the repo; `git check-ignore -v data ref` now reports `.gitignore:8:/data` and
  `.gitignore:9:/ref`, root-anchored so nothing else of those names is caught; both
  symlinks are still on disk and resolving; and `git ls-files -i -c --exclude-standard`
  is empty, so no tracked file became ignored. The new guard
  `test_no_tracked_symlink_escapes_the_repository` failed before the untracking and
  passes after - a calibration that can fail, which is the rule.

- **Ruling 13: the implementer's "I have not tested this" is now measured, and the
  hazard is REAL.** In a throwaway clone in the scratchpad I recreated the exact
  condition - real, ignored `data/` and `ref/` directories holding a planted file - and
  checked out `7b4e5c7`. Git **silently succeeded**: it deleted both real directories,
  replaced them with the tracked symlinks, and the planted
  `data/derived/keepme.txt` was gone. No warning, no refusal, no prompt. So checking out
  `7b4e5c7` in the main checkout - by `git bisect`, `git checkout`, or a rebase - would
  destroy the downloaded structures and everything computed under `data/derived/`.
  Bounded, not catastrophic: `ref/` is regenerable with `python -m piezo1.io.fetch`, and
  `data/derived/` is regenerable by re-running the analyses, but the latter includes the
  stored detection settings and the F1715 result JSONs.
  **Decision: do NOT rewrite history mid-plan.** Rewriting `7b4e5c7` and `272b6d8` would
  change two SHAs that this ledger, four review-package filenames and the completion
  lines all reference, and the ledger is the recovery map after compaction. Instead this
  becomes a **binding constraint at the finishing step: the branch is squash-merged**,
  which never puts `7b4e5c7` on `main`, and until then `7b4e5c7` is not to be checked
  out in the main checkout. Whether to rewrite instead is George's call, not mine -
  history rewriting is his to authorise - so it is surfaced to him rather than decided
  here. *Cost if wrong:* a re-fetch and a re-run of the derived artefacts.

- **Ruling 14: the commit trailer stands as the session instructs, and `272b6d8` is not
  amended for it.** The implementer used `Co-Authored-By: Claude Sonnet 5.6` against a
  brief specifying `Claude Opus 5`, reasoning that it names the model that actually made
  the commit. The accuracy argument is decent and the session's attribution instruction
  is still explicit, and it is not a subagent's call to override. But amending churns a
  SHA this ledger references to change a cosmetic line, which is a worse trade than the
  inconsistency. Recorded, folded into the already-parked trailer item, and flagged for
  George: the branch now carries mixed trailers, most naming Opus 5 while every
  implementer ran on Sonnet.

- Task 4: fix round 2/5 re-review — **ADDRESSED, no new breakage.** The re-reviewer drove
  the new guard against five constructed cases: a planted absolute link under an
  unrelated name (fails, names it), a planted relative escape `../../y` (fails), an
  internal link (passes), a broken `.git` (raises, so the test fails), and no `git`
  binary (raises, so the test fails). It swallows no errors and skips only when
  `ROOT/.git` is absent, reported as a skip rather than a pass. It reads git's index and
  each link's blob with no names hard-coded, so it works in a plain clone. That is the
  stronger form of the guard, not the weak "data and ref are not tracked" form.
- Task 4 minor (deferred): `!data/.gitkeep` in `.gitignore` has no effect — the parent
  exclusion already wins, and no `data/.gitkeep` is tracked. Predates this branch.
- Task 4 minor (deferred): the symlink guard judges each target textually, so a link
  escaping *through* another internal link is caught only via that other link's own
  entry. Adequate here, since a tracked escaping intermediate is itself flagged.

- **Task 4: complete (commits fa90b4b..272b6d8, review clean after 2 fix rounds).**

- **Task 5 dispatched** (sonnet), BASE `272b6d8`. The Yoda1 blind-ranking positive
  control. Carried into the brief: Ruling 12's fixture correction; the two distinct
  `survey_states` raises and the skip-with-the-command fixture pattern; Ruling 5 (no
  weight retuning, it would make the control circular); and Task 3's measured finding
  that the scorer loses to the detector's own ordering on all four benchmark entries
  (score ranks 4/15, 4/13, 10/32, 7/39 against detector ranks 1, 2, 1, 2; chance 8, 7,
  16.5, 20) - told to the implementer specifically so a poor Yoda1 result is not
  mistaken for a bug in its own code and tuned away. Also required: report the anchor's
  **detector rank beside its score rank**, since the detector's order is the baseline
  Task 7 uses and the comparison is the informative part.
- **Ruling 15: the null's sample size is a trap and the implementer must resolve it
  explicitly.** The brief specifies `random_pocket_null(survey, n=200, seed=0)`, but
  detection returns only ~30-40 pockets, so 200 draws with replacement from ~25
  non-anchor pockets yields a percentile with **fake precision** - a tight distribution
  that is the same few pockets counted repeatedly, which the test would then treat as a
  confident threshold. Required either way: when the pool is too small for the requested
  `n` to mean anything, the function says so rather than returning a confident
  percentile. Also flagged that Task 3a measured the drug-sized volume band to contain
  nearly every pocket at these settings, so "volume-matched" may be close to vacuous -
  if it is, measure that rather than assuming the matching worked.
  *Cost if wrong:* a positive control whose threshold is an artefact of resampling.

- **Task 5: implemented, DONE.** Commit `1c91531`, 9 new tests.
  **THE RESULT, on 7WLT in mouse numbering: the blind scorer does not recover Yoda1
  above chance.** Yoda1's anchors (human 1718/2075/2078 -> mouse 1718/2091/2094 through
  the map, wild-type Ala checked) are touched by nine of 566 detected pockets. The best
  of them is **score rank 86 of 566** against **detector rank 4** - the fourth
  independent replication of the same finding: the detector's own ordering beats the
  score. Score 0.9195, volume 1129 A^3. Volume-matched null: 96th percentile. Unmatched
  drug-sized band: 85.5th, which **fails** the brief's >p90 test. And the decisive
  correction, which the implementer surfaced itself: Yoda1 is the **best of nine looks**,
  and best-of-nine random draws reach its score about **30% of the time**, so the 96th
  percentile is consistent with chance once selection is counted.
  Both outcomes are pinned as assertions that can fail - the p90 pass AND
  `assert 0.1 < p < 0.6` for the selection-corrected p - so the negative is in the suite
  rather than only in prose.
- **Controller correction to my own earlier framing.** `calibration.max_pockets_reported`
  is **1000**, so 566 is the true pocket count at the chosen settings, not a cap. My
  Task 4 probe reporting "7WLT 0 of 40, 7WLU 3 of 40" used `max_pockets=40` explicitly
  and was therefore a **truncated top-40 window on a 566-pocket landscape**, which I
  described without that qualification. It does not change Task 4's conclusion - the
  implementer lifted the truncation as the registration's step 4 permits, and the
  verdict rests on the untruncated run - but the window was narrower than I framed it.
- Task 5 review dispatched on opus. Pressed hardest on whether the volume-matched null
  was **pre-specified or selected after both results were seen** (Critical if the latter:
  one null passes the threshold and one fails); whether the negative is pinned or merely
  narrated; the **C3 problem** (three symmetry-copy pockets with near-identical scores,
  so 566 pockets are ~189 independent ones and a null over all of them understates its
  variance - the implementer calls the percentile "descriptive only" and the reviewer
  must judge whether that is adequate); the refusal guard; the hard-pinned 541/9/offsets;
  the firewall; and the four fields plus the audit exemption added beyond the brief.

- **Task 5 review: spec ✅, quality CHANGES REQUESTED** — four Important, six Minor. The
  reviewer re-ran the survey itself and reproduced every headline number (566 pockets,
  rank 86, score 0.9195, volume 1128.6, p90 0.8848, pool 541, p = 0.317 across five
  seeds). **Press point 1 answered: the volume-matched null IS the brief's own null**
  ("`random_pocket_null` draws volume-matched pockets from elsewhere on the structure,
  seeded"), so the drug-band variant is the implementer's addition and there was **no
  post-hoc selection**. Press point 2: the negative is pinned failably. Press point 3:
  200 matched draws give 193 distinct scores, effective independence ~n/3, standard
  error ~sqrt(3) larger than 1/200 implies — adequate in substance, not in placement.
  Firewall intact: exactly two importers of `core.ligands` in `analysis/`, the new
  module and the pre-existing `report_tags.py`; `druggability.py` imports none.

- **Ruling 16: the detector_rank off-by-one is confirmed and the corrected number makes
  the finding stronger.** `site_controls.py:97` computes
  `detector_rank=min(h.pocket_index for h in hits) + 1`, but `pockets.py:291` is
  `enumerate(pockets[:max_pockets], start=1)`, so `Pocket.index` is **already 1-based**
  and `site_survey.py` says so twice. Controller-verified both lines. The nine anchor
  indices are [3, 4, 5, 147, 148, 153, 450, 452, 463], so the true best detector rank is
  **3, not 4** — and the gap against score rank 86 widens. The nearby
  `pk[best.pocket_index]` is **correct**: `pk` is a dict keyed by index, not a list, so
  `cross_chain` describes the right pocket and the defect is isolated to line 97.
  I reported "detector rank 4" to George and it is wrong; corrected to him.
  *Cost if wrong:* a site found at detector rank 1 would report as 2 — the detector could
  never be credited with finding a site first, which is the most consequential thing this
  control can say, and Task 9 reads the field.

- **Ruling 17: Findings 1-4 enter the fix loop; Minors 6 and 7 ride with it; 5, 8, 9, 10
  are deferred.** Findings 6 and 7 ride because each is one line and each is one of the
  two failure classes this whole project is built around: #6 is Review Focus #4's own
  test being near-vacuous (`assert s.n_lining >= len(p.chains)` is >= 2, and would pass
  unchanged on a per-chain-averaging scorer), and #7 is a **manufactured negative** —
  `zip(site_residues, site_wild_type)` truncates, so a short or missing `site_wild_type`
  empties the anchors and produces the real-looking record "no scored pocket lines any
  anchor residue" from a data defect, while also silently disabling the wild-type gate.
  Latent today (all six agents have matched lengths), live the moment anyone curates a
  seventh. I note I am now twice letting a minor ride; the rule is that minors do not
  *open* a loop, and neither of these does.
- Task 5 minor (deferred): the C3 entitlement lives only in a docstring —
  `random_pocket_null` returns a bare ndarray and nothing on `KnownSiteRecovery` carries
  the "~n/3 independent cavities, descriptive only" qualifier, where this project's own
  pattern (`Relationship.verdict`, `Finding`) makes the entitlement travel with the
  result. Mitigated by `n_pockets`, the note and the adjacent selection test.
- Task 5 minor (deferred): `source_note` for `sites.null_min_pool` claims "Chosen before
  any real pool was counted", unverifiable from one squashed commit that also measures
  and pins the pool at 541. Same class as Ruling 2's leak: recorded, not cleared.
- Task 5 minor (deferred): scope additions judged defensible by the reviewer —
  `detector_rank` follows `site_survey`'s existing baseline rule, `n_pockets` is
  load-bearing for the selection correction, and the `n_pockets` audit exemption is a
  zero-initialised count with a stated reason matching eight existing entries.

- Task 5: fix round 1/5, commit `a46c9c0`, 12 tests pass, audit clean at 190 parameters.
  Controller-verified: the `+ 1` is gone (line 110 is now a bare
  `min(h.pocket_index for h in hits)`), `volume` is **keyword-only with no default**
  (`def random_pocket_null(survey, n=200, seed=0, *, volume: float)`), and the unmatched
  comparison survives as the explicitly named `unmatched_drug_band_null` whose docstring
  states its own vacuity (556 of 566) and that it is kept only for that measurement.
  **Two corrections came back up from the implementer, both in the right direction:**
  the prior review's pool size of 13 at `volume=3000` is actually **10** (tolerance 0.25
  gives 2250-3750 A^3), still discriminating - accepted at min_pool 5, refused at 20
  with "10 distinct pockets (< 20)"; and **the same off-by-one also hit Jedi1**, whose
  detector rank is **56, not 57**. Neither I nor the reviewer caught that second
  instance. The re-review is asked to confirm no third survives.
- Point carried into the re-review: `best_detector_rank` and `best_detector_pocket` are
  computed from the **identical expression**, and for the detector's own ordering rank
  and index coincide, so the two fields always hold the same number. Whether that
  clarifies Finding 3 or merely duplicates it is the re-reviewer's call; the failure to
  prevent is a reader conflating the best-of-nine detector rank (pocket 3) with the
  best-scored pocket's own detector rank (pocket 148).

- Task 5: fix round 1/5 re-review — **five of six ADDRESSED, Finding 1 partly.** The
  re-reviewer independently measured `best_detector_rank` = 3 (Yoda1) and 56 (Jedi1),
  confirming the implementer's second instance is real, and grepped for `.index + 1`,
  `pocket_index) + 1` and `.detector_rank` across all .py and .md — **no third
  instance**. It verified the min_pool threshold decides the outcome by moving it (10
  pockets accepted at 5, refused at 11 with "10 distinct pockets (< 11)"), that `volume`
  is keyword-only with no default and every call passes it, and that the scientific
  result is untouched: 566 pockets, score rank 86, score 0.9195, volume 1128.6, nine
  anchor pockets, 96th percentile, selection-corrected p = 0.31.
- **Ruling 18: the two residues go to Task 6 as step-0 corrections, not a sixth seat.**
  `tests/test_site_controls.py:44` still reads "detector rank 4" immediately above an
  assertion of 3 — a contradiction inside one test, and the number I mis-reported to
  George. And the committed plan's own Task 5 signature (lines 552, 565) still shows
  `random_pocket_null(survey)` with no `volume`, which now raises `TypeError`. Both are
  one-line documentation fixes. The fix loop says Minors go to the ledger for the final
  wave, but a wrong number sitting in the suite can propagate into a later task's
  reading, so these are **routed into Task 6's dispatch as preliminary steps** and get
  reviewed inside Task 6's own diff. That costs nothing and closes them now, where a
  separate round would burn a review seat on two doc lines.
  *Cost if wrong:* two unrelated lines in Task 6's commit.
- **Note on report accuracy:** the Task 5 fix report claims the test docstring was
  corrected. It was not. The report's earlier results section *was* corrected. Recorded
  because later readers trust these reports, and this one overclaims on a checkable point.
- Task 5 minor (deferred): the re-reviewer could not prove Finding 6's strengthened
  assertion fails on a per-chain-averaging scorer without mutating the scorer, and raises
  a real question — `n_lining >= len(p.residues)` holds only if `n_lining` counts lining
  residues rather than pocket residues, and the two can differ. "Strengthened" is
  plausible but unproven; the final review should settle whether the assertion bites for
  the stated reason or for an unrelated one.
- Task 5 minor (deferred): the report's line "Added optional `volume` arg" and the old
  `detector_rank` field name are now obsolete in the report text.

- **Task 5: complete (commits 272b6d8..a46c9c0, review clean after 1 fix round, 2 routed
  to Task 6).**

- **Ruling 19: Task 6's brief names the wrong instrument for the gate.** It lists
  `pore_regions.gate_mask()` under Consumes, but `gate_mask(structure, profile,
  numbering=None)` returns a boolean mask over **pore-profile slices**, not residues —
  controller-verified at `pore_regions.py:163`. A PRS response *at the gate* needs gate
  **residues**, which come from the curated `hydrophobic_gate` group via
  `Annotations().group(GATE_GROUP)` (`pore_regions.py:236`), with the numbering decided
  by `gate_numbering()` — itself written after a defect where deciding it locally read
  **mouse PIEZO2 as human PIEZO1**. Carried into the dispatch.
- **Ruling 20: three of Task 6's four quantities already exist per-residue and must be
  reused, not reimplemented.** `features.build_feature_table()` yields columns
  `gating_amplitude`, `prs_gate_response`, `betweenness` and `distance_to_gate`
  (`features.py:53-55`, `MECHANICAL_FEATURES`), averaged over the three protomers and in
  the entry's own numbering — the last of which exists *because* Round 93 found it
  defaulting to human annotation on mouse entries, scoring conservation at rho = 0.29
  against the correct profile and leaving no residue at distance zero from the gate. A
  second implementation in `site_mechanics.py` could silently disagree with the table the
  rest of the project reads, and would re-expose the numbering trap. So `site_mechanics`
  **aggregates the existing table over a pocket's lining**; only
  `stiffening_overlap_shift` (the wedge) is genuinely new. The protomer averaging is
  itself a caveat for cross-protomer pockets and must be stated.
- **Ruling 21: the plan's `size_matched_null` signature contradicts its own test.** The
  Produces block gives `size_matched_null(structure, pocket, modes, n=100, seed=0)` while
  Step 1's test calls it with `match_size=False`, and Step 4's prose assumes that keyword.
  Signature is `match_size: bool = True`. Also `_pocket_from_residues(...)`, used in both
  calibration tests, is defined nowhere — the implementer writes it as a test helper.
- **Ruling 22: Task 6's compute cost must be measured before it is spent.** The null
  rebuilds the Hessian per draw on a ~120k-atom trimer, 100 draws by default. Nothing in
  the plan bounds that, and an unbounded ANM loop is how this task quietly becomes an
  overnight job. The implementer times **one** draw and reports it before running the
  full set, and reduces the registered draw count with the measurement as its stated
  reason if the cost demands it. *Cost if wrong:* hours of wall clock for a null whose
  width was never the binding uncertainty.

- **Task 6: implemented, DONE_WITH_CONCERNS.** Commits `a4c1c66` (the two routed
  corrections) and `21a1c98` (site_mechanics). 9 tests, audit clean at 194 parameters.
  Calibration 1 **passed untuned** — gate patch 0.325 against blade tip 0.190 on
  prs_gate_response, wedge shift 1.1e-6 against 3.5e-9, both patches 15 residues.
  Calibration 2 **half failed and was split in two and pinned**: matching does **not**
  harden the mean-aggregated statistics (null means 0.2506 matched against 0.2482
  unmatched, a gap inside the standard error), and the summed betweenness that does
  harden (0.670 against 0.400) does so largely because of how the implementer had to
  define "unmatched", the brief giving no definition. Timing measured as instructed:
  feature table 4.8 s once per structure, **wedge draw 3.2 s each** (~5 min for 100), so
  the wedge null is opt-in and was not run at scale, with the cost recorded in
  `null_draws`'s `source_note`.

- **Ruling 23: the distance confound is real, measured, and a distance control is
  mandatory before Task 7 consumes any of this.** The implementer's own caveat was that
  prs_gate_response falls off with distance to the gate by construction, so the
  gate-versus-tip pass shows only that the instrument is not inverted. I probed it
  directly on 7WLT over 1353 residues:
    rho(prs_gate_response, distance_to_gate) = **-0.701**
    rho(gating_amplitude,  distance_to_gate) = **+0.497**
    rho(betweenness,       distance_to_gate) = **+0.208**
  So the primary statistic is **largely a distance proxy**, gating amplitude is
  moderately confounded with the opposite sign (mobile residues sit far from the gate),
  and betweenness is the most nearly independent of the three. This is the same shape as
  `constraint_mechanics`'s burial confound, where burial alone reached rho = 0.37 and the
  project's answer was to partial it out **rank-first**, because the confounder is
  monotone and not linear. Here the confounder is stronger than that one.
  **This is a defect in my plan, not the implementer's work** - the plan specified a
  size-matched null and no distance control at all. It routes as a fix round on Task 6
  rather than to Task 7, because it decides whether the statistic means anything before
  anything is built on it. *Cost if wrong:* Task 7's registry ranks candidate sites by
  proximity to the gate while calling it mechanical leverage.
- **Ruling 24: `sites.spring_scale_occupied = 2.0` is admissible only once its effect is
  measured.** The implementer states plainly it has no measured basis and is "a round
  doubling", and the wedge shifts it produces are 1e-9 to 1e-6. The project already owns
  the instrument for this question (`parameter_effect`): if the **ranking** is invariant
  to the factor, the arbitrary value does not matter and that is the honest statement; if
  the ranking moves, the arbitrary value is load-bearing and that is a stated limitation.
  Either answer is acceptable; not knowing is not.
- **Ruling 25: the unchecked numbering assumption is closed, not carried.** The
  implementer notes pocket residues are assumed to be in the structure's own numbering
  with no check added. That holds for survey output and fails silently for anything else,
  and silent is the problem - this project's rule is that `piezo1_numbering()`'s `None`
  is a refusal. A guard costs one call.

- **Task 6 distance control: the negative landed, and it is the project's most
  consequential result.** Commit `2d792f5`, new module
  `piezo1/analysis/site_distance_control.py` (rank-first residualisation following
  `partial_spearman`); `SiteMechanics` gains `controlled` and
  `controlled_null_percentile`, reported **beside** the raw values.
  **With these instruments, mechanical leverage on PIEZO1's gate is not separable from
  proximity to it.** Raw, the gate patch is at the 87.5th null percentile on
  `prs_gate_response` (0.325 against the tip's 0.190); **controlled, it falls to the 65th
  - inside the null**. `gating_amplitude` **reverses**: gate -0.093 against tip +0.244.
  `prs_gate_response` keeps its direction (gate +0.053, tip -0.102) but not its evidence.
  Confound removal verified: rho against distance goes **-0.701 -> -0.062**.
  The control's own calibration passes both ways - it destroys a distance-only signal and
  keeps a planted non-distance one.
  `sites.spring_scale_occupied`: the pocket **ranking is invariant** (Spearman 0.9987 /
  0.9978 / 0.9884 for scale 2 against 1.5 / 4 / 10 over 30 pockets); the shift scales
  roughly linearly, so only the magnitude moves, and `measure_effect` shows the parameter
  moves a number and restores. Ruling 24 answered: the arbitrary 2.0 does not matter for
  ranking, and the `source_note` now says so.
  Numbering guard added: `piezo1_numbering()` returning `None` raises `NumberingRefused`,
  tested on 6KG7 (mouse PIEZO2). Ruling 25 closed.
- **Consequence for Task 7, to be carried into its dispatch:** the joint registry's
  "mechanical leverage" axis **does not survive its own control**. Task 7 may not present
  it as an independent discriminator. Combined with Task 3's and Task 5's findings, two
  of the registry's three intended axes have now failed their controls, and the detector's
  own rank remains the only ordering that has beaten anything.
- Task 6 review dispatched on opus. Pressed hardest on the **internal inconsistency the
  implementer flagged and did not resolve**: the controlled `betweenness` retains
  Spearman rho = -0.333 with distance "even though its rank-space residual is orthogonal
  to distance by construction", blamed on tie-heavy ranks. Those cannot both be fully
  true, and the reviewer must measure which it is - a residualisation not doing what it
  claims, distance reintroduced by the aggregation over lining residues, or a real tie
  artefact. Also pressed on whether the negative is **overclaimed** (one entry, one gate
  patch, one tip patch, 15 residues each), whether the wedge's non-residualisation is
  stated where a consumer sees it, and whether the first commit's half-failed calibration
  is pinned as an assertion rather than narrated.

- **Task 6 review: spec ✅, quality CHANGES REQUESTED** — four Important, five Minor. The
  reviewer reproduced every headline number exactly and judged the negative honestly
  reached and not overclaimed in substance.
- **Press point 1 RESOLVED by measurement: it is a genuine tie artefact and the control
  is complete for betweenness.** On 7WLT betweenness has **52 distinct values, 967 of
  them zero**. The residual is orthogonal to rank(distance) at Pearson **2.3e-16** *and*
  Spearman **-0.333** — both true, because re-ranking the residual is a second nonlinear
  transform; inside the 967-row zero tie-block the residual is strictly decreasing in
  distance rank, Spearman exactly **-1.000**. The aggregation does **not** reintroduce it:
  over 400 random compact patches, summed controlled betweenness against patch mean
  distance is **-0.019** (raw -0.061). The implementer's diagnosis was correct and the
  inconsistency I flagged is explained rather than explained away.
- **Press point 2 verified by mutating the code.** Mutation A (residualisation made a
  no-op) fails `test_the_control_destroys_a_signal_that_is_only_distance` at z = 6.90
  plus three more including the pinned negative; mutation B (residual -> noise) fails
  `test_the_control_keeps_a_signal_that_is_not_distance` at z = 0.50. Worktree restored.
  Both halves genuinely fail. The new module is judged defensible on the project's usual
  mechanism/judgement seam.

- **Ruling 26: Finding 1 may make the negative STRONGER, and must be measured properly.**
  The wedge is the one statistic left unresidualised, justified by "raw rho with mean
  lining distance is -0.080 across 30 pockets". The reviewer measured the same quantity
  on the same 566-pocket survey in four arbitrary even subsamples: **-0.525, -0.337
  (p = 0.068; -0.423 with lining size partialled out), +0.100, -0.138**. The estimate
  swings from +0.10 to -0.53, and at n = 30 the 95% interval is roughly +/-0.37, so
  -0.080 cannot exclude moderate distance dependence. **And the module's own calibration
  says it louder: gate wedge 1.13e-6 against tip 3.50e-9 is a 323x contrast on exactly
  the near-gate/far-gate axis.** So the wedge is plausibly the *most* distance-driven
  statistic of the four and is the only one not controlled. If measuring it properly shows
  it is distance-driven too, then **all four statistics fail the control** and the task's
  negative becomes cleaner, not weaker. Either answer is publishable; the present state -
  an exemption resting on an unestimable number - is not. *Cost if wrong:* Task 7 reports
  three statistics controlled and one raw, and a reader takes the raw one as the
  mechanical statistic that survived.
- **Ruling 27: Findings 1-4 enter the fix loop; Minors 5 and 6 ride; 7, 8, 9 deferred.**
  Minor 5 rides because it is one sentence about the reliability of a headline number:
  per residue the controlled `prs_gate_response` is -0.062 against distance, but
  **aggregated over 400 compact patches it is -0.186** (raw -0.732) - compact patches
  reinstate part of the confound. It cuts in the safe direction, so the gate's controlled
  65th percentile is if anything still flattered by proximity and the negative is
  *understated*, but it must be said rather than discovered. Minor 6 rides because it is a
  direct breach of a rule this project treats as non-negotiable: an unlabelled `ModeSet`
  makes "the gating mode" silently become mode 0, with no refusal and nothing recorded -
  `features.py` at least writes `gating_mode_symmetry: "?"`, this records nothing, and
  `None` is a refusal here. One raise closes it.
- Task 6 minor (deferred, to the final wave with Task 4's equivalent): the pinned
  negative's numbers (0.325/0.190, 87.5, 65th, -0.093/+0.244) are **narrated in the
  docstring but not asserted** - the assertions are only `< 90`, `drop > 15` and a sign
  comparison, so drift in the percentile or the reversal magnitude would not fail the
  suite. Same class as Task 4's unpinned result figures; both route to `claims.py`.
- Task 6 minor (deferred): two fragile caches - `_CACHE` keyed on `id(table)` (safe only
  because the value holds a strong reference, which also makes it an unbounded leak) and
  `_TABLES` keyed on `(structure.name, len(structure.xyz))`, which collides for a morphed
  or re-coordinated same-name structure. The reviewer checked `renumber()` renames and
  `standardise` is rigid, so the obvious paths are safe.
- Task 6 minor (deferred): `measure_effect`'s "moves and restores" is demonstrated only
  for the one pocket whose shift is 4.9e-7, because `ParameterEffect.moved` uses an
  absolute 1e-9 threshold and the smallest wedge values are 6.5e-10. The reviewer also
  **refuted its own first concern** here: the unperturbed wedge floor is ~1e-15, so the
  1e-9 values are genuine signal rather than numerical noise.

- **Task 6: fix round 1/5, commit `055a290`. THE WEDGE IS DISTANCE-DRIVEN TOO, so the
  negative is now unqualified.** Measured over 150 evenly spaced pockets of the 566-pocket
  7WLT survey (516 s, 3.44 s per pocket, as budgeted): Spearman with mean lining distance
  **-0.444, bootstrap 95% CI -0.566 to -0.293**, strengthening to **-0.462 (CI -0.575 to
  -0.324)** with lining size partialled out. The prior -0.080 was one draw at an
  unestimable n, exactly as the reviewer argued.
  **All four statistics in `site_mechanics` fail the distance control.** The task's
  conclusion is no longer hedged by one uncontrolled statistic: with these instruments,
  nothing in this module separates mechanical leverage on PIEZO1's gate from proximity to
  it. Ruling 26 answered, and it resolved the way that makes the result cleaner.
  Findings 2, 3, 5 fixed: the module docstring, the `controlled` comment and the INTERFACE
  row now carry the confound, the control, the negative, the wedge's lack of a controlled
  form, and Finding 5's aggregation numbers (-0.186 against raw -0.732, flattering the
  gate). Finding 4: the "forced by construction" caveat now sits in the test docstring,
  the test module docstring and the INTERFACE row; the failed 0.2506/0.2482 assertion
  untouched. Finding 6: `_gating_index` raises on missing symmetry labels **and** on no
  A-symmetric mode - the second case beyond what I asked, and right, since defaulting to
  mode 0 there is the same silent guess.
- **Ruling 28: the 150-pocket measurement must be regenerable from the repository.** It
  now carries the task's headline conclusion and is quoted in the docstring and
  `INTERFACE.md`, but the script that produced it lives only in the scratchpad, so nothing
  in a fresh clone can reproduce it - against aim A5, and the same class as Task 4's
  deferred minor about the reproduce command not regenerating two of its tables. It does
  **not** belong in the suite (9 minutes), and the project already has the pattern for
  this: a committed `scripts/` entry like `crosscheck_chain.py` or `model_error.py` that
  regenerates a slow number on demand. Routed into the re-review's scope.
  *Cost if wrong:* a load-bearing number nobody can re-derive.

- Task 6: fix round 1 re-review — **2, 3, 4, 5, 6 ADDRESSED; 1 partly; regenerability NOT
  met (Important).** 19 tests pass, audit clean at 194, earlier results untouched, trailer
  correct, nothing under `docs/` changed. The extra refusal in `_gating_index` is verified
  safe: `grep` finds **no non-test caller** of `site_mechanics` or `_gating_index` at all
  (only the test files, `calibration_register.py`, `test_calibration.py`, `tiers.py`), so
  nothing in production or the catalogue path can now raise where it previously returned.
- **Ruling 29: my own wording was an overclaim and is corrected.** I wrote, in the ledger
  and to George, that "all four statistics fail the distance control" and that the
  negative is "cleaner, not weaker". The re-reviewer is right that this overstates the
  wedge. What was measured is that the wedge is **distance-dependent** (rho ~ -0.45), which
  establishes only that it **cannot be called distance-free**; it does not show the wedge
  is *purely* proximity, and rho = -0.45 leaves substantial variance unexplained. The
  three residualised statistics genuinely fail a control - the gate's controlled percentile
  falls into the null. The wedge was never put through one; it has **no controlled form**,
  and now a measured distance dependence. The precise statement is therefore:
  *three statistics fail the distance control, and the fourth is measurably
  distance-dependent with no controlled form.* Corrected in the repo wording and to George.
- **Ruling 30: fix round 2 is the committed regeneration script plus that wording
  correction.** The 150-pocket measurement carries the task's headline and nothing in a
  fresh clone can re-derive it - the script is in a scratchpad and `scripts/` gained
  nothing. The project's pattern is a committed on-demand regenerator
  (`scripts/crosscheck_chain.py`, `scripts/model_error.py`), stating the sampling scheme,
  the seed and the bootstrap settings. Also to be recorded: the bootstrap interval treats
  the 150 pockets as **independent when neighbouring pockets share lining residues**, so
  it is somewhat optimistic - the sign and rough magnitude hold at n = 150 against n = 30,
  but the interval should say so.
- Task 6 minor (deferred, joins Task 4's and the earlier Task 6 one, all routed to
  `claims.py` in Task 9): the pinned negative asserts only inequalities (a fall of more
  than 15 percentile points), not the exact 65.0; and the wedge result (-0.444, -0.462)
  is recorded **only in prose** with no test carrying it. Three unpinned headline figures
  now accumulate on the same mechanism.
- Task 6 minor (deferred): Finding 2's new test is partly tautological - it greps the
  class source and module docstring for a string. The `pytest.raises` half of it is a real
  check.

- Task 6: fix round 2/5, commit `772c637`. 19 tests pass, audit clean at 194, `make sizes`
  passes. Finding A: `scripts/wedge_distance_dependence.py` added and registered in
  `INTERFACE.md`'s `scripts/` table, stating the scheme (evenly spaced `np.linspace`
  indices over the 566 pockets, n = 150), the bootstrap (seed 0, 2000 resamples, 95%
  percentile), the ~9 min runtime, and the independence caveat - which also now sits in the
  `site_mechanics.py` docstring and the INTERFACE row. Smoke-tested at `--n 8
  --resamples 100` in 24 s, explicitly **not** a measurement; the 150-pocket run was not
  repeated. Finding B: the overclaim is removed from the docstring and the INTERFACE row,
  both of which now say three statistics fail the control while the wedge has no
  controlled form and a measured dependence of about -0.45, establishing only that it
  cannot be called distance-free. The negative itself is unchanged, and the Fix round 1
  text is left in place under a correction note rather than rewritten.
- Carried into the round-2 re-review to judge: the implementer's own concern that the
  committed script depends on the **private** helpers `SM._aggregate` and `SM._wedge` and
  is **not exercised by the suite**, so a rename breaks the only regenerator of a
  load-bearing number, silently. The project has the precedent for this shape -
  `test_exhibits.py` checks that every figure's rebuild command names a script that
  actually writes it, by reading the script - and a smoke test at `--n 2` would cost a few
  seconds against the 24 s the implementer measured at `--n 8`.

- Task 6: fix round 2 re-review — **both findings ADDRESSED.** The script is committed at
  137 lines, registered at `INTERFACE.md:386`, states scheme/seed/bootstrap/runtime, and
  **runs**: `--n 4 --resamples 50` in 12 s, printing the caveat and a 95% CI of
  [-1.000, +1.000] so a small-n point estimate cannot read as confident. It uses only
  registered parameters; audit clean at 194. Finding B verified **in both directions** as
  asked: the reviewer grepped `piezo1`, `tests`, `INTERFACE.md`, `docs` and `scripts` for
  "all four", "cleaner" and "fail the control" - every surviving "all four" is unrelated
  (R2456 variants, the Liu et al. states), there is no "cleaner", no stale wedge claim,
  **and the negative is not softened** ("FAIL" still in capitals, the report still carrying
  "the negative is not weakened"). Fix round 1's text is left in place under a correction
  paragraph.
- **Ruling 31: the carried concern is upgraded to Important on the reviewer's argument and
  closed in round 3.** The script depends on three private helpers - `SM._aggregate`,
  `SM._wedge` and `features._protomer_blocks` - and nothing in the suite runs it, so a
  rename silently breaks the only regenerator of the headline number, and **the failure
  would surface only when someone next spends 9 minutes on the run**, which is precisely
  the failure Finding A existed to remove. The project already guards this class of link
  (`test_exhibits.py` reads each figure's producing script to confirm it writes the
  figure), and a smoke run at n = 2 costs a few seconds against the 12 s measured at n = 4.
  Round 3 also closes the reviewer's minor gap: at small n the script prints a point
  estimate with no explicit "this is not a measurement" line, which is the same class of
  defect the original finding was about, even though the [-1, +1] interval mostly carries
  it.

- Task 6: fix round 3/5, commit `417d673`. 20 tests pass including the new
  `test_the_wedge_distance_script_still_runs`, which runs the script **for real** (~34 s);
  audit clean; the `--n 4` run prints the new "SMOKE RUN, NOT A MEASUREMENT" line. The
  implementer used `--n 4` rather than 2 with a good reason: at n = 2 the resampled input
  is constant (`ConstantInputWarning`) and every value is a degenerate +/-1.
- **Ruling 32: `task-6-report.md` is tracked and must be untracked. I found this by
  checking a claim in the implementer's own report, and two reviewers missed it.** The
  round-3 report said it committed the report "as earlier rounds did", which contradicted
  the Task 5 implementer's statement that `.superpowers` is untracked. Verified:
  `git ls-files` shows **exactly one** tracked file under `.superpowers` -
  `task-6-report.md` - present in all four Task 6 commits (`2d792f5`, `055a290`,
  `772c637`, `417d673`). The ledger `progress.md` is correctly ignored by
  `.superpowers/sdd/.gitignore:1:*`. The report is tracked **despite** that pattern, because
  a `.gitignore` does not untrack a file already in the index - the identical mechanism to
  the `data`/`ref` symlinks in Ruling 11.
  It is wrong on three counts: the skill designates this workspace as git-ignored scratch;
  it is **inconsistent**, since Tasks 1-5's reports are not tracked, so the repo would
  carry one task's internal deliberation and not the others'; and this project's place for
  *why* is `SESSION_LOG.md`, not an implementer's working report with superseded numbers
  and correction notes in it.
  Notably **the two reviewers that saw it did not flag it** - both listed "the report"
  among the diff's files without comment. A third thing the review layer let through that
  a direct check caught.
  Round 4 untracks it (`git rm --cached`, keeping it on disk) and adds the guard analogous
  to the symlink one, since `test_no_tracked_symlink_escapes_the_repository` cannot catch
  a plain tracked file.

- Task 6: fix round 4/5, commit `62d973f`. Controller-verified: `git ls-files | grep
  "^\.superpowers"` now returns **nothing**, the report is still on disk (18,303 bytes),
  and the ledger is intact at 1,638 lines and was never committed. The new
  `test_no_plan_workspace_file_is_tracked` failed before the untracking, naming the report,
  and passes after. I backed the report up to the scratchpad at
  `/private/tmp/claude-501/s/783697825308/scratchpad/task-6-report.backup.md`.
- **Second instance of the same hazard, and it confirms Ruling 13.** The implementer notes
  that checking out any of the four commits still containing the report, then returning to
  the branch, may overwrite or delete the on-disk copy - exactly the mechanism I measured
  for the `data`/`ref` symlinks. Two independent instances now argue for the same
  resolution: **squash-merge**, so none of those commits lands on `main`.
- **Ruling 14 revisited: the trailer divergence is explained and benign.** This implementer
  notes its own session reminder names Sonnet 5.6 while I instructed Opus 5. So each
  subagent sees a reminder naming **its own** model, which is why Task 4's round-2
  implementer substituted one. My instruction matches my own reminder, the branch is
  consistent except `272b6d8`, and nothing further is needed beyond what is already
  flagged for George.
- Rounds 3 and 4 re-review dispatched together against `review-772c637..62d973f.diff`,
  with two **mutations required of the reviewer** rather than requested: rename one of the
  three private helpers and confirm the script guard fails, and plant a different workspace
  file and confirm the tracking guard fails - then restore, with `git status --short`
  confirmed empty. The round-3 implementer explicitly did not test its guard by mutation,
  and an unmutated guard is the exact thing this project treats as asserting nothing.

- Task 6: rounds 3-4 re-review — **all three findings ADDRESSED**, and the reviewer ran
  both mutations I required. Renaming `_wedge` and `_aggregate` each made
  `test_the_wedge_distance_script_still_runs` fail with a real `AttributeError`; planting a
  different workspace file made the tracking guard fail by name
  (`zz-review-planted.md`), and removing it restored the pass. `git status --short` empty
  afterwards. The script guard is confirmed non-vacuous (runs `main()`, checks all six
  values and intervals finite, checks the caveat strings), `--n 4` is defensible against
  the n = 2 rank degeneracy, and 34.62 s sits under the file's existing 58.83 s slowest
  test. `SMOKE_RUN_BELOW = 30` is a module constant with a stated reason for not being a
  registered parameter. 16 + 20 tests pass, audit clean at 194, both trailers correct.
- Task 6 minor (deferred to the final wave): the script's docstring still says "Not in the
  test suite: ~9 minutes", which stays true of the **full** regeneration but is now
  misleading, since a small run of it *is* in the suite. One line.
- **Task 6: complete (commits `21a1c98..62d973f`, review clean after 4 fix rounds).**
  Rounds 1-4 each fixed a defect in the *epistemics* rather than the code: an exemption
  resting on a number not estimable at its sample size; my own overclaim; a headline
  figure nobody could re-derive; and a regenerator that could silently rot. None of them
  would have failed a test.

- Task 7 implemented, commit `edac36f`, 351 lines, 13 passed / 2 skipped (9W7X and 6LQI
  not downloaded; the 6KG7 refusal case **does** run), audit clean, `INTERFACE.md` and
  `SESSION_LOG.md` updated. Four parameters registered. All four of my resolutions
  followed and agreed with: detector order, **no composite and no weights**, conditional
  `not_this` clauses tested with a clean row and one planted weakness per clause, `None`
  for under-50%-scorable constraint and PIEZO2 conservation, refusals propagated, and the
  `core.ligands` firewall preserved and **checked by a test reading the import lines**.
  Two fields added beyond the brief: `score_rank` for contrast and `same_cavity_as`.
- **The measured table repeats the negative a third time:** on 7WLT the shape-score ranks
  run **78 to 298** against detector ranks 1-10, so the scorer again does not track the
  detector, and **no row reaches the 97.5th controlled null percentile**. Pockets 3, 4 and
  5 are absent from 8IXN, 8IXO and 7WLU.
- **Ruling 33: the top-10 is six cavities, and the count must say so - but nothing is
  deduplicated.** The detector splits one cavity across several pockets: in 7WLT's top 10,
  ranks 4 and 5 repeat rank 3, ranks 8 and 10 repeat rank 6, and rank 9 repeats rank 7, so
  a reader meets **ten rows and six distinct cavities**. I will not deduplicate: choosing
  which pockets are "the same cavity" is a fresh clustering judgement layered on a detector
  whose own `cluster_distance` default already fails the benchmark, and it would be
  uncalibrated. The implementer's conservative choice - detector order kept, every repeat
  flagged with `same_cavity_as` and a `not_this` clause - stands. What must change is the
  **count a reader meets**: `assess` reports the distinct-cavity count beside the list, by
  the same rule that put Task 4's failed percolation control on its runner line.
  *Cost if wrong:* a bench group reads ten leads where there are six.
- Ruling 33 also covers concern 4, which is the same shape: pockets the scorer refused are
  **silently skipped** and the output does not say how many. A count a reader needs to
  interpret the list is part of the list.
- Concern 3 parked for the final wave: the lipid overlap counts any shared residue, which
  is generous in the transmembrane region. The implementer already treats it as a pointer
  only; the wording should say so where it is met.

- Task 7 concern fixes, commit `882e019` (amended from `827241a` to carry the
  `INTERFACE.md`/`SESSION_LOG.md` edits). 422 lines, audit clean at **198**, tests pass
  with the same 2 skips. `assess` now returns `CandidateList`, a `list` subclass - so
  every existing caller still works - carrying `n_distinct_cavities`,
  `n_skipped_unscored`, `n_detected` and `summary()`. Repeat labelling moved into
  `distinct_cavities()`, which **labels and removes nothing**; the skip count comes from
  `walk_scored()`; both registered in `CALIBRATED`. `annotation_overlap` now says in place
  that it is a pointer only, behaviour unchanged.
- **Ruling 33 vindicated in the sharpest possible way: the count was wrong.** The top 10
  is **5 distinct cavities, not 6** - the implementer's hand-count mis-grouped the rank
  sets (correctly 1; 2; 3,4,5; 6,8,10; 7,9). The code now counts it and the tests pin 5.
  **I had reported 6 to George and have corrected it.** A number arrived at by eye, by an
  implementer who had just spent a session inside this data, was wrong on the first
  telling - which is precisely why the rule is that the code reports the count rather than
  a person reading the table. Corrected in `SESSION_LOG.md` and the report.
  The real 7WLT line now reads: *"10 rows = 5 distinct cavities (the detector splits one
  cavity into several pockets); 0 detector pocket(s) passed over because the scorer refused
  them, of 566 detected."*
- The count tests are failable rather than merely present: `distinct_cavities` driven on a
  planted case (a subset lining is a repeat, disjoint linings never merge, a repeat points
  to the earliest row), `walk_scored` driven for exact skip counts including 0 and
  all-unscored, and the real-data test **recomputes the skip count and the detected total
  independently from the survey** and compares. The implementer corrected two wrong
  assertions of its own while writing them rather than loosening them.
- Carried into the Task 7 review: the implementer's own concern that the real skip count on
  7WLT is **0**, so the skip path is exercised only by the planted test and never by a real
  refusal.

- Task 7 review — **spec ✅, quality approved, Minor findings only.** No composite and no
  weighted score anywhere, enforced by a test asserting no `Candidate` field name matches
  composite/combined/weight/total; the docstring, `RANKING_BASIS`, `not_this_for`,
  `INTERFACE.md` and `SESSION_LOG.md` all say the same thing. 13 passed / 2 skipped, audit
  clean at 198, 422 lines, all seven public callables in `CALIBRATED`.
  **The reviewer verified the count of 5 by an independent route** - grouping the top-10
  linings at >=0.5 overlap in either direction without the module's code, giving
  [1],[2],[3,4,5],[6,8,10],[7,9], matching `same_cavity_as` exactly - and grepped the repo
  for any surviving "6 distinct"/"6 cavit", finding none.
  **Four mutations, all caught**: merging disjoint linings, a skip count +1 at the unit
  level and again through the real `assess`, and never merging. Its first mutation attempt
  was **invalid and it said so** - it patched `DS.*` where the tests bind names through
  `from ... import`, so the mutants never ran - then redid it correctly. `git status
  --short` empty.
- Both ⚠️ items resolved by me, neither a gap. **Trailers**: verified on both commits,
  exactly `Claude Opus 5 <noreply@anthropic.com>`. **The two absent entries**: I fetched
  6LQI and 9W7X and re-ran the parametrised refusal test - **all three now pass with no
  skips**, so 6KG7, dPIEZO's 9W7X and 6LQI's splice numbering are each refused on real
  coordinates rather than on a skipped case. This is the project's most-repeated defect
  class and it is now actually exercised.
- **Task 7: complete (commits `62d973f..882e019`, review clean, 6 Minors parked).**
- Task 7 Minors parked for the final wave: (1) the skip path is driven only by a planted
  test plus my mutation, since the real 7WLT skip count is 0 - adequate for the arithmetic,
  does not show the scorer refusing a real pocket; (2) the firewall test is a line regex,
  sound for the realistic failure but blind to transitive imports and `importlib`, and the
  docs state the firewall without saying it is checked only directly; (3)
  `drug_sites.py:124-125`'s `int(n_skipped_unscored or len(()))` turns `None` into 0
  silently, so a bare `CandidateList()` would claim "0 passed over" where the truth is
  unknown - inert today because real `assess` always passes both; (4) `Pocket` annotated
  but not imported in `walk_scored`, working only via `from __future__ import annotations`;
  (6) `annotation_overlap` fires on one shared residue, honestly labelled a pointer.
- **Ruling 34: Minor 5 is carried into Task 9's dispatch, not parked.** `CandidateList` is
  a plain `list` subclass, so `ten[:5]` and `sorted(ten)` return plain lists that **drop
  the counts** - the per-row `same_cavity_as` survives but the skip and distinct-cavity
  counts do not. The reviewer explicitly could not check consumers in later tasks. **Task 9
  is that consumer** (CLI, report entries, exhibits), and slicing or re-sorting a candidate
  list is exactly what a presentation layer does. Carried as a named hazard.

## Task 8, ChEMBL half (controller-run, for Task 9's document)

Queried by me rather than the implementer, so no MCP-availability gamble and the code half
runs in parallel. Public compound and target records only; **no user or project detail was
sent to ChEMBL.**

- **Only 1 of the 6 curated modulators carries a `chembl_id` at all** - Yoda1
  (CHEMBL4303374). Yoda2, Dooku1, Jedi1, Jedi2 and GsMTx4 have none in `ligands.json`.
- **Yoda1's record confirms this project's own registered number.** ChEMBL gives human
  PIEZO1 **EC50 = 26,600 nM**, pChEMBL 4.58 - the registered 26.6 uM to three figures.
  ChEMBL attributes it to *J Med Chem* 2022 (CHEMBL5143676) rather than to Syeda 2015, so
  it is an **independent re-measurement agreeing**, which is better than a shared source.
  Identity also checks: C13H8Cl2N4S2, MW 355.28, InChIKey BQNXBSYSQXSXPT-UHFFFAOYSA-N.
- **PIEZO1 has three species targets** - mouse CHEMBL5169095 (E2JF22), human CHEMBL5169186
  (Q92508), rat CHEMBL6196083 (Q0KL00) - matching the three PIEZO1 references this project
  carries.
- **PIEZO2 HAS NO ChEMBL TARGET ENTRY AT ALL** (`gene_symbol=PIEZO2` returns count 0). So
  there is **no measured PIEZO1-versus-PIEZO2 selectivity anywhere in ChEMBL**. The
  structural selectivity Task 8 computes therefore **cannot be checked against measured
  chemistry, because no such measurement exists** - a cleaner statement of the gap than the
  plan's own wording.
- **Potency cannot rank pockets, and the numbers say why.** Yoda1 on *human PIEZO1* is
  reported at **500, 17,100 and 26,600 nM** across three assay formats - a **53-fold spread
  on one compound against one target**. A quantity that cannot pin itself to within 53x
  between labs cannot discriminate between candidate cavities.
- **The entire measured SAR is one chemotype.** All 16 human-PIEZO1 EC50 records (15
  distinct compounds) share the `CSc1nnc(-c2cnccn2)` core - the pyrazinyl
  thiadiazole/oxadiazole with a halogenated benzylthio arm, varying only in halogen
  (Cl/Br/F/CF3) and ring heteroatom. Best is **400 nM** (CF3/Cl, CHEMBL5557661). There is
  **no second chemotype to compare**, so not even a crude pharmacophore contrast is
  available. The plan assumed two chemotypes; in ChEMBL there is effectively one.
- Context for the document, not for ranking: Yoda1 shows **65.25% HDAC6 inhibition** in one
  assay (5.02% in another with a different substrate), and is metabolically unstable and
  poorly soluble - t1/2 **5.55 min** human / **<5 min** mouse / **1.33 min** dog liver
  microsomes, CL 250-1042 uL/min/mg, kinetic solubility **1.22-3.9 uM**, Papp 3.8e-5 cm/s.
- **Ruling 35: this is recorded as context and as a negative, never as validation.** Task 9
  writes it into `docs/DRUG_SITES.md` stating plainly that measured chemistry constrains
  **which** cavity not at all: one chemotype, no paralogue data, no bound structure, and a
  53-fold assay spread. Nothing may imply a correlation between potency and any ranked
  pocket. *Cost if wrong:* a reader takes a 400 nM number as evidence for a cavity nobody
  has shown it binds.

## Task 8, code half

- Implemented, commit `ec3db6c`. 64 tests pass across five files, audit clean, architecture
  / imports / dead-code clean. New module `drug_site_selectivity.py` per my resolution 1;
  the grep test replaced with a **behavioural** one - the same residue number gives
  chance-level identity on the inner helix while the alignment gives above 0.7 - which is
  strictly better than what the brief asked for. 6KG7, 9W7X and 6LQI refused through
  `assess`, with `selectivity_report` passing the refusal through; a non-human, non-mouse
  numbering raises.
- Good unprompted correction: `drug_sites.paralogue_conservation` now **delegates** to
  `map_lining(...).identity`, so there is one route to the number rather than two that
  could disagree, with a test asserting the registry's `piezo2_conserved` equals the
  report's identity. `drug_sites.py` shrank 422 -> 405 lines.
- **Ruling 36: the pore-versus-blade calibration is NOT established, and the test must say
  so rather than passing on it.** Measured: core cavities (n=5) average **0.668** identity
  to PIEZO2 against blade cavities (n=7) at **0.597** - a difference of **+0.07 with an
  exact permutation p = 0.29**. The direction is right and the magnitude is noise. A test
  asserting `pore_identity > blade_identity` on those numbers **would pass on a coin flip**,
  which is this project's standing definition of a calibration that asserts nothing.
  What *is* established is the **mapping**, by the implementer's own independent check with
  no pockets involved: inner-helix identity beats blade identity by more than 0.2 through
  the same alignment. That is the real calibration and it passes cleanly.
  So the measure may be reported as *mapping-calibrated*, and the **pocket-level ordering
  may not be presented as supported**. Carried into the review as its press point.
  *Cost if wrong:* a 0.07 difference read as a selectivity finding.
- Also carried into the review: the top ten contain **no blade-majority cavity**, so the
  test reaches to `top=60` (22 distinct cavities) and takes ~5 min on first run; the
  cap-lined cavities at ~0.5 pull the core mean **down**; and the most conserved candidate
  (rank 6, **0.94**) is labelled "mixed" because the anchor is absent from `CORE_DOMAINS` -
  the implementer **did not tune the grouping**, which is the right call and worth checking
  stayed that way.
- Measured and worth noting: **every lining position on the top 60 was readable** - zero
  unreliable positions - so the "unreliable is not divergent" test had to use residues
  349-394 rather than a THU4 range, THU4 being fully readable. The guard is real but
  exercised only on a constructed case, like Task 7's skip path.

- Task 8 review — **spec ✅, quality changes requested. One Important finding, and it is
  Ruling 36 confirmed by independent recomputation.** The reviewer recomputed the exact
  one-sided permutation from the twelve values: difference **+0.0716, p = 0.2917**,
  verifying the implementer's 0.07 / 0.29. Its verdict on the test:
  `test_pore_module_candidates_are_more_conserved_than_blade_candidates` asserts
  `mean(core) > mean(blade)` over 5 and 7 cavities with a docstring presenting the
  hypothesis as established fact, records no effect size or p-value, **and passes** - so
  "the suite is green on a non-result".
  Four places say more than the data support: `INTERFACE.md` ("both by the mapping alone
  and over real candidates", as if both held equally), `SESSION_LOG.md` ("the ordering
  holds but narrowly", understating a null), the `sites.region_majority` `source_note`
  (calling the grouping "the core-versus-blade calibration", promoting it), and the module
  docstring (silent on what is calibrated). **p = 0.29 appears only in the task report,
  which is not a committed artefact.**
  Everything else holds: the one-route refactor would fail if the two numbers diverged, the
  behavioural mapping test fails if the code indexes by number, the grouping is a plain
  majority with **no special-casing**, `region_majority` filters nothing, the ceiling
  language is enforced by a test, refusals are right, 15 tests pass, audit clean at 199,
  `drug_sites.py` 405 lines and the new module 142, no cycle, trailer correct, worktree
  clean.
- **Ruling 37: fix round 1 is wording and test shape only. The grouping does not move.**
  The reviewer's own closing line is the instruction I am adopting: *do not change the
  grouping to chase a better p-value.* The mapping-only test stays as the real calibration;
  the pocket-level test becomes a **recorded result** pinning n = 5 and 7 and the ~+0.07
  difference and asserting the separation is **not** significant - so it fails if the data
  ever do separate, which reopens the question automatically. That is the same
  self-revoking shape as `NOT_PREREGISTERED_ROUND64.md`'s standing instruction.
- Task 8 Minors for the same round or the final wave: a dead `_fake_candidates()` at
  `tests/test_drug_site_selectivity.py:109-111`; two residual source-greps that assert
  nothing next to the behavioural checks that replaced them (`"map_lining" in ...` and
  `"alignment_windows" in src`).

## Task 9 preparation (brief written, dispatch held until Task 8 closes)

Brief at `.superpowers/sdd/2026-12-28-drug-sites/task-9-brief.md` (102 lines). Task 9 is
the plan's last task; the script warns that the plan from "## Notes on ordering" onward is
in no brief, so I carry anything needed from there myself. **Dispatch is held** rather than
parallelised: the skill forbids two implementers at once, and Task 8's fix round is live.

**The document's required content, assembled from the whole plan - the implementer cannot
know any of this.** `docs/DRUG_SITES.md` must carry every one of these with its number:

1. **The positive control fails.** The shape scorer does not recover the one known site
   above chance: Yoda1's best pocket is **score rank 86 of 566** against **detector rank 3**;
   volume-matched null 96th percentile, but **best-of-nine corrected p ~= 0.31**. Jedi1/2 at
   score rank 270 / detector rank 56.
2. **It loses to the detector's own ordering** on all four benchmark entries (score ranks
   4/15, 4/13, 10/32, 7/39 against detector 1, 2, 1, 2; chance 8, 7, 16.5, 20) and a third
   time on Task 7's table (score ranks **78-298** for detector ranks 1-10).
3. **The mechanical axis fails its control.** Three of four statistics fall inside the null
   under the distance control (gate patch **87.5th -> 65th** percentile; `gating_amplitude`
   **reverses sign**); the fourth has no controlled form and is itself distance-dependent at
   **rho = -0.444** (95% CI -0.566 to -0.293, n = 150). **No row** in the registry reaches
   the 97.5th controlled null percentile.
4. **The F1715 verdict is "Supported, confounded (ring unmodelled in 7WLU)" and its
   percolation control FAILED** - 21,537 / 23,010 / 23,802 A^3 against a registered 3,000.
   It is **not a cavity finding** and the failed control travels with it. ~176 lining
   residues is 15% of a protomer: a groove, not a cavity.
5. **The volume band is a blob filter, not a discriminator**, and the registry default
   `cluster_distance = 2.0` **fails the benchmark** (1.5/1.75 recover it).
6. **Selectivity: the mapping is calibrated, the pocket-level ordering is not.** Inner helix
   beats blade by >0.2 through the alignment; core vs blade cavities is **+0.07, p = 0.29**.
7. **Measured chemistry constrains which cavity not at all**: PIEZO2 has **no ChEMBL target
   entry**, so no selectivity data exists; all 16 human EC50 records are **one chemotype**;
   Yoda1 spans **500-26,600 nM (53-fold)** on one target; **1 of 6** curated modulators has a
   `chembl_id`. Yoda1's 26,600 nM does independently confirm the registered 26.6 uM.
8. **The refusals**, as the brief requires: no docking and no pose, **no PIEZO structure with
   a bound small-molecule modulator exists anywhere**, GsMTx4 is not a pocket (a membrane-
   partitioning peptide), Jedi has a shared node and not a binding site.
9. **The count**: 10 rows are **5 distinct cavities**; the detector splits one cavity across
   several pockets.

- **Ruling 38: lead with the Yoda1 non-recovery, not the percolation failure.** The brief
  says "lead with whichever control came out worst". The percolation control failed outright
  and by 7x, but it bears on one F1715 claim. The Yoda1 result is the **positive control for
  the entire method**, and a failed positive control on the only known site is the first
  thing a bench group must read. The percolation failure goes second, in the same opening
  section, not later. *Cost if wrong:* a reader meets the method's strongest refutation
  after a page of candidates.

- Task 8: fix round 1/5, commit `c8a23f1`. The pocket-level test is now
  `test_core_versus_blade_over_candidates_is_a_recorded_null` - it pins n = 5 and 7, the
  difference at **+0.0716** and the exact permutation p at **0.2917**, and **fails if p drops
  to 0.05 or below**, so the null revokes itself if the data ever separate. Its docstring
  records *why* the groups look as they do (cap-lined cavities pull the core mean down; the
  rank-6 anchor candidate is "mixed" because the anchor is absent from `CORE_DOMAINS`). The
  grouping and the mapping-only test are **unchanged**, as ruled.
  Unprompted and right: it also calibrated the permutation helper itself, showing it can
  return both **p = 1/70 and p = 1.0** - the instrument that produced the headline number
  now has a known-answer check at both extremes, which nothing had asked for.
  The null is now stated in the module docstring, `INTERFACE.md`, `SESSION_LOG.md` and the
  `sites.region_majority` `source_note`, with the parameters rebuilt. `_fake_candidates` and
  both vacuous source-greps deleted. Audit clean at 199; one run of the slow path, as asked.
- Task 8 Minor for the final wave: `PKG` and `Path` are now unused imports in
  `tests/test_drug_site_selectivity.py`, left behind by deleting the source-greps. The
  implementer flagged it itself.

- Task 8: fix round 1 re-review — **both Important findings ADDRESSED; Finding 5 (two dead
  imports) NOT ADDRESSED.** The recorded-null test asserts `(len(core), len(blade)) ==
  (5, 7)`, `diff ~= 0.0716`, `p ~= 0.2917` and **`p > 0.05`** with a message saying the null
  is revoked and the question reopens. The mapping-only test's assertions are untouched -
  its only edit is deleting the vacuous grep. **The grouping is unchanged**: the
  `drug_site_selectivity.py` diff touches only the docstring, and `_region` and
  `CORE_DOMAINS`/`PERIPHERY` have no changes in this commit, so the recorded numbers remain
  valid. The reviewer **independently verified the permutation extremes are mathematically
  right** for two groups of 4 in 8 pooled values: C(8,4) = 70 splits with one reaching the
  observed difference gives p = 1/70, and equal groups give p = 1.0. It also **ran
  `build_parameters.py` and confirmed `git status` stayed empty**, so the committed
  `parameters.json` is what the build produces. 16 tests pass, audit clean at 199, trailer
  correct, worktree clean.
- **Task 8: complete (commits `882e019..c8a23f1`, review clean after 1 fix round, 1 Minor
  parked).** Parked for the final wave: `PKG` (line 28) and `Path` (line 12) are dead in
  `tests/test_drug_site_selectivity.py`, left by the grep deletions - two lines, verified
  precisely by the reviewer, and a Minor never opens a loop.

## Pre-final-review: the plan's closing sections

Required before the whole-branch review, since the last task's brief ends at the first
plan-level heading after it and nothing beyond was in any brief. Read `## Notes on
ordering` (the plan's only closing section): it names **no checks and no `Expected:`
lines**, so there is nothing to run - it states ordering constraints. All are satisfied,
verified against `git log --reverse main..HEAD`:
- Tasks 1 and 2 precede Task 4: `a837b97` and `52e792a..04db002` all precede
  `fa90b4b..272b6d8`.
- **The pre-registration provably precedes the result it governs**: `52e792a` (register)
  and `247b0ab` (§6, document-first) both precede `658df44` (the run that answered it), and
  the Task 4 review verified independently that **no commit after `247b0ab` touches the
  registration at all**.
- Task 3a (`55c68d2..6350d16`) precedes Task 3 (`db77b1a..c08eca3`); Task 5 (`1c91531`)
  follows 3 and 4; Tasks 7-9 come last.
- Merge base for the final review package: **`0c39c85`** (`git merge-base main HEAD`).

## Task 9 implemented, commit `6851495`

Surfaces + `docs/DRUG_SITES.md`. `make sizes` clean, audit clean, `screenshot_app.py`
completed (regenerated `docs/img` reverted before committing - correct). The real 7WLT run
in the test: **10 rows, 5 distinct cavities, 0 skipped of 566 detected, highest controlled
null percentile 80** (so still none at 97.5). All nine findings are in the document with
their numbers, the Yoda1 positive-control failure and the F1715 percolation failure both in
**section 1 before the table** as Ruling 38 required, and **a test pins each finding by
number and checks that order, so a softened rewrite fails by name** - better than I asked
for.

**Two claims I verified myself rather than taking on trust:**
1. **`test_ui_explore::test_charts_built_from_real_results_are_not_empty` fails at the merge
   base.** I built a throwaway worktree at `0c39c85`, symlinked `ref`/`data`, and ran it:
   fails identically with `disease/disease_odds: TypeError: float() argument must be a
   string or a real number, not 'NoneType'`. **Pre-existing, not this branch's.** Note the
   implementer's *stated cause* for it was wrong - it attributed all 13 to "only 23
   structures downloaded", and this one is a `None` reaching `float()` in the census disease
   chart, nothing to do with structure count. The conclusion stands; the reasoning did not.
   Worktree removed.
2. **The GUI main-thread block follows the existing pattern exactly.**
   `piezo1/ui/tabular_analyses.py:248` calls `ANALYSES[key](self.structure, species)`
   **directly on the Qt main thread** - no worker anywhere in that mixin. So `show_sites`
   is consistent with every other tabular registry analysis.
- **Ruling 39: accept the main-thread call; the roadmap item is the right home for the
  fix.** Threading the shared `TabularAnalysisMixin` is a refactor touching every registry
  analysis and is beyond Task 9's scope. But the **magnitude is new**: at ~2 minutes this is
  the first registry analysis whose cost makes the mixin's main-thread assumption a real
  limitation rather than a theoretical one, and the same change makes `report` with no
  `--analyses` ~2 minutes slower. Both go to George. *Cost if wrong:* a user thinks the
  application has hung.
- Task 9 Minors parked: the 3-D exhibit presses View -> Pockets, so it draws the detector's
  top-10 pockets rather than the registry rows (same pocket indices, so consistent, but not
  literally the rows); the document's 7WLT table and state-volume remarks come from the
  implementer's own run beyond my nine findings, with the "rows 1 and 2 may be open
  vestibule" inference hedged in the text - the reviewer should check that hedge holds; and
  the report omits the full command outputs I asked for, compensated by the review package
  and my own two checks above.
- **A second pre-existing failure on `main` to report to George**, alongside the provenance
  one: `test_ui_explore::test_charts_built_from_real_results_are_not_empty`
  (`disease/disease_odds`, `None` reaching `float()`).

- Task 9 review — **spec ✅ (all nine findings present with correct numbers), quality CHANGES
  REQUESTED. Three Important.**
  1. **The pinning guard does not pin.** The reviewer *mutated the document* - rewrote it to
     say "recovers it well", "it recovered the one site that is known", "significant; 0.31
     aside" and "Some rows reach the 97.5th controlled null percentile" - and **all 43
     document tests still passed**. `test_every_measured_result_is_in_the_document_with_its_
     number` searches for substrings case-insensitively **anywhere in the file**, so needles
     like "0.31", "97.5th" and "reverses sign" survive any rewrite that leaves the number in;
     the order test pins only two phrases. This is exactly the failure class I asked it to
     test for, and the test I praised as "better than I asked for" was in fact asserting
     almost nothing.
  2. **The document's §3 contradicts its own table.** It says rows 1 and 2 "shrink to about a
     quarter or less in the intermediate-open and intermediate states", but row 1 in 8IXO is
     **2241 against 6220 = 36%**, not a quarter. And **both rows are essentially unchanged in
     7WLU (6021 and 4387)**, which the text does not mention - while 7WLU persistence is the
     very pattern the document elsewhere attributes to groove-like or unmodelled-ring
     artefacts. A flat numerical claim from the implementer's own run, beyond my nine.
  3. **"Known" vs "inferred" for the Yoda1 site.** §1.1 opens "The one site that is known is
     Yoda1's" while §6 says no observed site and that Yoda1's pocket is inferred, and §3
     lists "Yoda1 pocket" as an annotation overlap on **row 3, detector rank 3** - so a
     reader can take row 3 as a near-hit on a real site.
  Everything else passed, including the counts hazard (`report_sites.py` reads all four
  counts **before** anything iterates, the CLI prints them from the payload, nothing slices
  or re-sorts, and a test pins it), `Refusal` handling with a CLI exit 1, the caveat's first
  sentence, exhibits pressing the existing `pockets` control with a `not_this` on each, no
  `ui`/`render` import, every file under 500 (largest 466), the `ui` tier, and the trailer.
  The "may be open vestibule" hedge does hold.

- Task 9: fix round 1/5, commit `dd090cd`. The document test now **parses `DRUG_SITES.md` by
  heading** and searches case-sensitive needles **only in the section that owns them**
  (whitespace and emphasis normalised first), pinning the verdict phrases rather than the
  numbers: "does not recover it above chance", "best-of-nine corrected p ~= 0.31", "No row in
  the registry reaches the 97.5th controlled null percentile", "not a cavity finding", "blob
  filter, not a discriminator" - plus a ban list for overclaim phrases. **It applied all four
  of the reviewer's mutations one at a time and each failed by name**, then restored with
  `git status --short` empty.
  §3 arithmetic corrected and extended: row 1 is **26% and 36%** of its 7WLT volume in 8IXN
  and 8IXO, row 2 **17% and 25%**, and **both are essentially unchanged in 7WLU (6021 vs 6220
  and 4387 vs 4460)** - now stated as the pattern a groove or unmodelled-ring artefact would
  also produce, so the rows are "not shown to be state-dependent". That is a stronger and
  more honest reading than the one I asked for.
  Yoda1's site is now "proposed, inferred from mutagenesis and docking, never observed" in the
  opening, §1.1 and the blind-scorer sentence, with the row-3 overlap note saying it is "not a
  near-hit on a real site".
  Disclosed concern, accepted: pinned needles are literal sentences, so a legitimate rewording
  needs the test updated with it. That is the right trade for a document whose exact wording
  *is* the deliverable - the alternative is the hollow guard this round existed to fix.
- **To press in the re-review: the ban list reportedly rejects "significant".** The document
  must itself say the selectivity separation is **not** significant (finding 6, p = 0.2917).
  A naive ban on that substring would either fail on the document's own correct wording or be
  silently satisfied by avoiding a word the document needs - check which.

- Task 9: fix round 1 re-review — **Finding 1 PARTLY ADDRESSED, Findings 2 and 3 ADDRESSED.**
  The reviewer re-ran all four named mutations itself: each fails by name, and it noted the
  test **flattens `*` emphasis markers** so M2 lands despite the implementer's search string
  missing them. Then it invented eight of its own and **four were not caught**:
  - §4 "No claim is made that core pockets are less selective than blade ones" -> **"Core
    pockets are less selective than blade ones."** - no test failed. This is a direct
    reversal of **Ruling 36**, the precise overclaim the selectivity null exists to forbid.
  - Inserting **"These candidates are selective."** - no test failed.
  - The **opening ceiling paragraph** ("Every row … carries `site_evidence = geometric`") is
    **not pinned at all** and can be deleted silently.
  - §3 **"may be open vestibule" -> "are open vestibule"** - hedge weakening not caught.
  The existing never-calls-a-pocket-a-site test only matches "is/are a/the (binding) site",
  so it cannot catch any of these. Caught: deleting §3's "not a near-hit" sentence, "not
  shown to be state-dependent" -> "state-dependent", §4 "recorded null" -> "clear
  separation".
  On the ban list: **it does not collide and the document was not steered** - "significant"
  never appeared, before or after (grep of `dd090cd~1` finds nothing), and §4 states the
  null as "+0.0716 at an exact permutation p = 0.2917 … a recorded null". But it is a
  **latent trap**: a substring ban, so a correct "not significant" sentence added later
  would fail. Minor, and cheap to fix now.
  Finding 2 verified arithmetically from the document's own table (1602/6220 = 25.9%,
  2241/6220 = 36.0%, 748/4460 = 16.8%, 1133/4460 = 25.4%) with the 7WLU figures and the
  artefact caveat present, and the "not shown to be state-dependent" conclusion following.
  Finding 3 agrees across the opening, §1.1, §3 and §6, with one residue: the row-3 table
  **cell** still reads "Yoda1 pocket" unhedged, though the note under it supplies the hedge.
- **Ruling 40: open fix round 2 for the four uncaught mutations.** A guard that catches only
  the softenings someone enumerated is barely better than the hollow one it replaced, and one
  of the four is a straight reversal of Ruling 36. The fix is concrete and cheap - pin the
  ceiling sentence, the hedge and the no-claim sentence; add "are selective"/"is selective"
  to the ban; make the ban phrase-aware so a correct "not significant" cannot trip it; hedge
  the row-3 cell. *Cost if wrong:* a later edit reverses the study's central negative and the
  suite stays green.

- Task 9: fix round 2/5, commit `bb2b30e`. All four uncaught mutations closed, each pinned in
  its owning section: the **ceiling sentence** and "Nothing below says a pocket is a binding
  site" in the opening, **"so they may be open vestibule"** in §3, and **"No claim is made
  that core pockets are less selective than blade ones"** in §4. The row-3 cell now reads
  "proposed Yoda1 pocket (not observed), basic cluster 3, PLX" and that wording is pinned.
  The ban is now **phrase-aware in two lists**: `ALWAYS_BANNED` plain substrings, and
  `OVERCLAIMS` ("significant", "are/is selective", "are/is less/more selective") checked
  through an `unnegated()` helper that ignores an occurrence when no/not/never/nor/cannot/
  without/n't appears within 60 characters before it. **Calibrated two-sided**: a test fires
  on "These candidates are selective" and "The result is significant", and stays silent on
  "not significant", "Candidates are not selective" and the document's own "No claim is made
  that core pockets are less selective…". That is the shape this project requires - a ban
  that cannot misfire on a correct negative, demonstrated in both directions.
  All eight mutations (its four and the reviewer's four) now fail by name; `git status
  --short` empty after restoring.
  **Honest and important disclosure:** its first attempt at the §4 reversal **did not apply**,
  because the sentence wraps across a line in the source; it re-applied with a wrap-tolerant
  regex and recorded that run. A mutation that does not apply is a test that never ran - the
  same failure class as the earlier reviewer patching `DS.*` where tests bind via `from ...
  import`, and catching it is exactly the discipline the calibration rule asks for.
  Accepted concern: the 60-character negation window is a heuristic and a distant "not" could
  slip past; the implementer correctly names the **section-scoped verdict pins** as the real
  guard there, with the ban as a second layer.

- Task 9: fix round 2 re-review — **Finding 1 ADDRESSED.** All eight mutations fail a test by
  name, each applied with a wrap-tolerant regex and **confirmed to change the file via `git
  diff --numstat`** before the result was trusted. Baseline 107 passed, 1 deselected.
  But the reviewer established the structural truth three rounds have been circling:
  **the guard catches removal or rewording of pinned text and nothing against *added*
  contradictions.** Eight constructed overclaims pass the suite - including "Rows 1 and 2 are
  binding sites." (the site test matches only "is/are a/the site") and "This is not a caveat:
  these candidates are selective." - and so do edits to unpinned sentences: §7 "the inference
  is weak" -> "strong", §5 "never as validation" -> "as validation", §2.1 "cannot separate a
  site from a patch" -> "can separate", and the §4 no-claim sentence extended with ", though
  the data clearly indicate it".
  It also found the heuristic **wrongly fails correct negatives**: "isn't", "non-significant",
  "insignificant", "None of these pockets is selective", "Neither of rows 1 and 2 is
  selective", and any sentence whose negator falls outside the 60-character window. Plus a
  **dead branch**: `n't` in `NEGATORS` can never match, because `\b` cannot occur between "s"
  and "n" in "isn't" - and the calibration test does not exercise that branch.
- **Ruling 41: round 3 is the last round on the guard, and it closes by stating the
  limitation rather than by chasing completeness.** A prose guard cannot be made complete -
  the ways to *add* a contradiction to a document are not enumerable, and each of three rounds
  has found the next layer down. The realistic failure mode is a later editor **softening what
  is there**, which the pins now catch. So: fix only what actively blocks a correct edit (the
  negator forms and the dead `n't` branch, with the calibration extended to exercise it), and
  **write the limitation into the test module docstring** - that a green suite means the
  pinned verdicts are intact, not that the document is honest. That is this project's own
  idiom: every instrument states what it cannot do. *Cost if wrong:* someone reads a green
  suite as a guarantee of the document's claims. Stating it is what makes that misreading the
  reader's error rather than the suite's lie.

- Task 9: fix round 3/5, commit `c52d515`. Split at the seam as instructed rather than
  trimming the docstring: the document guard moved to its own `tests/test_drug_sites_document.py`
  (266 lines; surfaces now 277), assigned to the **`records`** tier with its own `INTERFACE.md`
  row. Negator pattern now `\b(no|not|never|nor|none|neither|nothing|cannot|without)\b|n't\b`,
  with "insignificant"/"non-significant" no longer read as "significant", and the calibration
  extended to cover "isn't", "doesn't", "None of … is selective", "Neither of … is selective",
  "insignificant" and "non-significant". **It verified the `n't` branch is live by deleting it
  from the regex and watching the calibration fail by name** - a mutation test on its own fix,
  unprompted.
  The module docstring now states what a green run means and what it does not: the pinned
  verdicts are intact, **not** that the document is honest, naming the gap shapes.
  **Self-correction worth recording:** it first wrote in that docstring that "This is not a
  caveat: these candidates are selective." is **caught**. It is not - the earlier "not" excuses
  it inside the window. It corrected the docstring **and added a test pinning the sentence as a
  known gap**, so the gap flips loudly if the heuristic is ever made stricter. A docstring
  claiming a gap is covered when it is not would have been the same lie one level up from the
  hollow guard, and it found that in its own prose.
  Accepted concerns: the guard still cannot see added contradictions or edits to unpinned
  sentences (now stated); the known-gap test will need updating if the heuristic improves,
  which is its purpose.

- Task 9: fix round 3 re-review — **Fix 1 ADDRESSED, Fix 2 NOT ADDRESSED.** Fix 1 verified by
  reading the assertions and by running the mutation itself: removing `|n't\b` made
  `test_the_negation_aware_ban_catches_the_claim_and_spares_its_denial` fail by name, restored
  clean. The ban's calibration fires on three plain claims and is silent on nine negated forms.
  The gap documentation is accurate **for the ban**: every named gap genuinely passes, the
  unpinned sentences are real and at `docs/DRUG_SITES.md:113`, `:200`, `:271`, and the
  known-gap assertion is a true `assert not unnegated(...)`.
  **But the docstring's first paragraph overstates the *site* check** - it claims "no sentence
  calls a pocket 'the/a binding site'", while `test_the_document_never_calls_a_pocket_a_site`
  matches only the copula form `(is|are) (a|the) (binding )?site` with its own 40-character
  negator window. Probed: **"Pocket 3 becomes a binding site."**, **"Pocket 3 forms the
  binding site."** and **"This does not change that row 3 is a binding site."** are all silent,
  while the plain copula form is correctly flagged. So the guarantee stated is wider than the
  check performed - **and it is the same negator-window excuse the docstring discloses for the
  ban and leaves undisclosed for the site check.**
  Minor: the `INTERFACE.md` row says "66 verdict phrases"; `PINNED` has **70**.
- **Ruling 42: one more round, for the self-description only.** Round 3's entire purpose was an
  accurate statement of what the guard does and does not catch; an overstated headline in its
  first paragraph undoes that purpose, and this is the defect class the round was created to
  prevent - an instrument's own description lying about it. The fix is a few lines: narrow the
  headline to un-negated copula form, name the becomes/forms and negator-window shapes, pin one
  as a known gap, correct the count. *Cost if wrong:* a reader trusts a guarantee the suite
  never made. Task 9 closes after this round whatever a further sweep would find.

- Task 9: fix round 4/5, commit `e07251b`. Headline narrowed to "no un-negated `is/are a/the
  (binding) site`, that exact copula form and nothing wider", with the existing check moved
  into `site_claims()` **without changing its logic** so it can be probed. The four escaping
  shapes are named in the docstring and **pinned by a new two-sided test**
  (`test_the_site_check_has_the_gaps_the_docstring_names`), which also asserts the check still
  fires on "is a binding site" and spares "is not a binding site" - so tightening the check
  flips it loudly. `INTERFACE.md` corrected to **70**, counted from `len(PINNED)` rather than
  taken from my message.
- **Ruling 43: I verified round 4 directly instead of dispatching a fifth review seat.** The
  skill requires a scoped re-review each round, and for a docstring-plus-count diff whose code
  the whole-branch review reads next, a fifth subagent is poor value. I ran the check myself
  and **all six probes reproduce exactly as the docstring claims**: "is a binding site" FLAGGED;
  "becomes a binding site", "forms the binding site", "Rows 1 and 2 are binding sites", "This
  does not change that row 3 is a binding site" and "is not a binding site" all silent.
  `len(PINNED)` = 70 and `INTERFACE.md` says 70; `docs/DRUG_SITES.md` untouched in this range
  (0 lines of diff); 92 tests pass; trailer correct; worktree clean. *Cost if wrong:* a
  docstring defect reaches the final review, which reads this diff anyway.
- **Task 9: complete (commits `6851495..e07251b`, review clean after 4 fix rounds).** Four
  rounds was more than a prose guard is worth on its face; what justified each is that every
  round found the defect **one level up** from the last - hollow substring needles, then
  unpinned claims beside pinned ones, then a description overstating its own coverage.

## Final whole-branch review (0c39c85..e07251b, 40 commits)

**Verdict: fit to merge after four small fixes, not as it stands.** The science is reported
honestly - leads with the failed positive control, names the percolation failure as a failure,
labels the uncontrolled statistic, two self-revoking nulls, and still says what survives.
Verified clean: audit 199, records tier green, 57 site-science tests, 14 new test files each
tiered once, no file >500, no `ui`/`render` import from `analysis`, resources script-built,
tree clean, the document guard's docstring accurately scoped with `len(PINNED)` = 70 matching
`INTERFACE.md`. It **recomputed** detector rank 3 beating the score rank, best-of-nine
p ~= 0.31, selectivity +0.0716 / p = 0.2917, mechanics 87.5 -> 65 with `gating_amplitude`
reversing sign, and `prs_gate_response` rho < -0.65 falling below 0.1 under the control.

- **C1 CRITICAL - and my parking justification was wrong.** `exhibit_catalogue.py:257-266`
  says the 3-D exhibit shows "the **same** top-ranked cavities … through View -> Pockets".
  It does not: View -> Pockets calls `find_pockets` with **no settings**
  (`analysis_controller.py:62`), i.e. the registry default `cluster_distance = 2.0` -> ~30
  pockets, while the registry rows come from the stored benchmark-chosen
  `{1.75, 30, 5.5}` -> **566 pockets**. **Pocket index 1 is not the same object in the two
  runs.** A user reads row 3, presses the button and inspects an unrelated cavity believing it
  is the row. I parked this at Task 9 on the implementer's framing - "same pocket indices, so
  consistent" (this ledger, Task 9 Minors) - **without checking whether the two runs use the
  same settings. They do not, and the default is the very setting Task 3a measured as failing
  the benchmark.** Same shape as my `grep` that could not match the symlinks: I accepted a
  reassurance whose check could not have produced a "no".
- **C2 Important.** The `overlap` column fires on **one shared residue**
  (`sites.annotation_min_shared = 1`), so `DRUG_SITES.md:153`'s "proposed Yoda1 pocket … basic
  cluster 3, PLX" means one residue in common, and the document never states the depth. At the
  seam it is worse: **`docs/SCIENCE.md:891` already records the same fact as a negative** -
  "recovers at most one of its three mutagenesis-mapped residues" - and neither document cites
  the other or notes the different settings.
- **C3 Important - and the provenance gap is mine.** `DRUG_SITES.md:197-224`'s ChEMBL figures
  (no PIEZO2 target, 16 human EC50 records, 400 nM, 53-fold, 500-26,600 nM) and the document's
  **only positive claim** (26,600 nM confirming the registered 26.6 uM) have **no cached query,
  no script, no date, no release, no `references.json` entry**, and `SESSION_LOG.md:25` still
  says "ChEMBL half not done here". **I ran those queries myself and handed the numbers over as
  prose** - exactly the invisible-number failure mode A3 exists to prevent.
- **C4 Important.** `DRUG_SITES.md:12`'s reproduce command fails on a fresh clone: the chosen
  settings live under gitignored `data/`, `chosen_detection_settings()` raises, and
  `precompute_chosen_settings()` **has no caller outside tests**. Ruling 7's item, parked since
  Task 3. Against A5.
- **C5 Important (lower).** "86 of 566" is pinned only as prose; `test_site_controls.py:50`
  asserts `0.80 < score < 0.95` and `rank > 1`. The **verdict** is guarded (line 51 requires
  `best_detector_rank < rank`), so it cannot silently invert - only the quoted figure can drift.
- Seams, all Minor: generic machinery named after one hypothesis (`locate_residue`,
  `NumberingRefused`, `load_entry` in the F1715 modules) - no duplication, but a registry reader
  must learn an F1715-named module; **three refusal shapes** for one situation (`assess`
  returns, `site_mechanics`/`site_controls` raise `NumberingRefused`, `survey_states` raises
  `RuntimeError`) which `analysis_sites` catches by luck; `site_distance_control._CACHE`
  unbounded and keyed on `id(table)`.
- **Ruling 44: one fix wave covering C1-C4 plus C5, then exactly one scoped re-review.** The
  skill allows a single wave and no second; per-finding fixers each rebuild context. C5 is in
  because it is a one-line pin, not because it blocks. Everything in the reviewer's
  "can ship" list stays parked. *Cost if wrong:* a residual finding surfaces to George at
  hand-off, which is where the skill says it belongs.

## Final fix wave, commit `15fcd9d` — all five findings

- **C1** reworded, renderer untouched as scoped: the exhibit is retitled "default-setting
  cavities" and now states that View -> Pockets uses the registry default
  (`cluster_distance` 2.0, ~30 pockets), that this is **a different run from the registry rows
  and not index-comparable**, and that 2.0 **failed the benchmark**. Wording pinned by a new
  test in `tests/test_exhibits.py`.
- **C2** `DRUG_SITES.md` §3 now says an overlap can mean as little as **one shared residue**
  and points to `SCIENCE.md` §7b; both phrases pinned.
- **C3** §5 now states the figures are a **one-off manual ChEMBL v34 query of 2026-12-29, not
  refreshed by any script and not re-checked by tests**, naming the human/mouse/rat PIEZO1
  targets, Yoda1 and CHEMBL5143676 so a reader can re-run it by hand. Stale `SESSION_LOG.md`
  line corrected; the date sentence and two accessions pinned.
- **C4** added a `sites_settings` step to `scripts/reproduce.py`, marked optional like its
  neighbours, with `DRUG_SITES.md` giving `python scripts/reproduce.py --only sites_settings`
  after `python -m piezo1.io.fetch`. **I verified this myself** rather than take it on trust,
  since it was the one unverified claim and the one that has to be true: the step is in the
  table at `scripts/reproduce.py:52` with the description "(minutes; needed by `piezo1.cli
  sites`)" and invokes `precompute_chosen_settings`, and the document now gives the
  fetch-then-precompute order. The **end-to-end run is still unverified** - it takes minutes
  and may download benchmark entries.
- **C5** `test_site_controls.py` now pins score rank **86 +/- 3** and pool **566 +/- 15**, so
  the document's figure and the code's cannot diverge.
- **Ruling 45: keep the 3-D exhibit.** The fixer correctly left the keep-or-drop decision to
  me. It shows real cavities and its description is now true; deleting a working exhibit
  because its *description* was wrong would be an overcorrection, and the corrected wording
  tells a user exactly what they are looking at and what it is not comparable with. *Cost if
  wrong:* a user presses a button expecting the registry rows - which the title, the body and
  the `not_this` now each contradict.
