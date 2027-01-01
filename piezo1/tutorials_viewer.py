"""**Learn the viewer**: ten chapters, each one control and one thing to do.

Every other tutorial here teaches PIEZO1 and uses the viewer to do it. This one
teaches the viewer. The gap it fills was measurable: the shipped tutorials name
15 of the 75 registered controls between them, so a reader who finished all of
them had still never been shown how to measure a distance, keep a selection,
label a residue, superpose a second entry, or open a file of their own.

**Each chapter ends in something the reader does, and the viewer marks it.**
The control is named as a ``[[Group ▸ Label]]`` marker, which the prose guard
resolves against the feature registry, and the step carries a
:class:`piezo1.learn_checks.Check` that reads the state that control changes —
so "press it" is checked rather than asserted. No question is multiple choice:
every one of them is answered by turning the camera, clicking a residue,
pressing a control or reading a number off a measurement.

The chapters are split in two files to stay inside the size limit: the first
five (moving, selecting, colouring, measuring, the pore) are here, and
:mod:`piezo1.tutorials_viewer_more` carries comparing, drawing, figure-making,
opening your own file and where everything else is.

Qt-free, like every tutorial module.
"""

from __future__ import annotations

from .learn_checks import Check
from .tour import TourStep, _pore
from .tutorials_viewer_more import MAKING

__all__ = ["VIEWER", "VIEWER_WHY", "MOVING"]

#: What the chooser says this tutorial is for.
VIEWER_WHY = ("Ten hands-on chapters on the viewer itself: turn and frame the "
              "model, select residues, colour them, measure a distance, read "
              "the pore, superpose a second entry, label, make a figure and "
              "open a file of your own. Each chapter asks you to press the "
              "control and says whether it worked.")


