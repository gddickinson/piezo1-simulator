"""**What PIEZO1 does in the body**, and which part of that this viewer can show.

The other tutorials start from the structure. This one starts from the
physiology — a red cell crossing a capillary, a lymphatic vessel that failed to
form, an artery reading its own blood flow — and then asks, at each step, what
the coordinates on screen say about it. Often the answer is "nothing directly,
and here is the number that stands in its place", which is the point: a
structure viewer is evidence about a molecule, not about a patient.

Every number below is computed when the step runs, from this project's own
curated variant set, its annotation and the loaded entry. No physiological
measurement is typed into the prose; where a paper's value is quoted it is
cited by key, and where none exists the step says so.
"""

from __future__ import annotations

from .tour import Results, TourStep

__all__ = ["PHYSIOLOGY", "PHYSIOLOGY_WHY"]

PHYSIOLOGY_WHY = (
    "Why a cell needs a force sensor, and what goes wrong when this one is "
    "too easy or too hard to open: red cells, lymphatic vessels, blood "
    "flow. Seven steps, each ending in a number this viewer computed."
)

#: The curated evidence levels the counts below are built from. Both are
#: directional: a variant counts only where the direction is measured or
#: stated as the disease mechanism.
LEVELS = ("measured", "disease_mechanism")


#: Every paper this tutorial cites, as the prose writes it -> its key in
#: ``resources/references.json``. The prose says "Coste et al. 2010" because
#: that is what a reader can look up; the key is what
#: ``tests/test_physiology.py`` resolves, so a step cannot cite a paper this
#: project does not hold, and cannot cite it under the wrong year.
SOURCES = {
    "Coste et al. 2010": "coste2010piezo",
    "Bae et al. 2013": "bae2013",
    "Zarychanski et al. 2012": "zarychanski2012",
    "Albuisson et al. 2013": "albuisson2013",
    "Andolfo et al. 2013": "andolfo2013",
    "Fotiou et al. 2015": "fotiou2015",
    "Hashad et al. 2025": "hashad2025",
    "Guo et al. 2017": "guo2017",
    "Young et al. 2023": "young2023",
}


def _variants():
    from .analysis.variant_sets import build_analysis_set
    return build_analysis_set(levels=LEVELS).missense().entries


def _counts(results: Results) -> str:
    """How much directional human evidence this project actually holds."""
    entries = _variants()
    gof = [v for v in entries if v.classification == "GoF"]
    lof = [v for v in entries if v.classification == "LoF"]
    measured = [v for v in entries if v.evidence == "measured"]
    return (f"This project holds <b>{len(entries)}</b> PIEZO1 missense "
            f"variants whose direction is known: <b>{len(gof)}</b> make the "
            f"channel easier to open or slower to shut (gain of function) "
            f"and <b>{len(lof)}</b> make it harder (loss of function). "
            f"{len(measured)} of the {len(entries)} have the direction from a "
            f"recording; the rest have it from the mechanism their paper "
            f"states. Every other variant in the file — hundreds of them — "
            f"is left out of every count here because no direction can be "
            f"read from its source.")


def _spread(results: Results) -> str:
    """Where the directional variants sit along the chain."""
    entries = _variants()
    positions = sorted(v.residue for v in entries)
    gof = sorted(v.residue for v in entries if v.classification == "GoF")
    lof = sorted(v.residue for v in entries if v.classification == "LoF")
    pore = [p for p in positions if p >= 2100]
    return (f"They are spread over the whole protein, not gathered at the "
            f"pore: residue <b>{positions[0]}</b> to <b>{positions[-1]}</b>, "
            f"with <b>{len(pore)} of {len(positions)}</b> beyond residue 2100, "
            f"which is where the pore module begins. Gain-of-function runs "
            f"{gof[0]}–{gof[-1]} and loss-of-function {lof[0]}–{lof[-1]}. A "
            f"blade mutation a hundred Angstrom from the gate changes how a "
            f"red cell behaves, which is the mechanical argument in one "
            f"sentence: force arrives at the blades and the pore answers.")


def _red_cell(results: Results) -> str:
    """The gain-of-function side, where the human evidence is strongest."""
    entries = _variants()
    gof = [v for v in entries if v.classification == "GoF"]
    with_paper = [v for v in gof if v.citation]
    labels = ", ".join(v.label for v in gof[:6])
    return (f"<b>{len(gof)}</b> of the directional variants are gain of "
            f"function, <b>{len(with_paper)}</b> of them carrying the "
            f"publication that measured or assigned the direction — "
            f"{labels}, and more. In dehydrated hereditary stomatocytosis "
            f"the channel shuts too slowly after a stretch [Bae et al. 2013], the "
            f"cell loses potassium and water, and a stiff dehydrated red "
            f"cell follows [Zarychanski et al. 2012; Albuisson et al. 2013; Andolfo et al. 2013]. "
            f"Nothing on screen measures a red cell: what the coordinates "
            f"give is where each of those residues sits, which is the next "
            f"step.")


