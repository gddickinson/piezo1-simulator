# Task 2 report: F1715 pre-registration

## Implemented
- References: `verkest2025` (PMID 41402296) and `jiang2023` (PMID 38060566) added to `scripts/reference_seed.py`, sections in `scripts/build_references.py`, rebuilt with `build_references.py`. Both passed the Europe PMC title gate (expect words "minflux", "modulation", checked against the real titles). 87/87 resolved. INTERFACE.md count 85 -> 87.
- `docs/PREREGISTRATION_SITES.md`: confound first (section 1), hypothesis, statistic, endpoints, frozen decision rule with machine-readable RULE block, failure meaning, caveats.
- `tests/test_preregistration_sites.py`, assigned to `records` in `tests/tiers.py`.

## Numbering
Mouse F1715 -> human 1715 via `core.sequence.mouse_to_human` (and `human_to_mouse(1715) == 1715`). Phenylalanine confirmed at index 1714 in both uniprot_human.json and uniprot_mouse.json. Agreement is local: mouse 2091 -> human 2075 (also tested).

## Decision rule
Supported only if, at matched coverage (7WLU vs 7WLT), in >= 2 of 3 protomers: V(7WLU) >= 100 A^3 and V(7WLT) <= 0.5 x V(7WLU). Statistic: Monte-Carlo union volume of the largest pocket with F1715 in its lining, per protomer, `find_pockets` defaults. Justification: 100 A^3 is the fragment-size floor; 0.5 is a round factor-of-two convention (stated as a convention, not derived); 2/3 is the minimal replication. 11ZC cannot support H1 (no side chains). Fails also if the difference exists only unmatched, or a pre-chosen negative-control residue shifts as much. No re-run after failure.

## Tests
RED: doc moved aside, `pytest tests/test_preregistration_sites.py` -> collection FileNotFoundError (expected: document absent).
GREEN: `pytest tests/test_preregistration_sites.py tests/test_tiers.py` -> all pass (21 + tiers). `make test-quick` 548 passed, 48 skipped. `make sizes` clean.
Each check also runs against 11 deliberately weakened copies of the document (confound moved to section 9, side-chain fact dropped, 11ZC allowed to support, ratio loosened to 0.9, floor set to 0, RULE block removed, re-run licence, failure called a refutation, "limit of the detector" dropped, mouse_to_human dropped, a Result section appended) and must fail on each; each mutation is asserted to change the text. During development the first run caught line-wrap fragility in my own assertions (fixed by whitespace-flattening sections).

## Files changed
scripts/reference_seed.py, scripts/build_references.py, piezo1/resources/references.json, docs/REFERENCES.md, INTERFACE.md, docs/PREREGISTRATION_SITES.md, tests/test_preregistration_sites.py, tests/tiers.py.

## Concerns
- Contact definition ("residue 1715 among lining residues") assumes `find_pockets` exposes lining residues per pocket; Task 4 should confirm it does and pass protomer separation through. 
- The 100 A^3 and 0.5 thresholds are conventions; flagged as such in the document. If Task 3/4 registers them as parameters (`parameter_table_sites.py`), the values must match the RULE block; a test could cross-check.
- No `docs/SESSION_LOG.md` update done (not in task scope).

