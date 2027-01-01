"""The in-application help text.

Kept as data in its own module so the dialog stays a widget and the text stays
reviewable. Every scientific claim here carries the same provenance the rest of
the project demands: where the number came from, and what it does not mean.
"""

from __future__ import annotations

from .help_topics_physics import PHYSICS
from .help_topics_tags import TAGS_AND_CURRENT
from .help_topics_assistant import ASSISTANT
from .help_topics_paper import PAPER
from .help_topics_family import FAMILY
from .help_topics_explore import EXPLORE
from .help_topics_views import VIEWS
from .theme import ink

__all__ = ["TOPICS", "DOC_LINKS", "SHORTCUTS", "topic_html"]

#: Documents shipped with the project, opened in the system viewer.
DOC_LINKS = [
    ("What was established", "docs/CONCLUSION.md",
     "The one page: what this project showed, and what it could not"),
    ("README.md", "README.md", "Overview, install, and the headline results"),
    ("Scientific basis", "docs/SCIENCE.md",
     "Every parameter, its source, and the open gaps"),
    ("Navigation map", "INTERFACE.md",
     "What each module contains and how they connect"),
    ("Headless API", "docs/NOTEBOOK.md",
     "Driving the engine from a notebook, with the traps listed"),
    ("Pre-registration", "docs/PREREGISTRATION.md",
     "The frozen hypothesis for the blind variant test"),
    ("Validation result", "docs/VALIDATION.md",
     "The Round 7 null result, reported in the pre-registered order"),
    ("Negative-result protocol", "docs/NEGATIVE_RESULT_PROTOCOL.md",
     "Standing policy on power, multiplicity and what a null may claim"),
    ("Bibliography", "docs/REFERENCES.md", "All 60 verified references"),
    ("Session log", "SESSION_LOG.md", "What was done each round, and why"),
    ("Roadmap", "ROADMAP.md", "What is still open — 12 items across six rounds"),
    ("Completed rounds", "docs/ROADMAP_COMPLETED.md",
     "The result of every finished round, 75 of them"),
]

#: Every binding the application has. The list is complete rather than
#: representative, and a test enforces that: `test_ui_controls` fails if a menu
#: action carries a shortcut this does not mention, or if a key the viewport
#: handles is missing. Four bindings were undocumented until that check existed
#: — middle-drag, right-drag, O and the +/- pair.
SHORTCUTS = [
    # Mouse — the viewport
    ("Drag", "Rotate the model"),
    ("Shift + drag", "Pan"),
    ("Middle-drag", "Pan"),
    ("Right-click", "Open the context menu: select this residue, this chain "
                    "or all three copies, add it to a measurement, centre on "
                    "it, copy its label — plus representation, colouring and "
                    "the view toggles"),
    ("Right-drag", "Zoom — dragging never opens the menu"),
    ("Wheel", "Zoom"),
    ("Click an atom", "Identify it and mark it in gold — chain, residue, "
                      "domain, any annotation. Dragging to rotate never picks, "
                      "however the drag ends. Press Start picking in the "
                      "[[Measure ▸ Distances and angles]] section to measure "
                      "between clicks instead"),
    # Keys — the viewport, which must have focus (click it once)
    ("R", "Reset the camera to frame the model"),
    ("O", "Switch between perspective and orthographic projection"),
    ("Space", "Toggle spin"),
    ("+ / -", "Grow or shrink the drawn atoms"),
    # Menu shortcuts
    ("Ctrl+O", "Open a structure file"),
    ("Ctrl+Z", "Undo the last mark you made — selection, label, measurement"),
    ("Ctrl+Shift+Z", "Redo it"),
    ("Ctrl+Shift+O", "Fetch any PDB entry by its four-character code"),
    ("Ctrl+Right / Ctrl+Left",
     "Next / previous frame of a simulation you loaded"),
    ("Ctrl+S / Ctrl+L", "Save / load a session"),
    ("Ctrl+E", "Export an analysis report"),
    ("Ctrl+Shift+S", "Sequence window"),
    ("Ctrl+Shift+K", "Ask Claude — through Claude Code on this machine or "
                     "the Anthropic API with your own key"),
    ("Ctrl+Shift+P", "Read a paper in 3-D — a paper's figures, rebuilt"),
    ("Ctrl+Shift+T", "Topology diagram — Figure 3 for this entry"),
    ("Ctrl+I", "Isolate the highlighted residues — the site alone, its "
               "neighbours within 12 Å as a faint backbone, the rest hidden"),
    ("Ctrl+D", "Display options — what the overlay shows"),
    ("Ctrl+P", "Parameters — every registered number, with its source"),
    ("Ctrl+R", "Reset the panel layout"),
    ("Ctrl+F", "Find anything: every feature by name, with where it lives"),
    ("F11", "Presentation mode (full screen)"),
    ("F1", "This help"),
    ("F2", "Start the chosen tutorial"),
    ("Ctrl+Q", "Quit"),
]

