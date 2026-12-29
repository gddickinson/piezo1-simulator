# Drug-sites plan workspace — the reasoning record

These are the working notes of the nine-task drug-site plan
(`docs/superpowers/plans/2026-12-28-drug-sites.md`), preserved because
they are the only record of *why* the work came out the way it did.
`docs/ROADMAP_COMPLETED.md` records results; this records reasoning.

| File | What it holds |
|---|---|
| `progress.md` | The ledger: 42 rulings (6 unnumbered, then 10–45), parked findings, per-task logs. The recovery map. |
| `task-N-brief.md` | What each implementer was told, and nothing else — each worked from its brief alone. |
| `task-N-report.md` | What each implementer reported back, including the numbers it measured. |
| `final-fix-report.md` | The five findings of the whole-branch review and what was done about each. |

**Why the rulings matter.** A running plan does not stop to ask. Forty-two
decisions were taken on the user's behalf and are recorded here with what each
costs if wrong. Four of them changed the science:

- Task 3a was inserted to calibrate the pocket detector before trusting it.
- Task 4 was required to pass a percolation control *and* a coverage control
  before its verdict was recorded. **The percolation control then failed**,
  which is why the F1715 result ships labelled confounded.
- The pore-versus-blade ordering is recorded as a null rather than asserted.
- ChEMBL evidence is context, never validation.

**What is not here.** Thirty `review-*.diff` files, 2.0 MB, each a
`git diff A..B` over commit ranges in this branch's history. They are
restatements of what git already holds, so they were not committed.
Regenerate any of them with:

    git diff -U10 <base>..<head>

The commit ranges are named in `progress.md` against each task.

**Status.** Frozen. These files describe a plan that is complete and merged;
nothing here should be edited. A correction belongs in the document or the
code it concerns, not in a historical note.
