"""Reading a protein structure, with PIEZO1 as the worked example.

Pitched at somebody starting a PhD: not "what is a protein", but **what a
structure file actually contains, what a picture of it leaves out, and which
of its claims carry evidence**. A senior reader gets the same thing from it —
how this project depicts each idea, and which of its answers are measured.

Every number is computed when the step runs, from the entry on screen or from
the project's own curated records, so none of it can go stale. Split from
:mod:`piezo1.tutorials` to keep both files under the size limit.
"""

from __future__ import annotations

from .tour import Results, TourStep

__all__ = ["BASICS"]


def _sequence(results: Results) -> str:
    """The chain as a sequence, against what this entry resolves."""
    import json

    from .config import RESOURCE_DIR
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    uniprot = json.loads(
        (RESOURCE_DIR / "uniprot_human.json").read_text())
    chain = sorted(structure.chains)[0]
    mask = structure.mask_ca() & (structure.chain == chain)
    return (f"Human PIEZO1 is <b>{uniprot['length']}</b> amino acids long "
            f"(UniProt {uniprot['accession']}), and three identical copies "
            f"form the channel. The entry on screen places "
            f"<b>{int(mask.sum())}</b> of them per copy. Residue numbers in "
            f"this viewer are UniProt numbers, which is why a mouse entry "
            f"needs converting rather than offsetting.")


def _atoms(results: Results) -> str:
    """What a coordinate file is, counted."""
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    ca = int(structure.mask_ca().sum())
    return (f"<b>{structure.n_atoms:,}</b> atoms, each an x, y and z in "
            f"ångströms, grouped into <b>{ca:,}</b> amino acids. That is the "
            f"whole file: no bonds, no secondary structure, no surface. "
            f"Everything else on screen — the ribbon, the spheres, the "
            f"pore — is drawn from these coordinates by a rule.")


def _secondary(results: Results) -> str:
    """Secondary structure, assigned here rather than read from the file."""
    import numpy as np

    from .render.spline import assign_secondary_structure
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    chain = sorted(structure.chains)[0]
    mask = structure.mask_ca() & (structure.chain == chain)
    ss = assign_secondary_structure(structure.xyz[mask].astype(float))
    helix = float(np.mean(ss == 1)) if len(ss) else float("nan")
    sheet = float(np.mean(ss == 2)) if len(ss) else float("nan")
    return (f"Of this copy's resolved residues, <b>{helix:.0%}</b> are helix "
            f"and <b>{sheet:.0%}</b> are sheet — assigned here from the "
            f"backbone's own geometry, not copied from the file. A membrane "
            f"protein is helix-rich because a helix satisfies its own "
            f"backbone hydrogen bonds, which is what crossing a bilayer "
            f"costs.")


def _resolution(results: Results) -> str:
    """How sharp the map was, and how certain each atom is."""
    record = results.get("record")
    structure = results.get("structure")
    if record is None or structure is None:
        return "load a catalogued entry to see this number"
    b = structure.b_factor
    return (f"{record.pdb} was solved at <b>{record.resolution} Å</b>. Its "
            f"B-factors run {b.min():.0f}–{b.max():.0f}: higher means the "
            f"atom's position is less certain. At 6–7 Å a map shows where a helix "
            f"runs, not which way a side chain points — so a side-chain "
            f"argument needs a sharp entry.")


def _membrane(results: Results) -> str:
    """Which parts sit in the bilayer, from the curated topology."""
    from .core.annotations import load_annotations

    annotations = load_annotations("human")
    helices = {tm for domain in annotations.domains
               for tm in (domain.extra.get("transmembrane") or ())}
    return (f"The curated topology gives PIEZO1 <b>{len(helices)}</b> "
            f"membrane-crossing helices per copy, 36 of them in the blades. "
            f"Colouring by hydropathy shows why: the belt that faces lipid "
            f"is the greasy one. The viewer fits the bilayer to those "
            f"helices rather than assuming a plane, which is what makes "
            f"\"above the membrane\" a measurement here.")


