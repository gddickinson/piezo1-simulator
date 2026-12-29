# Pre-registration — drug sites, the F1715 flattening-dependent cavity

**Status: committed before detection was run on any flattened structure.**
Written under `docs/NEGATIVE_RESULT_PROTOCOL.md` §2. Nothing below was written
after seeing a result, and no cavity volume for 7WLT, 7WLU, 8IXO or 11ZC had
been computed when it was written. The rule in §5 is frozen; Task 4 of the
drug-sites plan is tested against it and may not edit it.

This is a pre-registration for a *detector validation*, not for a drug claim.
The expectation comes from somebody else's paper, so the question is whether
this project's detector, which knows nothing about that paper, reproduces it.

**Revision note.** The document was reviewed and revised five times before any
pocket detection was run. The three thresholds of the original rule — 100 Å³,
one half, two of three — are unchanged since the first commit; the four
procedure constants were *added* as the procedure was made executable and none
has been changed once added. The revisions made the matched-coverage
comparison executable, replaced a negative control that sat inside the region
it was supposed to be outside, recorded in §1.2 two weaknesses that bound what
the result may be called, and put the first of them into the **name** of every
supported verdict (§5.3) rather than only in a sentence beside it. No revision
was made with
knowledge of a detection result, and none is a narrowing around a number that
had been seen.

---

## 1. The confound, stated first

**Coverage differs between the states, and a cavity can appear in a flattened
structure merely because less is resolved there.** Four facts, all measured
from the deposited files and not assumptions:

- **11ZC carries no side chains.** It is the only open-state entry and is
  deposited with N, CA, C and O atoms only. A residue with no side chain leaves
  a hole where its side chain would have been, and a cavity detector reads that
  hole as a cavity. F1715 is a phenylalanine: in 11ZC there is no ring to
  occupy the space at all.
- **7WLU does not model F1715's own side chain either.** In all three
  protomers of the primary flattened entry, residue 1715 is modelled as N, CA,
  C, O and CB — one of the phenylalanine's seven side-chain heavy atoms. 7WLT
  models all seven in all three protomers, 8IXO all seven, 11ZC none. Read
  off the deposited files by atom name, before any detection was run. So the
  primary comparison carries, **at the target residue itself**, the defect
  that disqualifies 11ZC: the space the ring would occupy is empty in the
  flattened entry and filled in the curved one.
- **Both flattened entries are lower resolution than 7WLT.** A lower-resolution
  model has more unmodelled loops and side chains, hence more empty space.
- **Coverage differs by entry**, not only by state, so "flattened has the
  cavity" and "flattened has fewer atoms near F1715" are the same observation
  until separated.

Consequence, fixed now: **11ZC cannot support the hypothesis.** It may be
reported, and it may *fail* to support it, but a cavity there is not evidence.
The only comparison that can support the hypothesis is **7WLU against 7WLT at
matched coverage** — the same protein, the same lab, the same method, curved
and flattened — restricted to the residues both entries model, with the
side-chain atoms of the residues lining the cavity present in both.

A positive result that survives only in the unmatched comparison is a result
about coverage, and is recorded as one.

**And that comparison carries the same defect.** §1.1 step 3 asks only that a
shell residue keep *at least one* side-chain heavy atom in both entries, which
CB satisfies, so the procedure passes F1715 in 7WLU while its ring is absent.
Step 4 does not close it either: it matches the two entries' *residue* lists,
not their atom lists, so even inside the common set *S* the flattened entry is
short six atoms at residue 1715 — CG, CD1, CD2, CE1, CE2 and CZ. The
matched-coverage procedure was written to control exactly this confound and
does not catch it at the one residue the hypothesis is about. That is a
weakness of the procedure, recorded rather than repaired; §1.2(a) says what is
done about it and what was rejected.

### 1.1 Matched coverage, as a procedure

"Matched coverage" is executed exactly as follows. No step uses a detection
result, so nothing below can be chosen to suit one.

