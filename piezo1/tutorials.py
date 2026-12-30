"""Short tutorials for somebody meeting PIEZO1, or this viewer, for the first time.

The full tour in :mod:`piezo1.tour` walks the whole argument, including the
parts that failed. That is thirteen steps of dense prose, which is right for a
reader and wrong for a first ten minutes or a room full of people. These are
the short ones: at most nine steps, one idea each, one thing to try.

**Where a step shows the protein rather than measuring it, it loads the
AlphaFold-filled model** (``fill="full"``), because the deposited entries stop
part-way down each blade and a reader cannot see what is absent. A step that
reports a number does not: filling changes the measurement — the flattened
11ZC bottleneck reads 3.27 Å deposited and 1.94 Å filled — and the number on
screen has to be the one the structure supports.

They are made of the same :class:`~piezo1.tour.TourStep` and keep its rule:
**a measured number is computed when the step runs, never typed into the
prose.** Every step names its structure, so any step can be opened first.

Qt-free. The panel is :mod:`piezo1.ui.tour_panel`.
"""

from __future__ import annotations

from dataclasses import dataclass

from .tour import (TOUR, Results, TourStep, _dome, _pore, _record, _variant)
from .tutorials_basics import BASICS
from .tutorials_paper import PAPER
from .tutorials_sites import SITES
from .tutorials_uses import USES

__all__ = ["Tutorial", "TUTORIALS", "SHOWS", "tutorial_by_key"]

#: Displays a step may draw: key -> the View-menu entry that owns it. The
#: morph has no menu entry; the Physics panel's own controls are pressed.
SHOWS = {
    "dome_surface": "&Dome surface",
    "pore_surface": "&Pore surface",
    "halotag": "Show modelled &tags",
    "halotag_fold": "Show tag &structure",
    "allosteric_path": "&Allosteric path",
    "pockets": "P&ockets",
    "drug_sites": "Candidate drug &sites",
    "contacts": "&Contacts",
    "micelle": "&Micelle density (modelled)",
    "membrane": "Planar &membrane (one protomer)",
    "ion_flux": "&Ion flux animation",
    "morph": "",
}


@dataclass(frozen=True)
class Tutorial:
    key: str
    title: str
    summary: str
    steps: list[TourStep]


def _tag_distance(results: Results) -> str:
    model = results.get("fusion")
    if model is None:
        return "draw the tags to see this number"
    distances = model.pore_exit_distances()
    return (f"Modelled distance from the tag's centre to the pore exit: "
            f"<b>{float(distances[0]):.1f} nm</b>. The position is a model; "
            f"no structure of the fusion exists.")


def _numbering(results: Results) -> str:
    from .core.sequence import human_to_mouse
    return (f"Human R2456 is mouse R<b>{human_to_mouse(2456)}</b>. The offset "
            f"changes along the protein, so look the number up rather than "
            f"adding a constant.")


def _resolved(results: Results) -> str:
    """How much of the chain the deposited entry actually resolves."""
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    chain = sorted(structure.chains)[0]
    mask = structure.mask_ca() & (structure.chain == chain)
    numbers = sorted(int(r) for r in structure.res_seq[mask])
    gaps = sum(1 for a, b in zip(numbers, numbers[1:]) if b - a > 1)
    return (f"This entry resolves <b>{len(numbers)}</b> residues of each copy, "
            f"the first at <b>{numbers[0]}</b> and the last at "
            f"<b>{numbers[-1]}</b>, in {gaps + 1} pieces. Everything before "
            f"residue {numbers[0]}, and everything in those {gaps} internal "
            f"gaps, is missing from the experiment.")


def _filled(results: Results) -> str:
    """What the graft added, counted on the model that is on screen."""
    model = results.get("full_length")
    structure = results.get("structure")
    if model is None or structure is None:
        return 'set Completeness to "+ AlphaFold (full length)" to see this'
    from .structure.full_length import GAP_KEY, predicted_mask

    chain = sorted(model.seams)[0]
    seam = int(model.seams[chain])
    ca = structure.mask_ca() & (structure.chain == chain)
    predicted = predicted_mask(structure)
    blade = ca & predicted & (structure.res_seq < seam)
    skipped = sum(last - first + 1 for c, first, last
                  in model.meta.get("skipped", ()) if c == chain)
    return (f"Per copy: <b>{int((ca & ~predicted).sum())}</b> residues "
            f"measured, <b>{int(blade.sum())}</b> predicted in the outer "
            f"blade (orange), <b>{int((ca & predicted).sum() - blade.sum())}"
            f"</b> predicted in "
            f"{len(structure.meta.get(GAP_KEY, {}).get(chain, []))} internal "
            f"gaps (teal). Another {skipped} are left out: too long a gap to "
            f"fill honestly. The blade joins the experiment at residue {seam} "
            f"to {model.seam_rmsd[chain]:.1f} Å.")