def _sites(results: Results) -> str:
    """The residues this project treats as load-bearing, and their sources."""
    from .core.annotations import load_annotations

    annotations = load_annotations("human")
    groups = annotations.residue_groups
    classes = annotations.variant_classes()
    return (f"<b>{len(groups)}</b> curated residue groups — the hydrophobic "
            f"gate, the pore lining, the acidic selectivity residues, the "
            f"cap gate and the lipid-binding clusters — and "
            f"<b>{len(annotations.variants)}</b> variants in "
            f"{len(classes)} classes, each with its paper. Click any residue "
            f"and the status bar says which group it belongs to, so a "
            f"\"functionally important\" claim can be traced to its source.")


def _pockets(results: Results) -> str:
    """What the cavity detector found, and what a cavity is not."""
    pockets = results.get("pockets")
    if not pockets:
        return "run [[Measure ▸ Pockets]] to see these numbers"
    top = pockets[0]
    return (f"<b>{len(pockets)}</b> cavities found, the largest "
            f"<b>{top.volume:,.0f} Å<sup>3</sup></b> and lined by "
            f"{len(top.residues)} residues, buriedness {top.buriedness:.2f}. "
            f"The detector is calibrated on complexes whose answer is known, "
            f"so it finds a real cavity. A cavity is still not a binding "
            f"site: it is a hole that a molecule of that size could occupy.")


def _yoda(results: Results) -> str:
    """One proposed site, with the evidence behind it spelled out."""
    from .core.ligands import load_ligands

    yoda = load_ligands().get("yoda1")
    if yoda is None:
        return "the ligand records are not loaded"
    potency = yoda.potency or {}
    residues = ", ".join(str(r) for r in yoda.site_residues)
    return (f"Yoda1 activates the channel with an {potency.get('measure')} of "
            f"<b>{potency.get('value')} µM</b> ({potency.get('assay')}). The "
            f"pocket drawn here is residues {residues}, and its evidence is "
            f"<b>{yoda.site_evidence.replace('docking_md', 'docking and MD')}</b> — a pose from "
            f"simulation, not a contact anyone has seen. The numbering was "
            f"checked against the sequence rather than copied.")


def _docking(results: Results) -> str:
    """The evidence behind every PIEZO1 modulator site this project holds."""
    from collections import Counter

    from .core.ligands import load_ligands

    ligands = load_ligands()
    counts = Counter(ligand.site_evidence for ligand in ligands.ligands)
    counted = ", ".join(
        f"{n}&nbsp;{level.replace('docking_md', 'docking or MD')}"
        for level, n in sorted(counts.items(), key=lambda kv: -kv[1]))
    return (f"{len(ligands.ligands)} modulators, by strength of site "
            f"evidence: {counted}. <b>None is \"bound structure\"</b> — no "
            f"PIEZO structure with a small-molecule modulator in it has been "
            f"deposited, and the build checks that against the downloaded "
            f"entries. A docking score computed against a pocket like these "
            f"is a ranking, not an affinity.")


