# Docking against PIEZO1, and why it is not admitted as a scorer

**Verdict: not admitted.** The setup is calibrated and works. The target cannot
be calibrated, and the ranking docking would be asked to improve is confounded
with the quantity docking responds to. Both of those are properties of the
problem rather than of the tools, so neither is fixed by running more docking.

The plan admitted docking as a third independently-failing scorer **only with a
decoy null and a redocking calibration**. This records what happened when those
conditions were applied.

---

## 1. The instrument works

`docking_calibration.redock()` strips benzamidine out of trypsin (PDB 3PTB, the
conventional validation case), rebuilds the ligand from its chemistry, embeds a
fresh conformer carrying none of the answer, docks it back, and measures the
heavy-atom RMSD to the deposited pose.

| | |
|---|---|
| RMSD to the deposited pose | **0.37 Å** |
| Registered limit (`docking.redock_rmsd_limit`) | 2.0 Å |
| Affinity | −6.02 kcal/mol |
| Toolchain | AutoDock Vina 1.2.7, RDKit 2026.03.1, Meeko 0.9.0 |

Receptor preparation, ligand preparation, box placement, the search and the
parsing are therefore all demonstrably working. Nothing below is a complaint
about the software.

## 2. The target cannot be calibrated

A redocking case needs a deposited non-covalent ligand whose pose is observed.
**The PIEZO catalogue contains none.** Every resolved component, with
heavy-atom counts measured from the downloaded coordinates:

| Component | Heavy atoms/copy | Entries | Why it cannot calibrate |
|---|---|---|---|
| `PLX` | 52 | 5 | phospholipid, two long acyl chains — far beyond the registered flexibility ceiling |
| `PEE` | 51 | 4 | phosphatidylethanolamine — torsions several times the ceiling |
| `P5S` | 54 | 4 | phosphoinositide-like — beyond the ceiling, and its headgroup charge state is not determined by the model, so even *which molecule to dock* would be a guess |
| `L9Q` | 51 | 5 | same class, same objection |
| `D12` | 12 | 3 | dodecane — featureless; no pharmacophore, and its RMSD is degenerate under chain reversal, so reproducing it would demonstrate nothing |
| `NAG` | 14 | 1 | a covalently attached glycan — not a non-covalent binding event at all |

And no PIEZO structure anywhere resolves a **bound small-molecule modulator**,
so the six molecules this project would want to dock have no observed pose in
this protein to check against. `ligands.json` records only one residue-level
site, at `docking_md` evidence — itself from somebody else's docking.

`target_is_calibrated()` derives this from the catalogue on disk rather than
stating it, so if such a structure is ever deposited and fetched, the test
pinning it fails and reopens the question.

## 3. The ranking is a size ranking, and docking responds to size

This is the part that cannot be worked around, and it was found by the null
disagreeing with itself.

Docking 7WLT's top ten candidate cavities against size-matched arbitrary ones
gave a clean separation: **−0.69 kcal/mol, permutation p = 0.000**. The
candidates' boxes were 36,028 Å³ against the nulls' 24,221 — so the matching
had not matched. A docking score falls as the box grows, and here box volume
predicts affinity at **ρ = −0.41 (p = 0.026)**.

Matching on box volume instead of sphere count changed nothing, because there
is nothing to match with:

| | |
|---|---|
| Detector rank vs box volume, all 566 pockets | **ρ = −0.980** |
| Smallest of the top ten candidates | 33,002 Å³ |
| Non-candidate pockets at least that large | **4 of 556** |
| Median non-candidate | 14,913 Å³ |

The detector's rank order *is* a size order. The registry is ordered by that
rank — `RANKING_BASIS`, because the shape score lost to it — so the cavities
docking would be asked to rank are the largest cavities in the structure, and
there is no pool of comparable size that is not already a candidate.

**So the separation is uninterpretable.** It is exactly what a scorer that
responds to box size returns when compared across groups whose boxes differ by
2.4×. The comparison cannot be built, not merely that it failed.

## 4. What this does and does not say

It does **not** say docking is useless on PIEZO1, and it does not say these
cavities are not binding sites. It says three things:

1. A docking score here cannot be checked against any observed pose in this
   protein.
2. The ordering it would be asked to improve is confounded with the quantity it
   responds to, and the confound cannot be controlled with the cavities that
   exist.
3. Therefore no docking number produced against this ranking is evidence about
   a site, and none is reported beside the candidates.

The registry is unchanged. `site_evidence` stays at the `geometric` ceiling and
no docking column was added, because adding one would put a number in a table
that the table cannot support — the failure mode this project has spent most of
its effort avoiding.

## What would change the answer

- **A deposited PIEZO structure with a bound modulator.** It would supply the
  observed pose and make §2 obsolete; `target_is_calibrated` would start
  returning True and its test would fail by design.
- **A detection setting whose rank order is not a size order.** The confound in
  §3 is a property of the detector's output, not of docking. Note that the
  registry default `pockets.cluster_distance = 2.0` **fails the detector
  benchmark**, so this cannot simply be changed.
- **A ligand-level decoy null.** Not run: it needs a property-matched decoy
  library this project does not hold, and generating decoys here would mean
  inventing the comparison set for a comparison. Recorded as not done rather
  than approximated.

## Reproducing

```bash
python -c "from piezo1.analysis.docking_calibration import redock; print(redock().summary())"
python -c "from piezo1.analysis.docking_calibration import target_is_calibrated; print(target_is_calibrated()[1])"
python scripts/run_docking_null.py --entry 7WLT --ligand Yoda1    # ~8 min
pytest tests/test_docking.py -q
```

The validation case lives in `ref/docking/`, deliberately **not** in
`ref/structures/`: several tests glob that directory and assert PIEZO-shaped
properties of every file, and a foreign structure dropped among them is how
`test_entities` came to fail on a SNAP-tag crystal.