MOVING = [
    TourStep(
        key="turn", title="1 · Drag turns the model, the wheel zooms, R puts "
                          "it back in frame",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        try_this="Drag across the 3-D view to turn the channel, then press R.",
        check=Check(
            key="turn", kind="do", reads="camera_moved",
            ask="Turn the channel with the mouse, then press Check.",
            because="The mouse never moves the model, only the camera: "
                    "dragging turns it, shift-drag or the middle button pans, "
                    "the wheel and right-drag zoom, R reframes and the space "
                    "bar spins. Nothing you do here changes a coordinate."),
        body="""
<p><b>Everything in this viewer is one model seen from somewhere, and the
mouse only moves the somewhere.</b> Six gestures cover the whole
camera:</p>
<ul>
<li><b>Drag</b> &mdash; turn. <b>Shift-drag</b> or the middle button
&mdash; pan.</li>
<li><b>Wheel</b> or <b>right-drag</b> &mdash; zoom. Right-drag never
opens the context menu.</li>
<li><b>R</b> &mdash; frame the whole model again. <b>Space</b> &mdash;
spin it.</li>
</ul>
<p>A drag never selects anything, however it ends: a click counts only
if the mouse has barely moved between press and release.</p>"""),

    TourStep(
        key="click", title="2 · A click selects the copy under the cursor; a "
                           "curated row selects the residue in all three",
        structure="8YEZ", style="cartoon", color_by="domain",
        # Nothing is pre-selected here on purpose: the question below asks
        # the reader to select the beam, and a step that had already done it
        # would mark every reader correct for arriving.
        try_this="Open [[Annotate ▸ Domains]] and click the Beam row, or "
                 "click an atom of the long stalk that runs out to the blade.",
        check=Check(
            key="beam", kind="pick", reads="selected_residues", expect="Beam",
            where="[[Annotate ▸ Domains]]",
            ask="Select a residue of the beam — from the curated rows or by "
                "clicking one in the 3-D view — then press Check.",
            because="The beam is human 1305–1370, with its coiled coil "
                    "1339–1370 inside it. A click means one atom, so it "
                    "selects that protomer's copy alone; a curated row means "
                    "a residue number, which is all three copies at once."),
        body="""
<p><b>The two ways of selecting mean different things, and the viewer
keeps them apart.</b> What you select turns gold.</p>
<ul>
<li><b>Clicking an atom</b> names it in the status line &mdash; chain,
residue, domain, any variant there &mdash; and marks that copy.</li>
<li><b>A curated row</b> selects a residue <i>number</i>, so all three
copies are marked.</li>
<li><b>Ctrl-click</b> adds to the selection, and clicking the same atom
again takes it out.</li>
</ul>
<p>A selection can be kept as a named group, drawn its own way, in
[[Annotate ▸ Selections]].</p>"""),

    TourStep(
        key="colour", title="3 · Colour by chain separates the three copies; "
                            "colour by domain separates the 21 parts",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        try_this="In [[Structure ▸ Model]], set Colour by to Chain, then try "
                 "Domain and B-factor.",
        check=Check(
            key="chain", kind="do", reads="color_by", expect="chain",
            where="[[Structure ▸ Model]]",
            ask="Colour the model by chain, then press Check.",
            because="Colouring answers a question rather than decorating: "
                    "chain shows that the channel is three identical copies, "
                    "domain shows which part does what, and pLDDT shows how "
                    "much of a part-predicted model is prediction. A "
                    "cryo-EM B-factor is not a pLDDT and the viewer will not "
                    "colour one as the other."),
        body="""
<p><b>Each colouring answers one question about the model, so the
picture is part of the argument rather than decoration.</b></p>
<ul>
<li><b>Chain</b> &mdash; the three protomers, one colour each.</li>
<li><b>Domain</b> &mdash; the curated parts, each with its own
provenance.</li>
<li><b>B-factor</b>, <b>pLDDT</b>, <b>secondary structure</b>,
<b>element</b> &mdash; what the file itself carries.</li>
<li><b>Computed value</b> &mdash; whatever the last measurement
produced.</li>
</ul>
<p>The key in the corner of the 3-D view says what the current scheme
means; the shapes themselves are chosen in [[Structure ▸ Rendering]].
</p>"""),

    TourStep(
        key="measure", title="4 · Picking is armed on purpose, because a "
                             "click already means “tell me about this”",
        structure="8YEZ", style="cartoon", color_by="domain",
        try_this="Open [[Measure ▸ Distances and angles]], press Start "
                 "picking, and click two atoms.",
        check=Check(
            key="distance", kind="do", reads="n_measurements",
            where="[[Measure ▸ Distances and angles]]",
            ask="Measure one distance — two clicked atoms — then press "
                "Check.",
            because="Measuring needs arming because clicks already mean "
                    "“tell me about this residue”, and a tool that silently "
                    "ate them would break inspection. Two atoms give a "
                    "distance, three an angle, four a dihedral; the standing "
                    "regression case is the C2411–C2415 disulfide, which has "
                    "to come out at 2.04 Å."),
        body="""
<p><b>A measurement in this viewer is made of atoms you chose, and it
says which ones.</b></p>
<ol>
<li>Choose <b>distance</b>, <b>angle</b> or <b>dihedral</b>.</li>
<li>Press <b>Start picking</b>. The button says <i>Picking — click
atoms</i> while it is armed.</li>
<li>Click the atoms. Each appears in the table at once, in blue, with
how many are still to go.</li>
<li>On the last one the row resolves to a value and its unit.</li>
</ol>
<p>Measurements stack up in the table and export to CSV, each carrying
the atoms it was taken between.</p>"""),

    TourStep(
        key="pore", title="5 · The pore is measured as a radius along the "
                         "axis, and a wide pore can still be shut",
        structure="8YEZ", style="cartoon", color_by="domain",
        run="pore", measure=_pore, show=("pore_surface",),
        cites=("pore.ion_radius", "hydration.closed_cutoff"),
        try_this="Open [[Measure ▸ Pore profile]] and press Compute pore "
                 "profile; the narrowest radius is printed under this step.",
        check=Check(
            key="bottleneck", kind="read", reads="pore_bottleneck", unit="Å",
            # Interface slack for a typed answer, in the unit the reader
            # types: 0.1 Å is narrower than the 0.15 nm water radius the
            # verdict turns on, so a reader cannot pass by rounding to the
            # wrong side of it. Not a measured quantity.
            tolerance=0.1, where="[[Measure ▸ Pore profile]]",
            ask="Read the narrowest radius off the line under this step and "
                "type it, in Å.",
            because="Radius alone separates conducting from non-conducting "
                    "pores at AUROC 0.59 and radius with hydrophobicity at "
                    "0.91, so the verdict reports two ways to be shut: too "
                    "narrow for water at all, and wide enough but lined so "
                    "that water leaves. The red spheres on the drawn surface "
                    "mark where an ion does not fit."),
        body="""
<p><b>The pore profile is the radius of the largest sphere that fits at
each height along the conduction axis</b>, and the surface drawn on the
model is made of those very spheres.</p>
<ul>
<li><b>Red</b> &mdash; an ion does not fit. <b>Blue</b> &mdash; wide
open.</li>
<li><b>The hydrophobicity trace beside it</b> is the other half of the
answer: a lining that pushes water out stops ions in a pore wide enough
to pass them.</li>
</ul>
<p>Click anywhere on the plot to select the residues lining the pore at
that height.</p>"""),
]

#: The whole tutorial: moving and measuring, then making things.
VIEWER = MOVING + MAKING