def _confidence(results: Results) -> str:
    """AlphaFold's own confidence, where it is being relied on."""
    model = results.get("full_length")
    structure = results.get("structure")
    if model is None or structure is None:
        return 'set Completeness to "+ AlphaFold (full length)" to see this'
    from .structure.full_length import predicted_mask

    chain = sorted(model.seams)[0]
    ca = structure.mask_ca() & (structure.chain == chain)
    blade = ca & predicted_mask(structure) & (
        structure.res_seq < int(model.seams[chain]))
    confident = float((structure.b_factor[blade] >= 70).mean())
    worst = max(model.global_rmsd.values(), default=float("nan"))
    return (f"<b>{confident:.0%}</b> of the predicted blade clears pLDDT 70, "
            f"AlphaFold's own confidence threshold. Where the prediction and "
            f"this experiment both cover the chain they differ by "
            f"<b>{worst:.0f} Å</b>, so a blade that joins well at the seam is "
            f"placed, not checked.")


ALPHAFOLD = [
    TourStep(
        key="missing", title="1 · What the experiment did not see",
        structure="8YEZ", style="cartoon", color_by="domain",
        measure=_resolved,
        try_this="Look at the outer end of each blade: the chain simply "
                 "stops.",
        body="""
<p>Human PIEZO1, exactly as deposited. Parts of the protein move too much to
appear in a cryo-EM map, so they are <b>absent</b> rather than wrong: the outer
end of each blade, and short stretches inside the chain.</p>
<p>Absent is easy to miss on screen, because nothing marks the holes.</p>"""),
    TourStep(
        key="filled", title="2 · AlphaFold fills in the rest",
        structure="8YEZ", style="cartoon", color_by="provenance", fill="full",
        measure=_filled,
        try_this="Change Colour by back to Domain, and notice that the join "
                 "becomes invisible.",
        body="""
<p>The same entry with AlphaFold's prediction spliced in, coloured by where
each atom came from: <b>grey</b> measured, <b>orange</b> the outer blade,
<b>teal</b> the internal gaps.</p>
<p>The two filled kinds are not equally safe. A gap has measured structure on
both sides holding it in place. The blade is attached at one end only, so it is
a guess that grows worse towards the tip.</p>
<p>You can do this yourself: <b>Completeness</b>, in [[Structure ▸ Model]].</p>"""),
    TourStep(
        key="confidence", title="3 · How much to trust the prediction",
        structure="8YEZ", style="cartoon", color_by="plddt", fill="full",
        measure=_confidence, cites=("hybrid.plddt_confident",),
        try_this="Follow one blade outwards: blue near the join, orange at "
                 "the tip.",
        body="""
<p>The predicted part in AlphaFold's own confidence colours — blue is
confident, orange is not — and the measured part left grey, because a cryo-EM
B-factor is not a pLDDT and must not be read as one.</p>
<p>Confidence falls towards the blade tips, which is exactly where our SNAP-tag
site sits.</p>"""),
    TourStep(
        key="cost", title="4 · What it changes, and when not to use it",
        structure="8YEZ", style="cartoon", color_by="provenance", fill="full",
        run="pore", measure=_pore,
        cites=("pore.ion_radius", "hydration.closed_cutoff"),
        try_this="Set Completeness back to Deposited only, then press Next "
                 "and Back to see the pore change.",
        body="""
<p>Every measurement runs on whatever is loaded, and cannot tell the two apart.
The pore below is measured on the <b>filled</b> model; the other tutorials
measure it on the deposited one, and the answers differ.</p>
<p>So: fill it in to see <b>where things are</b> — a tag site, a loop, the
whole shape. Use the deposited structure for <b>numbers</b>, and say which you
used.</p>"""),
]


