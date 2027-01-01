"""Wu et al. 2026, a review, read with the structures it describes.

*Piezo1 channel: structure, mechanogating mechanism, functions, diseases and
therapeutic strategy*, Molecular Biomedicine 7:144 (open access, CC BY).

A review's figures are drawings rather than data, so almost nothing here is a
"reproduction". What the viewer adds is the other half of the reading: when
the review says the gate opens, or that a mutation causes disease, or that a
compound acts on the blade, you can put the structure it is talking about on
screen and see what is and is not known. The review's own Figure 1a is PDB
8YEZ, which is in this catalogue, so that one panel is exact.

The explanatory scenes at the end are not panels of the paper. They are the
questions a reader has while reading it: where do the drugs act, why does a
bilayer-acting compound have no pose, and what would docking settle.
"""

from __future__ import annotations

from ..render.viewpoints import axis_view
from . import wu2026_measures as W
from .base import Paper, PaperFigure, Scene

__all__ = ["WU2026"]

ENTRY = "8YEZ"

FIGURES = (
    PaperFigure(
        key="1a", panel="wu2026.1a", label="Figure 1a", status="recreated",
        title="The review's structure panel is 8YEZ, and so is this",
        shows="The structure of human Piezo1, rendered by the RCSB from "
              "PDB 8YEZ.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="chain",
                    orientation=axis_view("extracellular", distance=520.0),
                    fidelity=(
                        "The camera looks down the three-fold axis from "
                        "the extracellular side, which is where the "
                        "canonical frame puts +z — computed from the "
                        "coordinates, not matched by eye. That is the "
                        "review's left-hand panel. Its middle and "
                        "right-hand panels are the same model from the "
                        "side and from the cytosol. Colour and zoom are "
                        "this viewer's, not the RCSB's."),
                    try_this="Set Completeness to the full-length model and "
                             "watch the blade tips appear: they are AlphaFold's "
                             "prediction, and the review's picture leaves "
                             "them out."),
        measure=W.architecture,
        body="""
<p>This is the one panel of the review that is a structure rather than a
drawing, and it is an entry this project already holds — so the picture in
the paper and the model on screen are the same coordinates.</p>
<p>Everything else in the review is written about structures; this is the one
you can turn.</p>"""),
    PaperFigure(
        key="1b", panel="wu2026.1b", label="Figure 1b", status="analogue",
        title="38 transmembrane helices per subunit, counted not drawn",
        shows="A 38-transmembrane topology model of a single Piezo1 subunit.",
        scene=Scene(structure=ENTRY, style="cartoon",
                    color_by="hydrophobicity",
                    try_this="Ctrl+Shift+T opens the topology diagram, where "
                             "each four-helix repeat can be boxed and "
                             "selected on the model."),
        measure=W.topology,
        body="""
<p>Thirty-eight helices crossing the membrane in one subunit, 114 in the
trimer, is what makes PIEZO1 strange: most of the protein is membrane.</p>
<p>A topology diagram is a drawing of connectivity, so the viewer's version
is a different object from the review's — but the count behind it is checked
against the curated domain table.</p>"""),
    PaperFigure(
        key="2", panel="wu2026.2", label="Figure 2", status="analogue",
        title="Closed and open are solved; inactivated is not",
        shows="The gating cycle: closed, open and inactivated states, with "
              "the blades flattening and the inner helix compressing.",
        scene=Scene(structure="7WLT", style="cartoon", color_by="domain",
                    run="dome", show=("dome_surface", "morph"),
                    try_this="Let the morph run, then load 8IXO for the "
                             "intermediate state the morph interpolates "
                             "past."),
        measure=W.states,
        body="""
<p>The review's cycle has three states, and the structural evidence for them
is uneven: two are deposited coordinates and one is a kinetic description of
a current that decays.</p>
<p>The morph shown here interpolates between two experiments. It is not a
trajectory, and the frames in between are not states anybody has
observed.</p>"""),
    PaperFigure(
        key="3", panel="wu2026.3", label="Figure 3", status="not_recreatable",
        title="Where Piezo1 acts in the body",
        shows="A summary of physiological and cellular functions across "
              "tissues: vascular, musculoskeletal, neural, sensory, immune "
              "and cell-volume regulation.",
        reason="a physiological summary across tissues and cell types. "
               "Nothing in a coordinate file carries it, and a structure "
               "viewer that drew a kidney would be lying about its sources",
        needs=("the literature the review cites",)),
    PaperFigure(
        key="4", panel="wu2026.4", label="Figure 4", status="recreated",
        title="The review's disease variants, placed on the model",
        shows="Mutations and dysregulation of Piezo1 in genetic, "
              "cardiovascular, infectious, autoimmune and malignant disease.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    highlight=(2456, 2488), zoom=True, isolate=14.0,
                    try_this="Open [[Annotate ▸ Variants]] and filter by "
                             "classification: every entry names its paper."),
        measure=W.disease,
        body="""
<p>The review's worked examples are R2456H and R2488Q, both from dehydrated
hereditary stomatocytosis, both gain of function.</p>
<p>Putting them on the model answers the question the review's figure cannot:
what is next to them. R2456 reaches across to the neighbouring subunit, which
is a mechanical story rather than a pore-blocking one.</p>"""),
    PaperFigure(
        key="pharm", label="Added here", status="explanatory",
        title="Where each modulator is proposed to act, and on what evidence",
        shows="Not a panel: the review's pharmacology table, read against "
              "what the structures actually show.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    highlight_group="Yoda1", zoom=True, isolate=14.0,
                    try_this="[[Structure ▸ Candidate drug sites]] marks the cavities "
                             "this project scored, each with its evidence."),
        measure=W.pharmacology,
        body="""
<p>The review tabulates agonists and antagonists with their potencies, and
that table is solid: those numbers are measured currents.</p>
<p>The structural half is much weaker, and the gap matters for anyone
planning a binding experiment: a potency says a compound acts, not where.</p>"""),
    PaperFigure(
        key="bilayer", label="Added here", status="explanatory",
        title="A drug can act on PIEZO1 without touching it",
        shows="Not a panel: why GsMTx4, margaric acid and the other "
              "bilayer-acting compounds in the review's table have no pose "
              "to draw.",
        scene=Scene(structure="7WLT", style="cartoon",
                    color_by="hydrophobicity", show=("micelle",),
                    try_this="Turn the model side-on: the band of grease is "
                             "the target for this class of compound."),
        measure=W.bilayer,
        body="""
<p>PIEZO1 is gated by the membrane, so anything that changes the membrane
changes the channel. That is a mechanism of action with no binding site in
it.</p>
<p>It is also the reason a docking campaign cannot cover this pharmacology:
half the compounds in the review's table do not have a pocket to be docked
into.</p>"""),
    PaperFigure(
        key="dock", label="Added here", status="explanatory",
        title="What an in-silico screen against PIEZO1 would be worth",
        shows="Not a panel: the review's hope for AI-driven drug discovery, "
              "measured against what this target can currently support.",
        scene=Scene(structure=ENTRY, style="cartoon", color_by="domain",
                    run="pockets", show=("pockets",),
                    try_this="Compare the cavities found here with the "
                             "proposed Yoda1 site: they are not the same "
                             "list."),
        measure=W.screening,
        body="""
<p>The review closes on AI-driven discovery and better delivery. The
structural prerequisite for either is a site you can trust.</p>
<p>This project's position, recorded in its own calibration module: the
docking instrument works — 0.37 Å redocking benzamidine into trypsin — and
the target is uncalibrated, because no PIEZO structure anywhere resolves a
bound small-molecule modulator. A screen would rank compounds against a site
nobody has seen occupied.</p>"""),
)

WU2026 = Paper(
    key="wu2026",
    title="Piezo1 channel: structure, mechanogating mechanism, functions, "
          "diseases and therapeutic strategy",
    authors="Wu Q, Hu Y, Wang Y, Zhu F, Xu Q, Xu L, Xu J, Xu T",
    journal="Molecular Biomedicine 7:144",
    year=2026,
    doi="10.1186/s43556-026-00549-7",
    pmid="42616243",
    entries=(ENTRY,),
    numbering="human",
    note="A review, so its figures are drawings. Read it here for the "
         "structures behind its claims — and for the three places where the "
         "drawing is ahead of the evidence: the inactivated state, the "
         "binding sites, and what a docking score would settle.",
    figures=FIGURES,
)