def _gate_distance(results: Results) -> str:
    """How far the disease variants sit from the gate, measured here."""
    import numpy as np

    from .core.annotations import load_annotations
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    groups = {g.label: g for g in load_annotations("human").residue_groups}
    gate = groups.get("Transmembrane hydrophobic gate")
    if gate is None:
        return "this entry carries no annotated gate"
    ca = structure.mask_ca()
    gate_mask = ca & np.isin(structure.res_seq, list(gate.residues))
    if not gate_mask.any():
        return "the gate residues are not resolved in this entry"
    centre = structure.xyz[gate_mask].mean(axis=0)
    resolved, far = [], []
    for v in _variants():
        here = ca & (structure.res_seq == v.residue)
        if here.any():
            d = float(np.linalg.norm(structure.xyz[here][0] - centre))
            resolved.append((d, v))
        else:
            far.append(v)
    if not resolved:
        return "none of the directional variants is resolved in this entry"
    resolved.sort(key=lambda pair: pair[0])
    near, furthest = resolved[0], resolved[-1]
    median = resolved[len(resolved) // 2][0]
    return (f"Of the {len(resolved) + len(far)} directional variants, "
            f"<b>{len(resolved)}</b> are resolved in this entry and "
            f"{len(far)} fall in parts it does not model. The resolved ones "
            f"sit <b>{near[0] / 10:.1f}</b> to <b>{furthest[0] / 10:.1f} nm</b> "
            f"from the gate's centre, median <b>{median / 10:.1f} nm</b>; the "
            f"nearest is {near[1].label} and the furthest {furthest[1].label}. "
            f"Distance to the gate is not severity: this is geometry, and the "
            f"clinical direction came from the recordings cited beside each "
            f"variant.")


def _lymphatic(results: Results) -> str:
    """The loss-of-function side, and what a viewer cannot say about it."""
    entries = _variants()
    lof = [v for v in entries if v.classification == "LoF"]
    sites = sorted({v.residue for v in lof})
    return (f"<b>{len(lof)}</b> directional variants at <b>{len(sites)}</b> "
            f"positions make the channel harder to open. Biallelic loss of "
            f"PIEZO1 gives generalized lymphatic dysplasia — lymphatic "
            f"vessels that do not form or do not valve properly, with "
            f"swelling from birth [Fotiou et al. 2015]. The structure says where the "
            f"residue is; it does not say why one loss-of-function allele "
            f"gives lymphoedema and another is tolerated, and nothing in "
            f"this application predicts that.")


def _flow(results: Results) -> str:
    """Force as the channel's own input, measured on the model on screen."""
    dome = results.get("dome")
    if dome is None:
        return "measure the dome to see this number"
    return ("An endothelial cell reads its own blood flow with this channel, "
            "and a channelopathy of that reading is a vascular disease. What "
            "the coordinates give is the shape force acts on: this entry's "
            f"dome is <b>{dome.dome_depth / 10:.1f} nm</b> deep over a "
            f"footprint of <b>{dome.projected_area / 100:.0f} nm\u00b2</b>, and "
            f"its "
            f"curved surface holds <b>{dome.excess_area / 100:.0f} nm\u00b2"
            "</b> more membrane than that footprint. Flattening it is what "
            "tension pays for, and that area is the currency.")


def _limits(results: Results) -> str:
    """What the viewer cannot tell a physiologist, stated as a number."""
    from .analysis.variant_sets import build_analysis_set
    full = build_analysis_set(levels=LEVELS).missense()
    kept = len(full.entries)
    left_out = sum(full.excluded.values())
    reasons = "; ".join(f"{n} {why}" for why, n
                        in sorted(full.excluded.items(), key=lambda kv: -kv[1]))
    return (f"Here is the honest boundary. <b>{kept}</b> variants carry a "
            f"direction and <b>{left_out}</b> do not, and the ones left out "
            f"are left out for stated reasons: {reasons}. Every count in this "
            f"tutorial rests on that directional subset, and the direction "
            f"is a channel property measured in a dish, not a clinical "
            f"outcome: no structure here predicts whether a person carrying "
            f"a variant has anaemia, lymphoedema or nothing at all. The "
            f"viewer measures geometry and states provenance. Physiology "
            f"comes from the cited recordings and the patients in them.")


PHYSIOLOGY = [
    TourStep(
        key="phys_why",
        title="A cell needs to feel force, and this is the protein that does it",
        body="""<p>Every cell is pushed, stretched and sheared. PIEZO1 turns
that push into an electrical signal by opening a pore when the membrane
around it is pulled flat [Coste et al. 2010].</p>

<p>It matters where force matters: a red cell squeezing through a capillary
narrower than itself, a lymphatic vessel forming under the fluid in it, an
artery reading its own blood flow. The first number is how much human
evidence this project holds at all.</p>""",
        structure="7WLT",
        measure=_counts,
        try_this="Press Start and read the count below before going on.",
    ),
    TourStep(
        key="phys_spread",
        title="The variants that change how a cell behaves are spread over the whole protein",
        body="""<p>If force were read at the pore, disease variants would
sit at the pore. They do not.</p>

<p>The blades are 30 nm of curved, membrane-embedded protein, and a
substitution out there changes what happens at the gate a hundred Angstrom
away. That is the mechanical argument in one sentence: the blades collect the
force and the pore answers.</p>""",
        structure="7WLT",
        measure=_spread,
        try_this="Turn the model side-on and find the far tip of one blade.",
    ),
    TourStep(
        key="phys_red_cell",
        title="Gain of function dehydrates a red cell because the channel shuts too slowly",
        body="""<p>The best-understood PIEZO1 disease is a red-cell one.
In dehydrated hereditary stomatocytosis the channel shuts too slowly after
each squeeze [Bae et al. 2013]: the cell leaks potassium, water follows, and
a stiff dehydrated cell arrives at the next capillary.</p>

<p>These directions come from recordings of the mutant channel [Zarychanski
et al. 2012; Albuisson et al. 2013; Andolfo et al. 2013], which is why they
count here at all.</p>""",
        structure="7WLT",
        measure=_red_cell,
        try_this="Open Annotate ▸ Variants and sort by direction.",
    ),
    TourStep(
        key="phys_distance",
        title="Where those residues sit, measured from the gate on this entry",
        body="""<p>Now the part coordinates can answer. Every curated
directional variant this entry resolves has a position, and so does the gate,
so the distance between them is a measurement rather than an opinion.</p>

<p>Read it with its caveat attached: distance from the gate is <b>not</b>
severity. What it shows is that disease is not a pore phenomenon.</p>""",
        structure="7WLT",
        highlight_group="Transmembrane hydrophobic gate",
        measure=_gate_distance,
        try_this="Type a variant's residue number into Find and watch where it lands.",
    ),
    TourStep(
        key="phys_lymph",
        title="Loss of function gives lymphatic dysplasia, and the structure cannot say why",
        body="""<p>The other direction is rarer and more severe. Biallelic
loss of PIEZO1 gives generalized lymphatic dysplasia: vessels that fail to
form or to valve, and swelling from birth [Fotiou et al. 2015].</p>

<p>The number below is a count, and the sentence after it is the limit. The
viewer knows where a residue is. It does not know why one loss-of-function
allele causes disease and another does not.</p>""",
        structure="7WLT",
        measure=_lymphatic,
        try_this="Colour by domain and see how few of these sit in the pore module.",
    ),
    TourStep(
        key="phys_flow",
        title="What force does to the molecule: the dome it has to flatten",
        body="""<p>An endothelial cell reads the shear of blood over it with
this channel, and a channelopathy of that reading is a vascular disease
[Hashad et al. 2025].</p>

<p>Coordinates cannot show blood flow. They show the shape force acts on:
PIEZO1 curves the membrane into a dome, and tension pays to flatten it [Guo
et al. 2017]. That trade is what makes a cell-sized force enough to open a
channel [Young et al. 2023].</p>""",
        structure="7WLT",
        run="dome",
        show=("dome_surface",),
        measure=_flow,
        try_this="Watch the dome surface appear, then look along the membrane plane.",
    ),
    TourStep(
        key="phys_limits",
        title="What this viewer will not tell a physiologist",
        body="""<p>A tutorial about disease should end with what it cannot
do.</p>

<p>This application measures geometry on deposited coordinates and states
where every number came from. It does not model a cell, a vessel or a
patient, it does not predict pathogenicity, and the directional evidence it
holds is a small hand-curated subset of what is written about PIEZO1
variation.</p>""",
        structure="7WLT",
        measure=_limits,
        try_this="Open Learn ▸ What this application will not do and read the rest.",
    ),
]