_MODEL = """
<h2>Structure</h2>
<p>Chooses which structure is loaded and how it is drawn.</p>

<h3>Structure</h3>
<p><b>Four filters narrow the catalogue</b> — protein, species, state and
gating — and each box lists the values the records actually take, so a new
entry appears in it without anyone remembering to add it. The count underneath
says how much is hidden.</p>
<p><b>Protein</b> is the one worth knowing about: the catalogue contains one
PIEZO2 entry, <b>6KG7</b>, and it is filed as <i>mouse</i> like fifteen other
entries, so before this it was reachable only by knowing which one it was. It
is identified by measurement — each file's own residue names scored against
every reference sequence — not by a curated label. <b>Gating</b> is the other
useful one: every deposited human entry is closed, and 11ZC is the only
possibly-open structure in the set.</p>
<p>Filters never hide a structure something else asked for by name: opening one
with <tt>--structure</tt>, restoring a session or starting a morph clears
whatever filter was in the way rather than silently leaving the previous model
on screen.</p>
<p>Twenty-eight deposited PIEZO structures, plus seven AlphaFold models. Each entry states its <b>gating
state</b>, resolution, the residue range actually resolved, its <b>numbering
species</b>, bound ligands and the paper it came from. That matters more than it
looks: most functional literature uses <i>mouse</i> numbering and most disease
variants use <i>human</i>, and the offset between them is <b>not constant</b> —
it varies from 0 to +26 across twelve blocks. The application converts through a
real alignment, never by adding a constant.</p>

<h3>Representation</h3>
<ul>
<li><b>Cartoon</b> — secondary structure ribbons. Helices and strands are
assigned from C-alpha geometry (P-SEA), because most of these entries are
C-alpha traces without the backbone atoms DSSP needs.</li>
<li><b>Spheres</b> — every atom at its van der Waals radius.</li>
<li><b>Balls</b> — the same atoms drawn small, so the shape of the chain shows
through.</li>
<li><b>Sticks</b> — bonds only, no atom spheres. The clearest view of a side
chain's geometry.</li>
<li><b>Ball and stick</b> — both, the usual chemical drawing.</li>
<li><b>Backbone</b> — a fast trace for orientation on a 120,000-atom trimer.</li>
</ul>
<p>The four atomic styles are ray-cast impostors: each atom is a screen-space quad whose
fragment shader solves the ray–sphere intersection, so the spheres are
mathematically exact at any zoom rather than tessellated. <b>The bonds were never
drawn at all.</b> The cylinder shader had a sign error that negated
both roots of its quadratic, putting every near hit behind the eye, and the
depth guard then discarded the fragment — so <i>Ball and stick</i> drew balls
only, and the HaloTag linker seam drew nothing at all, for the whole life of
the renderer. This help page listed sticks as available throughout. A test now
renders each style to a framebuffer and counts lit pixels, which is the only
check that would have caught it.</p>

<h3>Colour by</h3>
<ul>
<li><b>Domain</b> — the 17 architectural domains, each with its provenance
(UniProt, derived by rule, or literature).</li>
<li><b>Chain</b> — the three protomers.</li>
<li><b>Secondary structure</b>, <b>B-factor</b>, <b>pLDDT</b> (AlphaFold
confidence), <b>element</b>.</li>
<li><b>Computed value</b> — whatever [[Measure ▸ Pore profile]] last produced.</li>
</ul>
"""

