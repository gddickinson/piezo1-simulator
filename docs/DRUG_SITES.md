# Candidate drug sites on PIEZO1 — and the controls they failed

What this project can and cannot say about where a small molecule might bind
PIEZO1. Written for a bench group deciding whether any of it is worth a
mutagenesis or a docking campaign. Short version: the method produces a short
list of **geometrically plausible cavities, with their state-dependence across
four deposited gating structures, each labelled with what it must not be read
as** — and it did **not** recover the one *proposed* site (Yoda1's, inferred from
mutagenesis and docking, never observed). Read section 1
before the table in section 3.

Reproduce with `python -m piezo1.cli sites 7WLT` (about two minutes the first
time). On a fresh clone, after `python -m piezo1.io.fetch`, first run the
one-off step that stores the benchmark-chosen detection settings (several
minutes; the settings file lives under git-ignored `data/`):
`python scripts/reproduce.py --only sites_settings`. Or use *Analysis → Candidate drug sites…* in the application. Design and
the pre-registered pieces: `docs/superpowers/specs/2026-12-28-drug-sites-design.md`,
`docs/PREREGISTRATION_SITES.md`, `docs/RESULT_SITES_F1715.md`.

**The ceiling, stated once and meant everywhere.** Every row in this project's
registry carries `site_evidence = "geometric"` and no row may exceed it.
Nothing below says a pocket *is* a binding site. A "candidate site" is a cavity
a detector found in a deposited structure, scored from its shape and ranked by
the detector's own order.

---

## 1. What went wrong first: the controls

### 1.1 The positive control fails

The one *proposed* site is Yoda1's: inferred from mutagenesis and docking,
not observed, because no PIEZO structure with a bound modulator exists
(section 6). It is the only anchor there is. The shape scorer — written blind to the
proposed sites, so that recovering one would not be circular — **does not recover
it above chance**:

* Yoda1's best pocket is **score rank 86 of 566**, while the *detector's own*
  order puts it at **detector rank 3**.
* Against a volume-matched null it sits at the **96th percentile**, which
  looks like a result until it is corrected for having been looked for in nine
  places: **best-of-nine corrected p ≈ 0.31**.
* The Jedi1/2 site is worse: **score rank 270** against **detector rank 56**.

A scorer that cannot find the only site anyone knows is not evidence for the
sites it does find.

### 1.2 The only thing that has beaten anything is the detector's own order

The shape score loses to the plain detector ordering **three times,
independently**:

1. On the four benchmark entries (soluble 1HSG and 3PTB, membrane 4EIY and
   2RH1), the true site is at score ranks **4/15, 4/13, 10/32, 7/39** against
   detector ranks **1, 2, 1, 2** — chance would be 8, 7, 16.5, 20.
2. On Yoda1, as above (86 against 3).
3. On the registry's own table: score ranks **78–298** for detector ranks
   1–10.

So the registry is in **the detector's order**, which is the only ordering in
this project that has beaten anything, and the shape score is shown only as a
contrast. This is **not** a claim that the detector's order is validated: it is
the least-bad order available, and it is not tested on PIEZO1.

### 1.3 The mechanical axis fails its control

Each cavity is also scored for mechanical leverage on the gating coordinate
(an elastic-network perturbation against a size-matched null). Distance to the
gate confounds that, so the statistics were re-run with distance held fixed
(rank-first residuals):

* **Three of four statistics fall inside the null.** The gate patch goes from
  the **87.5th to the 65th** null percentile, and `gating_amplitude`
  **reverses sign**.
* The **fourth has no controlled form** and is itself distance-dependent:
  **ρ = −0.444** (95% CI −0.566 to −0.293, n = 150 pockets).
* **No row in the registry reaches the 97.5th controlled null percentile.**
  The highest row in the 7WLT table sits at the 80th.

Mechanical columns are reported as properties that did not discriminate.
Nothing is combined into a score.

### 1.4 The F1715 cavity is a groove, and its control failed

The sharpest hypothesis tested, pre-registered before it was run, was that a
cavity at F1715 depends on the dome flattening. The frozen rule's verdict is

> **Supported, confounded (ring unmodelled in 7WLU)**

and it is **not a cavity finding**, for two reasons that travel with the
verdict wherever it is quoted:

* **The confound.** 7WLU models residue 1715 with five atoms (N, CA, C, O, CB)
  against 7WLT's eleven; the aromatic ring is absent, so a larger pocket there
  is what a missing ring would produce.
* **The percolation control FAILED.** The object the rule is satisfied by is
  **21,537 / 23,010 / 23,802 Å³** (one per protomer) against a registered
  **3,000 Å³** drug-sized limit — seven to eight times over, the largest pocket
  in the entry, lined by about **176 residues, ~15% of a protomer**. That is a
  groove running along the flattened dome, not a cavity. The control was not in
  the frozen document and could only weaken the result; it does not rename the
  verdict (the rule admits three names) and is reported on its own line.

The rule's failure direction ("no cavity even with the ring absent") did not
occur, and the verdict above is what the rule outputs, not what the object is.