## Fix round 1
Changed (docs/PREREGISTRATION_SITES.md; thresholds 100 A^3 / 0.5 / 2-of-3 untouched; `find_pockets` never run):
1. New section 1.1: matched coverage as a 5-step procedure. Shell = residues within `coverage_shell_A` (10 A) of the F1715 side-chain centroid in either entry (symmetric, position only, neither detection used, hence not circular); shell must be complete with side chains in both or the protomer is "not evaluable"; detection runs on a restricted atom set (common residue set), not a masked volume; contact is per protomer via `Pocket.atom_indices` (Pocket.residues/.chains are unpaired); `max_pockets` truncation lifted.
2. Section 5.1: pairing by `match_protomers` after canonical framing, over common residues; ambiguous if runner-up RMSD < 1.25 x best, then Supported only if supported under every such pairing.
3. Negative control named: mouse F1729 = human F1729 (nearest Phe in sequence, 14 residues, 7.0 A nearest heavy-atom distance to F1715 in 7WLT chain A; distance lookup only). Criterion: median over evaluable protomers of V(7WLU)-V(7WLT) >= 0.5 x F1715's median.
4. "Supported" rule and failure list rewritten as exact complements, both including matched coverage, control, pairing, evaluable protomers. RULE block gained three procedure constants (shell 10, control fraction 0.5, ambiguity 1.25). Caveat: that F1729 is not implicated by Verkest et al. is my literature judgement without their residue list; flagged in the document.
Tests (tests/test_preregistration_sites.py): prose and RULE block asserted separately; section order checked by title; no-result check covers any heading level and any volume other than 0/100 A^3; new `check_operationalised` and `check_rule_and_failure_agree`; 17 new mutations (swapped titles, prose-only protomer count and ratio, constants changed, matched-coverage dropped, masking, circular shell, label pairing, ambiguity dropped, control unnamed/metric dropped/removed from failure list, h3 result); control residue checked as F in both sequences.
Command: `pytest tests/test_preregistration_sites.py tests/test_tiers.py -v` -> all passed; `make test-quick` -> 548 passed, 48 skipped; `make sizes` clean.

## Fix round 2
Changed (docs/PREREGISTRATION_SITES.md; 100 A^3 / 0.5 / 2-of-3 untouched; `find_pockets` never run):
1. Control replaced. F1729 was 7.0 A from F1715, inside the 10 A shell. §4 item 4 now gives a selection rule (all heavy atoms >= 20 A = shell + 10 A margin from every F1715 side-chain centroid; Phe; closest relative SASA to F1715; ties by sequence proximity) and names mouse F1769 = human F1769 (Phe in both sequences). Distance lookup in 7WLT chain A: 24.1 A from the F1715 centroid; relative SASA 0.035 vs F1715's 0.035; 54 residues away. Traded away: identical local environment (burial matched, but outside F1715's neighbourhood by construction). Verkest non-implication stays a stated literature judgement, outside the rule. New RULE constant `control_min_separation_A = 20`.
2. Control metric is now absolute: median |d_control| >= 0.5 x F1715's median d, with the rationale stated.
3. A pocket touching F1715 in several protomers is attributed to one protomer only (most F1715 lining atoms, ties by pairing order) and not counted for the others; stated as conservative.
4. Control shell is centred on the control residue's own side-chain centroid (§1.1 step 2 now says "target residue").
5. Volume guard broadened: `A^3`, `Å^3`, `A3`, `Å³` all caught.
Tests: updated `check_operationalised`, FROZEN gained the new constant, 11 new mutations (control back inside shell, margin dropped, separation constant changed, signed metric, rationale dropped, multi-protomer counting x2, shell centred on F1715, volume as A^3 / Å^3 / A3), control residue test now F1769.
Command: `pytest tests/test_preregistration_sites.py tests/test_tiers.py -v` -> all passed; `make test-quick` -> 548 passed, 48 skipped; `make sizes` clean.

