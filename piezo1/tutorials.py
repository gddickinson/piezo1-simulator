"""Short tutorials for somebody meeting PIEZO1, or this viewer, for the first time.

The full tour in :mod:`piezo1.tour` walks the whole argument, including the
parts that failed. That is thirteen steps of dense prose, which is right for a
reader and wrong for a first ten minutes or a room full of people. These are
the short ones: at most ten steps, one idea each, one thing to try.

**Where a step shows the protein rather than measuring it, it loads the
AlphaFold-filled model** (``fill="full"``), because the deposited entries stop
part-way down each blade and a reader cannot see what is absent. A step that
reports a number does not: filling changes the measurement — the flattened
11ZC bottleneck reads 3.30 Å deposited and 1.95 Å filled — and the number on
screen has to be the one the structure supports.

They are made of the same :class:`~piezo1.tour.TourStep` and keep its rule:
**a measured number is computed when the step runs, never typed into the
prose.** Every step names its structure, so any step can be opened first.

Qt-free. The panel is :mod:`piezo1.ui.tour_panel`.
"""

from __future__ import annotations

from dataclasses import dataclass

from .tour import TOUR, Results, TourStep, _dome, _pore, _record, _variant
from .tutorials_alphafold import ALPHAFOLD, _numbering
from .tutorials_basics import BASICS
from .tutorials_paper import PAPER
from .tutorials_physiology import PHYSIOLOGY, PHYSIOLOGY_WHY
from .tutorials_sites import SITES
from .tutorials_uses import USES
from .tutorials_viewer import VIEWER, VIEWER_WHY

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


