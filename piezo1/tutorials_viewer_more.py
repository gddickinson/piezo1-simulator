"""**Learn the viewer, chapters 6–10**: comparing, drawing and your own file.

The second half of :mod:`piezo1.tutorials_viewer`, split from it to stay inside
the size limit and split where the subject changes: the first five chapters are
about reading what is already on screen, and these five are about putting
something of your own on it — a second entry, a label, a figure, a file from
your disk — and then finding whatever this tutorial did not cover.

Each chapter keeps the same contract: one control, named as a marker the prose
guard resolves, and one :class:`piezo1.learn_checks.Check` that reads the state
that control changes.
"""

from __future__ import annotations

from .learn_checks import Check
from .tour import Results, TourStep

__all__ = ["MAKING"]


def _registered(results: Results) -> str:
    """How much of the viewer there is to find, counted from the registry.

    Counted rather than stated: the number grows every round, and a tutorial
    that printed last round's count would be the fifth place it has to be
    updated. The registry is Qt-free, so this reads in the quick tier too.
    """
    from .ui.feature_map import FAMILIES, FEATURES, GROUPS
    from .glossary import TERMS

    return (f"<b>{len(FEATURES)}</b> controls are registered across "
            f"{len(GROUPS)} groups, plus {len(FAMILIES)} families built from "
            f"whatever is loaded, and <b>{len(TERMS)}</b> terms have a "
            f"glossary sentence. Ctrl+F searches all of the first by name; "
            f"hovering a term anywhere in this panel gives the second.")


