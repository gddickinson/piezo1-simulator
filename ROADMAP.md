# ROADMAP — what is not done

Planned work, in ~20-minute rounds. Each round: implement, test, fix, update
the docs, commit. Items are `[ ]` planned, `[~]` in progress, `[x]` done.

**Status: one open item** — session persistence for the Round 90 style
controls, at the end of the Rounds 90–92 section. Block R is finished;
Rounds 89–95 were added on request after it. The next block has not been
written; see `docs/CONCLUSION.md` before adding one.
Rounds **84b** through **84f** were added mid-block on request and completed
out of order; Round 84 itself is still open. Their records are in the archive.
Everything finished — **453** items, each carrying the result it measured — is
in [`docs/ROADMAP_COMPLETED.md`](docs/ROADMAP_COMPLETED.md). The count is the
one `tests/test_roadmap.py` ratchets, counted the same way across both files;
the round total that used to sit beside it had drifted from two different
counting rules and is not restated.

Round 75 split the two apart. This file had grown to 2,702 lines of which 96%
was a record of work already done, duplicating `SESSION_LOG.md`, and the thing
it is supposed to answer — *what is left?* — took scrolling to find. Splitting
it also surfaced a defect that length had hidden: **two entries numbered Round
68**, adjacent, one ticked as superseded by Round 63 and one still open with the
same question. Round 67 had recorded the supersession by adding a heading rather
than ticking the original. Merged in the archive, with what happened recorded
rather than tidied away.

Nothing was lost in the split, and that is checked rather than asserted:
`tests/test_roadmap.py` compares both files against the pre-split original in
git, item by item.

**Before adding to this list, read [`docs/CONCLUSION.md`](docs/CONCLUSION.md).**
The variant-effect prediction this project was built for does not work — five
pre-registered tests, five nulls — and a sixth on the same variant set should
not be run whatever predictor goes into it. Items that would reopen that
question need the feasibility argument answered first, not a new predictor.

---

## The destination

Everything here builds toward one capability, which is the reason the project
exists:

> **Predict, from structure alone, whether a PIEZO1 variant is gain- or
> loss-of-function — and validate that prediction blind against the 68 curated
> variants whose phenotypes are already known.**

If elastic-network perturbation at a mutated residue systematically shifts the
predicted gating energetics in the direction of the measured phenotype, that is
a real, testable, publishable result. Every item below is either a component of
that pipeline or a tool for interrogating it.

The chain is: **structure → elastic network → gating coordinate → dome area
change → tension-dependent free energy → open probability → comparison with
measured P50 and inactivation kinetics.** Each round closes one link.

---

## Standing per-round checklist

1. Run the full test suite; fix anything red before adding features.
2. Run the scripted GUI smoke test — mechanical refactors of Qt code have
   broken it twice, silently.
3. Check no file exceeds 500 lines.
4. Update `INTERFACE.md` status, `SESSION_LOG.md` reasoning, `docs/SCIENCE.md`
   if a parameter or source changed, and this file's checkboxes.
5. Commit with a message explaining *why*, not just what.

---

## Deliberately not doing

- All-atom MD in the interactive loop. OpenMM is available for offline
  refinement, but interactive dynamics stay coarse-grained by design.
- Cooperativity between channels: measured P50 and open probability are
  invariant from 1 to 100 channels/µm² (Lewis & Grandl 2021), so modelling it
  would be inventing physics.
- Modelling the gain-of-function activation latency (344 ± 133 ms) inside the
  Markov scheme — the authors state explicitly that no Markov model reproduces
  it.
- Full C3 block-diagonalisation of the Hessian: benchmarked at only 1.76× on
  top of the sparse solve, not worth the complexity. Symmetry *labelling* gives
  the scientific payoff already.

## Block Q — what the last five rounds exposed (Rounds 76–80)

---

## Block R — what a comparable research tool has and this does not (Rounds 81–85)

*Added 2026-08-10, after reviewing the codebase against HOLE, CHAP, MOLEonline,
ProDy and the APBS/PDB2PQR electrostatics route. Three of the five items below
are gaps this project can state as measurements rather than opinions: an API
argument nothing supplies, a field on every structure nothing reads, and a
downloaded entry nothing compares.*

