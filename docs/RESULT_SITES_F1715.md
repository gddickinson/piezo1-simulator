# Result — the F1715 flattening-dependent cavity

The outcome of applying `docs/PREREGISTRATION_SITES.md` §5 once. It is a
separate file on purpose: the pre-registration is guarded by a test that it
contains no result (`check_no_result`), and appending one would have meant
weakening that guard in the same commit.

**Commit order, which is the evidence that the rule preceded its answer.**
`247b0ab` qualified §6 (the only edit to the document; no frozen constant
touched; four mutations added). `667abb3` added the rule as code and the
confound tag computed from coordinates — no detector imported. `6ddb83d` added
the procedure, calibrated on planted pockets and run once on **7WLT against
itself** as a true null (every d = 0, Not supported). Only after those was
7WLT run against 7WLU, once. No qualifier, constant, residue or detector
setting was changed after that run.

## Verdict

> **Supported, confounded (ring unmodelled in 7WLU)**

with every qualifier the rule attaches, and with a failed control that the
rule does not contain (below). It is **not evidence that the cavity is
conformation-dependent**: 7WLU models residue 1715 as N, CA, C, O, CB in all
three protomers (5 atoms, against 7WLT's 11), computed from the coordinates at
the point the tag was applied. It is the same under all three protomer
pairings within the ambiguity ratio (best 19.7 Å; the two cyclic partners are
equal to the third decimal; by-label pairing is 71.2 Å).

## The numbers (Å³, registry defaults, 1274 common residues)

| | slot 0 | slot 1 | slot 2 |
|---|---|---|---|
| V(7WLT), F1715 | 2178 | 2246 | 2236 |
| V(7WLU), F1715 | 21537 | 23010 | 23802 |
| lining residues, 7WLT / 7WLU | 20 / 176 | 20 / 176 | 20 / 176 |
| evaluable at matched coverage | yes | yes | yes |

Clause 1 holds in 3 of 3 (V(7WLU) ≥ 100 and V(7WLT) ≤ 0.5 × V(7WLU)); clause 2
holds because the matched runs decide (unmatched: 7WLT 2178 / 2246 / 2236,
7WLU 21302 / 22876 / 23577 — the difference is not an artefact of coverage
matching). The rule is satisfied by **a factor of ten**, not by a margin.

## The two controls

**Negative control F2239 (human F2223): pass.** Valid and evaluable in all
three protomers. *Both readings, both entries, every protomer:* the permissive
reading (any heavy atom) and the strict one (a side-chain atom) both find a
pocket on the control in 7WLT and in 7WLU — so it was **informative**, the
likely failure of §1.2(b) did not occur. Fail test (permissive): median
|d_control| = 6–35 Å³ against F1715's median d ≈ 20 800 Å³ (the line is one
half of that), so it did not fail. The control sits in a ~2000 Å³, 19-residue
pocket in *both* states (2005 / 2063 / 2062 curved, 2057 / 2067 / 2029 flat).

**Percolation control: FAIL.** The pocket the claim rests on in 7WLU is
21 500–23 800 Å³ with 176 lining residues, 7–8 times the upper edge of the
registered drug-sized band (3000 Å³, `calibration.drug_volume_max`); it is the
largest pocket in the entry. That is a groove running along the flattened
dome, not a site-sized cavity. The control is not in the frozen document — it
came from the plan's amendment — and it can only weaken a result. It is
reported as its own line and **does not rename the verdict**, because §5.3
admits exactly three names. A reader should take the verdict as *what the
frozen rule outputs*, and the percolation failure as the statement that the
object it is satisfied by is not a cavity.

## Other entries (reported, not decisive; unmatched, registry defaults)

| entry | F1715 atoms modelled | volume at F1715 (per chain) | lining |
|---|---|---|---|
| 8IXO (intermediate-open) | 11 | 2146 / 2087 / 2116 | 17 |
| 11ZC (flat, backbone only) | 4 | 4706 / 4769 / 4652 | 31 |

8IXO looks like the curved state. 11ZC, which cannot support H1 (§1), also
has a larger pocket at F1715 than 7WLT — consistent with the missing ring, and
smaller than 7WLU's, which is not a pocket in any ordinary sense.

**State sweep at the benchmark-chosen settings** (`cluster_distance` 1.75,
`min_neighbours` 30, `r_max` 5.5 — a sensitivity, not the verdict). Pockets
lined by F1715, detector's own rank beside the score's rank:
7WLT 1103–1129 Å³ (detector ranks 147–153, score ranks 86–106);
8IXN 298–1185 Å³; 8IXO 315–1973 Å³; 7WLU 4208–5064 Å³ (detector ranks 2–12,
score ranks 38–157). The direction agrees with the registry-default run; the
scale is smaller; the flattened pockets still exceed the 3000 Å³ band. The
score does not beat the detector's own order here either, and rank 1 is not a
site.

## What this does and does not say

* It says the detector, which knows nothing about Verkest et al., reports a
  much larger object at F1715 in 7WLU than in 7WLT, in every protomer, after
  matching coverage, and that a control residue far from F1715 does not move.
* It does **not** say a cavity opens on flattening: the ring is absent from
  7WLU (the confound), and the object is 176 residues of lining, which is a
  groove (the percolation control).
* The failure direction of §6 — "no cavity even with the ring absent" — is
  **not** what happened; it would have been the firmer result and it did not
  occur.

## Defects found in the frozen rule, applied anyway

1. **The ratio clause is satisfiable by a percolating blob.** V(7WLT) ≤
   0.5 × V(7WLU) is met by any large V(7WLU); the rule never asks whether
   V(7WLU) is the size of a site. 7WLT itself has a 2200 Å³, 20-residue
   pocket at F1715, so "absent or materially smaller in 7WLT" is true only
   because the flattened object is ten times larger.
2. **At d(F1715) ≤ 0 the control's fail test is met trivially** (`|d| ≥ 0.5·0`).
   Clause 1 fails there anyway; the result carries a `degenerate` flag so it
   cannot be read as a control that detected something. Not triggered here.
3. **§2 says 11ZC is human.** `piezo1_numbering` identifies it as mouse (the
   registry also says mouse). Immaterial to the rule — F1715 is residue 1715
   in both numberings — and left unedited.

## Interpretations the document leaves open

A shell residue must lie in the common set and keep a side-chain atom in both
entries; F1715's own median d for the control test is over F1715-evaluable
protomers; the percolation control reads the flattened pocket against the
registered drug-sized band. All three are stated in `f1715_procedure`'s
docstring, and none of them changes the outcome (every protomer is evaluable
and valid).

Reproduce: `PYTHONPATH=. python scripts/run_f1715.py` (22 s), then
`pytest tests/test_f1715_procedure.py`.