## Fix round 3
Changed (docs/PREREGISTRATION_SITES.md; all frozen constants untouched; `find_pockets` never run):
1. Pocket-level bound: the 20 A margin is now explicitly a pre-filter. If any detected pocket in either entry has lining atoms from both residue 1715 and the control residue in the same protomer, the control is invalid for that protomer (neither pass nor failure). Separation is now required in BOTH entries.
2. Control has three states: fail / pass / uninformative. Uninformative = no detected pocket contacting the control in either entry in any evaluable protomer, or fewer than two valid-and-evaluable protomers. Results must report per entry whether the control had any pocket. Supported rule clause 3 is "control does not fail"; with an uninformative control the specificity to flattening "was not tested" and the result is worded so. Chose a third state because collapsing it into pass would overstate what the control showed.
3. Selection rule made executable: `analysis.measure.sasa` at registered defaults, whole 7WLT trimer, residue area / MAX_ASA for Phe, mean of three protomers, rounded to 3 dp; ties: nearest in sequence to 1715 then lower number; separation criterion and reported figure are the same quantity (nearest heavy atom of the candidate, any protomer copy, to the F1715 side-chain centroid of any protomer, both entries).
4. Consequence: re-applying the rule over all protomers and both entries moved the control. F1769 (chain-A-only SASA) is NOT modelled in 7WLU, so it was invalid. The rule now selects mouse F2239 = human F2223 (different numbers; Phe in both sequences). Measured: relative SASA 0.033 vs F1715 0.034; separation 67.4 A (7WLT) and 75.5 A (7WLU). Region is not matched (traded away, stated). All lookups, no detection.
Tests: `check_operationalised` extended; mutation helper `rep()` now ignores line wrapping and fails collection if a target is not found (this exposed that several earlier mutations had only worked on unwrapped text, and one genuine gap: the 20 A margin value was unasserted, now asserted). 14 new mutations (margin as guarantee, invalidity clause dropped/inverted, uninformative state dropped, no-pocket reporting dropped, SASA algorithm/averaging/rounding/tie-break, separation in one entry only, rule control clause reverted, failure list reverted). New coordinate tests: control is F in both numberings with differing numbers; control separation >= 20 A in both entries and SASA match recomputed from the structures, with calibrations (F1729 inside 10 A; F1769 unmodelled in 7WLU).
Command: `pytest tests/test_preregistration_sites.py tests/test_tiers.py` -> 65 passed; `make test-quick` -> 548 passed, 48 skipped; `make sizes` clean. Commit shown above.

## Fix round 4

Commit `cb2c7ef`. No frozen constant touched (RULE block byte-identical).
`find_pockets` was not run, for any reason; every number below is a distance,
an atom name or a Shrake-Rupley area.

### What I changed

**1. "Supported + uninformative" no longer yields a headline "Supported".**
§5.2 now names **Supported, specificity untested** as a verdict of its own:
clauses 1 and 2 hold and the control is uninformative. It states that this is
weaker than Supported, is not corroboration of flattening-specificity, and may
not be reported as "Supported" with a footnote, in a heading, in an abstract or
in a table. Clause 3 of Supported now requires the control to have *passed*. New
§5.3 names the three verdicts; "There is no third outcome" is gone, and a test
asserts that sentence is absent from the whole document. The failure list is
unchanged and is still the exact complement — both supported verdicts require
clauses 1-2 and a control that does not fail — and its intro now says so.
New §1.2(b), ahead of the hypothesis, states that an uninformative control is
the **likely** case, that the control was **not** selected for any likelihood of
bordering a cavity, and that this is a limitation of the design rather than a
merit of it.

**2. The pocket-level invalidity clause is executable.** §1.1 step 5 now carries
a **Definition (contact)**: `Pocket.atom_indices` containing **any** heavy atom
of the residue in that chain, backbone or side chain, with no side-chain
restriction — the plain reading of what `find_pockets` records, chosen because
it is permissive symmetrically in the two entries. It adds that `atom_indices`
are positions in the *filtered* array (protein, non-hetero, restricted to S) and
**not** indices into `Structure.xyz`. One definition, three uses, named: the
statistic, the control's "had any pocket" test and the invalidity clause; §3's
looser restatement now defers to it. Two more things settled: P is **every**
protomer in which a pocket contacts both residues, **not** the one-protomer
volume attribution (stated as the stricter reading, with the reason), in either
entry independently; and there is **one** `match_protomers` pairing and **one**
pair of detection runs for both residues, because step 4's S is global and does
not depend on any shell.

**3. The side-chain centroid is defined** — unweighted mean of every modelled
heavy atom whose name is not N, CA, C or O, CB included, per protomer and per
entry. Defining it is what found item 5 below.

**4. Mutations for the conditions**, not just the string: 18 for the contact and
centroid definitions (narrowed to side chains, `Structure.xyz` indexing,
attribution routing, single-protomer or single-entry invalidity, the control
given its own pairing or its own runs, the no-pocket test losing the
definition), 12 for the weaknesses and 7 for the verdict labelling. 88 in total,
each required to change the text and to break its named check.