_ANNOTATION = """
<h2>Annotate</h2>
<p>Curated knowledge mapped onto the structure. Selecting anything highlights it
in the viewport and explains it, with the PMID.</p>

<h3>Domains</h3>
<p>17 domains with ranges in both numbering systems. Each carries a
<b>confidence</b> and a source; boundaries we could not verify are labelled
rather than quietly rounded.</p>

<h3>Sites</h3>
<p>37 residues in 11 functional groups — the hydrophobic gate, the selectivity
glutamates, the CTD constrictions, the Yoda1 pocket, the PIP2 cluster, the basic
patches. Every one was verified against the UniProt sequence when the resource
was built.</p>

<h3>Variants</h3>
<p>68 curated variants, each with its wild-type residue checked against Q92508,
its phenotype classification, and which deposited structures resolve it. The
<b>classification</b> field distinguishes gain-of-function (22),
loss-of-function (17), engineered mutations (15), variants of uncertain
significance (8) and blood-group antigens (6). Many variants are
<i>not resolved</i> in any structure — the panel says so rather than showing
nothing.</p>
"""

_ANALYSIS = """
<h2>Measure</h2>

<h3>Pore</h3>
<p>The radius of the largest sphere that fits at each height along the
conduction axis, with the probe tethered near the axis. Without that leash the
clearance function has no interior maximum and the answer escapes to ~6000 Å —
a true maximum, and useless.</p>
<p>The <b>hydrophobicity trace</b> drawn against it is the point. Radius alone
predicts the conductive state at <b>AUROC 0.59</b>; radius combined with
hydrophobicity reaches <b>0.91</b> (Rao et al. 2019). A pore can be wide enough
for a hydrated ion and still block, because a hydrophobic neck expels liquid
water.</p>
<p>The verdict separates two independent ways to be shut:</p>
<ul>
<li><b>Sterically occluded</b> — narrower than a water molecule (0.15 nm).</li>
<li><b>Hydrophobic gate</b> — wide enough, but the lining would dewet.</li>
</ul>
<p>They are reported separately because PIEZO1 has structures that are one and
not the other: 7WLU is sterically shut with a hydrophilic lining.</p>
<p>The score adds up every subunit's copy of each residue that faces the pore, as
the published method does, and calls the pore closed above 0.55.</p>
<p>Click anywhere on the plot to select the residues lining the pore there.</p>

<h3>Pockets</h3>
<p>Delaunay alpha-sphere detection — the fpocket construction, reimplemented in
numpy — with a burial filter. Without that filter the largest "pocket"
percolates over the entire surface and comes out at 408,000 Å&sup3; across 601
residues. Volumes are Monte-Carlo <i>unions</i>, not sums of overlapping
spheres.</p>

<h3>Conservation</h3>
<p>Per-residue Shannon entropy over vertebrate PIEZO1 orthologs, one sequence
per species, anchored on the human reference. Positions where fewer than 70% of
orthologs align are dropped: their value measures the alignment rather than
selection pressure on the residue.</p>

<h3>Coupling to the gate (PRS)</h3>
<p>Perturbation response scanning — push each residue in turn, measure how much
the gate moves. Requires normal modes first. The anchor domain comes out as the
force-transmission hub, which agrees with the independent conservation result
and with the lever model from the literature.</p>
<p>Values are averaged over the three protomers, since the trimer is symmetric
and a per-protomer difference is numerical noise.</p>
"""

_MEASURE = """
<h2>Selecting and measuring</h2>

<h3>What a click does</h3>
<p>Clicking an atom in the 3-D view always does two things: it names the
residue in the status bar — with its domain, any annotated site, and any
variant reported there — and it <b>marks that residue in gold on the model</b>.
The mark is the copy you clicked, not all three protomers: a click means one
specific atom, where selecting a residue from the Annotations panel means the
residue number and therefore all three.</p>
<p>Rotating does not select. A click only registers if the mouse has barely
moved between press and release, so dragging to turn the structure will not
pick anything by accident, however the drag ends.</p>

<h3>Right-click — the context menu</h3>
<p>Right-clicking opens a menu for whatever is under the cursor. On a residue
it offers to select that copy, the same residue number in all three protomers,
or the whole chain; to add the atom to a measurement (<i>arming picking for
you</i>, so this is the short way in); to centre the view on it; and to copy its
label. Any variant reported at that residue is named. On empty background the
residue entries are simply absent.</p>
<p>Either way the menu carries <b>Representation</b>, <b>Colour by</b>, and the
view toggles — reset, spin, orthographic projection. Those drive [[Structure ▸ Model]]'s own controls rather than a second copy of them, so the panel and the
menu can never disagree about what is on screen.</p>
<p>Opening the menu selects nothing. It identifies the residue so the entries
can name it, and dismissing it leaves the model exactly as it was. Right-<i>drag</i>
still zooms and never opens the menu.</p>

<h3>Measuring — Measure ▸ Distances and angles</h3>
<p>Measuring needs picking to be <b>armed</b>, because clicks already mean
"tell me about this residue" and a measurement tool that silently consumed
them would break inspection. So:</p>
<ol>
<li>Choose <b>distance</b> (two atoms), <b>angle</b> (three) or
<b>dihedral</b> (four).</li>
<li>Press <b>Start picking</b>. The button changes to
<i>Picking — click atoms</i>.</li>
<li>Click the atoms in the 3-D view. Each one appears in the
<b>Selection</b> table straight away, in blue, with the number still to go —
and is marked in blue on the model.</li>
<li>On the last atom the row resolves to a value and units.</li>
</ol>
<p>Pressing the button again abandons any half-made selection. Selecting the
blue pending row and pressing <b>Delete</b> does the same without disarming;
selecting a completed row and pressing Delete removes that measurement.</p>
<p>Measurements accumulate in the table and export to CSV. The measurement
logic is deliberately free of Qt so it can be tested without a display; the
regression case is the C2411–C2415 disulfide, which must come out at
<b>2.04 Å</b>.</p>
"""