### Round 81 — The pore has no charge, and the API already says so
- [x] `solve_pnp` takes a `fixed_charge` argument, its documented equation
      carries a ρ_fixed term, and **no caller anywhere has ever supplied one**.
      Every permeation number this project has produced treats the pore as
      electrically neutral. Meanwhile `functional_residues.json` curates four
      sequence-verified acidic residues as *"acidic residues setting ion
      selectivity"* — human E2117, E2461, E2469, E2470, so twelve charges
      across the trimer — and `default_species()` offers a generic "cation" and
      "anion" that are not even named Na⁺, K⁺ and Ca²⁺. A cation channel
      modelled without charge cannot be selective, and this one is not.
      **Done.** `physics/pore_charge.py` builds the density; the species are
      now K⁺/Cl⁻/Ca²⁺ and a NaCl set exists for the published protocol.
- [x] Map the curated acidic and basic pore-lining residues onto the axial
      slices the pore profile already produces, and pass the result through.
      **Done, and it measured something on the way:** three of the four curated
      selectivity glutamates are not within side-chain reach of the lumen
      (E2117 at 12.9 Å past the wall), which is what Coste et al. 2015
      concluded about E2117 from function alone. Two routes are reported side
      by side — curated (6 charges, net −6) and geometric (46, net **+8**) —
      because they disagree in kind.
- [x] *Validate:* the charged pore must make the model **cation-selective**, as
      a permeability ratio compared with the published PIEZO1 value — and if it
      does not, that is the result and it gets reported. Zero fixed charge must
      reproduce today's numbers **exactly**, so the change is visible,
      reversible, and cannot silently move the existing conductance claim.
      **Yes, in direction; no, in value.** P_Cl/P_Na = 0.021 curated and 0.207
      geometric against a published 0.14, from an uncharged baseline of 0.904
      — the two routes bracket the measurement tenfold apart rather than
      reproducing it, and the curated route only gets there at an in-pore
      concentration of 13.9 M, which is flagged as outside the continuum
      model's validity. An explicitly zero charge reproduces the neutral pore
      bit for bit. Finding this required correcting an **inverted drift sign**
      in the Scharfetter-Gummel flux that no test could see while every
      current was computed between identical baths; the correction moved the
      recorded conductance by one part in 10¹⁴.

### Round 82 — The B-factors every structure carries, and nothing reads
- [x] `Structure` parses `b_factor` for every atom and no analysis has ever
      looked at one. Comparing predicted mean-square fluctuation against
      observed B-factor is the standard validation of an elastic network — the
      one ProDy users run first — and this project has never run it on the
      network its central mechanism claim rests on. There is no GNM here
      either; the ANM has no scalar-fluctuation counterpart.
      **Done, with one correction to the premise:** the *prediction* did
      exist — `ModeSet.msf` sums `|v|²/λ` and the feature table already
      consumes it. What was missing was the comparison, so this round is a
      missing validation rather than missing physics.
      `analysis/fluctuations.py`, reachable from the CLI and the GUI.
- [x] *Validate:* report the correlation **including if it is poor**, and
      calibrate before believing it: cryo-EM B-factors are sharpened, per-atom
      values in a backbone-only model may be uniform, and some entries carry
      pLDDT rather than B in that column. Establish on a case with a known
      answer that the comparison can distinguish a good network from a
      deliberately bad one, or record why the comparison cannot be made here.
      **All three, and the answer is split.** Calibrated on a planted
      fluctuation that the right network recovers exactly and one built on
      shuffled coordinates does not. All three bad-column cases are refused
      with the reason — and the pLDDT gate is shown to point the right way by
      measurement, not assertion: AlphaFold's own column anti-correlates at
      −0.57. Measured across the catalogue: **18 of 21 entries can answer**,
      median Spearman **0.74** against a contact-number control's **0.32**,
      winning 13 of 15 — but on Pearson **0.48 against 0.39**, winning only 9
      of 15. The network orders residues by mobility much better than burial
      does and predicts how far they move barely better; both are reported.
      Three entries have a *negative* control, meaning their B-factor rises
      with burial and is not a mobility at all.

### Round 83 — PIEZO2 is downloaded, classified, and only ever excluded
- [x] 6KG7 is fetched, entity-classified and then excluded from every ensemble
      as a paralogue. That exclusion is correct for a PIEZO1 ensemble and wrong
      as a final answer. PIEZO2 is the tactile paralogue with different
      inactivation kinetics, and it is the obvious control for the question
      this project never asks: **how much of this mechanism is PIEZO1, and how
      much is the fold?**
      **Done — and the registry was wrong about the entry.** Its note said
      6KG7 "resolves residues 8-823"; it resolves **8–2822 in 16 segments,
      1,817 C-alphas per protomer**, more than any PIEZO1 entry here and
      including all 38 TM helices. Corrected, and pinned against the file.
      `analysis/paralogue.py`, reachable from the CLI and the GUI.