**5. The control is now the rule's output, not its assertion.** New
`tests/test_preregistration_sites_coords.py` applies the selection rule over the
whole candidate set — 91 phenylalanines modelled with side chains in all three
protomers of both entries, 74 clearing the 20 A pre-filter in both — and asserts
it returns F2239, with a strict win on burial so the tie-break is demonstrably
not what decided it. Calibrated: substituting the runner-up (F2531, the next
closest on burial) fails. Also pinned that F1715 is excluded by the pre-filter,
F1729 by separation, F1769 by not being modelled in 7WLU.

Also corrected: F1729's rejection distance, which the document gave as 7.0 A.
Measured as the quantity the rule actually defines (nearest heavy atom to the
F1715 side-chain centroid) it is **9.9 A**; 7.0 A was a
nearest-atom-to-nearest-atom distance from round 1. Rejected on either, and the
document now says which quantity each figure is.

**6. A finding, not on the list — 7WLU does not model F1715's ring.** Read by
atom name while defining the centroid: in **all three protomers** 7WLU models
residue 1715 as N, CA, C, O and **CB only** — one of the seven side-chain heavy
atoms. 7WLT models all seven in all three, 8IXO all seven, 11ZC none. So the
confound §1 was written around, and which it uses to disqualify 11ZC outright,
is present in the primary comparison **at the target residue itself**: the space
the ring would occupy is empty in the flattened entry and filled in the curved
one. Matched coverage does not catch it — step 3 asks only for *at least one*
side-chain heavy atom (CB satisfies it) and step 4 matches the two entries'
**residue** lists, not their atom lists, so even inside S the flattened entry is
short six atoms at 1715.

I recorded it in §1.2(a) and did **not** repair it. Tightening step 3 to demand
a complete side chain would leave the primary comparison with no evaluable
protomer and so settle the verdict — a change made after the coordinates had
been looked at, which is the thing a registration exists to prevent. The
alternative is written down as considered and rejected, with the argument, so a
reader who prefers it can apply it from the facts given. What the clause does
instead is bind the reading: neither supported verdict is evidence that the
cavity is conformation-dependent, and the result must carry that sentence beside
the verdict. The amendment can only ever weaken the conclusion the document may
reach, whichever way the volumes come out, and the document says that too.

### Judgement: can this control test specificity at all?

**Not reliably, and no wording fixes that — but the honest version is now what
the document claims.** The control can only fire if the control residue borders
a detected cavity whose volume changes. Nothing in its selection raises that
probability: it is matched on burial and separated by construction, and burial
does not imply bordering a cavity. So the specificity arm is *contingent*, and
its precondition was never arranged.

It cannot be arranged, which is the structural point and the most useful thing I
can report: a control guaranteed to have teeth would have to be selected for
bordering a cavity, which requires running the detector, and a control selected
by the detector is selected by the very thing it exists to check. Nor does a
positive control help — a site expected to change tests whether the detector
sees *any* state-dependence, which is a different question. Within the
constraint that no detection may inform the design, a specificity control with
guaranteed teeth does not exist.

So I did not polish prose around it. The document now says, before the
hypothesis: an uninformative control is the likely case; the control was not
selected for any likelihood of bordering a cavity; this is a limitation of the
design, not a merit of it; a control that cannot fail is not evidence; and the
weak case gets its own weaker verdict name rather than the word Supported. Taken
with §1.2(a), §1.2 ends by saying outright that **on the structures this project
holds, the primary comparison cannot deliver a clean test of Verkest et al.'s
claim**, and that it is registered as a detector check whose strongest honest
headline is bounded in advance. That is the finding, stated rather than dressed.

What the control *can* still do is fail, informatively: if it does border a
pocket and that pocket's volume moves by at least half of F1715's, the
registration says the result is Not supported. That outcome is real and
pre-committed. It is simply not one the design made likely.

### What I tested

```
$ pytest tests/test_preregistration_sites.py \
         tests/test_preregistration_sites_coords.py tests/test_tiers.py
110 passed in 3.81s          # 10 checks x real document, 88 mutations, 8 coords, tiers
$ make test-records
277 passed, 36 skipped, 1986 deselected in 55.92s     # +2.5 s for the new file
$ make test-quick
548 passed, 48 skipped, 1703 deselected in 30.45s
$ make sizes
all files within 500 lines
```