---

## 2. Two more things the detector's settings say

### 2.1 The volume band is a blob filter, not a discriminator

The drug-sized band (200–3,000 Å³) looks like a way to separate sites from
surface patches. At the settings that recover the benchmark it admits **every
detected pocket** on every benchmark entry (15/15, 13/13, 32/32, 38/39), so it
cannot separate a site from a patch. Its one demonstrated use is rejecting a
glued blob at the shipped default (below), and that depends on the clustering
setting rather than on an independent cavity size. Volume is therefore reported
and **enters no score**. PIEZO1 at those settings gives 566 pockets, 556 in
band, median 891 Å³: that is a property of the clustering, not 556 drug-sized
cavities.

### 2.2 The registry's default `cluster_distance = 2.0` fails the benchmark

At the parameter registry's default of **2.0** the 1HSG site is swallowed into
a 4,853 Å³ blob. **1.5 and 1.75 recover it** (45 of 125 grid settings recover
all four entries). The drug-site modules pass settings explicitly and record
them with every result; the shipped default was **not changed**, because it
feeds every earlier pocket result and the claims registry. Whether to change it
is a separate decision for the maintainer, and is recorded rather than made.

---

## 3. What the method does produce

`piezo1.analysis.drug_sites.assess("7WLT")` returns, for the first ten scored
pockets in the detector's order, the lining residues, the shape score (for
contrast), the cavity's volume in each of the four gating structures (7WLT,
8IXN, 8IXO, 7WLU — a volume of 0 means absent there, not unmeasured), mean
evolutionary constraint, conservation of the lining in PIEZO2 through the
alignment, overlap with curated annotation, and a `not_this` line. An **overlap** means
as little as **one shared residue** (`sites.annotation_min_shared = 1`);
`docs/SCIENCE.md` section 7b already records that searching for enclosed
cavities recovers at most one of the Yoda1 site's three mutagenesis-mapped
residues, so a single-residue overlap is the expected depth, not a near-hit.

**Ten rows are five distinct cavities.** The detector splits one cavity across
several pockets; rows that repeat an earlier cavity are kept (the detector's
order is the ranking) but marked, and are not independent candidates. Any table
quoting the row count without the distinct-cavity count overstates the
evidence two-fold.

7WLT, registry order (`same as` = repeats that earlier row; `ctrl pct` = the
distance-controlled gate-coupling percentile, with 97.5 the registered limit):

| row | pocket | lining | volume Å³ (7WLT / 8IXN / 8IXO / 7WLU) | shape rank | ctrl pct | constraint | PIEZO2 kept | overlap |
|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 23 | 6220 / 1602 / 2241 / 6021 | 298 | 80 | 0.74 | 0.44 | cap gate |
| 2 | 2 | 17 | 4460 / 748 / 1133 / 4387 | 143 | 79 | 0.69 | 0.55 | cap constriction |
| 3 | 3 | 28 | 3439 / 0 / 0 / 0 | 261 | 23 | 0.71 | 0.50 | proposed Yoda1 pocket (not observed), basic cluster 3, PLX |
| 4, 5 | | | same as row 3 | | | | | |
| 6 | 6 | 33 | 3073 / 3356 / 4933 / 3280 | 78 | 79 | 0.84 | 0.94 | anchor brake, PEE |
| 7 | 7 | 35 | 3225 / 2648 / 0 / 1834 | 239 | 17 | 0.59 | 0.54 | none |
| 8, 10 | | | same as row 6 | | | | | |
| 9 | | | same as row 7 | | | | | |

What legitimately survives is a **ranked list of geometrically plausible
cavities with state-dependence**, and the state-dependence is the part worth a
bench group's attention: row 3 exists only in the curved 7WLT structure and
vanishes in the other three; rows 1 and 2 are smaller in the two intermediate structures (row 1
at 26% and 36% of its 7WLT volume in 8IXN and 8IXO, row 2 at 17% and 25%) but
**essentially unchanged in the flattened 7WLU** (6021 against 6220 Å³, and 4387
against 4460 Å³). Persistence in the flattened entry is the pattern a
groove-like object or an unmodelled-side-chain artefact would also produce
(section 1.4), so these two rows are not shown to be state-dependent and must
not be read as such; row 6 is the most conserved in PIEZO2, which makes it the
weakest basis for PIEZO1-selective design. These are descriptions of
deposited coordinates, each with a `not_this` line. Rows 1 and 2 exceed the
3,000 Å³ band and overlap the cap-gate annotation, so they may be open
vestibule rather than a pocket in the ordinary sense; the Yoda1-annotated overlap on row 3 is a pointer to what to
read, not a near-hit on a real site: the Yoda1 pocket is itself only proposed
(sections 1.1 and 6), and the scorer that was meant to find it did not.

---

## 4. Selectivity over PIEZO2

For each candidate, the fraction of its lining PIEZO2 kept is read through this
project's own global alignment (`drug_site_selectivity.py`), gated by whether
the alignment is in register at that position.