- [x] *Validate:* the dome geometry and the gating-mode symmetry analysis must
      run on PIEZO2 and be reported beside PIEZO1. If the two are
      indistinguishable, say so plainly — that is a result about generality,
      not a failure. Cross-species numbering must go through the alignment, and
      PIEZO2 is 2,752 aa, so a constant offset is certain to be wrong.
      **They are indistinguishable, and saying so needed the coverage
      matching.** Measured naively PIEZO2's dome is 8.5 nm deep against
      PIEZO1's 4.9 — a **coverage artefact**, since 6KG7 resolves 38 helices
      against 22. Matched to the shared helices it gives 5.6 nm and R_c
      10.32 against 9.72, inside the PIEZO1 range on every quantity. The
      gating mode is the fold's: overlap **0.804** with one PIEZO2 symmetric
      mode, **0.925** of it inside PIEZO2's symmetric subspace, against a
      shuffled-correspondence control of 0.190. Numbering is measured rather
      than assumed — each entry matches one of four UniProt references at
      1.000 — and 6KG7 is **mouse** Piezo2 (Q8CD54, 2,822 aa), not the human
      2,752 the roadmap assumed. The TM-index pairing is confirmed by the
      alignment for 37 of 38 helices, and the protomer order is **(2, 0, 1)**,
      so chain labels would have been wrong.

### Round 84 — Nothing computed can leave the application
- [x] Conservation, mechanical coupling, PRS response, mode displacement and
      the wetting score are all per-residue scalars, and none of them could be
      exported in a form another viewer can colour by. **Done:**
      `core/export.py`, reachable as `piezo1.cli export` and from
      **File → Export coloured structure**, which writes whatever scalar is
      currently painted on the model.
- [x] *Validate:* the round trip checked **numerically**, atom by atom against
      the source array. **Done, and it caught two things.** Unscored atoms go
      out with **occupancy 0.00** rather than a zero score, and the GUI exports
      the raw residue map rather than `view.values`, whose unmeasured entries
      are filled to the map floor for display. And the B-factor field is six
      characters, so `-999.99` — the sentinel this first used — **overflows it
      and shifts every column after it**, producing a file that still parses
      and is wrong. The limit is now derived by formatting a value and
      measuring it rather than remembered.

### Rounds 84b–84f — requested mid-block, completed out of order

Five rounds added on request while Round 84 above was still open: replicating
Guo & MacKinnon 2017 panel by panel, fixing an ion animation that had never
drawn an ion, replicating Liu et al. 2025 and making the conduction pathway a
choice, a component viewer, and correcting how the two halves of the wetting
verdict are composed. **Their records are in
[`docs/ROADMAP_COMPLETED.md`](docs/ROADMAP_COMPLETED.md)**, with the reasoning
in `SESSION_LOG.md`.

### Round 85 — Review after Rounds 81–84
- [x] Five-round review. **Done, and it found a hole.** The discipline held for
      positives — every new instrument was calibrated first and each calibration
      caught something. It did **not** hold for negatives: Round 84d recorded
      "the lateral route does not separate open from closed" as an honest null
      and pinned it with a test, and it was an artefact of its own composition.
      Every guard in this repository is aimed at not over-claiming; nothing
      interrogates a "no". The rule added: **a null needs a positive control**,
      an input on which the instrument must return "yes", exactly as a checker
      needs an input on which it must say "no". Written up in
      `docs/ROADMAP_COMPLETED.md` and `docs/METHODS_NOTE.md`.

### Round 86 — Two deposited entries are not in the numbering we read them in
*Found by Round 83's identification instrument, which reports the shift that
would repair what it finds. Nothing applied it.*
- [x] **6LQI** is the Piezo1.1 isoform, deposited in the isoform's own
      continuous numbering across its 1382-1405 deletion. **Corrected:
      identity 0.447 -> 1.000 with a +24 shift over 765 residues.**
- [x] **8ZU3, 8YFC, 9VMX and 8YFG** carry residues **767-857 numbered 22 low**.
      **Corrected: 0.932 -> 1.000 on three of them, and 0.999 on 8YFG**, which
      is right — it carries the R2456H substitution, a genuine residue change
      that a numbering fix must not absorb.
- [x] *Validate:* full agreement on every corrected entry, **and the null**.
      8YEZ resolves the same 767-857 region correctly and must come back
      untouched; 7WLT, 3JAC and 6B3R likewise. A renumberer is a rewriter, and
      one that touched a correct file would corrupt it.