MEET = [
    TourStep(
        key="trimer", title="1 · Three identical parts",
        structure="8YEZ", style="cartoon", color_by="chain", fill="full",
        try_this="Drag to rotate. Look straight down from the top: the three "
                 "blades sweep round like a propeller.",
        body="""
<p><b>Three copies of the same protein</b>, one colour each. This is
human PIEZO1, closed.</p>
<ul>
<li><b>The hole ions pass through</b> runs down the middle, where the
three copies meet.</li>
<li><b>Most of the protein is nowhere near it</b> &mdash; which is the
puzzle the rest of this tour is about.</li>
</ul>"""),
    TourStep(
        key="parts", title="2 · Blades, cap and pore",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        try_this="Click any part of the protein. The status bar names the "
                 "residue and the region it belongs to.",
        body="""
<p><b>Four regions, and each does a different job.</b></p>
<ul>
<li><b>Blades</b> (blue) &mdash; in the membrane, where force
arrives.</li>
<li><b>Cap</b> (green) &mdash; outside the cell, over the pore.</li>
<li><b>Pore</b> (red) &mdash; the centre, where ions cross.</li>
<li><b>Beam</b> (orange) &mdash; underneath, inside the cell, linking
blade to pore.</li>
</ul>
<p>The outer blade is too mobile for cryo-EM, so it is AlphaFold's
prediction here. "Measured or predicted?" shows which.</p>"""),
    TourStep(
        key="dome", title="3 · Its shape bends the membrane",
        structure="7WLT", style="cartoon", color_by="domain",
        run="dome", measure=_dome, show=("dome_surface",),
        cites=("dome.published_radius_closed",),
        try_this="Turn the model side-on, so you can see the curve.",
        body="""
<p><b>Bending a membrane costs energy, and that is how PIEZO1 feels
force.</b> This is mouse Piezo1, solved in a lipid membrane.</p>
<ul>
<li><b>The blades are not flat</b>, so they hold the membrane around
them in a dome.</li>
<li><b>The drawn surface is a sphere fitted</b> to the middle of the
membrane &mdash; a fit, not a measured object.</li>
</ul>"""),
    TourStep(
        key="flatten", title="4 · Tension flattens the dome",
        structure="7WLT", style="cartoon", color_by="domain",
        show=("morph",),
        try_this="Watch the blade tips, then the centre. Which moves more?",
        body="""
<p><b>Stretching the membrane pulls the dome flat</b>, and the blades
carry that movement to the pore.</p>
<ul>
<li><b>Both ends are real structures.</b></li>
<li><b>Everything in between is interpolated</b> &mdash; it shows what
changes, not the route and not the speed.</li>
</ul>"""),
    TourStep(
        key="lever", title="5 · How the blades reach the pore",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        highlight_group="beam",
        try_this="Turn the model so you are looking from inside the cell. The "
                 "gold helix runs from under a blade towards the middle.",
        body="""
<p><b>The blades never touch the gate.</b> The movement is handed
along:</p>
<ul>
<li><b>Beam</b> &mdash; a long helix under the membrane.</li>
<li><b>Anchor</b> &mdash; where the beam meets the pore module.</li>
<li><b>Pore-lining helices</b> &mdash; the gate itself.</li>
</ul>
<p>It works as a lever: a large movement at the blade becomes a small
one at the gate. That is why a mutation far from the pore can still
change gating.</p>"""),
    TourStep(
        key="closed", title="6 · The pore when closed",
        structure="8YEZ", style="cartoon", color_by="domain",
        run="pore", measure=_pore, show=("pore_surface",),
        cites=("pore.ion_radius", "hydration.closed_cutoff"),
        try_this="Find the red spheres. They mark where an ion does not fit.",
        body="""
<p><b>A pore can be shut in two ways</b>, and the line below checks
both.</p>
<ul>
<li><b>Too narrow</b> &mdash; red spheres mark where an ion does not
fit; blue is wide open.</li>
<li><b>Too greasy</b> &mdash; a lining that pushes water out stops
ions in a channel wide enough to pass them.</li>
</ul>"""),
    TourStep(
        key="flat", title="7 · The pore when flattened",
        structure="11ZC", style="cartoon", color_by="domain",
        run="pore", measure=_pore, show=("pore_surface",),
        cites=("pore.ion_radius", "hydration.closed_cutoff"),
        try_this="Press Back and Next to compare the two pores.",
        body="""
<p><b>Nobody has solved a PIEZO1 structure everyone agrees is open.</b>
This is a flattened mouse Piezo1 &mdash; compare its narrowest point
with the step before.</p>
<ul>
<li><b>6 Å</b> &mdash; low resolution, so side-chain positions here
carry little weight.</li>
<li><b>Its authors say "may be opening"</b>, not "open".</li>
</ul>"""),
    TourStep(
        key="variant", title="8 · Where a disease mutation sits",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        highlight=(2456,), measure=_variant,
        try_this="Open [[Annotate ▸ Variants]] and pick another one.",
        body="""
<p><b>R2456H makes the channel slow to switch off</b>, and causes a
red blood cell disease, hereditary xerocytosis.</p>
<ul>
<li><b>Gold</b> &mdash; R2456, close to the pore, on all three
copies.</li>
<li><b>Each variant carries its source</b>, because the effect is a
published measurement, not something read off the structure.</li>
</ul>"""),
    TourStep(
        key="limits", title="9 · What this can't tell you",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        measure=_record,
        try_this="Pick one thing you would like to know about PIEZO1. Could "
                 "you see it here, or would it need an experiment?",
        body="""
<p><b>This viewer shows where things are. It does not predict what a
mutation will do</b> &mdash; that was tested here, properly, and it did
not work.</p>
<ul>
<li><b>Use it to form an idea</b> &mdash; where a residue sits, what
it touches, how far apart two things are.</li>
<li><b>Then test the idea</b> &mdash; a mutant, a recording, or a full
molecular dynamics simulation.</li>
</ul>"""),
]