Calibration of the coordinate guards — each mutation applied to a copy, run,
and required to fail:

```
CONTROL = 2239 -> 2531   FAILED premises, FAILED selection rule
candidate count 91 -> 90 FAILED selection rule
winner == 2531           FAILED selection rule
("7WLU", 1) -> ("7WLU", 7) FAILED which-atoms[7WLU-7]
```

Tier: the coordinate file is in **records**, with the document it checks, not in
`science`. It costs one Shrake-Rupley pass on the 7WLT trimer (1.6 s) and two
mmCIF loads, shared by a name-keyed cache — 2.5 s on a 56 s tier. These numbers
are claims made *in a document*, so they must be re-derived whenever the
document is touched; in `science` they would not be.

### Files changed

`docs/PREREGISTRATION_SITES.md`, `tests/test_preregistration_sites.py`,
`tests/test_preregistration_sites_coords.py` (new),
`tests/tiers.py`, `INTERFACE.md`, `SESSION_LOG.md`.

### Self-review findings

Found by reading my own diff and fixed before committing:

- `check_operationalised` asserted `"in both entries"`, and the paragraph I
  added about pairing contains that phrase in plain text — so the mutation that
  blanks the **bolded** one passed. Narrowed to the bolded form.
- `check_weaknesses_stated_first` was satisfied by heading *text*, so
  renumbering §1.2 to §7.1 left it physically inside §1 and passed. Now asserts
  the exact `### 1.2 ` heading, and a second mutation **relocates the block
  bodily to the end with every word intact** — a weakness printed after the rule
  is one a reader meets having already formed a view, and `rep` cannot express
  a move.
- Three new assertions had no mutation driving them (the borderline clause, the
  ring qualifier in §5, the centroid atom list). Added.
- `rep` and `_section` ignored line wraps but not blockquote continuation
  markers, so **no assertion spanning a wrap inside the §5 rule could ever
  match** — the clauses most worth mutating. This is the same fragility round 3
  found and fixed for plain prose only; both now treat `>` as a separator.
- A chained `assert x == approx(9.9) < 10` raised `TypeError` rather than
  comparing. Split.
- §1's bullet list said "Three facts" with four bullets.

Against the brief's three questions. *Does the document state its own weakness
before its result?* Yes — §1.2 is ahead of the hypothesis, the statistic and the
rule, and it says the strongest headline is bounded before saying what the
headline could be. *Could a reader argue a clause was decided afterwards?* The
only clause added after looking at coordinates is §1.2(a), and it can only
weaken the conclusion; the document makes that argument and names the stronger
treatment it declined. *Can every new guard fail?* Each of the 88 mutations is
asserted to change the text and required to break its check; the four coordinate
guards were each driven to failure above.

### Concerns

1. **The primary comparison is compromised at the target residue** (§1.2(a)) and
   I chose to bound the reading rather than disqualify 7WLU. A reviewer may
   reasonably take the other view. If so the change is one line in §1.1 step 3
   (complete side chain, not "at least one"), the consequence is that the
   primary has no evaluable protomer and the verdict is Not supported by the
   existing failure list, and the document should say so explicitly rather than
   reaching it by arithmetic. I did not take it because it settles the verdict
   from a fact seen after the rule was frozen.
2. **The control's teeth remain contingent** (judgement above). Task 4 should
   expect "Supported, specificity untested" or "Not supported" and should not be
   surprised into treating an uninformative control as a pass.
3. **Contact is defined as any heavy atom**, which is the permissive reading. I
   kept it because it is what the existing sentence already meant and because it
   is permissive symmetrically; a reviewer who wants side-chain-only contact
   should say so now, since changing it after Task 4 runs would be a narrowing.
4. Out of scope, still open: F1715's own evaluability in a protomer where the
   control is invalid (presumably unaffected); "cubic angstrom" and "nm3" are
   not caught by the volume guard.