MEET = [
    TourStep(
        key="trimer", title="1 · Three identical parts",
        structure="8YEZ", style="cartoon", color_by="chain", fill="full",
        try_this="Drag to rotate. Look straight down from the top: the three "
                 "blades sweep round like a propeller.",
        body="""
<p>This is human PIEZO1, closed. It is built from <b>three copies of the same
protein</b>, one colour each.</p>
<p>The hole that ions pass through runs down the middle, where the three copies
meet. Most of the protein is nowhere near it.</p>"""),
    TourStep(
        key="parts", title="2 · Blades, cap and pore",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        try_this="Click any part of the protein. The status bar names the "
                 "residue and the region it belongs to.",
        body="""
<p>The same structure, coloured by region. The <b>blades</b> (blue) sit in the
membrane. The <b>cap</b> (green) is outside the cell. The <b>pore</b> (red) is
in the centre, and the <b>beam</b> (orange) runs underneath, inside the
cell.</p>
<p>The outer end of each blade is too mobile for cryo-EM to see, so it is drawn
here from AlphaFold’s prediction. "Measured or predicted?" shows which.</p>"""),
    TourStep(
        key="dome", title="3 · Its shape bends the membrane",
        structure="7WLT", style="cartoon", color_by="domain",
        run="dome", measure=_dome, show=("dome_surface",),
        cites=("dome.published_radius_closed",),
        try_this="Turn the model side-on, so you can see the curve.",
        body="""
<p>Mouse Piezo1, solved in a lipid membrane. The blades are not flat, so they
hold the membrane around them in a <b>dome</b>. The drawn surface is a sphere
fitted to the middle of the membrane.</p>
<p>Bending a membrane costs energy, and that is how PIEZO1 feels force.</p>"""),
    TourStep(
        key="flatten", title="4 · Tension flattens the dome",
        structure="7WLT", style="cartoon", color_by="domain",
        show=("morph",),
        try_this="Watch the blade tips, then the centre. Which moves more?",
        body="""
<p>Stretching the membrane pulls the dome flat. The blades swing outwards and
down, and that movement is passed to the pore.</p>
<p>Both ends of this movie are real structures. <b>Everything in between is
filled in by the computer</b>: it shows what changes, not the route or the
speed.</p>"""),
    TourStep(
        key="lever", title="5 · How the blades reach the pore",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        highlight_group="beam",
        try_this="Turn the model so you are looking from inside the cell. The "
                 "gold helix runs from under a blade towards the middle.",
        body="""
<p>The blades do not touch the gate. Their movement travels along the
<b>beam</b>, a long helix under the membrane, to the <b>anchor</b>, and from
there to the pore-lining helices.</p>
<p>It is a lever: a large movement at the blade becomes a small one at the
gate. That is why a mutation far from the pore can still change gating.</p>"""),
    TourStep(
        key="closed", title="6 · The pore when closed",
        structure="8YEZ", style="cartoon", color_by="domain",
        run="pore", measure=_pore, show=("pore_surface",),
        cites=("pore.ion_radius", "hydration.closed_cutoff"),
        try_this="Find the red spheres. They mark where an ion does not fit.",
        body="""
<p>The spheres fill the free space down the middle. Red is too narrow for an
ion; blue is wide open.</p>
<p>A pore can be shut in two ways: <b>too narrow</b>, or lined with greasy
residues that <b>push water out</b>. The line below checks both.</p>"""),
    TourStep(
        key="flat", title="7 · The pore when flattened",
        structure="11ZC", style="cartoon", color_by="domain",
        run="pore", measure=_pore, show=("pore_surface",),
        cites=("pore.ion_radius", "hydration.closed_cutoff"),
        try_this="Press Back and Next to compare the two pores.",
        body="""
<p>A flattened mouse Piezo1. Compare the narrowest point with the step
before.</p>
<p>Be careful with this one. It is a <b>low-resolution</b> structure (6 Å), and
its authors say only that the pore <i>may</i> be opening. Nobody has yet solved
a structure that everyone agrees is fully open.</p>"""),
    TourStep(
        key="variant", title="8 · Where a disease mutation sits",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        highlight=(2456,), measure=_variant,
        try_this="Open [[Annotate ▸ Variants]] and pick another one.",
        body="""
<p>The gold atoms are <b>R2456</b>, close to the pore. Changing it to histidine
(R2456H) makes the channel slow to switch off, and causes a red blood cell
disease, hereditary xerocytosis.</p>
<p>The viewer holds a curated list of variants, each with its source.</p>"""),
    TourStep(
        key="limits", title="9 · What this can't tell you",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        measure=_record,
        try_this="Pick one thing you would like to know about PIEZO1. Could "
                 "you see it here, or would it need an experiment?",
        body="""
<p>The viewer shows <b>where</b> things are and measures them. It does not
predict <b>what a mutation will do</b>. That was tested properly, and it did
not work.</p>
<p>So use it to form an idea, then test the idea: with a mutant, a recording, or
a full molecular dynamics simulation.</p>"""),
]

HALOTAG = [
    TourStep(
        key="cterm", title="1 · Where the tag attaches",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight=(2521,),
        try_this="Turn the model over and look from inside the cell.",
        body="""
<p>The gold atoms are the last residue of each copy, the
<b>C-terminus</b>. It is inside the cell, close to where ions leave the
pore.</p>
<p>A HaloTag fused here comes in threes: one on each copy.</p>"""),
    TourStep(
        key="tags", title="2 · Three tags under the channel",
        structure="8YEZ", style="cartoon", color_by="domain",
        measure=_tag_distance, show=("halotag",),
        try_this="Use [[Tags & ligands ▸ HaloTag fusion]] → Show accessible volume to see "
                 "everywhere the tag could reach.",
        body="""
<p>Each orange sphere stands for one HaloTag, at a position worked out from the
channel's end and the tag's size.</p>
<p>This distance matters for calcium-sensing dyes: calcium is concentrated near
the pore exit and falls off quickly further away.</p>"""),
    TourStep(
        key="fold", title="3 · The tag at its real size",
        structure="7WLT", style="cartoon", color_by="domain",
        measure=_tag_distance, show=("halotag_fold", "halotag"),
        try_this="Use [[Tags & ligands ▸ HaloTag fusion]] → Turn tag orientation. The tag "
                 "turns and nothing else moves.",
        body="""
<p>Now the tag's own crystal structure, on a curved mouse channel. Atoms drawn
red would overlap the channel.</p>
<p>The tag hangs on a flexible linker, so <b>which way it faces is not
known</b>. Treat this as one possible arrangement of many.</p>"""),
]