* **The mapping is calibrated.** Inner-helix lining is more identical than
  blade lining by **more than 0.2** through the alignment, and the same residue
  numbers read *without* the alignment give chance-level identity on the inner
  helix. That is a real calibration of the instrument.
* **The pocket-level ordering is not.** Core cavities (n = 5) against blade
  cavities (n = 7) differ by **+0.0716 at an exact permutation p = 0.2917**.
  That is a recorded null, pinned by a test that fails if p falls to 0.05 or
  below, so it revokes itself if the data ever separate. No claim is made that
  core pockets are less selective than blade ones.

---

## 5. What measured chemistry constrains: which cavity, not at all

The curated modulators were checked against ChEMBL (public records only; no
project detail sent) as context, **never as validation**.

**Provenance of these figures.** They are a one-off manual query of ChEMBL v34
on 2026-12-29, not refreshed by any script and not re-checked by the test
suite. To re-run by hand: human PIEZO1 is target CHEMBL5169186 (Q92508), mouse
CHEMBL5169095 (E2JF22), rat CHEMBL6196083 (Q0KL00); a `gene_symbol=PIEZO2`
target search returns count 0; Yoda1 is CHEMBL4303374 and its 26,600 nM EC50 is
attributed to document CHEMBL5143676 (*J Med Chem* 2022).

* **PIEZO2 has no ChEMBL target entry at all.** A gene-symbol query returns
  nothing. No measured PIEZO1-versus-PIEZO2 selectivity exists anywhere in
  ChEMBL, so the structural selectivity of section 4 cannot be checked against
  measured chemistry, because that measurement does not exist.
* **The measured SAR is one chemotype.** All **16** human PIEZO1 EC50 records
  share the pyrazinyl thiadiazole/oxadiazole core with a halogenated benzylthio
  arm, varying in halogen and ring heteroatom; the best is **400 nM**. There is
  no second chemotype to compare, so not even a pharmacophore contrast is
  possible.
* **Potency cannot pin itself down.** Yoda1 on human PIEZO1 spans
  **500–26,600 nM across assay formats on one target: 53-fold**. A number that
  disagrees with itself by that much between assays cannot discriminate between
  candidate cavities.
* **Only 1 of 6** curated modulators has a `chembl_id` (Yoda1). Yoda2, Dooku1,
  Jedi1, Jedi2 and GsMTx4 have none in `ligands.json`.
* **One positive.** ChEMBL's Yoda1 EC50 of **26,600 nM** independently confirms
  this project's registered **26.6 µM**. ChEMBL attributes it to a 2022 *J Med
  Chem* paper rather than Syeda 2015, so it is a re-measurement agreeing, not
  one source counted twice. It validates a registered number, not a site.

A 400 nM compound is not evidence for a cavity nobody has shown it binds, and
nothing in the registry implies a correlation between potency and any ranked
pocket.

---

## 6. What was refused, and why

* **No docking and no pose.** There is no docking engine in this project and no
  ligand geometry is placed anywhere. A scored pose would be a number with no
  bound structure behind it.
* **No PIEZO structure with a bound small-molecule modulator exists anywhere in
  the PDB.** Every ligand site in this project is inferred from mutagenesis,
  docking elsewhere, or geometry. There is no observed site to calibrate
  against, which is why section 1.1 could only use Yoda1's inferred pocket and
  why no row can claim more than "candidate".
* **GsMTx4 is not a pocket.** It is a membrane-partitioning peptide; a cavity
  detector asks the wrong question of it.
* **Jedi has a shared node, not a binding site.** The curated Jedi1/2 record
  names a node the two share; it is not a residue-level site, and the
  positive-control comparison reports "no anchor" where none exists rather than
  scoring a miss against an empty set.
* **Numbering that cannot be read is refused.** A paralogue, a non-vertebrate
  PIEZO or a splice numbering (6KG7, 9W7X, 6LQI) returns a refusal with the
  reason, never a score read against whatever sits at PIEZO1's numbers.
* **Entries without side chains.** The open structure 11ZC has backbone atoms
  only; hydrophobic fraction is reported unavailable there rather than computed
  from the backbone.

---

## 7. How to use it, and how not to

**Useful for:** choosing which cavities to look at first on a curved-state
structure; seeing which cavities exist only in one gating state; seeing which
cavities PIEZO2 conserves; reading lining residues in the entry's own
numbering for a mutagenesis panel, with every residue number stating its
numbering system.

**Not for:** treating rank 1 as a site; quoting ten rows as ten leads (five
cavities); reading a mechanical column as leverage on gating; reading a
cavity's disappearance in another state as a conformational switch (coverage and
unmodelled side chains can produce it, as F1715 did); inferring selectivity
from the core-versus-blade comparison; or reading any potency as evidence for a
location.

**What would change this.** A deposited structure of PIEZO1 with a bound
modulator would give the first positive control the method has ever had, and
would replace section 1.1 with a measurement. Until then, every candidate here
is an inference from geometry, and the controls say the inference is weak.