5. `make test-science`, `test-ui` and `test-render` were not run — this round
   touched only a document, two test files, `tiers.py` and two maps. `quick` and
   `records` cover every file that reads them.

## Fix round 5

Commit `04db002`, linear on top of `cb2c7ef` (the coordinator's `3c7af2c` plan
amendment landed in between). RULE block byte-identical; `find_pockets` not run.
All three items implemented as asked — I did not judge any of them wrong, and in
particular item 1 does not make the verdict unusable: the two qualifiers compose
into three names that are still one line each, and the confound tag is
unconditional on this comparison so there is no combinatorial fan-out.

### 1. The confound is now in the verdict's name

§5.2's two supported verdicts are renamed **"Supported, confounded (ring
unmodelled in 7WLU)"** and **"Supported, confounded, specificity untested"**, in
the style already used for the specificity qualifier, so the two compose. §5.3
lists the three names as *whole names* and states that no untagged "Supported"
is available on this comparison and that a result reporting one is wrong on its
face. The mandatory §1.2(a) sentence is kept, with a line saying why both exist:
a name travels where a sentence does not, and the name does not discharge it.

One refinement beyond the instruction, because "ring unmodelled in 7WLU" would
otherwise be a hard-coded fact inside a general rule: **the tag is attached by a
stated condition** — a supported verdict takes `confounded` whenever the
flattened entry does not model residue 1715's complete side chain in the
protomers the verdict rests on. That is a coordinate check, not a detection one,
and for 7WLU the answer is already known and recorded in §1. A flattened entry
that modelled the ring would earn the untagged name; 7WLU does not.

Consequential tidying, since there is no longer a verdict called plain
"Supported": §5.2's "weaker verdict than Supported" became "weaker verdict than
the first", §5.1's "the prediction is Supported only if…" became "reaches a
supported verdict only if…", and two other loose uses were made generic. A
`grep` for remaining bare uses is in the self-review below.

### 2. The control's "had a pocket" test, and the symmetry claim

**Both readings reported, and each test given the reading that weakens.** Your
diagnosis is right that permissive is unsafe for this test — but it is not
simply "tighten it", because the two readings pull **opposite** ways: strict
also shrinks the control's |d| and so makes *failure* less likely, which is the
unsafe direction for the other half. Neither reading is conservative throughout,
so a single definition cannot be chosen on that principle at all.

What the document now does instead is evaluate the states **in an order**, each
on its weakening reading:

- **Fail**, asked first, on the **permissive** definition — largest |d|, so
  failure (the weakest available conclusion) is as easy as it honestly can be.
- **Uninformative**, asked only of a control that did not fail, on a **strict**
  side-chain reading — no pocket has a side-chain heavy atom of the control
  residue among its `Pocket.atom_indices`. A backbone atom inside the lining
  cutoff of a pocket the side chain never reaches is not the control bordering a
  cavity, and counting it would make uninformative rarer.
- **Pass** is the remainder, stated explicitly.

Both readings are reported per entry and per protomer, and the result must say
so in the same sentence as the verdict if they disagree. §1.1 step 5's "one
definition, three uses" became "where this definition is used, and the one place
it is not", which names the split and the reason.

**The symmetry claim was wrong and is corrected, not qualified.** 7WLT offers
eleven atoms of residue 1715 for a pocket to be within the lining cutoff of and
7WLU offers five, so a permissive definition is *less* permissive at that residue
in the flattened entry. The document now says so, says the asymmetry runs
**against** H₁ (it makes the flattened cavity harder to register, not easier),
and says that is why the definition is kept at F1715 — a stricter one there
would change what the frozen primary statistic measures.

### 3. §6 says the null is the firmer direction

New paragraph, before the existing success discussion: the failure is the more
informative direction *of this test*, said now because it is the reverse of the
usual asymmetry. 7WLU is missing six atoms that would otherwise occupy the space,
so the detector was handed a model biased **towards** finding a cavity there;
finding none is a statement these coordinates can carry, while the supported
verdicts cannot be separated from the missing ring at all. A reader meeting "Not
supported" is told not to read it as the uninformative outcome, and that the
stronger the bias towards a cavity the firmer the null gets. The non-refutation
of Verkest et al. is restated in the same paragraph so the two do not read as
contradicting each other.