BASICS = [
    TourStep(
        key="sequence", title="1 · A chain of amino acids, numbered",
        structure="8YEZ", style="cartoon", color_by="chain", fill="full",
        measure=_sequence,
        try_this="Open [[Annotate ▸ Sequences]] and drag across the sequence: "
                 "the matching part of the model highlights as you go.",
        body="""
<p>A gene gives a chain of amino acids; the chain folds; the fold is what the
viewer draws. Everything downstream hangs on the <b>numbering</b>, because a
residue number is how a mutation, a tag site and a paper refer to the same
place.</p>
<p>Human and mouse PIEZO1 do not share numbering, and the offset is not
constant.</p>"""),
    TourStep(
        key="atoms", title="2 · What the file actually contains",
        structure="8YEZ", style="ball_and_stick", color_by="element",
        measure=_atoms,
        try_this="Switch Style between Cartoon, Ball and stick and Spheres. "
                 "Same coordinates, three claims about what matters.",
        body="""
<p><b>A deposited entry is a table of atoms</b> &mdash; coordinates,
occupancy, B-factor. Nothing else. Every picture of it is an
interpretation, and each one hides something different.</p>
<ul>
<li><b>Cartoon</b> &mdash; shape. Hides every side chain, smooths the
backbone.</li>
<li><b>Ball and stick</b> &mdash; contact. Every atom, nothing
inferred.</li>
<li><b>Spheres</b> &mdash; bulk. What actually fills the space.</li>
</ul>"""),
    TourStep(
        key="fold", title="3 · Helix, sheet and the rest",
        structure="8YEZ", style="cartoon", color_by="secondary",
        measure=_secondary,
        try_this="Find the long helix running under the membrane: that is the "
                 "beam, one continuous helix of about 70 residues.",
        body="""
<p>Secondary structure is a <b>pattern of backbone hydrogen bonds</b>, and the
viewer assigns it from the coordinates rather than trusting the file's own
annotation, which is often inherited from an older model.</p>
<p>Cartoon: helix as a flat ribbon on its axis, sheet as an arrow to
the C-terminus, the rest a thin loop. The ribbon is smoothed onto the
axis, so the helix turns are gone.</p>
<p>Coiled helices leaves them in, as most structure papers draw them.
Same coordinates, two drawings: Structure &rarr; Style.</p>"""),
    TourStep(
        key="certainty", title="4 · How much to believe each atom",
        structure="8YEZ", style="cartoon", color_by="bfactor",
        measure=_resolution,
        try_this="Load 7WLU (6.81 Å) and look at the same colouring. Then "
                 "come back.",
        body="""
<p>Resolution is a property of the whole map; the B-factor is per atom. The
scale runs dark purple for the best-ordered atoms through green to yellow for
the worst, auto-ranged over this entry.</p>
<p>This is the first thing to check before using a structure for an argument:
a claim about a side-chain contact needs a sharp map, and much of PIEZO1 is
not sharp.</p>"""),
    TourStep(
        key="membrane", title="5 · Where the membrane is",
        structure="7WLT", style="cartoon", color_by="hydrophobicity",
        measure=_membrane,
        try_this="Turn the model side-on. The greasy belt across the middle "
                 "is where the bilayer sits.",
        body="""
<p>Nothing in a coordinate file says where the membrane is. The viewer fits
it to the transmembrane helices, and that fit is what every depth and
\"outside the cell\" measurement here is made against.</p>
<p>Hydropathy colouring is the sanity check: the fitted band should be the
greasy one.</p>"""),
    TourStep(
        key="sites", title="6 · The residues that do the work",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight_group="pore-lining", measure=_sites,
        try_this="Open [[Annotate ▸ Domains]] and click through them. Each says "
                 "where it came from.",
        body="""
<p>A handful of residues carry most of the function: the ones lining the
conduction path, the hydrophobic gate, the acidic residues that set
selectivity, and the lipid-binding clusters.</p>
<p>Gold marks the pore lining. The viewer keeps the <b>source</b> of every
such group, because \"important residue\" is a claim somebody made in a
paper.</p>"""),
    TourStep(
        key="pockets", title="7 · Cavities a molecule could sit in",
        structure="8YEZ", style="cartoon", color_by="domain",
        run="pockets", measure=_pockets, show=("pockets",),
        try_this="Rotate to see which cavities are inside the protein and "
                 "which are dents on its surface.",
        body="""
<p>The spheres fill the empty space the protein encloses, found geometrically
and ranked by how buried each cavity is.</p>
<p>This is how a druggability question starts, and it is also where it most
easily goes wrong: a big cavity in one structure can be absent in another
state of the same protein.</p>"""),
    TourStep(
        key="binding", title="8 · Binding sites, and what the evidence is",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight_group="Yoda1", measure=_yoda,
        try_this="Use [[Structure ▸ Candidate drug sites]] to see the cavities this "
                 "project scored, each with its own caveats.",
        body="""
<p>Gold is where Yoda1 is proposed to act. \"Proposed\" is the point: every
PIEZO1 modulator site known today comes from mutagenesis, docking or
geometry, not from seeing the molecule in a map.</p>
<p>The viewer grades each site by that evidence rather than drawing them all
alike.</p>"""),
    TourStep(
        key="docking", title="9 · What docking can and cannot settle",
        structure="8YEZ", style="cartoon", color_by="domain",
        measure=_docking,
        try_this="Ask yourself what result would change your mind about a "
                 "proposed site, then look for it in the viewer.",
        body="""
<p>Docking puts a molecule in a cavity and scores the fit. The score ranks
poses within one pocket reasonably well and compares poorly between pockets,
so it suggests an experiment rather than settling one.</p>
<p>For PIEZO1 the honest summary is: plausible sites, no observed one.</p>"""),
]