- [x] Say which published numbers move. **Done, and the answer is specific:
      the dome moves and the pore does not.** 8ZU3/8YFC/9VMX go 12.50 -> 11.91
      nm, 8YFG 11.12 -> 10.77, 6LQI 9.35 -> 11.03, and the transmembrane
      helices found go 25 -> 26 (23 -> 26 on 6LQI) because the correction
      recovers helices that were being missed. The pore bottleneck does not
      move by an Angstrom — it is geometric and reads no residue number. **No
      frozen claim uses any affected entry**, so nothing is superseded, and a
      test fails if one ever starts.



### Round 89 — The family is nine and we held six (added on request)
*Asked directly: find the other homologues, orthologs, isoforms and related
PIEZOs; decide whether the application needs BLAST built in; improve the
alignment tool; bring across what is useful from `../piezo_genes`.*

- [x] Add the three reviewed PIEZOs this project did not hold — **rat Piezo1**
      (Q0KL00), ***Arabidopsis* PIEZO** (F4IN58) and ***Dictyostelium* pzoA**
      (Q54S52) — and the six deposited structures it was missing. **Done:**
      catalogue 28 → 34 entries across five proteins; `REFERENCES` six → nine.
      Adding rat looked certain to break `identify_numbering` (94.2% identical
      to mouse) and does not: it scores **0.066** against a mouse entry,
      because the identification reads residue names at their own *numbers* and
      a twelve-residue length difference puts everything past the first indel
      out of register.
- [x] Decide the BLAST question with a measurement rather than a preference.
      **No BLAST client**, recorded in `docs/HOMOLOGY_SEARCH.md` in the form
      `NOT_PREREGISTERED_ROUND64.md` uses. The family is enumerable — one query
      returns exactly nine — and **percent identity is the wrong statistic at
      the distances that matter**: 15 of 36 pairs fall below Rost's line, and
      PEZO-1 against AtPIEZO is 23.8% identical against a composition-matched
      shuffle's 22.5% (z = 1.5) while the *local* score on the same pair is
      z = 64. What was missing was BLAST's statistic, not BLAST.
- [x] *Validate:* every instrument calibrated before it is believed, including
      on inputs where it must say **no**. **Done, and two of them were wrong
      first.** The site-reliability gate used window *identity* — the statistic
      the module next to it argues against — and its width had no power at the
      family's divergence: the gate's z runs 1.3–2.6 at width 31 in every
      non-mammalian member, refusing a mapping that is visibly right. A power
      scan across 21–201 set it at **101**, where the worm, fly and plant clear
      3σ and Dictyostelium correctly does not.
- [x] Generalise the structural comparison past PIEZO2. **Done, and the result
      is a null the first pair would have hidden.** 7WLT against 9W7X gives a
      gating-mode overlap of **0.980** with dPIEZO; **8YEZ against the same
      entry gives 0.189** and does not clear its own control. `OverlapSpread`
      now runs every combination: PIEZO2 **0.80–0.98, 6 of 6, stable** — the
      positive control that makes the rest a finding — against PEZO-1
      0.18–0.98 and dPIEZO 0.19–0.98, neither stable. What does hold is the
      dome: 9.25 nm for mouse PIEZO1 against PEZO-1's **9.24**.
- [x] Four defects found on the way, each recorded in `SESSION_LOG.md`:
      `fetch_alphafold` took `entries[0]` and for human PIEZO2 that is a
      **709-residue isoform** (the `piezo_genes` lesson, arriving here on the
      same protein); `prediction_confidence` picked its model by
      `sorted(glob)[-1]`, right only by luck; `ModeComparison.summary` had
      "PIEZO2" as a literal and printed it for dPIEZO; and 4PKE/4PKX were
      excluded with a stated reason that was wrong in both halves.

**What this does not do.** The plant and amoebal PIEZOs cannot enter the
structural comparison at all — the only representation either has is an
AlphaFold *monomer*, and everything here needs three protomers. So whether the
dome is a property of the fold rather than of animals is **not answerable from
structure with what exists**. That is a gap in the world, not in this code.


### Round 89b/89c — the annotation gap, and a trimer from one protomer
*Both raised from use rather than planned: a crash on the plant filter, and a
request to display an assembled trimer where only one protomer exists.*

- [x] **89b.** Loading any entry in a numbering this project has no curated
      annotation for raised `KeyError` in the domain palette — the default
      colouring, so the entry could not be opened. **Predates Round 89**: the
      registry has carried `worm_piezo`, `fly_piezo` and both PIEZO2 numberings
      since Round 83, so 6KG7 and 9UOY behaved identically. The second face was
      worse and silent: the functional-residue loader handed **mouse PIEZO1
      residue numbers to every non-human numbering**. Fixed by one statement in
      one place — `ANNOTATED_NUMBERINGS = ("human", "mouse")` — with an
      unannotated numbering yielding nothing and the reason travelling to the
      status line, because uniform grey reads as "no domains here".