MAKING = [
    TourStep(
        key="compare", title="6 · A superposition reports one RMSD, and it "
                             "means nothing without the residues it covers",
        structure="7WLT", style="cartoon", color_by="domain",
        try_this="Open [[Compare ▸ Superpose a structure]], choose a second "
                 "entry and press Superpose.",
        check=Check(
            key="rmsd", kind="do", reads="overlay_rmsd",
            where="[[Compare ▸ Superpose a structure]]",
            ask="Superpose a second entry on this one, then press Check.",
            because="Matching two entries by residue number is only valid "
                    "when the numbering corresponds: mouse Piezo1 residue "
                    "1500 is not mouse Piezo2 residue 1500, and matching by "
                    "number there gives a confident 47.9 Å. Fitting 7WLT to "
                    "PIEZO2's 6KG7 by shape alone instead gives 905 residues "
                    "at 1.91 Å, TM 0.65 — which is why the count of aligned "
                    "residues is reported beside every RMSD."),
        body="""
<p><b>Two structures can be put in one frame in four ways, and they are
not equally safe.</b></p>
<ul>
<li><b>By residue number</b> &mdash; exact, and refused across species,
where numbering does not correspond.</li>
<li><b>On the pore module</b> &mdash; corresponded through a sequence
alignment, then the blades measured.</li>
<li><b>By shape alone</b> &mdash; no numbers, no sequence; reported
with a TM-score as well as an RMSD.</li>
<li><b>Side by side</b> &mdash; several entries in one frame: display,
not measurement.</li>
</ul>
<p>Whatever else is on screen, every analysis runs on the primary
structure.</p>"""),

    TourStep(
        key="draw", title="7 · A label is anchored to a residue, so it "
                          "survives a turn and a change of entry",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight_group="hydrophobic gate",
        try_this="With the gate selected, open [[Annotate ▸ Labels]] and "
                 "label the selection.",
        check=Check(
            key="label", kind="do", reads="n_labels",
            where="[[Annotate ▸ Labels]]",
            ask="Put one label on the structure, then press Check.",
            because="A label pinned to the screen is wrong as soon as you "
                    "turn the model, and one pinned to raw coordinates is "
                    "wrong as soon as you load another entry. These anchor "
                    "to a residue — optionally to one atom of it — so the "
                    "text follows its side chain, and is dropped quietly "
                    "when an entry has no such residue."),
        body="""
<p><b>Everything this viewer draws on the structure can be taken off
again in one press</b>, which is what makes drawing on it safe.</p>
<ul>
<li><b>Labels</b> &mdash; text on a leader line, anchored to a residue,
named in the literature's own form (F2494).</li>
<li><b>Marks</b> &mdash; size bars, dashed membrane curves, boxes,
ellipses, arrows and corner captions, from [[Annotate ▸ Figure]].</li>
<li><b>Remove everything drawn</b> &mdash; one entry in the Structure
group takes off every drawing at once and keeps the labels,
measurements and results.</li>
</ul>"""),

    TourStep(
        key="figure", title="8 · Figure mode changes the page and the shapes, "
                           "and not one measured value",
        structure="8YEZ", style="cartoon", color_by="domain",
        try_this="In [[Annotate ▸ Figure]], press the figure-mode button, "
                 "then put it back.",
        check=Check(
            key="paper", kind="do", reads="preset", expect="paper",
            where="[[Annotate ▸ Figure]]",
            ask="Turn figure mode on, then press Check.",
            because="Figure mode sets a white page, coiled helices with flat "
                    "arrows, matte shading and black labels — the drawing "
                    "conventions a journal prints. It changes how the model "
                    "is drawn and nothing that was measured, which is why it "
                    "is safe to leave on while you work."),
        body="""
<p><b>A publishable panel is built from the selection, in the viewer,
with its provenance intact.</b></p>
<ul>
<li><b>The white page</b> &mdash; background, shapes and shading a
journal expects.</li>
<li><b>The selection as a panel</b> &mdash; coloured, side chains as
sticks with oxygens red and nitrogens blue, everything else ghosted
pale grey, each residue named.</li>
<li><b>The marks a figure carries</b> &mdash; a scale bar with end
caps, a rotation mark, a colour bar with its numbers.</li>
</ul>
<p>Any panel built from a model rather than an experiment says so on
the picture.</p>"""),

    TourStep(
        key="own", title="9 · An opened file is read in its own numbering, "
                        "measured from the file rather than assumed",
        structure="8YEZ", style="cartoon", color_by="domain",
        try_this="Press Ctrl+O (File ▸ Open structure…) and open an mmCIF or "
                 "PDB file of your own, or Ctrl+Shift+O to fetch any entry by "
                 "its four-character code.",
        check=Check(
            key="opened", kind="do", reads="own_file",
            where="[[Structure ▸ Model]]",
            ask="Open a structure file of your own, or fetch any entry by "
                "code, then press Check.",
            because="Which numbering a file uses is measured from its own "
                    "residue names scored against every reference sequence, "
                    "not inherited from whatever was loaded before it, and "
                    "the status line says which it came out as. A structure "
                    "this project holds no annotation for is drawn with "
                    "every annotation refused rather than mislabelled."),
        body="""
<p><b>Your own coordinates get the same treatment as the catalogued
ones, minus the curation this project cannot have for them.</b></p>
<ul>
<li><b>Open structure</b> &mdash; any mmCIF or PDB file from disk.</li>
<li><b>Fetch a structure from the PDB</b> &mdash; any RCSB entry by
code, read as an opened file rather than as a catalogued PIEZO
entry.</li>
<li><b>Completeness</b> applies to catalogued entries only: an opened
file has no registry row to rebuild from, and is shown as
deposited.</li>
</ul>
"""),

    TourStep(
        key="rest", title="10 · Every control is findable by name, and every "
                         "term has one sentence",
        structure="8YEZ", style="cartoon", color_by="domain", fill="full",
        measure=_registered,
        try_this="Open [[Learn ▸ Glossary]] and press Show me on a word you "
                 "do not use every day.",
        check=Check(
            key="glossary", kind="do", reads="glossary_open",
            where="[[Learn ▸ Glossary]]",
            ask="Open the glossary, then press Check.",
            because="Each glossary term carries one plain sentence and a "
                    "Show me that marks the thing on the model, draws it, or "
                    "takes you to the control that measures it — so a word "
                    "you do not know costs a hover rather than a search."),
        body="""
<p><b>This tutorial covered ten controls; the viewer has many more, and
none of them is hidden.</b></p>
<ul>
<li><b>Ctrl+F</b> &mdash; find any control by name, by what it does or
by the word the literature uses. A residue number typed there selects
it.</li>
<li><b>[[Learn ▸ Glossary]]</b> &mdash; one sentence per term, with a
Show me for each.</li>
<li><b>[[Learn ▸ Where to start]]</b> &mdash; the four doors this
viewer opens with.</li>
<li><b>[[Learn ▸ Feature guide]]</b> (F1) &mdash; what each part is
for, and what its results must not be read as.</li>
</ul>"""),
]