_HONESTY = """
<h2>What this application will not do</h2>
<p>The project's central claim — predicting gain- versus loss-of-function from
structure — <b>has been tested and did not work</b>, and that result is shipped
rather than hidden.</p>

<h3>The blind test</h3>
<p>A pre-registered comparison of an elastic-network ΔΔG against 25 phenotyped
variants returned <b>p = 0.234, Cliff's delta −0.083, AUROC 0.542</b>. The null
hypothesis was not rejected. The diagnostic is the useful part: <b>99.8% of the
predictor's variance is between-position</b>, meaning it reports <i>where a
residue sits</i> rather than <i>which substitution occurred</i>. All four R2456
substitutions score as "softening" although three are gain-of-function and one
is loss-of-function.</p>

<h3>What that null is entitled to claim</h3>
<p>With 16 gain- against 9 loss-of-function variants, the design reached 80%
power only at |Cliff's delta| ≥ 0.55 — beyond "large". Power at the observed
effect was <b>0.13</b>. So the result excludes a <i>large</i> mechanical effect
and says little about a small or medium one. Detecting a medium effect would
need about <b>98</b> phenotyped variants against the 25 available; the binding
constraint is data, not method.</p>

<h3>Numbers that have been corrected</h3>
<p>The linearised membrane footprint was reported at 622 nm² of excess area.
Solved without the small-slope approximation — which PIEZO1's 63° contact slope
badly violates — it is <b>179 nm²</b>. The earlier figure was 3.5× too large and
the conclusion drawn from it reversed. Both are left visible in the session log,
because the correction is the informative part.</p>

<h3>Provenance</h3>
<p>Every parameter in this application carries its source. Values that could not
be verified are labelled <tt>UNVERIFIED</tt> rather than rounded into
plausibility. Anything interpolated for visual purposes says so.</p>
"""

_GETTING_STARTED = """
<h2>Getting started</h2>
<ol>
<li>Pick a structure in [[Structure ▸ Model]]. <b>8YEZ</b> is the closed human
channel; <b>11ZC</b> is flattened and possibly open.</li>
<li>Drag to rotate. Press <b>R</b> to reframe, <b>space</b> to spin.</li>
<li>Click any atom to identify it.</li>
<li>In <b>[[Measure ▸ Dome and modes]]</b>, press <i>Measure dome</i> — you
should get about 9.7 nm for a curved structure.</li>
<li>In <b>[[Measure ▸ Pore profile]]</b>, press <i>Compute pore profile</i>. On 8YEZ the
bottleneck is 1.02 Å and the verdict is non-conductive.</li>
<li>Compute normal modes in <b>Measure</b>, then stay there to
scan coupling to the gate.</li>
</ol>

<h3>Panels</h3>
<p>The rail down the right-hand edge chooses which of the six groups the
panel shows, one at a time; inside a panel each section opens and closes by
its heading. <b>View ▸ Panels ▸ Open a second panel beside this one…</b>
keeps a second group on screen — an annotation beside a measurement. The
panel is a dock: drag its title bar to another edge, drag it out of the
window to float it, or close it and bring it back from <b>View ▸ Panels</b>.
<b>View ▸ Reset layout</b> (Ctrl+R) restores the arrangement the application
ships with. <b>Ctrl+F</b> finds any feature by name.</p>

<h3>If something is missing</h3>
<p>Structures, sequences and the hydrophobic-gating grid are downloaded, not
bundled. Run <tt>python -m piezo1.io.fetch</tt> once. Analyses degrade to
"unavailable" rather than failing when their data is absent.</p>
"""