### Tests

Guards: two new checks (`check_confound_is_in_the_verdict_name`,
`check_failure_is_the_firmer_direction`), 12 in all, and **23 new mutations** —
one or more per clause changed, including the label reverted on each verdict, the
tag attached by fiat, the tag made a detection check, the untagged name left
available, the sentence discharged by the name, the states unordered, one reading
used throughout, the control's test reverted to permissive, the side-chain
requirement dropped, fail judged strictly, both-readings reporting dropped, the
false symmetry claim reinstated, the asymmetry direction unstated, and five on §6.
111 mutations in total.

```
$ pytest tests/test_preregistration_sites.py \
         tests/test_preregistration_sites_coords.py tests/test_tiers.py
135 passed in 3.97s       # 12 checks x real document, 111 mutations, 8 coords, tiers
$ make test-records
302 passed, 36 skipped, 1986 deselected in 58.13s
$ make test-quick
548 passed, 48 skipped, 1728 deselected in 31.78s
$ make sizes
all files within 500 lines
```

The test module went to 628 lines, so it is split again, at the seam
`calibration_register.py` uses: **`tests/preregistration_sites_checks.py`** (291
lines) holds the twelve checks — the half a reader audits by eye — and
`test_preregistration_sites.py` (366) holds the weakened copies and the two
parametrised tests, the mechanism that proves each clause can fail. The checks
module is not a `test_*.py` file, so it needs no tier, exactly as
`calibration_register.py` and `tiers.py` do not.

### Files changed

`docs/PREREGISTRATION_SITES.md`, `tests/preregistration_sites_checks.py` (new),
`tests/test_preregistration_sites.py`, `INTERFACE.md`, `SESSION_LOG.md`.

### Self-review findings

- **One check would have failed on the real document**: it asserted lower-case
  `"no fourth, no borderline"` against a sentence the document capitalises. It
  surfaced only because a mutation target went missing at collection time — the
  real-document check had not yet run. Fixed, and worth noting as the failure
  mode of writing the guard and the prose in the same pass.
- **Four mutation targets went stale** under the renaming (`One definition,
  three uses`, `no pocket in either entry **contacts** (§1.1 step 5)`,
  `**Supported, specificity untested**`, `no fourth, no borderline`). `rep`'s
  must-match assertion caught every one at collection, which is what it is for.
- **`check_rule_and_failure_agree` sliced on `s5.index("**Supported**")`**,
  which no longer exists — that would have raised `ValueError` rather than
  failing cleanly. Re-anchored on `"only if **all** hold"`.
- `grep` for bare "Supported" left five hits, all legitimate: three are the
  document arguing about the *word* ("the word \"Supported\" would suggest", "no
  untagged \"Supported\"", "may not be reported as \"Supported\""), and two were
  loose references I made generic.
- The hazard sentence "a buried Phe … would pass the criterion trivially" now
  reads oddly beside the new ordering, since that case is uninformative rather
  than a pass. Amended in place to say so.

### Concerns

1. **The two-reading scheme is more intricate than a single definition**, and
   Task 4 must implement the ordering (fail first, permissive; then
   uninformative, strict) rather than computing the states independently.
   Computing them independently can contradict — a control with a large
   permissive |d| and no strict contact is both "would fail" and "would be
   uninformative" — which is exactly why the order is stated. A test in Task 4
   should pin that ordering.
2. **The `confounded` tag's condition is executable but unexercised**: nothing
   in this round checks it against coordinates, because the answer for 7WLU is
   already pinned by `test_which_atoms_of_f1715_each_entry_models`. If Task 4
   ever runs the rule on another flattened entry, the condition is the thing to
   evaluate rather than the hard-coded phrase.
3. Unchanged from round 4 and still open: contact at F1715 stays the permissive
   reading (now with its asymmetry stated rather than denied); the hard-coded
   91/74 candidate counts; the revision note's unverifiable "no narrowing"
   clause.
