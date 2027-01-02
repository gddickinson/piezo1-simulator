# PIEZO1 Dynamic Structural Simulator

An interactive 3-D model of the **PIEZO1** mechanosensitive ion channel, driven
by physics rather than animation. It is meant to work as a teaching instrument
and as a research one.

![Human PIEZO1](docs/img/hero_human_piezo1.png)

*Human PIEZO1 (PDB 8YEZ, 3.3 Å) seen down its three-fold axis. Blue: the nine
transmembrane helical units of each of the three blades. Green: the
extracellular cap. Red: the pore. Orange: the beam, the intracellular lever
that carries blade motion to the gate.*

---

> ### Read this first
> **[What this project established, and what it could not](docs/CONCLUSION.md)**
>
> The structural machinery works and reproduces published measurements. The
> variant-effect prediction the project was built for **does not work**, and
> the data that would settle it does not exist. One page, and every number on
> it is traceable to the code that produced it.

---

## Contents

- [What PIEZO1 is](#what-piezo1-is-and-why-its-shape-is-the-mechanism)
- [What the software does](#what-the-software-does)
- [The PIEZO family](#compare-piezo1-with-the-rest-of-its-family)
- [Numbers it reproduces](#numbers-it-reproduces)
- [Web interface](#web-interface)
- [Installing](#installing)
- [Running it](#running-it)
- [Command line](#command-line)
- [Notebooks](#notebooks)
- [How it is built](#how-it-is-built)
- [Residue numbering](#a-warning-about-residue-numbering)
- [How the project checks itself](#how-the-project-checks-itself)
- [What this established, and what it did not](#what-this-established-and-what-it-did-not)
- [References](#references)

---

## What PIEZO1 is, and why its shape is the mechanism

PIEZO1 turns mechanical force into an electrical signal. It was identified in
2010 as the pore-forming subunit of a mechanically activated cation channel
(Coste et al. 2010). It is how the lining of your blood vessels senses flow,
how red blood cells set their volume, and how lymphatic valves form. Mutations
cause hereditary xerocytosis (Zarychanski et al. 2012; Andolfo et al. 2013) and
lymphatic dysplasia (Fotiou et al. 2015). One variant, E756del, reaches a gnomAD
allele frequency of 0.166–0.173 in African populations. It was proposed to
protect against severe malaria (Ma et al. 2018), but that is **contested**: a
later association study found an odds ratio of 0.91 (p = 0.19), and the
original mouse work tested a different allele, R2482H. The software records it
that way rather than repeating the headline — see
[`docs/SCIENCE.md`](docs/SCIENCE.md) for the detail.

**Its shape is not incidental to how it works — it is how it works.** The
channel is a trimer whose three curved blades bend the surrounding membrane
into a dome (Guo & MacKinnon 2017). Membrane tension flattens that dome, the
blades act as levers on the central pore, and the pore opens (Zhao et al. 2018;
Yang et al. 2022). The dome also distorts the membrane well beyond the protein
itself, and that "footprint" contributes much of the channel's sensitivity to
tension (Haselwandter & MacKinnon 2018).

You cannot see this in a sequence, and you cannot see it in a single static
picture. You have to watch it move — which is what this software is for.

---

## What the software does

### See the real structures

Twenty-eight deposited entries (twenty of them PIEZO1; the rest PIEZO2,
*C. elegans* PEZO-1 and *Drosophila* PIEZO) plus seven AlphaFold models,
each catalogued with its gating state,
resolution, the residues actually resolved, its numbering species, bound
ligands, and the paper it came from. These span the first Piezo1 cryo-EM
structure (Ge et al. 2015; Saotome et al. 2018), curved and flattened states in
a lipid bilayer (Yang et al. 2022), structures in native vesicles (Vaisey &
MacKinnon 2026), and entries carrying the MDFIC auxiliary subunit (Zhou et al.
2023).

### Draw it the way the paper you are reading drew it

Twelve representations — cartoon, C-alpha trace, backbone, lines, stick,
ball-and-stick, spheres, dot surface, putty, molecular surface and two
cartoon variants — and **seven style presets** that set every shape and
radius at once: *This viewer*, *PyMOL*, *ChimeraX*, *Mol\**, *Blender
(Molecular Nodes)*, *Paper* (coiled helices, flat arrows, round loops) and
*Topology* (helices as straight rods). The PyMOL and ChimeraX presets use
those programs' own published defaults — PyMOL's `cartoon_oval_length` 1.2,
`cartoon_rect_width` 0.4 and `cartoon_helix_radius` 2.0; ChimeraX's 2.0 Å
cartoon width and 0.4 Å thickness — so a figure made there can be matched
rather than approximated. Mol\* and Molecular Nodes publish no Angstrom
defaults, and those two presets say on screen that they are matched by eye.

Everything the preset set stays adjustable under **Structure ▸ Rendering**:
the helix, strand and loop shapes, the swept cross-section (oval, sharp-edged
rectangle, pinched barbell), half-widths and thickness, arrowhead flare, the
putty convention that carries a B-factor or pLDDT in the tube's own radius,
and the molecular surface — Gaussian, van der Waals or solvent-accessible,
drawn solid, as a wire mesh or as dots. Three lighting modes: lit, matte, and
an illustrative flat-with-outlines mode that survives greyscale printing.
A surface of the whole trimer takes 2.6–3.8 s and is contoured on a worker
thread, so the window stays usable while it builds.

**Structure ▸ Emphasise** bundles the choices that answer one question:
*Transmembrane helices* (rods, with UniProt's 38 spans selected),
*Ligand pocket* (thin tube, ball-and-stick ligands, everything within 5 Å of
a ligand selected), *Conformational morph* (one tube for every element, so no
arrowhead grows between frames), *Fit to cryo-EM density* (backbone sticks
under the wire map) and *Journal figure*. Each says on the status line what it
changed; none changes a measured value, and sessions save the shapes with the
rest of the view.

### Build the figure a paper printed, from the same conventions

**Annotate ▸ Figure** makes a published panel out of whatever is selected.
*Figure mode* sets the white page, the paper's shapes and matte shading in
one click, and *Back to screen* undoes it. *Colour it, ghost the rest* pales
everything outside the selection to a single grey, which is what makes one
helix findable in 31,000 atoms. *Side chains as sticks* draws the selected
residues at a 0.17 Å stick radius over the cartoon, oxygens red and
nitrogens blue, carbons in the colour you pick. *Name them* labels each one
as `F2494` — one letter and the number, the format structure papers use.

Nine kinds of mark go on top, each anchored to the atoms it was made from so
it turns with the model: a size bar with end caps that reports the distance
it spans, a dashed curve, an arrow, a box, a dotted ellipse, text on the
selection, a corner caption, a rotation mark, and a colour bar carrying the
numbers at its ends (±20 k_BT/e for the electrostatic colouring). *Out / In*
writes the two words on the fitted bilayer, and *Paper domain colours*
colours the named domains as Saotome et al. 2018 coloured them — colours
matched to the printed figure, ranges from this project's own `domains.json`
except the three Piezo repeats and the latch, which that paper's Figure 1f
states. A density map can be drawn as the whole-map solid surface and the
translucent 0.8-sigma shell that encloses the detergent micelle, beside the
wire mesh that was already there. Sessions save the ghost, the sticks, the
marks and the background, so a panel reopens instead of being rebuilt.

### Measure the membrane dome from coordinates

The software recovers the three-fold axis from the coordinates, fits the
mid-membrane surface, and reports the radius of curvature, the dome depth and
the excess membrane area. These are numbers you can compare directly with the
literature, and they do compare — see [below](#numbers-it-reproduces).

![Curved versus flattened](docs/img/curved_vs_flat.png)

*The gating transition. Both panels are drawn at the same scale and
orientation. Left: curved mouse Piezo1 in a bilayer (7WLT). Right: the
flattened state (7WLU). The curvature in each was measured by this code from
the deposited coordinates.*

### Find the gating motion, and check it against symmetry

An elastic network model is built over the C-alpha trace, and its
low-frequency normal modes are extracted. Each mode is labelled by how it
behaves under the channel's three-fold rotation: **A** modes are symmetric,
**E** modes are not.

This label is not decoration. Membrane tension is isotropic, so it is itself
three-fold symmetric, and only an A mode can couple to it at first order. The
software tells you which modes are candidate gating coordinates and which ones
symmetry forbids — so a degenerate E mode cannot be mistaken for a mechanism.

### Follow the ion through the pore

Three separate questions, kept separate because a pore can be shut in more than
one way:

1. **Is it wide enough?** A radius profile along the conduction axis, found by
   maximising clearance in each slice.
2. **Would water stay in it?** A hydrophobic gate expels liquid water from a
   pore that is geometrically wide enough. The software applies the published
   heuristic of Rao et al. (2019), using their MD-derived free-energy grid.
   Radius alone predicts the conducting state at AUROC 0.59; radius combined
   with hydrophobicity reaches 0.91.
3. **What current would flow?** A one-dimensional drift-diffusion calculation
   over the measured pore, with access resistance, reporting every blocking
   mechanism rather than the first one it finds.

**Structure ▸ Ion flux animation** then draws ions crossing at the rate the computed
current sets. A channel passes about 10⁷ ions per second, so any watchable
stream runs roughly a millionfold slow — and the display says so, rather than
implying you are watching real time. A structure the wetting model calls shut
draws no ions at all, and states why.

### Work with variants

68 curated variants, each with its wild-type residue verified against the
reference sequence, and each annotated with which deposited structures actually
resolve it. Where none do, the viewer says so instead of highlighting nothing.
A further 232 ClinVar pathogenic and likely-pathogenic variants are included
separately, with their direction inferred from the disease rather than measured.

### Model a HaloTag fusion

Imaging experiments often fuse HaloTag (Los et al. 2008) to PIEZO1's cytosolic
C-terminus, one per protomer. There is no experimental structure of that
fusion, so the software does not pretend there is one. It computes the
**accessible volume**: the region the tag centre can occupy without clashing,
given a flexible linker.

![HaloTag fold on PIEZO1](docs/img/halotag_fold.png)

*The tag drawn as its real fold (PDB 6U32) at the modelled position. The tag's
own structure is experimental; where it sits is modelled; and the rotation
about the linker is not determined by anything, so the interface lets you turn
it and see that for yourself.*

You can draw the tag either as a sphere of its radius of gyration — which
claims exactly what the model determined and no more — or as the real fold.
Drawing the fold measured something the sphere could only assert: across 36
orientations the fold clears the channel in 27 of them on 7WLT, 7 on 8YFG, 1 on
8YEZ, and none at all on 11ZC. 11ZC is precisely the entry whose sphere
clearance falls below the tag's radius of gyration, so the two methods agree on
which structures can host a tag, while the sphere is optimistic about how much
room there is.

The software also predicts labelling kinetics and the calcium concentration a
dye on the tag would see when the channel opens.

### Where the current actually goes, and why nothing conducts

Liu et al., *Neuron* 2025 (PDB 8IXN, 8IXO) solved the only **intermediate-open**
PIEZO1 structure, and reported that ions never use the pore axis end to end:
they enter through three lateral cap gates and leave through intracellular
lateral portals, because the cap is shut above R2295 and the cytoplasmic
constriction neck stays closed.

That is why this project's axial conduction model refuses almost every
structure. **Structure ▸ Ion flux pathway** makes the route a choice — axial stays
the default — and **Structure ▸ Ion flux voltage** sweeps their four potentials:

```bash
python -m piezo1.cli liu2025 --coverage           # panel by panel
python scripts/make_liu2025_figures.py            # the replicable panels
```

> 6 of 24 panels reproduce from deposited coordinates, 7 have an analogue that
> is not the same quantity, and 11 need patch clamp, a cryo-EM map or a
> molecular-dynamics trajectory this project does not hold.

Seven distances they state come back within about an Angstrom — the pore axis
shortening 110 → 100 Å, the transmembrane gate's V2476 side-chain diagonal
opening 7 → 14 Å, the cap-gate loops separating 4.3 → 16.2 Å. The curvature
radii do **not**: our sphere fit reproduces the curved state and saturates on a
flat one, giving 18 nm where they report 117, and that is reported rather than
adjusted.

### Replicate the paper the dome model comes from

The membrane dome mechanism is Guo & MacKinnon, *eLife* 2017 — PDB 6B3R. Its
figures are enumerated panel by panel, with what each shows and whether this
project can reproduce it:

```bash
python -m piezo1.cli guo2017 --coverage
```

> 16 of 31 panels reproduce from deposited coordinates, 3 have an analogue that
> is not the same quantity, and 12 need experimental data this project does not
> hold.

Every number in Figure 7 and its supplement comes out to the paper's own
rounding. The twelve that cannot be reproduced are **in** the registry with the
reason — a Fourier shell correlation needs two half maps, four panels are
micrographs of proteoliposomes — because a tool that quietly covered the
tractable parts of a paper would leave a reader assuming the rest. The three
analogues carry their caveat structurally: a projection of an atomic model is
not a 2D class average, and a screened-Coulomb surface is not APBS.

### Reading the status line

The status bar carries the caveats, and several are long. It **shortens them to
fit** rather than resizing the window — a plain label demands a 12,566-pixel
window for a 1500-character message, which is how the window used to end up
wider than the monitor. Hover for the whole message, or click **⋯** for the
full text and a scrollable history of everything the session has reported.

### Draw what Figure 4 shows

Three views in the main window, each labelled with what it is not:

- **Structure ▸ Micelle density (modelled)** — the detergent envelope of Figure 4b.
  Built as the surface a fixed distance outside the hydrophobic belt, because
  this project holds no cryo-EM map. The shell thickness is a parameter and
  carries no information; the **curvature** is a fit to the belt itself and
  comes out at 9.8 nm against the paper's 10.2 nm idealisation.
- **Structure ▸ Colour by electrostatics** — Figure 4c's surface potential on the
  same fixed ±5 k_BT/e scale. Not APBS: screened Coulomb through a uniform
  dielectric, which gets the sign and pattern right and under-estimates the
  magnitude.
- **Structure ▸ Planar membrane** — Figure 4a's two grey rules across one protomer,
  with the trimer fit available as the control that makes it a claim.

### See a monomer's topology in the membrane

**Annotate ▸ Topology diagram** (Ctrl+Shift+T) draws Figure 3a for whichever
entry is loaded: 38 transmembrane helices in a membrane band, grouped into the
nine 4-TM units, with the cap above and the beam and cuff below. Tick a unit to
box it as Figure 3b does — the box is a *selection*, so the same residues light
up on the 3-D model.

Helices the entry does not resolve are drawn **dashed, never dropped**. Dropping
one would put TM13 where TM1 belongs and silently renumber every helix after it.
6B3R greys out TM1–12; 7WLT greys out TM1–16; both are read from the
coordinates.

### Compare PIEZO1 with the rest of its family

**Compare ▸ PIEZO family comparison** compares the loaded entry with every
other PIEZO in the catalogue; `python -m piezo1.cli homology` works on the
family itself.

The reference family is **ten proteins**, which is small enough to hold in full:
PIEZO1 (human, mouse, rat), PIEZO2 (human, mouse), zebrafish **piezo3**,
*C. elegans* PEZO-1, *Drosophila* PIEZO, *Arabidopsis* PIEZO and *Dictyostelium*
pzoA. All ten ship as committed annotation, and the sequence viewer will align
any two of them. piezo3 is the newest and the odd one out: it is the third
vertebrate PIEZO, human piezo3 has been a pseudogene since before the primate
radiation, and the only coordinates it has anywhere are one AlphaFold model of
the zebrafish protein — see the family section above.

The *census* the family sits in is much larger, and measured rather than
assumed: 8,329 PIEZO-like proteins across Metazoa, Viridiplantae, protists and
Fungi, with zero hits in 628 archaeal reference proteomes. The nine reviewed
sequences are a sample of that, and now say so.

Two things the comparison insists on, both because a number here is easy to
misread:

**Percent identity stops being evidence before the family ends.** Seventeen of
the forty-five pairs fall below the ~30% "twilight zone" boundary. PEZO-1 and
*Arabidopsis* PIEZO are 23.8% identical — and a *scrambled* Arabidopsis sequence
of the same amino-acid composition is 22.5% identical to PEZO-1. The homology is
real (the local alignment score is 64 standard deviations above the same null),
but the percentage is nearly all noise. Every identity is reported beside its
shuffled null for that reason.

This is also why the application has **no BLAST search** and does not need one:
the family is enumerable, and what was actually missing was BLAST's *statistic*.
The reasoning is recorded as a decision in
[`docs/HOMOLOGY_SEARCH.md`](docs/HOMOLOGY_SEARCH.md).

**One pair of structures is not a measurement of two proteins.** Comparing mouse
PIEZO1 7WLT with *Drosophila* 9W7X gives a gating-mode overlap of 0.98; human
8YEZ against the same entry gives 0.19. So the comparison reports a **range**
over every available entry pair, with the fraction clearing a shuffled control:
PIEZO2 comes back 0.80–0.98 and stable, the invertebrates 0.18–0.98 and not. The
paralogue result holds; the extension to invertebrates does not, with these
structures.

Neither non-animal PIEZO can join at all — the only structural representation
either has is an AlphaFold *monomer*, and the dome, the pore and the elastic
network all need three protomers.

### Ask what half a billion years protected, and why

A sibling project, `piezo_genes`, ran a 194-genome census of the PIEZO family:
its true range, a **third** vertebrate PIEZO gene the databases largely missed,
and which parts of the protein evolution has refused to change. It is a sequence
project with no coordinates. This one is a physics project with no evolutionary
depth. **Compare ▸ The PIEZO family census** and the four entries below it are
the join; `docs/FAMILY.md` is the full account.

Thirteen imported statements sit in a committed resource, each with the numbers
it rests on and what it does *not* establish. The importer re-reads all
thirty-two of those numbers from the census's own *committed* files (currently
commit b8a738d) on every build, and refuses to write at all if the census is
not on disk — an imported finding whose
source has moved is a confident quotation of a superseded value, and nothing
else would notice.

**What replicated, on boundaries the census did not choose.** The two projects'
domain partitions put the anchor **141 residues apart** (until the census
corrected its anchor at commit b8a738d, measured on the channel's three-fold
axis; they now agree to within a dozen). On ours the conserved
core is still the pore machinery — anchor 0.832, CTD 0.810, inner helix 0.789
against THU1's 0.630 — and the one exception the census reports, the
extracellular cap, lands at **0.404 identity between PIEZO1 and PIEZO2 against
their 0.396**, from a different alignment. PIEZO1 R2456 (hereditary xerocytosis)
and PIEZO2 R2686 (Gordon syndrome) really are the same residue of the same
machine: this project's own alignment pairs them independently, and after
superposing the two channels by the pore module alone each is the **nearest
residue of the other paralogue to within one** — which is also the resolution a
3.5 Å cross-paralogue fit can honestly claim.

**And three places the answer came out differently.** The census's
distal-versus-proximal blade gradient turns out to be band composition: its two
bands are 30% and **66%** inter-unit linker, linker scores the same either side,
and restricted to the four-TM units the ordering reverses. Its disease
enrichment replicated against a *population* comparator on its own boundaries
(odds ratio 3.63, P = 0.0033) and not on ours, because the 120 residues the two
disagreed about carried six pathogenic positions. The census has since moved
its anchor and outer helix to where the structure puts them (b8a738d): its own
pore-module enrichment is now odds ratio 2.3, P = 0.061, and here both
partitions give 1.60, P = 0.25. And the
blades "splaying" in its structural figure is not paralogue divergence: an
AlphaFold monomer splays **7.2–9.1× from an experimental structure of the protein
it models**, while three experimental cross-paralogue pairs splay 0.8–2.5×.

**The question neither project could ask alone**: is a residue's evolutionary
constraint predicted by how mechanically coupled it is, or only by how buried it
is? Burial alone reaches ρ = 0.37. With burial held fixed, the elastic network's
perturbation response *at the gate* keeps **ρ = 0.29** (q = 0.007) against a
circular-shift null — a permutation null is measured to be three times too
narrow, because both series are autocorrelated along the chain. Five of eight
mechanical features survive. Modest, and that is its honest size.

**Structure ▸ Colour by evolutionary constraint** paints it on the model, on a fixed
0–1 scale so two entries stay comparable, with unscored residues in grey rather
than dark: the blade tips are where coverage is worst and where low constraint is
exactly the claim being made.

### Build the full-length model

Cryo-EM resolves roughly residues 570–2521. The remaining 569 residues of the
distal blade have never been resolved by any experiment. The software grafts
the AlphaFold prediction onto the experimental core to give a full-length
model — and keeps the join visible rather than hiding it.

![Full-length model](docs/img/hybrid_model.png)

*The experimental core is grey. The grafted blade carries AlphaFold's own pLDDT
confidence colours, so you can see where the prediction is weak instead of
being handed one summary number. The seam is marked in pink.*

Every atom in the model records where it came from, so no analysis can average
across the join. Only 48% of the grafted region clears the conventional pLDDT
70 confidence threshold. The two models agree to 2.4 Å at the seam but differ
by 75 Å over the region they share — which is the number a good local fit
would otherwise hide.

---

## Numbers it reproduces

These are recomputed from the coordinates on every test run and checked against
the published values. If one drifts, the suite fails.

| Quantity | This software | Published | Source |
|---|---|---|---|
| Dome radius of curvature (7WLT, curved) | **9.7 nm** | 10.2 nm | Guo & MacKinnon 2017 |
| Half-activation tension T₅₀ | **2.71 mN/m** | 2.7 ± 0.1 mN/m | Lewis & Grandl 2015 |
| Footprint decay length (round trip) | **14.00 nm** | 14 nm | Haselwandter & MacKinnon 2018 |
| Pore bottleneck, closed (8YEZ) | **1.02 Å** | closed | Rao et al. 2019 criterion |
| Pore bottleneck, flat and possibly open (11ZC) | **3.3 Å** | conducting in the model | Vaisey & MacKinnon 2026 |
| Single-channel conductance | 42 pS | 25–30 pS | Coste et al. 2012; Shi et al. 2020 |
| Idealised dome mid-plane area | **397 nm²** | 400 nm² | Guo & MacKinnon 2017, Fig 7—S1 |
| Idealised dome projected area | **277 nm²** | 280 nm² | Guo & MacKinnon 2017, Fig 7—S1 |
| Area released on complete flattening | **121 nm²** | 120 nm² | Guo & MacKinnon 2017 |
| Bending energy of the dome | **153 k_BT** | ~150 k_BT | Guo & MacKinnon 2017, Fig 7—S1 |
| Beam-to-pore-axis angle (6B3R) | **55.8°** | "about 60°" | Guo & MacKinnon 2017 |

The conductance is the one that does **not** agree, and it is reported that way
rather than tuned. Two of its inputs — the in-pore diffusivity and the
effective ion radius — have never been measured, and across their plausible
ranges the answer spans 17–94 pS. Agreement would have been fitting, not
prediction.

### The gating motion

An elastic network model built from the **closed structure alone** reproduces
the experimentally observed transition to the flattened state. Comparing curved
mouse Piezo1 (7WLT) with the flattened state (7WLU) over the 1,274 residues
resolved in all six protomers, a 19.7 Å trimer RMSD:

| | |
|---|---|
| Best single-mode overlap with the observed change | **0.705** (mode 3, symmetry A) |
| Cumulative overlap over 40 modes | **0.964** |
| Best **E**-mode overlap | **0.0011** |
| Share of total overlap carried by A modes | **100.00%** |

Every symmetry-forbidden mode scores essentially zero. The model does not
merely fit the transition; it finds it through the channel that theory permits.

The three-fold axis is recovered exactly: 120.00°, 0.00 Å RMSD.

### Membrane mechanics

The linear Helfrich theory usually applied to PIEZO1 assumes small slopes.
PIEZO1's dome meets the membrane at about 63°, which is not small. Solving the
full nonlinear axisymmetric problem instead shows the linear approximation
overestimates the footprint energy by **3.65×** and the excess area by 3.48×.
Feeding the corrected area change back into the gating energetics moves the
predicted T₅₀ *toward* the measured value, though it does not close the gap
between the structural and functional estimates.

---

## Web interface

A read-only web version of part of the application: the trimer in 3-D, the
dome measured from coordinates, the elastic-network modes and the variant map,
with every number carrying its source. It runs locally, and the same pages are
published as a static site on GitHub Pages
(<https://gddickinson.github.io/piezo1-simulator/>).

```bash
pip install -r requirements-web.txt
python run_web.py                      # http://127.0.0.1:8116 (first run downloads 3 entries, ~11 MB)
python scripts/build_static.py         # the static site, into site/
```

| Page | Runs in the browser | Precomputed in Python |
|---|---|---|
| Structure | WebGL drawing (own minimal code, no library), picking, colouring by domain, protomer or sequence | C-alpha traces of 8YEZ, 7WLT and 7WLU in the canonical frame |
| Dome | `measure_dome`, the idealised Figure 7 dome and the two-state gating curve, ported to JS | the transmembrane surface points |
| Modes | a **reduced** elastic network (every k-th residue): Hessian, eigensolve, A/E labels, overlap with 7WLT → 7WLU | the full 3,822-site 7WLT modes and the 7WLU superposition |
| Variants | filtering, and placing each variant on 8YEZ where it is resolved | the curated and ClinVar records as committed |
| Record | tables | the claims registry, with the closed-form claims recomputed at build time |

The JavaScript ports are checked against the Python on the shipped
coordinates by node tests (`piezo1/web/static/*.test.mjs`, run by
`tests/test_web.py`): dome radii, depths and areas to 10⁻⁶, reduced-network
eigenvalues to 10⁻⁶ with identical symmetry labels and A-mode overlaps. The
shipped coordinates are C-alpha atoms derived from the wwPDB entries (CC0)
and are **not committed**: `piezo1.web.structure_cache` downloads 8YEZ, 7WLT
and 7WLU from files.rcsb.org into the git-ignored `web_cache/` (at deploy, in
`scripts/build_static.py`, and on the first `python run_web.py`) and exports
them with `piezo1.web.export`. Every build re-checks the export — the 7WLT
dome radius and the gating overlap against the recorded claims, and every
curated variant's placement on 8YEZ — and stops on a mismatch or a failed
download (`python -m piezo1.web.structure_cache --force` rebuilds it). The
tests need no network: without the export they use the small committed
`tests/fixtures/web_export_index.json` and skip the coordinate checks. The
JS-vs-Python fixture is `scripts/make_web_fixture.py`. Everything else in this README needs the
desktop application.

![Web: structure](docs/img/web_structure.png)
![Web: dome](docs/img/web_dome.png)
![Web: modes](docs/img/web_modes.png)
![Web: variants](docs/img/web_variants.png)

---

## Installing

No install: the [web version](https://gddickinson.github.io/piezo1-simulator/)
runs in a browser. It has the 3-D structure, the dome, the motions, the
variants, and now every tutorial's text and every worksheet to print — but
not the measurements those steps end on, and not the tags.

For the full viewer you need [conda](https://conda-forge.org/download/) and
git. Then:

```bash
git clone https://github.com/gddickinson/piezo1-simulator.git
cd piezo1-simulator

conda create -n piezo1 -c conda-forge python=3.11
conda activate piezo1
pip install -e ".[gui]"         # about 540 MB in all

python -m piezo1.io.fetch       # downloads ~110 MB of structures and sequences

python -m piezo1                # run
```

Next time, only `conda activate piezo1` and `python -m piezo1` are needed, from
the project folder.

To develop the project rather than use it, `bash scripts/create_env.sh`
replaces the `conda create` and `pip install` lines. It adds the test,
figure and molecular-dynamics packages (about 2.4 GB).

You need a GPU supporting **OpenGL 4.1 core**. Verified on macOS with Apple
Silicon; Linux and Windows should work but are not routinely tested.

Nothing downloaded is stored in the repository. `python -m piezo1.io.fetch`
regenerates all of it.

---

## Running it

### Start here: the tutorials

Press **F2**, or choose **Learn ▸ Tutorials**. The Tutorials section opens by
itself the first time you run the viewer.

| Tutorial | What it covers | Steps |
|---|---|---|
| **Meet PIEZO1** | What it looks like, how force opens it, what the viewer can't tell you | 9 |
| **Reading a protein structure** | What a coordinate file holds, what a picture leaves out, cavities, binding sites and what a docking score is worth | 9 |
| **Close up on the sites that matter** | Side chains, salt bridges, lipid contacts and the measured distances between them | 6 |
| **Measured or predicted?** | Which parts are AlphaFold's, how far to trust them, and when not to measure on them | 4 |
| **Read a paper in 3-D: Liu 2025** | The four states, panel by panel, against what the coordinates give | 7 |
| **HaloTag on PIEZO1** | Where a C-terminal tag sits, and how much of that is known | 3 |
| **Look up a variant** | Find a residue, and avoid the human/mouse numbering trap | 3 |
| **Use it in your own work** | A distance to cite, a ligand's contacts, a shape change, a figure and a movie | 6 |
| **The full mechanism** | The detailed tour, with the physics and the tests that failed | 13 |
| **Paper: Wu 2026** | A review read with the structures behind its claims | 7 |
| **Paper: Saotome 2018** | The first Piezo1 core model, figure by figure | 16 |
| **Learn the viewer** | One chapter per control, with a check you answer by doing it | 10 |
| **What PIEZO1 does in the body** | A red cell in a capillary, a lymphatic vessel, an artery reading its flow — and what the coordinates can and cannot say about each | 7 |

### Guided investigations: a question, the steps, a worksheet

**Learn ▸ Guided investigations** turns the viewer into an exercise. Each one
is a question — "Is this channel open, and how would I know?", "What does it
cost the membrane to flatten this channel?", "How much of this structure was
actually seen?" — broken into steps that each end in a number you write down,
beside the number the application measured.

The worksheet fills only from measurements you have actually run, and only
from the entry the row is about: a row naming 7WLU stays empty while 7WLT is
on screen, and the status line says so, so you cannot subtract a structure
from itself. Every sheet keeps at least one line the application will not
answer — the verdict, the sign of a difference, which of your own
measurements a missing loop would change. Save it as Markdown to print, or as
CSV with the entry, the numbering and the parameter state in its header.

### Build a lesson

**Learn ▸ Build a lesson** puts the 13 tutorials, each of their chapters, the
3 investigations and every glossary term in one list — 140 parts — and lets
you arrange your own, with your note on each part and your estimate in
minutes. It runs part by part in the window, prints as a handout, and saves as
one small file a colleague can open.

A lesson holds **references, not content**, so it teaches whatever the build
it opens on measures; a file naming something a build does not have is refused
whole, with the names, rather than opened with gaps.

### Read a paper in 3-D

**Learn ▸ Read a paper in 3-D** (Ctrl+Shift+P) lists a catalogued paper's
figures, each with one of four statuses: rebuilt from the deposited
coordinates, shown as an analogue of a different quantity, added here to
explain a mechanism the text describes, or needing data this project does not
hold. Of Saotome 2018's 24 catalogued panels, 10 are rebuilt and 8 need a
density map, a particle stack or a patch-clamp rig; the window lists the
refusals beside the reproductions, each with its reason, because a catalogue
that showed only the tractable panels would read as a reproduced paper.

Selecting a figure sets its scene up on the model and recomputes the number the
panel states — M2493's side chains 4.3 Å apart, E2133–R2482 at 4.80 Å across
neighbouring subunits — so the figure becomes something you can turn, section
and measure rather than something you look at. **Read it as a walk-through**
hands the paper to the tutorial panel and steps through it.

Each step sets up the view, measures what it describes, and gives you one thing
to try. Tick **Larger text** when showing it on a projector.

### Compare with the published panel, side by side

**Learn ▸ Compare with the published panel…** puts your own copy of a figure
panel next to the viewer's picture of the same thing. Pick one of Saotome
2018's 24 panels: the viewer loads that panel's entry (6B3R, not the 8YEZ it
opens on), turns to the published view, frames on what the panel is about,
colours it the paper's way, draws the side chains the panel draws and writes
the same labels — then crops its own picture to the panel's printed shape,
0.761 : 1 for a half-page-square box, so the two are the same slice of the
model at the same proportions.

Four panels are pictures of a **surface** rather than a ribbon: 1a and 1b draw
the model's own molecular surface in the teal the paper paints modelled density
in, 1c colours that surface by electrostatic potential on the paper's ±20
k_BT/e scale, and 3b draws the pore mouth white with a blue inner helix and a
magenta CTD. A close-up panel draws only its own neighbourhood — Figure 2f is
the beam alone, as the printed panel has it — and no panel names a domain the
printed one does not name.

Two of the panels are built on **6BPZ**, this paper's other deposit, rather
than the trimer 6B3R: 6B3R models nothing between residues 1400 and 1420 in
any of its three chains, so Figure 3f's Y1412 and five of Figure 4e's twenty
side chains could not be drawn from it at all. Where a panel does name a
residue the loaded entry does not model, the status line says which.

17 of Saotome 2018's 24 panels are built this way, and 7 of the 9 from
Wu et al. 2026. The other 9 say what is missing — a
detergent micelle density, a 2-D particle stack, patch-clamp traces — rather
than showing an approximation. Every built panel carries one sentence under the
pictures saying how the rebuild differs from the print, and the differences
that remain are real: domain boundaries are this project's curation and not the
paper's, and a close-up's grey ribbons are what lies within 13–16 Å of the
subject rather than what the authors chose to keep.

Figure 4d's magenta mesh is unassigned cryo-EM density, and the viewer draws
it in a 12 Å box around the pocket the moment a map is open — magenta is
already this viewer's colour for density, for the same reason the paper uses
it. The map is the one thing this project cannot supply: EMD-7042 is the
authors' own deposit, and you open it with **Structure ▸ Open a density
map…**. Without it the panel is set up and the status line says the mesh is
missing rather than leaving you to wonder. The contour is your own sigma; the
authors do not state theirs for that panel.

**The published images are not shipped and never will be.** The window reads
them out of your own PDF with *Extract panels from a PDF…*, which writes them
into `ref/papers/figures/` — outside the repository, gitignored. What this
project carries is the numbers: where each panel sits on its page, and how to
set the viewer up for it.

**Put my view back** restores the entry, the colours, the labels, the
background and the camera, so the comparison is where looking starts rather
than a mode to escape from.

In **Learn ▸ Read a paper in 3-D** (Ctrl+Shift+P), **Compare with the printed
panel…** sits between *Show this figure* and *Read it as a walk-through* and
opens this comparison on the figure you are looking at, already set up. It is
greyed out for a figure that names no catalogued panel — 16 of Saotome 2018's
24. The smaller *Read a figure in 3-D* dialog has the same button.

The same rebuilds are what **Learn ▸ Read a paper in 3-D** and the paper's
walk-through tutorial show: eight of Saotome 2018's catalogued figures name
the panel whose recipe rebuilds them — 1d, 2d, 3a, 3d, 3e, 3f, 4b and 4d — so
the picture a tutorial step puts on screen is the one the comparison window
draws beside the print, not a looser setting of the same topic. On those steps
the viewer's own marker spheres stay off, because the panel draws those
residues as side chains.

A step also chooses its **completeness**: the steps that show you the protein
load the AlphaFold-filled model, and the steps that measure something load the
deposited coordinates, because filling changes the answer — the flattened 11ZC
pore bottleneck reads 3.30 Å deposited and 1.95 Å filled. **Colour by →
Measured or predicted** shows the split: grey measured, orange the outer blade,
teal the internal gaps.

### Superpose two structures that number differently

The overlay's fourth mode, **Fit by shape alone (no residue numbers)**, aligns
two C-alpha traces with no join key at all: combinatorial extension (Shindyalov
& Bourne 1998) finds the correspondence, and the fit is reported with a
TM-score (Zhang & Skolnick 2004) as well as an RMSD, because an RMSD says
nothing about how much of each chain was aligned.

This is what the other modes cannot do. Mouse PIEZO1 (7WLT) against mouse
PIEZO2 (6KG7) is refused by every mode that joins on residue number, and
rightly — matching by number gives a confident 47.9 Å. By shape, chain A
against chain A, it is a measurement: **905 residues aligned at 1.91 Å, TM
0.65, 50 % identical over those pairs.**

Two limits the panel states rather than hides: the superposition is CE's and
not TM-align's own, so every TM-score here is a lower bound; and CE returns no
residue pairs, so they are recovered as mutual nearest neighbours within 5 Å.
An alignment of fewer than 20 pairs is refused instead of reported.

### Ask Claude, by whichever route you have

**Learn ▸ Ask Claude…** (Ctrl+Shift+K) asks about PIEZO1, about what is on
screen, or about this viewer. Two routes are offered and you choose; they are
different things, and the panel says which is which rather than picking for
you.

| | Claude Code on this machine | Anthropic API with your own key |
|---|---|---|
| Needs | `claude` installed and signed in | an API key from console.anthropic.com |
| Costs | nothing beyond your Claude account | one billed call per question |
| Can see | this project's files, and can change them | only the text the panel shows you |
| Good for | "add a tutorial for the paper I am reading" | asking anything without installing Claude Code |

Either way, **What will be sent** prints the whole briefing before anything
leaves the machine: which entry is loaded, how it is drawn, what is selected,
which tutorial step is open, and the viewer's tutorial and paper registries. No
file contents and no identity go with it. A pasted key is kept only for the
session unless you tick **Remember on this machine**, which stores it in the
viewer's settings file in plain text.

The answer comes back on a worker thread, so a question that takes two minutes
does not freeze the model on screen, and closing the panel waits for a question
in flight rather than killing a `claude` that may be part-way through writing a
module.

**Your own tutorials.** Put a folder holding a `tutorial.json` and its model
files into `local_tutorials/`. Git ignores that folder, so an unpublished
construct stays private. The format is at the top of
[`piezo1/local_tutorials.py`](piezo1/local_tutorials.py).

![Application](docs/img/app_modes.png)

```bash
python -m piezo1                            # or --structure 8YEZ --geometry 1280x800
```

On macOS you can also double-click **Start Viewer.command** and
**Stop Viewer.command** in the project folder. They run `scripts/viewer.sh start`
and `stop`, which keep the viewer in the background; stopping it this way still
saves the panel layout.

### Controls

| Input | What it does |
|---|---|
| Drag | Rotate |
| Shift-drag, or middle-drag | Pan |
| Right-drag, or wheel | Zoom |
| **Left-click an atom** | Identify it and mark it in gold. Rotating never selects, however the drag ends. |
| **Right-click** | Context menu for whatever is under the cursor |
| `R` / `O` / `Space` | Reset camera / switch projection / spin |
| `+` `-` | Grow or shrink the drawn atoms |
| `F1` / `F2` | Feature guide / start the chosen tutorial |
| `Ctrl+P` | Every registered parameter, with its source |

The right-click menu offers to select the residue you clicked, the same residue
in all three protomers, or the whole chain; to add the atom to a measurement;
to centre the view on it; and to copy its label. It also carries the
representation, colouring and view settings. It names any variant reported at
that residue.

Under *View*, then *Background*, in that same menu it changes the colour behind the structure: *Switch
between black and white* flips between the two colours figures are made on,
five named colours run from midnight to white, and *Other colour…* opens the
system colour picker for anything else. Whatever is chosen is also the
depth-cue fog colour, so distant atoms recede into the background rather than
into a haze of another colour, and the scale bar, readouts and labels take a
light or dark halo from its luminance so they stay legible on any of them. The
same choices are under Options ▸ Viewport background, and the one in force is
remembered between sessions and stored in a saved session file.

### Measuring

Clicking normally identifies a residue, so measuring is a mode you enter
deliberately. In the **Measure** panel, choose distance, angle or dihedral,
press **Start picking**, then click atoms in the 3-D view. Each pick appears in
the table immediately and is marked in blue on the model. The regression case
is the C2411–C2415 disulfide, which must come out at 2.04 Å.

### Panels

The rail down the right-hand edge chooses which of the six groups the panel
shows; inside a panel each section opens and closes by its heading. *View*, then
*Panels*, then *Open a second panel beside this one…* keeps a second group on
screen. Each panel is a dock: drag it to another edge, drag it out into its own
window, or close it and bring it back from *View*, then *Panels*. `Ctrl+R`
restores the shipped arrangement, and `Ctrl+F` finds any feature by name.

- **Structure** — choose a structure, how it is drawn, and what is drawn on it.
- **Annotate** — domains, functional sites, variants and labels. Selecting one
  highlights it and explains it, with the PMID.
- **Measure** — distances, angles and dihedrals by clicking, with CSV export;
  the dome, the normal modes, the pore profile with hydrophobicity drawn
  against it, pockets, and per-residue maps. Click the pore plot to select the
  residues lining it at that height.
- **Compare** — a second entry superposed on the first, and the other PIEZOs.
- **Tags & ligands** — modelled tag positions and candidate binding sites.
- **Learn** — the tutorials, papers rebuilt in 3-D, Ask Claude and the feature
  guide.

![Pore analysis](docs/img/app_pore.png)

### Drawing what was measured

Seven results can be drawn on top of the structure from the **Structure** menu. None
of them computes anything of its own — each reads the same result the panel or
table shows, so a picture and a panel cannot be of different runs. Each also
carries, on the status line, what it must *not* be read as, because a drawn
surface is more persuasive than the number it came from.

| Overlay | What it draws | What it is not |
|---|---|---|
| **Dome surface** | The fitted sphere cap and its flat projection; the gap between them is the excess area | The far-field membrane footprint is not drawn — linear theory overestimates it 3.65× at this contact slope |
| **Contacts** | One cylinder per detected interaction, coloured by kind | Heavy-atom geometry: no deposited entry has hydrogens, so a drawn hydrogen bond is an inference |
| **Pore surface** | The probe spheres the radius profile was measured with, banded red/amber/blue | The space that fits, not the pore wall — and a radius does not say conducting |
| **Pockets** | The top-ranked cavities as their alpha spheres | The spheres overlap, so counting them is not a volume; a cavity is not a binding site |
| **Allosteric path** | The cheapest blade-to-gate route, coloured by each step's correlation | Not unique: the best route avoiding it costs 1.001× on 8YEZ, and the status line says so |
| **Calcium nanodomain** | Concentration shells around the measured cytosolic pore mouth | A point source in free solution — the shells pass through the protein; a shut structure draws nothing rather than borrowing a current |
| **Full-length model** | The AlphaFold distal blade grafted on, coloured by pLDDT | Prediction, and the seam is marked rather than hidden |

Other windows: **Overlay** superposes a second structure and reports where the
two differ, searching protomer correspondence rather than trusting chain labels
(7WLU on 7WLT gives 19.7 Å over all three protomers once matched, against
71.2 Å by label). Its third mode,
**fit on the pore module only**, is not a better fit but a different question:
it puts the two pore modules on top of each other and then *measures* where the
blades land. That is the only mode that works across paralogues — by residue
number PIEZO1 against PIEZO2 is refused, and rightly, because that pairing
gives a confident 47.9 Å — and it is what the family results are made of.
PIEZO1's own curved-to-flat pair comes out at a splay of 19×. **Sequences**
(`Ctrl+Shift+S`) shows protein and coding sequences, with selection linked to
the 3-D view. **Presentation mode** (`F11`) fills the screen, and `Ctrl+D`
chooses what the overlay shows, so a screenshot carries its own scale bar and
its own numbers.

Sessions save and reload what you were looking at — never results. Analysis
reports export to Markdown or JSON with the provenance of every number attached.

### Explore the finding behind the number

Every analysis window — ion permeation, the family census, the two paper
replications, all of them — carries an **Explore these findings…** button. A
number in a table is where a piece of reasoning ends; the button is the rest of
it. Four kinds of exhibit, and the window says which kind you are looking at,
because on screen they are indistinguishable:

| Kind | What it is | The rule it follows |
|---|---|---|
| **Figure** | A generated picture from `docs/img` | A clone that has not built one shows the command that builds it, not a broken image |
| **Chart** | Drawn from the result *already in the window* | Never recomputed, so the picture and the table are always of one run |
| **Simulation** | A model you drive with sliders | Controls that are registered parameters start at the registry's own value; **nothing here writes to the registry**, so reports and the claims verifier are untouched |
| **On the model** | One of 53 structural displays — load the entry a result is about, superpose a partner, show one component, mark the residues a finding is made of, recolour, morph | Each presses the same control you would, so the menus can never disagree with what is drawn, and pressing it *moves* that control so you can see where a selection came from |

The simulations are the part worth opening first. How far would the
constriction have to open before the model passes the published single-channel
conductance — with this entry's own bottleneck marked, and the two unmeasured
inputs on sliders that move the answer by a factor of six? What does the
calcium field look like against the sensor's own K_D? Guo & MacKinnon's Figure
7c, flattened at constant membrane area, with the released area and the
bending energy following the slider.

Every exhibit ends on a line in amber saying what it must **not** be read as,
and a moved slider is labelled a sensitivity rather than a measurement — the
distinction `docs/SCIENCE.md` and the uncertainty machinery already keep, and
the one a curve you have just produced yourself most invites you to forget.

### Domain colour key

![Domain key](docs/img/domain_key.png)

---

## Command line

Everything the GUI computes is scriptable, and every result carries its
provenance.

```bash
python -m piezo1.cli list                        # what is available
python -m piezo1.cli dome 8YEZ --json            # membrane dome geometry
python -m piezo1.cli pore 11ZC                   # pore profile and bottleneck
python -m piezo1.cli modes 8YEZ --n-modes 30     # modes with symmetry labels
python -m piezo1.cli permeation 11ZC             # ion current through the pore
python -m piezo1.cli hybrid 8YEZ                 # full-length model
python -m piezo1.cli fusion 8YEZ                 # HaloTag fusion geometry
python -m piezo1.cli guo2017 --coverage          # Guo & MacKinnon 2017, panel by panel
python -m piezo1.cli guo2017 --panel 7-S1        # one panel against its published numbers
python -m piezo1.cli report 8YEZ -o report.md    # everything, with provenance
python -m piezo1.cli batch --analyses dome pore  # across every structure
```

The batch run reproduces the gating series in one command: curved entries at
radius of curvature 9.3–12.5 nm, the 8IXO intermediate at 16.5 nm, and flat
11ZC at 21.6 nm — the only one the wetting model calls conductive.

See [`docs/NOTEBOOK.md`](docs/NOTEBOOK.md) for the Python API.

### Notebooks

Four worked examples are in [`notebooks/`](notebooks/), meant to be read in
order:

| | |
|---|---|
| `01_first_look` | What is in a deposited structure, how to frame it, and measuring the dome |
| `02_gating_motion` | The elastic network model and the symmetry rule that says which motions can couple to tension |
| `03_pore_to_current` | Is the pore open, would water stay in it, and what current would flow |
| `04_variants_and_the_null` | The variant workflow, and the result that did not work |

```bash
pip install -e ".[notebooks]"
jupyter lab notebooks/
```

They ship **without stored outputs** and `assert` the numbers they quote
instead, so running one checks the science rather than only the syntax. A
committed output is a number nobody recomputes, and it goes stale silently.

### Animations

```bash
python scripts/make_animations.py --list    # what is available
python scripts/make_animations.py           # render all as GIF
```

![PIEZO1 gating](docs/img/gating_morph_small.gif)

Seven animations ship. Every frame is captioned with what it shows, and states
plainly that a morph is an interpolation between two experimental endpoints
rather than a simulated trajectory.

---

## How it is built

```
io ──▶ core ──▶ structure ──▶ physics ──▶ analysis
                                  │
                   render ◀───────┴───────▶ ui
```

Nothing at or below `physics` imports from the renderer or the GUI, so the
whole scientific engine can be driven from a notebook or a test with no display
attached.

**Rendering** uses ray-cast impostors. A sphere is drawn as a four-vertex
screen-facing quad whose fragment shader solves the ray–sphere intersection and
writes the depth directly. This is the technique PyMOL, VMD and ChimeraX use,
and it keeps a 120,000-atom model interactive: a full PIEZO1 trimer renders in
14–20 ms.

**Secondary structure** is assigned from C-alpha geometry alone, because large
parts of these cryo-EM models are backbone-only, where a hydrogen-bond method
such as DSSP cannot run at all.

**Normal modes** come from a sparse Hessian solved by shift-invert Lanczos: 40
modes over 12,177 degrees of freedom in about three seconds.

See [`INTERFACE.md`](INTERFACE.md) for the module-by-module map and
[`docs/SCIENCE.md`](docs/SCIENCE.md) for the scientific basis and its sources.

---

## A warning about residue numbering

Most PIEZO1 *mechanism* papers number residues by **mouse** Piezo1 (2,547
residues). Most *disease* papers number by **human** PIEZO1 (2,521 residues).

**The offset between them is not constant.** It varies from 0 to +26 across the
chain in twelve distinct blocks, and it passes through zero twice. Mouse A1718
and human A1718 are the same residue; mouse E2496 is human E2470. Getting this
wrong silently highlights the wrong helix.

So this project never hard-codes a conversion. Every conversion goes through a
real global alignment, every residue number in every data file states which
system it is in, and the build scripts verify each declared residue against the
actual reference sequence and refuse to ship a mismatch.

---

## How the project checks itself

These are deliberate, and as a research tool they are the point.

**Every number is a registered parameter.** All 104 numbers the calculations
depend on live in one registry, each with a unit, bounds, a kind and a
citation. You can inspect and override any of them from **Options →
Parameters** (`Ctrl+P`). A constant hidden in a function default cannot be
listed, shown to a user, or traced to a paper — and several numbers this
project has had to correct were hidden in exactly that way. An automated audit
fails the build if a new one appears.

**Provenance travels with every number.** Each domain boundary records whether
it came from UniProt, from a stated derivation rule, or from a paper, with a
confidence label. Results carry the structure and the parameter set that
produced them, recorded at the time they were computed.

**Coverage is reported, not hidden.** 14 of the 68 curated variants — including
the malaria-associated E756del allele — are not resolved in *any* human PIEZO1
structure. The viewer says so.

**Unverifiable annotations are left out.** Two domain names common in secondary
sources ("clasp", "latch") were dropped because neither survived checking
against the primary literature. Inventing boundaries would colour residues with
false confidence.

**A checking instrument is calibrated before it is believed.** The most
expensive errors in this project all had the same shape: a second method,
written to check the first, was itself wrong — and returned a plausible number
rather than an error, so the disagreement looked like a finding. Every checking
routine is now registered with the known-answer case that calibrates it, and a
test fails if one is added without one.

### Reproducing everything

```bash
make reproduce      # fetch, rebuild, test, re-run both validations, verify
make coldclone      # run the whole project from a genuinely empty clone
make verify         # check every documented number against the code
```

`make coldclone` exists because a cache hides a whole class of defect: it found
three on its first run, including a download endpoint that had been broken for
months. On an empty clone a data-dependent test must *skip*, never fail.

---

## What this established, and what it did not

The structural machinery works, and the numbers are in
[`docs/CONCLUSION.md`](docs/CONCLUSION.md) alongside the code that regenerates
each one. The dome curvature, the half-activation tension, the gating mode and
the closed-pore dewetting all reproduce or predict something checkable.

**The variant prediction it was built for does not work.** Five pre-registered
tests, five different predictor families — elastic-network energy, FoldX
stability, a substitution-aware version of the first, population constraint,
and the wild-type structural context of the position — and five nulls. Every
effect interval crosses zero.

![Five pre-registered tests](docs/img/record_nulls.png)

**And the data that would decide it does not exist.** This is what makes the
result more than a list of failures, and it was measured rather than assumed.
Across positions, the effect the best predictor produces would need **134**
directional variants; the most this project could ever assemble is **59**.
Within positions — comparing two variants at the same residue, which removes
the between-position variance that consumed 99.8% of the first predictor's
signal — the curated and ClinVar sets together contain exactly **one** usable
site.

So a sixth test on this variant set should not be run, whatever predictor goes
into it. What is reusable is not the predictor but the apparatus that showed it
could not be validated: pre-registration with a decision rule fixed in advance,
a negative control in every test, feasibility costed before another attempt,
and every checking instrument calibrated against a known answer before its
disagreement is believed. That apparatus is written up for reuse in
[`docs/METHODS_NOTE.md`](docs/METHODS_NOTE.md).

---

## Data sources

Structures from the [RCSB PDB](https://www.rcsb.org/); sequences and features
from [UniProt](https://www.uniprot.org/) (Q92508 human, E2JF22 mouse);
predicted structure from [AlphaFold DB](https://alphafold.ebi.ac.uk/);
compounds from [PubChem](https://pubchem.ncbi.nlm.nih.gov/); population
constraint from [gnomAD](https://gnomad.broadinstitute.org/); variant effect
predictions from [ProtVar](https://www.ebi.ac.uk/ProtVar/) (EMBL-EBI, CC BY
4.0); the pore hydration grid from
[CHAP](https://www.channotation.org/) (MIT licence).

None of it is committed to this repository.

---

## Licence and citation

Released under the [MIT licence](LICENSE). For research and education: **this is not a clinical tool and nothing in it
is validated for diagnosis.**

If you use this in published work, please cite the underlying structural and
functional papers below rather than this software. They did the hard part.

---

## References

The full bibliography — 92 references, each verified against Europe PMC
metadata, with a note on what it is used for — is in
[`docs/REFERENCES.md`](docs/REFERENCES.md). The papers behind the numbers
quoted above are:

**Discovery and physiology**

1. Coste B, Mathur J, Schmidt M, Earley TJ, Ranade S, Petrus MJ, Dubin AE,
   Patapoutian A. Piezo1 and Piezo2 are essential components of distinct
   mechanically activated cation channels. *Science* 2010;330:55–60.
   [doi:10.1126/science.1193270](https://doi.org/10.1126/science.1193270)
2. Zarychanski R, Schulz VP, Houston BL, Maksimova Y, Houston DS, Smith B,
   Rinehart J, Gallagher PG. Mutations in the mechanotransduction protein
   PIEZO1 are associated with hereditary xerocytosis. *Blood*
   2012;120:1908–1915.
   [doi:10.1182/blood-2012-04-422253](https://doi.org/10.1182/blood-2012-04-422253)
3. Andolfo I, Alper SL, De Franceschi L, *et al.* Multiple clinical forms of
   dehydrated hereditary stomatocytosis arise from mutations in PIEZO1. *Blood*
   2013;121:3925–3935.
   [doi:10.1182/blood-2013-02-482489](https://doi.org/10.1182/blood-2013-02-482489)
4. Fotiou E, Martin-Almedina S, Simpson MA, *et al.* Novel mutations in PIEZO1
   cause an autosomal recessive generalized lymphatic dysplasia with non-immune
   hydrops fetalis. *Nature Communications* 2015;6:8085.
   [doi:10.1038/ncomms9085](https://doi.org/10.1038/ncomms9085)
5. Ma S, Cahalan S, LaMonte G, *et al.* Common PIEZO1 allele in African
   populations causes RBC dehydration and attenuates *Plasmodium* infection.
   *Cell* 2018;173:443–455.e12.
   [doi:10.1016/j.cell.2018.02.047](https://doi.org/10.1016/j.cell.2018.02.047)

**Structure**

6. Ge J, Li W, Zhao Q, *et al.* Architecture of the mammalian mechanosensitive
   Piezo1 channel. *Nature* 2015;527:64–69.
   [doi:10.1038/nature15247](https://doi.org/10.1038/nature15247)
7. Guo YR, MacKinnon R. Structure-based membrane dome mechanism for Piezo
   mechanosensitivity. *eLife* 2017;6:e33660.
   [doi:10.7554/eLife.33660](https://doi.org/10.7554/elife.33660)
8. Saotome K, Murthy SE, Kefauver JM, Whitwam T, Patapoutian A, Ward AB.
   Structure of the mechanically activated ion channel Piezo1. *Nature*
   2018;554:481–486.
   [doi:10.1038/nature25453](https://doi.org/10.1038/nature25453)
9. Zhao Q, Zhou H, Chi S, *et al.* Structure and mechanogating mechanism of the
   Piezo1 channel. *Nature* 2018;554:487–492.
   [doi:10.1038/nature25743](https://doi.org/10.1038/nature25743)
10. Geng J, Liu W, Zhou H, *et al.* A plug-and-latch mechanism for gating the
    mechanosensitive Piezo channel. *Neuron* 2020;106:438–451.e6.
    [doi:10.1016/j.neuron.2020.02.010](https://doi.org/10.1016/j.neuron.2020.02.010)
11. Yang X, Lin C, Chen X, Li S, Li X, Xiao B. Structure deformation and
    curvature sensing of PIEZO1 in lipid membranes. *Nature* 2022;604:377–383.
    [doi:10.1038/s41586-022-04574-8](https://doi.org/10.1038/s41586-022-04574-8)
12. Zhou Z, Ma X, Lin Y, *et al.* MyoD-family inhibitor proteins act as
    auxiliary subunits of Piezo channels. *Science* 2023;381:799–804.
    [doi:10.1126/science.adh8190](https://doi.org/10.1126/science.adh8190)
13. Vaisey G, MacKinnon R. Lipid composition and mechanical force underlie
    multi-modal regulation of Piezo1 gating. *Science Advances* 2026;12:eaed7115.
    [doi:10.1126/sciadv.aed7115](https://doi.org/10.1126/sciadv.aed7115)

**Membrane mechanics and energetics**

14. Haselwandter CA, MacKinnon R. Piezo's membrane footprint and its
    contribution to mechanosensitivity. *eLife* 2018;7:e41968.
    [doi:10.7554/eLife.41968](https://doi.org/10.7554/elife.41968)
15. Dixit S, Noé F, Weikl TR. Conformational changes, excess area, and
    elasticity of the Piezo protein–membrane nanodome from coarse-grained and
    atomistic simulations. *eLife* 2025;14:RP105138.
    [doi:10.7554/eLife.105138](https://doi.org/10.7554/elife.105138)

**Gating, kinetics and pharmacology**

16. Bae C, Sachs F, Gottlieb PA. The mechanosensitive ion channel Piezo1 is
    inhibited by the peptide GsMTx4. *Biochemistry* 2011;50:6295–6300.
    [doi:10.1021/bi200770q](https://doi.org/10.1021/bi200770q)
17. Syeda R, Xu J, Dubin AE, *et al.* Chemical activation of the
    mechanotransduction channel Piezo1. *eLife* 2015;4:e07369.
    [doi:10.7554/eLife.07369](https://doi.org/10.7554/elife.07369)
18. Lewis AH, Grandl J. Mechanical sensitivity of Piezo1 ion channels can be
    tuned by cellular membrane tension. *eLife* 2015;4:e12088.
    [doi:10.7554/eLife.12088](https://doi.org/10.7554/elife.12088)
19. Shi J, Hyman AJ, De Vecchis D, *et al.* Sphingomyelinase disables
    inactivation in endogenous PIEZO1 channels. *Cell Reports* 2020;33:108225.
    [doi:10.1016/j.celrep.2020.108225](https://doi.org/10.1016/j.celrep.2020.108225)
20. Young MN, Sindoni MJ, Lewis AH, Zauscher S, Grandl J. The energetics of
    rapid cellular mechanotransduction. *PNAS* 2023;120:e2215747120.
    [doi:10.1073/pnas.2215747120](https://doi.org/10.1073/pnas.2215747120)

**Methods this project applies**

21. Rao S, Klesse G, Stansfeld PJ, Tucker SJ, Sansom MSP. A heuristic derived
    from analysis of the ion channel structural proteome permits the rapid
    identification of hydrophobic gates. *PNAS* 2019;116:13989–13995.
    [doi:10.1073/pnas.1902702116](https://doi.org/10.1073/pnas.1902702116)
22. Los GV, Encell LP, McDougall MG, *et al.* HaloTag: a novel protein labeling
    technology for cell imaging and protein analysis. *ACS Chemical Biology*
    2008;3:373–382.
    [doi:10.1021/cb800025k](https://doi.org/10.1021/cb800025k)
23. Shindyalov IN, Bourne PE. Protein structure alignment by incremental
    combinatorial extension (CE) of the optimal path. *Protein Engineering*
    1998;11:739–747.
    [doi:10.1093/protein/11.9.739](https://doi.org/10.1093/protein/11.9.739)
24. Zhang Y, Skolnick J. Scoring function for automated assessment of protein
    structure template quality. *Proteins* 2004;57:702–710.
    [doi:10.1002/prot.20264](https://doi.org/10.1002/prot.20264)