#: Ordered so the list reads as a tour rather than an index.

_FRAMING = """
<h2>Compare: where a structure sits, and showing more than one</h2>

<h3>Structure alignment — Compare &rarr; Structure alignment</h3>
<p>Nothing about a PDB coordinate frame is canonical: across the twenty
downloaded entries, pairs sit <b>29–147 Å</b> apart before any alignment, which
is why loading one after another used to look like the molecule jumping.</p>
<ul>
<li><b>As deposited</b> — the file's own frame.</li>
<li><b>Canonical</b> — a frame defined by the structure's <i>own</i> three-fold
symmetry: axis vertical, cytosolic side down, centred. Needs no other structure,
so it works across species and for PIEZO2. This brings those same pairs to
<b>0.9–25 Å</b>, within about an angstrom of what a least-squares superposition
achieves — what is left is real conformational difference, not framing.</li>
<li><b>Superpose on the loaded structure</b> — least-squares onto the first
structure loaded. Needs a shared residue numbering, so it falls back to
canonical across species rather than aligning non-equivalent residues.</li>
</ul>

<h3>Showing several structures — Compare &rarr; Show multiple structures</h3>
<p><b>Off by default</b>, because two entries in the same frame sit on top of
each other and one left behind reads as extra density. With it on, loading keeps
the previous structure as a companion in its own colour, and [[Structure ▸ Model]]
lists what is drawn. Turning it off drops the extras.</p>
<p>This is <i>display</i>, not measurement. The overlay feature superposes one
nominated structure and reports an RMSD; this simply draws several. Every
analysis runs on the primary structure, whatever else is on screen.</p>
<p><b>This is how to see PIEZO1 and PIEZO2 together.</b> The shared frame is
each structure's own three-fold symmetry, so it needs no correspondence between
them and works across the paralogue.</p>
<p><b>For a measured comparison of two entries that number differently</b>,
the overlay has two modes that do not join on residue number — the modes that
do refuse the pair, and rightly: mouse Piezo1 residue 1500 is not mouse Piezo2
residue 1500, and matching by number gives a confident 47.9 Å.
<i>Fit on the pore module only</i> corresponds them through a sequence
alignment and then measures the blades. <i>Fit by shape alone</i> uses no
numbers and no sequence at all: combinatorial extension finds the
correspondence from the two C-alpha traces, and the result is reported with a
TM-score as well as an RMSD, because an RMSD alone does not say how much of
each chain was aligned — 7WLT against PIEZO2's 6KG7 gives <b>905 residues at
1.91 Å, TM 0.65</b>. The superposition is CE's rather than TM-align's own, so
the TM-score is a lower bound. Compare &rarr; PIEZO2 comparison answers the
same question in tabular form.</p>
"""


def _hazards_topic() -> str:
    """Built from the hazard register, so the guide cannot overstate the guards.

    Hand-written HTML here would be a second copy of `ui/hazards.py` and would
    drift from it the first time a guard changed.
    """
    from .hazards import HAZARDS

    rows = []
    for hazard in HAZARDS:
        rows.append(
            f"<li><b>{hazard.scenario}</b><br>"
            f"<i>What would be wrong:</i> {hazard.wrong}<br>"
            f"<i>What stops it ({hazard.status}):</i> {hazard.guard}</li>")
    return ("\n<h2>Ways to get a wrong number, and what stops them</h2>\n"
            "<p>Every analysis here can be run in a situation where its answer "
            "would not mean what it appears to. These are the ones known "
            "about, each with the mechanism that prevents or marks it. "
            "Anything not on this list has not been audited.</p>\n<ul>\n"
            + "\n".join(rows) + "\n</ul>\n")


