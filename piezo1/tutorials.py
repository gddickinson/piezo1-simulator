"""Short tutorials for somebody meeting PIEZO1, or this viewer, for the first time.

The full tour in :mod:`piezo1.tour` walks the whole argument, including the
parts that failed. That is thirteen steps of dense prose, which is right for a
reader and wrong for a first ten minutes or a room full of people. These are
the short ones: at most eight steps, one idea each, one thing to try.

They are made of the same :class:`~piezo1.tour.TourStep` and keep its rule:
**a measured number is computed when the step runs, never typed into the
prose.** Every step names its structure, so any step can be opened first.

Qt-free. The panel is :mod:`piezo1.ui.tour_panel`.
"""

from __future__ import annotations

from dataclasses import dataclass

from .tour import (TOUR, Results, TourStep, _dome, _pore, _record, _variant)

__all__ = ["Tutorial", "TUTORIALS", "SHOWS", "tutorial_by_key"]

#: Displays a step may draw: key -> the View-menu entry that owns it. The
#: morph has no menu entry; the Physics panel's own controls are pressed.
SHOWS = {
    "dome_surface": "&Dome surface",
    "pore_surface": "&Pore surface",
    "halotag": "Show modelled &tags",
    "halotag_fold": "Show tag &structure",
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


MEET = [
    TourStep(
        key="trimer", title="1 · Three identical parts",
        structure="8YEZ", style="cartoon", color_by="chain",
        try_this="Drag to rotate. Look straight down from the top: the three "
                 "blades sweep round like a propeller.",
        body="""
<p>This is human PIEZO1, closed. It is built from <b>three copies of the same
protein</b>, one colour each.</p>
<p>The hole that ions pass through runs down the middle, where the three copies
meet. Most of the protein is nowhere near it.</p>"""),
    TourStep(
        key="parts", title="2 · Blades, cap and pore",
        structure="8YEZ", style="cartoon", color_by="domain",
        try_this="Click any part of the protein. The status bar names the "
                 "residue and the region it belongs to.",
        body="""
<p>The same structure, coloured by region. The <b>blades</b> (blue) sit in the
membrane. The <b>cap</b> (green) is outside the cell. The <b>pore</b> (red) is
in the centre, and the <b>beam</b> (orange) runs underneath, inside the
cell.</p>
<p>The outer end of each blade is missing: it moves too much to be seen in this
structure.</p>"""),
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
        key="closed", title="5 · The pore when closed",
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
        key="flat", title="6 · The pore when flattened",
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
        key="variant", title="7 · Where a disease mutation sits",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight=(2456,), measure=_variant,
        try_this="Open the Variants tab on the right and pick another one.",
        body="""
<p>The gold atoms are <b>R2456</b>, close to the pore. Changing it to histidine
(R2456H) makes the channel slow to switch off, and causes a red blood cell
disease, hereditary xerocytosis.</p>
<p>The viewer holds a curated list of variants, each with its source.</p>"""),
    TourStep(
        key="limits", title="8 · What this can't tell you",
        structure="8YEZ", style="cartoon", color_by="domain",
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
        try_this="Use View → HaloTag fusion → Show accessible volume to see "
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
        try_this="Use View → HaloTag fusion → Turn tag orientation. The tag "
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
        try_this="On the right, open Annotation → Variants, type 2456 in the "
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
        try_this="Use Analysis → Sequences to look up a residue you work on.",
        body="""
<p>The same arginine, in <b>mouse</b> Piezo1. Most lab work is written in mouse
numbers and most patient variants in human numbers, which is an easy way to
mutate the wrong residue.</p>
<p>The Model panel says which numbering the structure on screen uses.</p>"""),
]

TUTORIALS = [
    Tutorial("meet", "Meet PIEZO1",
             "What it looks like, how force opens it, and what this viewer "
             "can't tell you. Eight steps, no background needed.", MEET),
    Tutorial("halotag", "HaloTag on PIEZO1",
             "Where a C-terminal HaloTag sits and how much of that is known. "
             "Three steps.", HALOTAG),
    Tutorial("variant", "Look up a variant",
             "Find a residue, see where it is, and avoid the human/mouse "
             "numbering trap. Three steps.", VARIANT),
    Tutorial("mechanism", "The full mechanism",
             "The detailed tour, with the physics, the evidence and the tests "
             "that failed. Thirteen steps.", TOUR),
]


def tutorial_by_key(key: str) -> Tutorial | None:
    return next((t for t in TUTORIALS if t.key == key), None)