- [x] *And one that was Round 89's.* `piezo1_numbering()` gated on
      `PIEZO1_REFERENCES`, which had just gained rat. Every caller takes its
      return straight to `load_annotations`, so the rat model would have
      reached the component selector and the conduction path as a numbering
      they find nothing in — an empty result where a refusal belongs. It gates
      on annotation now. *Which protein is this* has nine answers; *can I read
      annotation into it* has two.
- [x] **89c.** `structure/assembly.py`: place a monomer three times onto a
      deposited trimer's protomers, reachable as **Completeness → Assembled
      trimer (MODELLED)**. The plant PIEZO now draws as a trimer and the dome,
      pore and elastic network accept it.
- [x] *Validate:* an exact known answer. Chain A pulled out of 6B3R and rebuilt
      against 6B3R gives **0.00 Å and 8 clashes — 6B3R's own count**; against
      7WLT it gives 1.34 Å and 36, which is the half that makes the first mean
      something. The clash counter calibrated too: real trimers score 3–8 where
      assemblies score thousands.
- [x] *Say what it is worth, including if that is little.* **79% (worm), 83%
      (plant), 96% (rat) of an assembly's departure from planarity is the
      template's arrangement**, measured with `structure.planarity`'s existing
      decomposition. So a dome measured on one is mostly a measurement of the
      template, and this does **not** answer whether the dome is a property of
      the fold rather than of animals. It narrows Round 89's "cannot be asked
      from structure at all" to "can be asked, and would be 83% about 9ZIS" —
      a sharper statement of the same gap, not a way round it.

### Rounds 90–92 — display controls, universal picking, load hygiene, viewer options
*90 and 90c asked directly (restyle the HaloTag and the other fixed-form
features; select atoms in any structure); 90b asked directly (tiered test
runs); 91 was "research improvements", answered by auditing the new seams;
92 asked directly (viewer appearance options, consolidated and tested).*

- [x] **90.** Per-feature rendering styles — the fold, the graft, the
      companions, the component highlight, the ligands — with the rule that
      restyling moves no caveat, and `color_override` so the meaning-bearing
      colours survive any style. **90b.** The suite partitioned into five
      situational tiers behind `--suite`, with the partition enforced and the
      selector calibrated two-sided. **90c.** A click answers for everything
      drawn, each answer saying what the thing is (MODELLED, PREDICTED, an
      extra structure); the HETATM annotation lie fixed.
- [x] **91.** The stale-overlay class closed: four more controllers were
      missing from `load_structure`'s clear list (micelle, planar membrane,
      potential colouring, and the **ion stream, which kept animating the old
      entry's ions over the new structure**), and the open-a-file path had a
      two-entry copy of the list plus the documented resurrection ordering
      live in a second place. One shared list now; the guard is an
      *equivalence* (loading B after using A must equal loading B fresh) over
      overlays found by discovery, calibrated by removing one clear and
      watching it name the survivor. Picking follows visibility (a hidden
      atom must not answer clicks) and the right-click routes through every
      pick source.
- [x] **92.** Viewer appearance options, and one rule for the Options menu:
      *Options holds what is remembered across sessions; View holds what is
      shown right now.* Four persisted preferences moved out of View; two new
      options added — **viewport background** (five steps to white, shared
      with the depth-cue fog so the two cannot disagree, the default asserted
      against `RenderSettings` at import) and **interface theme** (dark /
      light / system, one stylesheet template over per-theme tokens). Each
      option tested to make an actual change — the background to the rendered
      corner pixel and the fog uniform, the theme to the palette — and the
      two deliberate exceptions (flux pathway and voltage, which change what
      is computed) pinned staying beside their animation.
- [ ] Session persistence for the Round 90 style controls: fold, companion,
      hybrid, highlight and ligand styles are not saved in sessions. Needs
      `session.py`'s format guards extended, not just keys added.

### Drug sites follow-ups (Task 9, 2026-12-29)

- [ ] **Decide whether to change the registry `cluster_distance` default (2.0).** It fails the pocket benchmark (1.5 and 1.75 recover it) but feeds every earlier pocket result and the claims registry; the drug-site modules pass settings explicitly. A separate decision, deliberately not made in the drug-site work.
- [ ] **Run `sites` off the Qt main thread.** `show_sites` blocks the window for about two minutes on a cold run, like the other registry analyses (homology, a minute); `AnalysisWorker` is the pattern.
- [ ] **A bound-modulator structure is the only thing that would give the method a positive control.** None exists in the PDB for any PIEZO; revisit when one is deposited.