VARIANT = [
    TourStep(
        key="find", title="1 · Find a variant",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight=(2456,),
        try_this="On the right, open [[Annotate ▸ Variants]], type 2456 in the "
                 "search box and click a row.",
        body="""
<p>The Variants tab lists published PIEZO1 variants. Clicking one marks it in
gold on all three copies and shows what is known, with the paper it came
from.</p>
<p>If the residue is missing from the structure on screen, the viewer says
so.</p>"""),
    TourStep(
        key="same", title="2 · Same position, different effects",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight=(2456,), measure=_variant,
        try_this="Right-click a gold atom to centre the view on it, then zoom "
                 "in to see its neighbours.",
        body="""
<p>Where a residue sits is a clue, not an answer. At this one position, some
changes make the channel <b>more</b> active and one makes it <b>less</b>
active.</p>
<p>That is why the viewer does not guess the effect of a new variant.</p>"""),
    TourStep(
        key="numbers", title="3 · Human and mouse numbers differ",
        structure="7WLT", style="cartoon", color_by="domain",
        highlight=(2482,), measure=_numbering,
        try_this="Use [[Annotate ▸ Sequences]] to look up a residue you work on.",
        body="""
<p>The same arginine, in <b>mouse</b> Piezo1. Most lab work is written in mouse
numbers and most patient variants in human numbers, which is an easy way to
mutate the wrong residue.</p>
<p>[[Structure ▸ Model]] says which numbering the structure on screen uses.</p>"""),
]

TUTORIALS = [
    Tutorial("meet", "Meet PIEZO1",
             "What it looks like, how force opens it, and what this viewer "
             "can't tell you. Nine steps, no background needed.", MEET),
    Tutorial("basics", "Reading a protein structure",
             "What a coordinate file holds, what a picture of it leaves out, "
             "and how far a site or a docking score can be trusted. Nine "
             "steps.", BASICS),
    Tutorial("sites", "Close up on the sites that matter",
             "Six close-ups with the side chains drawn and the distances "
             "labelled: the gate, the acidic ring, an inter-subunit salt "
             "bridge at a disease residue, a lipid-binding cluster, a bound "
             "lipid and the Yoda1 pocket.", SITES),
    Tutorial("alphafold", "Measured or predicted?",
             "Half of PIEZO1 has never been seen by an experiment. What "
             "AlphaFold adds, how far to trust it, and when not to measure on "
             "it. Four steps.", ALPHAFOLD),
    Tutorial("paper", "Read a paper in 3-D: Liu 2025",
             "Seven panels of one structure paper, recomputed on its own "
             "deposited coordinates — including the one that disagrees.",
             PAPER),
    Tutorial("halotag", "HaloTag on PIEZO1",
             "Where a C-terminal HaloTag sits and how much of that is known. "
             "Three steps.", HALOTAG),
    Tutorial("variant", "Look up a variant",
             "Find a residue, see where it is, and avoid the human/mouse "
             "numbering trap. Three steps.", VARIANT),
    Tutorial("uses", "Use it in your own work",
             "Six things to take away: a distance you can cite, a ligand's "
             "contacts, the shape change between two states, one residue's "
             "context, a figure that carries its provenance, and a movie.",
             USES),
    Tutorial("mechanism", "The full mechanism",
             "The detailed tour, with the physics, the evidence and the tests "
             "that failed. Thirteen steps.", TOUR),
]


def _append_papers() -> None:
    """Add one walk-through per catalogued paper, after the hand-written ones.

    Imported late and appended rather than written into the list above,
    because :mod:`piezo1.papers` imports this module for ``Tutorial`` — and
    because the papers are a growing catalogue while the tutorials above are
    a curated sequence that starts with Meet PIEZO1 whatever else exists.
    """
    from .papers import tutorials as paper_tutorials

    have = {t.key for t in TUTORIALS}
    TUTORIALS.extend(t for t in paper_tutorials() if t.key not in have)


_append_papers()


def tutorial_by_key(key: str) -> Tutorial | None:
    return next((t for t in TUTORIALS if t.key == key), None)