_LEARN = """
<h2>Learn: thirteen tutorials, three worksheets, a glossary and a lesson
builder</h2>

<p>Everything that teaches rather than measures is in one menu. Each entry
below opens with what it is for, because they overlap: every tutorial and
both paper walk-throughs move the same camera and run the same analyses.</p>

<h3>Where to start — Learn &rarr; Where do I start?</h3>
<p>Four doors: meet the protein, learn the controls, bring your own data, or
go straight to the measurements. Each opens the part of this application that
answers it, so nobody has to guess which of the menus above is theirs.</p>

<h3>Guided investigations — Learn &rarr; Guided investigations</h3>
<p>A question, the steps in this viewer that answer it, and a worksheet
carrying your answer beside the one the application measured. A row stays
empty until you have run that measurement <b>on the entry the row is about</b>,
so a sheet comparing two structures cannot hold one structure twice. Every
sheet keeps at least one line the application will not answer at all. Saves as
Markdown to print, or CSV with the usual provenance header.</p>

<h3>Build a lesson — Learn &rarr; Build a lesson</h3>
<p>Your own order over the tutorials, their chapters, the investigations and
the glossary, each part with your note and your estimate in minutes. It runs
part by part in this window, prints as a handout and saves as one small file.
The file holds <b>references, not content</b>: a lesson taught next year
teaches next year's numbers, and one naming something a build does not have is
refused whole rather than opened with gaps.</p>

<h3>Glossary — Learn &rarr; Glossary</h3>
<p>Every term this application uses in one list, each with a plain sentence,
its source, and a button that shows you the thing on the model. Hovering a
glossary word in any prose here does the same.</p>

<h3>Tutorials — Learn &rarr; Tutorials (F2 starts the chosen one)</h3>
<p>Step-by-step packs, each a sequence of camera positions and measurements
with the number printed under the step. They are data, not code: a pack is a
<b>tutorial.json</b> folder under the tutorials directory, so a lab can write
its own and it appears in this menu beside the shipped ones. A pack that names
a control the viewer does not have still reads as prose, and the panel says
which name was wrong.</p>

<h3>Read a paper in 3-D — Learn &rarr; Read a paper in 3-D (Ctrl+Shift+P)</h3>
<p>A catalogued paper's figures, each with what it shows, whether this
application can rebuild it from deposited coordinates, and the reason where it
cannot. Of Saotome 2018's 24 catalogued panels, 10 are rebuilt and 8 need the
cryo-EM map this application does not read.</p>

<h3>The two figure replications — Learn &rarr; Liu 2025 / Guo &amp; MacKinnon 2017</h3>
<p>The same thing run to completion for one paper each, with the count of
panels reproduced printed in the menu tooltip rather than claimed here.</p>

<h3>Ask Claude — Learn &rarr; Ask Claude</h3>
<p>An assistant told which structure is loaded, how it is drawn and what the
viewer can do. It is not sent computed numbers or coordinates, and it cannot
change what is on screen. What is sent can be read before it is sent.</p>
"""

TOPICS: list[tuple[str, str]] = [
    ("Getting started", _GETTING_STARTED),
    # Named for the six task groups, which is what the rail, the menus and
    # the markers all use. They were named after panels that no longer exist.
    ("Structure", _MODEL),
    ("Annotate", _ANNOTATION),
    ("Measure — dome and modes", PHYSICS),
    ("Measure — pore, pockets and maps", _ANALYSIS),
    ("Measure — selecting atoms", _MEASURE),
    ("Compare", _FRAMING),
    ("Tags & ligands", TAGS_AND_CURRENT),
    ("Learn", _LEARN),
    ("Explore these findings", EXPLORE),
    ("Drawing what was measured", VIEWS),
    ("The PIEZO family census", FAMILY),
    ("Reproducing Guo & MacKinnon 2017", PAPER),
    ("Asking Claude", ASSISTANT),
    ("Limits and honesty", _HONESTY),
    ("Wrong numbers, and what stops them", _hazards_topic()),
]


def topic_html(title: str, body: str) -> str:
    """Wrap a topic in styling that matches the dark theme."""
    return f"""<html><head><style>
      body {{ color:{ink('body')}; font-size:13px; line-height:1.5; }}
      h2 {{ color:{ink('link')}; font-size:16px; margin-bottom:2px; }}
      h3 {{ color:{ink('strong')}; font-size:13px; margin-top:14px; margin-bottom:2px; }}
      b {{ color:{ink('strong')}; }}
      tt {{ color:{ink('warn')}; }}
      li {{ margin-bottom:4px; }}
    </style></head><body>{body}</body></html>"""