1. **Frame and pair the protomers** (§5.1), then work protomer by protomer.
2. **The shell.** In each paired protomer, the *shell* is every residue with
   any heavy atom within `coverage_shell_A` (10 Å) of the *target residue's*
   side-chain centroid (F1715's, or for the control its own — §4 item 4), **in either entry** (the union over 7WLT and 7WLU, after framing).

   **Definition (side-chain centroid).** The unweighted mean of the
   coordinates of every *modelled* heavy atom of the residue **whose atom name
   is not N, CA, C or O** — for a fully modelled phenylalanine the seven atoms
   CB, CG, CD1, CD2, CE1, CE2 and CZ, CB included. Hydrogens are absent from
   these entries, so no weighting question arises, and no residue named in
   this document is a chain terminus, so a C-terminal OXT does not arise
   either. The centroid is taken **per protomer and per entry**, over whatever
   is modelled there, so in 7WLU — where F1715's ring is not modelled (§1) —
   it is the position of CB alone. Every distance in this document, including
   the control's separation figures in §4, is measured to a centroid so
   defined.

   The shell is defined by position alone, from both entries symmetrically. It
   is not taken from 7WLU's detection (circular: it would keep exactly the
   residues that make 7WLU's cavity) and not from 7WLT's alone (a different
   test, in which the curved entry decides what counts).
3. **The shell must be complete in both.** Every shell residue must be modelled
   in both entries, with at least one side-chain heavy atom in both (glycine
   exempt). If any is not, that protomer is **not evaluable**: it counts toward
   neither support nor failure, is reported by name, and the 2-of-3 count is
   then taken over the evaluable protomers, still requiring two.
4. **Detection runs on a restricted atom set, not on a masked volume.** For
   each entry, the structure passed to `find_pockets` keeps only protein atoms
   of residues in the common set *S* — residues modelled in all three
   protomers of both entries — so both entries are detected on the identical
   residue list. Masking a volume afterwards would leave unmodelled neighbours
   to shape the alpha spheres differently in the two entries, which is the
   confound. `find_pockets` is called with registry defaults; only the
   `max_pockets` truncation is lifted, since ranking by volume and burial and
   then keeping 30 could hide a small F1715 cavity.
5. **Contact is per protomer, and a pocket is counted once.**

   **Definition (contact).** A pocket *contacts residue R in protomer P* if
   `Pocket.atom_indices` contains **any heavy atom** of residue R in chain P —
   backbone or side chain, with **no side-chain restriction**. That is the
   plain reading of what `find_pockets` records: `atom_indices` is every atom
   within `pockets.lining_cutoff` of any of the cluster's alpha-sphere centres,
   and it does not distinguish backbone from side chain. It is the **more
   permissive** of the two possible readings.

   **It is not symmetric at residue 1715, and an earlier draft of this document
   wrongly said it was.** 7WLT offers eleven atoms of that residue for a pocket
   to be within the lining cutoff of and 7WLU offers five (§1), so a 7WLU
   pocket has to come nearer the backbone or CB to register as contacting it at
   all. The asymmetry runs **against** H₁ — it makes the flattened cavity
   harder to register, not easier — which is why the permissive definition is
   kept here; a stricter one would change what the primary statistic measures,
   and that is frozen. Where the permissive reading runs the *other* way, in
   deciding whether the **control** bordered a cavity at all, §4 item 4 uses a
   strict reading instead and says why.

   `Pocket.residues` and `Pocket.chains` are two independently
   sorted sets and cannot answer a per-protomer question at all, which is why
   they are not used for this.

   **Indexing.** `Pocket.atom_indices` are positions in the *filtered* atom
   array `find_pockets` built — protein, non-hetero, restricted to *S* (step
   4) — and **not indices into `Structure.xyz`**. Task 4 must map them back
   through the same mask before reading a residue number or a chain label.

   **Where this definition is used, and the one place it is not.** It is used,
   and no looser one, for the statistic (§3) and for the pocket-level
   invalidity clause (§4 item 4) — in both of which a permissive reading
   weakens the conclusion rather than strengthening it, since invalidation only
   ever removes a control and a larger control change only ever makes the
   control fail. It is **not** used to decide whether the control residue
   bordered a cavity at all: there the permissive reading points the other way,
   and §4 item 4 states the strict one it uses instead. No third definition
   appears anywhere.

   A pocket touching F1715 in more than one protomer (a central or
   inter-protomer cavity) is **attributed to one protomer only** — the one in
   which it has the most F1715 lining atoms, ties to the protomer first in the
   pairing order of §5.1 — and is not counted for the others. The other
   protomers take their largest remaining pocket, or 0 Å³. So one pocket can
   contribute to the 2-of-3 count once. This is conservative: a genuine
   three-fold cavity then cannot reach two protomers alone, and the document
   accepts that cost. V(entry, P) is the union volume of the pocket
   attributed to P.

### 1.2 The two weaknesses, named before any volume is computed

Both are known now, both were established from coordinates and atom names with
no detection run, and together they bound what this test may honestly be
called. They are here, ahead of the hypothesis, because each of them makes the
headline weaker than the word "Supported" would suggest.

**(a) The flattened entry does not model the ring.** A cavity detected at
F1715 in 7WLU sits, at least in part, where that unmodelled ring would be; in
7WLT the ring is modelled and fills the same space. "A cavity opens on
flattening" and "the flattened model omits this side chain" are therefore not
separable on these coordinates. **Pre-committed consequence:** a *supported*
verdict from the primary comparison is **not evidence that the cavity is
conformation-dependent**, and the result must carry that sentence beside the
verdict rather than in a footnote. What it would be is a statement about what
this detector does on two deposited models, one of which is missing the
relevant side chain.

*Considered and rejected: disqualifying 7WLU outright, as 11ZC is
disqualified.* The stated principle is the same, and that treatment is
defensible. It is rejected because the rule in §5 was frozen before this was
noticed, and tightening §1.1 step 3 to demand a **complete** side chain would
leave the primary comparison with no evaluable protomer and so settle the
verdict — a change made after the coordinates had been looked at. A
registration that can be edited into producing its own answer is not a
registration. The fact is therefore recorded here, measured, before any volume
was computed, and it binds the *reading* of the result and not its arithmetic.
A reader who prefers the stronger treatment has everything needed to apply it.
And the objection a late addition normally invites does not apply to this one:
a clause can only be a post-hoc rescue if it could rescue something. Both of
the clauses added in §1.2 can only ever **weaken** the conclusion this document
is allowed to reach, whichever way the volumes come out, which is the one kind
of amendment a registration can take safely.

**(b) The negative control may well not fire, and probably will not.** The
control of §4 item 4 can only say anything if the control residue borders a
cavity whose volume could change. It was **not selected for any likelihood of
bordering one**: it was selected for burial and for distance from F1715. The
reason is structural and is the honest summary of this arm of the design —
*a control whose teeth are guaranteed cannot be chosen without running the
detector, and a control chosen with the detector is chosen by the very thing
it exists to check.* No choice of residue repairs that. So the control is a
buried phenylalanine (relative SASA 0.033) sitting 67.4 Å from F1715 in 7WLT
and 75.5 Å in 7WLU, outside the matched region, with burial as its only
matched property — and burial alone does not make a residue border a cavity.
"No detected pocket contacts the control in either entry, d = 0 in every
protomer, uninformative" is a **likely** result here and not an exceptional
one. That is a **limitation of this design, not a merit of it**: the control
is cheap to pass and hard to fire, and a control that cannot fail is not
evidence.

Because of (b), §5.2 names **Supported, confounded, specificity untested** as a
verdict in its own right, weaker than a supported verdict with a working control
and explicitly not corroboration that a cavity change is specific to flattening.
Because of (a), **every** supported verdict is named `confounded` and no untagged
"Supported" is available on this comparison at all — a sentence beside a verdict
is not what gets quoted, so the confound is in the name as well (§5.3). Taken together: on the structures this
project holds, the primary comparison cannot deliver a clean test of Verkest
et al.'s claim, and it is registered as a detector check whose strongest
honest headline is bounded in advance.

---

## 2. The hypothesis

Verkest et al. 2025 (PMID 41402296; key `verkest2025`) report that **F1715**
lines a cavity accessible only in the flattened PIEZO1 conformation, and that
this cavity separates Yoda1's modulation of mechanically evoked currents from
its activation pathway. Jiang et al. 2023 (PMID 38060566; `jiang2023`)
independently report the Yoda1 site as deeper, with higher affinity, in the
open state.

> **H₁.** A cavity contacting F1715 is detected in the flattened structure
> **7WLU** and is **absent or materially smaller** in the curved structure
> **7WLT**, where "materially smaller" is defined in §5.
>
> **H₀.** The cavity volume contacting F1715 does not differ in that
> direction between 7WLU and 7WLT.

**Numbering.** Verkest et al. number residues in **mouse** PIEZO1. The human
equivalent was obtained through `core.sequence.mouse_to_human`, never by
offset: mouse **F1715** is human **F1715** — the same number, with phenylalanine
confirmed at that position in both UniProt sequences (E2JF22 and Q92508). The
agreement is local to this region. The offset is not constant over the chain:
mouse 1718 is human 1718, while mouse 2091 is human 2075. 7WLT, 7WLU and 8IXO
are mouse entries and are read by mouse number; 11ZC is human. Any residue
number below states its numbering, and a structure whose numbering
`piezo1_numbering` cannot read is refused, not defaulted to human.

---

## 3. The statistic

For each entry, `analysis.pockets.find_pockets` at **registry defaults**
(no parameter overridden; the run records the parameter set). A pocket
*contacts F1715 in a protomer* exactly as **§1.1 step 5** defines it — any
heavy atom of residue 1715 of that chain among `Pocket.atom_indices` — and by
no other definition. The statistic is

> **V(entry, protomer)** — the Monte-Carlo union volume in Å³ of the largest
> pocket contacting F1715 in that protomer, and 0 Å³ if none does.

The three protomers are reported separately; they are the unit of replication.
Volumes are union volumes, not sums of alpha-sphere volumes, because the
spheres overlap and a sum overcounts severalfold.

Ligands and lipids are excluded before detection, as `find_pockets` does by
default, so a detected cavity may sit exactly on a resolved lipid. That is
reported and does not change the statistic.

---

## 4. Endpoints

**Primary — exactly one.** V(7WLU) against V(7WLT), **at matched coverage**
(§1), judged by the rule in §5.

**Reported, not decisive:**

1. The same comparison unmatched — to show how much of any difference is
   coverage.
2. 8IXO (intermediate-open), as a third state. It is not part of the rule.
3. 11ZC, with the explicit statement that it carries no side chains and cannot
   support H₁ (§1).
4. A **negative control, selected by a rule and named now:
   mouse F2239 (human F2223** — different numbers: the human number comes from
   `mouse_to_human`, not from an offset). *Selection rule, applied by distance
   and SASA lookups alone; no cavity detection was run.* Candidates are
   phenylalanines modelled with side-chain atoms in all three protomers of both
   7WLT and 7WLU. (i) **Separation pre-filter:** the distance from the
   candidate's nearest heavy atom (any protomer copy) to the F1715 side-chain
   centroid of any protomer must be at least `control_min_separation_A` (20 Å =
   the 10 Å shell plus a 10 Å margin) **in both entries**, since 7WLU is the
   flattened one and moves. (ii) **Burial match:** relative SASA is computed by
   `analysis.measure.sasa` at its registered defaults (Shrake–Rupley,
   `sasa.probe_radius`, `sasa.n_points`) on all protein atoms of the whole 7WLT
   trimer, residue area divided by the `analysis.features.MAX_ASA` value for
   Phe, **averaged over the three protomers**, and **rounded to three
   decimals**; the candidate closest to F1715's rounded value wins. (iii) Ties:
   nearest in sequence to 1715, then the lower residue number.
   Measured: F1715 0.034; F2239 0.033; separation 67.4 Å in 7WLT and 75.5 Å in
   7WLU. 74 of the 91 candidates clear the separation pre-filter, and F2239 is
   the strict winner on burial, not a tie broken by rule (iii). (The previously
   considered F1729 sits 9.9 Å from the F1715 side-chain centroid in 7WLT,
   **inside the shell** — an earlier draft quoted 7.0 Å for it, which was a
   nearest-heavy-atom-to-nearest-heavy-atom distance and not the quantity this
   rule defines; it is rejected on either. F1769, chosen in an earlier draft on
   chain-A-only SASA, is not modelled at all in 7WLU. Both were rejected, not
   tuned.)

   **The 20 Å margin is a pre-filter, not the guarantee.** A residue-distance
   margin does not bound how far a detected pocket extends, and an elongated
   channel could contact both residues. The guarantee is at the pocket level:
   *if any detected pocket **contacts** (§1.1 step 5) both residue 1715 and
   the control residue within the same protomer P, the control is **invalid
   for P**.* It is reported, and counts as neither a pass nor a failure for P.

   **Which protomer P, exactly.** Invalidity is **not** decided by the
   one-protomer attribution of §1.1 step 5. That attribution exists only to
   stop one cavity counting more than once toward the 2-of-3 replication; a
   pocket invalidates the control in **every** protomer P in which it contacts
   both residues, whether or not its volume was attributed to P, and **in
   either entry** independently — invalidity in one entry invalidates P. This
   is the stricter of the two readings and is chosen for that reason: going
   through the attribution would let a contaminated protomer escape
   invalidation because the pocket's volume happened to be credited elsewhere.

   **One pairing, and one pair of detection runs.** "Protomer P" means the
   same paired protomer for residue 1715 and for the control, in both entries,
   under the single `match_protomers` correspondence of §5.1 taken over *S*;
   **the control does not get a pairing of its own.** Nor does it get detection
   runs of its own: step 4's restricted set *S* is global — the residues
   modelled in all three protomers of both entries — and does not depend on any
   shell, so the control's pockets are read off the **same two runs** as
   F1715's. Only the evaluability shell of steps 2–3 is re-centred, below.

   **What the control can and cannot show.** It only has teeth if the control
   residue lines a cavity whose volume could change. A buried Phe that borders
   no detected pocket in either entry gives d = 0 in every protomer and would
   pass the fail criterion trivially — which is precisely why that case is
   named **uninformative** below and not *passed*; matched burial does not
   prevent it, and
   **this residue was not selected for any likelihood of bordering a cavity**
   (§1.2(b) — a limitation of the design, not a merit of it, and the likely
   case rather than the exceptional one). So the result **must report, per
   entry, whether the control residue had any detected pocket at all** — under
   **both** contact readings, the permissive one of §1.1 step 5 and the strict
   side-chain one defined just below, because which of them is used is what
   decides whether the control was informative.

   The control has three states, not two: **fail**, **pass** and
   **uninformative**, evaluated **in that order** and with the two tests using
   **different contact definitions on purpose** — the permissive definition of
   §1.1 step 5 pulls opposite ways in the two halves, so neither reading is the
   conservative one throughout and each half is given the reading that weakens
   the conclusion rather than strengthening it.

   - **Fail**, asked first, is judged on the **permissive** definition (§1.1
     step 5, any heavy atom), which gives the control the largest |d| it can
     have and so makes failure — the weakest available conclusion — as easy as
     it honestly can be. The criterion is below.
   - **Uninformative**, asked only of a control that did not fail, is judged on
     a **strict** reading: no pocket in either entry has a **side-chain** heavy
     atom of the control residue (a name other than N, CA, C or O) among its
     `Pocket.atom_indices`, in any protomer that is valid and evaluable for it;
     or fewer than two protomers are valid-and-evaluable for it (including when
     invalidation removes them). A backbone atom lying inside the lining cutoff
     of a pocket the side chain never reaches is not the control *bordering a
     cavity*, and counting it would make the uninformative state rarer — the
     direction that favours the stronger verdict, which is the one direction
     this document must not take by a definitional choice.
   - **Pass** is what is left: it did not fail, it bordered a cavity by the
     strict reading in at least one protomer, and at least two protomers are
     valid and evaluable for it.

   **Both readings are reported**, per entry and per protomer, so a reader can
   see how much of the answer the choice decided; if they disagree about
   whether the control bordered a cavity, the result says so in the same
   sentence as the verdict. An uninformative control is not a passed control,
   and §5.2 gives it a verdict of its own rather than folding it into the
   first.

   The control receives the procedure of §1.1 and §5.1 with **its own shell,
   centred on the control residue's side-chain centroid**, not F1715's.
   **Fail criterion:** the median over valid, evaluable protomers of
   |d_control|, with d = V(7WLU) − V(7WLT) (Å³, paired), is at least
   `control_max_fraction_of_f1715_change` (0.5) of F1715's own median d. The
   control is judged by **absolute** change: a control that loses volume on
   flattening shows that flattening moves cavity volumes in general, which is
   what the control exists to detect. (F1715's own d must be positive for
   clause 1 of §5.2 to hold at all.) **Traded away:** an identical local
   environment — burial is matched, region is not, and the control sits far
   from F1715 by construction. Not being implicated by Verkest et al. is a
   literature judgement of mine, made without their residue list, and is not
   part of the selection rule.

---

## 5. Decision rule, fixed in advance

The machine-readable block below is the frozen rule. Task 4 reads it.

```
RULE
min_flattened_volume_A3 = 100
max_curved_to_flattened_ratio = 0.5
min_protomers = 2
coverage_shell_A = 10
control_max_fraction_of_f1715_change = 0.5
control_min_separation_A = 20
ambiguous_pairing_rmsd_ratio = 1.25
```

### 5.1 Protomer pairing

Chain labels are not used: deposited trimers can label their chains in
opposite rotational order (7WLU onto 7WLT is 12.3 Å matched against 90.7 Å by
label). Each entry is put in its canonical frame (`structure.frame`), and the
protomers are paired by `structure.superpose.match_protomers` on C-alpha blocks
over the common residue set *S*. **Ambiguous pairing:** if the runner-up
correspondence in `ProtomerMatch.all_rmsd` has RMSD below
`ambiguous_pairing_rmsd_ratio` (1.25) × the best, the pairing is ambiguous. The
rule is then evaluated under **every** correspondence within that ratio and
the prediction reaches a supported verdict only if it reaches one under all of
them; the ambiguity is reported.

### 5.2 The rule

> **Supported, confounded (ring unmodelled in 7WLU)** — only if **all** hold,
> at matched coverage (§1.1), under the pairing of §5.1:
>
> 1. in **at least 2 of the 3 protomers** (of those evaluable): V(7WLU) ≥
>    **100 Å³** *and* V(7WLT) ≤ **0.5 × V(7WLU)** (a cavity absent in 7WLT —
>    0 Å³ — satisfies the second clause);
> 2. the difference is not confined to the unmatched comparison — clause 1
>    holds on the matched-coverage runs, and it is those that decide;
> 3. the negative control F2239 does not **fail** (§4 item 4) **and is not
>    uninformative** — that is, it passes.

> **Supported, confounded, specificity untested** — clauses 1 and 2 hold and
> the negative control comes out **uninformative** (§4 item 4). This is a
> **weaker verdict than the first and is not corroboration** of
> flattening-specificity: the specificity of the effect to flattening was
> **not tested** at all. It may not be reported as "Supported" with a footnote,
> in a heading, in an abstract or in a table — the qualifiers are part of the
> verdict's name and travel with it. §1.2(b) says why this is the likely case
> rather than the exceptional one.

Anything else is **Not supported**.

**Why the confound is in the name and not only beside it.** A sentence printed
next to a verdict is not what gets quoted; the verdict is. On this comparison a
bare "Supported" would assert no more than *the detector reports a cavity in the
one model that is missing the ring which would fill it* (§1.2(a)), so the word
alone would claim more than the evidence can carry. The tag is attached by a
stated condition rather than by fiat: **a supported verdict takes `confounded`
whenever the flattened entry does not model the complete side chain of residue
1715 in the protomers the verdict rests on.** That is a coordinate check, not a
detection one, and for 7WLU the answer is already known and recorded in §1 —
backbone plus CB, in all three protomers. A flattened entry that modelled the
ring would be entitled to the untagged names; 7WLU is not, so on this
comparison the untagged forms are unavailable and a result reporting one is
wrong on its face.

**Justification, given before the numbers are seen.** 100 Å³ is the floor
below which a cavity cannot hold a fragment-sized ligand, roughly the molecular
volume of a benzene ring plus a substituent, so a smaller "cavity" is not a
site of interest even if it exists. The ratio of one half is a round factor
of two, chosen so that a difference has to be larger than the spread a
cavity-volume estimate plausibly has between near-identical chains; it is a
convention (kind `convention`), not a derived quantity, and is stated as one.
Two of three protomers is the least that is a replication and not one chain's
behaviour; three of three is not required because the chains of a deposited
trimer are not guaranteed to be modelled equally well.

The thresholds are **not** tuned to the sizes expected. Had the volumes been
known when the rule was chosen, it would have been chosen no differently,
because each clause is justified by what the detector can resolve and not by
what a cavity "ought" to measure.

**The prediction fails if any of these holds** (the exact complement of the
two supported verdicts above, taken together — both require clauses 1 and 2
and a control that does not fail, so the list below is "Not supported"):

- fewer than two evaluable protomers satisfy both V(7WLU) ≥ 100 Å³ and
  V(7WLT) ≤ 0.5 × V(7WLU) — either no flattened-state cavity is detected, or
  the curved state has it too;
- fewer than two protomers are evaluable at matched coverage (§1.1);
- the difference appears only in the unmatched comparison, and not at matched
  coverage;
- the negative control **fails** — it changes between states by at least half
  as much as F1715 does (§4 item 4);
- the result is not supported under every pairing within the ambiguity ratio
  (§5.1).

A failure is **not** followed by changing the threshold, the residue, the
contact definition or the detector parameters and re-running. The rule is
applied once.

### 5.3 The three verdicts, fixed here

There are exactly three, and on this comparison these are their whole names:

1. **Supported, confounded (ring unmodelled in 7WLU)**
2. **Supported, confounded, specificity untested**
3. **Not supported**

No fourth, no borderline, no "partially supported", and no untagged
"Supported" — that form is unavailable here for the reason given above. Which
one is reached is decided by the clauses of §5.2 and by nothing else.

The names do not replace the sentence. Both supported verdicts still carry the
pre-committed statement of §1.2(a) — F1715's own ring is **not modelled in
7WLU**, so neither is evidence that the cavity is conformation-dependent — and
neither may be stated without it. The tag is there because a name travels
where a sentence does not, not because the sentence has been discharged.

---

## 6. What a failure means

**A failure is a limit of the detector, reported as such.** It says that a
geometric cavity detector run on these deposited coordinates does not resolve
a state-dependent cavity at F1715. It is **not a refutation of Verkest et al.**
That paper measured with 3D-MINFLUX nanoscopy in cells; this project holds no
density map, no MINFLUX data and no functional measurement, and cannot test
the claim as made. A transient or induced-fit cavity, or one that exists only
with a ligand bound, is invisible to a detector given apo coordinates, and its
absence there is the expected outcome rather than evidence against.

**And here the failure is the more informative direction of this test — said
now, because it is the opposite of the usual one.** Normally the positive result is the
interesting one and a null is the weak outcome. Not on these coordinates. 7WLU
is missing six atoms at residue 1715 that would otherwise occupy exactly the
space in question (§1.2(a)), so the detector has been handed a model biased
**towards** finding a cavity there. If it finds none, that is a statement the
data can actually carry: *no state-dependent cavity is resolved at F1715 even
with the ring absent, and absent in the direction that would have manufactured
one.* The supported verdicts cannot be separated from the missing ring at all,
which is why they are named `confounded` (§5.3). So a reader meeting **Not
supported** should not read it as the uninformative outcome — it is the firmer
of the two, and the stronger the bias towards a cavity, the firmer it gets.
What it is still **not** is a refutation of Verkest et al., for the reasons
above: their claim was not made on apo coordinates and cannot be settled on
them.

**That firmness is conditional, and the condition is stated here.** It holds
only when **Not supported** comes from **clause 1 of §5.2 failing because no
flattened-state cavity is detected** — fewer than two evaluable protomers
reaching V(7WLU) ≥ 100 Å³ — since that is the outcome that says a cavity is
absent even with the ring absent. §5.2 reaches **Not supported** by other
routes too — the negative control failing, pairing ambiguity, fewer than two
evaluable protomers at matched coverage, a difference confined to the unmatched
comparison, and a curved-state cavity as large as the flattened one — and none
of those says anything about whether a flattened-state cavity exists. A
**Not supported** reached by any of them is not the firmer direction and is
reported with the route that produced it.

A success is a **consistency** result: a geometric detector that knows nothing
about the paper finds the cavity where the paper says it is. It does not show
that the cavity is a binding site, that Yoda1 occupies it, or that it is
druggable. Every candidate in this project is a *candidate site*, never a site.
And on these two entries it does not even show that the cavity is
conformation-dependent, for the reason given in §1.2(a): the flattened entry
does not model F1715's ring.

---

## 7. Pre-committed caveats

- **Resolution.** 7WLT and 7WLU are both modest-resolution cryo-EM models of a
  flexible protein; side-chain placement at F1715 may be less certain than the
  coordinates suggest — and in 7WLU it is not placed at all beyond CB (§1,
  §1.2(a)), which is the single most important caveat on this page.
- **Two entries.** The primary comparison is one curved and one flattened
  model. It cannot separate a state difference from a model-building
  difference between two refinements.
- **Lipid-dependent state.** The flattened entry was solved in a different
  membrane environment. A difference could reflect that rather than
  conformation alone.
- **One detector.** `find_pockets` is an alpha-sphere method with one burial
  filter. Agreement or disagreement is a statement about it, not about cavity
  detection in general.
- **A pass is one of several outcomes that are cheap to obtain.** Cavities
  appear and vanish with small coordinate changes, which is why the rule asks
  for replication across protomers and a matched control and not for a single
  volume.