HALOTAG = [
    TourStep(
        key="cterm", title="1 · Where the tag attaches",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight=(2521,),
        try_this="Turn the model over and look from inside the cell.",
        body="""
<p><b>A tag fused at the C-terminus comes in threes</b> &mdash; one
on each copy.</p>
<ul>
<li><b>Gold</b> &mdash; the last residue of each copy.</li>
<li><b>Inside the cell</b>, close to where ions leave the pore, which
is what makes the position useful and crowded at once.</li>
</ul>"""),
    TourStep(
        key="tags", title="2 · Three tags under the channel",
        structure="8YEZ", style="cartoon", color_by="domain",
        measure=_tag_distance, show=("halotag",),
        try_this="Use [[Tags & ligands ▸ HaloTag fusion]] → Show accessible volume to see "
                 "everywhere the tag could reach.",
        body="""
<p><b>The distance matters for calcium-sensing dyes.</b> Calcium is
concentrated near the pore exit and falls off quickly further
away.</p>
<ul>
<li><b>Each orange sphere is one HaloTag</b>, placed from the
channel's end and the tag's size.</li>
<li><b>A position, not an observation</b> &mdash; nothing here was
seen in a map.</li>
</ul>"""),
    TourStep(
        key="fold", title="3 · The tag at its real size",
        structure="7WLT", style="cartoon", color_by="domain",
        measure=_tag_distance, show=("halotag_fold", "halotag"),
        try_this="Use [[Tags & ligands ▸ HaloTag fusion]] → Turn tag orientation. The tag "
                 "turns and nothing else moves.",
        body="""
<p><b>Which way the tag faces is not known.</b> This is the tag's own
crystal structure, on a curved mouse channel.</p>
<ul>
<li><b>Red atoms</b> &mdash; would overlap the channel in this
arrangement.</li>
<li><b>The linker is flexible</b>, so treat this as one arrangement of
many, not the arrangement.</li>
</ul>"""),
]

VARIANT = [
    TourStep(
        key="find", title="1 · Find a variant",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight=(2456,),
        try_this="On the right, open [[Annotate ▸ Variants]], type 2456 in the "
                 "search box and click a row.",
        body="""
<p><b>Every variant here is published, and carries the paper it came
from.</b> Clicking one in [[Annotate ▸ Variants]]:</p>
<ul>
<li><b>Marks it gold</b> on all three copies.</li>
<li><b>Shows what is known</b> about it, with the source.</li>
<li><b>Says so</b> when the residue is missing from the structure on
screen, rather than quietly marking nothing.</li>
</ul>"""),
    TourStep(
        key="same", title="2 · Same position, different effects",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight=(2456,), measure=_variant,
        try_this="Right-click a gold atom to centre the view on it, then zoom "
                 "in to see its neighbours.",
        body="""
<p><b>Where a residue sits is a clue, not an answer.</b> At this one
position:</p>
<ul>
<li><b>Some substitutions make the channel more active.</b></li>
<li><b>One makes it less active</b> &mdash; same residue, same
neighbours, opposite effect.</li>
</ul>
<p>Which is why the viewer will not guess the effect of a new
variant.</p>"""),
    TourStep(
        key="numbers", title="3 · Human and mouse numbers differ",
        structure="7WLT", style="cartoon", color_by="domain",
        highlight=(2482,), measure=_numbering,
        try_this="Use [[Annotate ▸ Sequences]] to look up a residue you work on.",
        body="""
<p><b>The same arginine, under a different number.</b> This is mouse
Piezo1.</p>
<ul>
<li><b>Lab work is mostly written in mouse numbers.</b></li>
<li><b>Patient variants are mostly written in human numbers.</b></li>
<li>Mixing them is an easy way to mutate the wrong residue.</li>
</ul>
<p>[[Structure ▸ Model]] says which numbering is on screen.</p>"""),
]

TUTORIALS = [
    Tutorial("meet", "Meet PIEZO1",
             "What it looks like, how force opens it, and what this viewer "
             "can't tell you. Nine steps, no background needed.", MEET),
    Tutorial("viewer", "Learn the viewer", VIEWER_WHY, VIEWER),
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
    Tutorial("physiology", "What PIEZO1 does in the body",
             PHYSIOLOGY_WHY, PHYSIOLOGY),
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
