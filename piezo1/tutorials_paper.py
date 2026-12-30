"""Reading one structure paper with the model in front of you.

Liu et al. 2025 (Neuron 113:590-604, PMID 39719701) deposited four states of
mouse PIEZO1 and measured seven distances across them. Every step here loads
the state the panel is about, frames the side chains it names, and recomputes
the distance from the coordinates — so the paper's figure becomes something
you can turn around, and the agreement or disagreement is a number rather
than an impression.

Each measure runs when the step runs, on the deposited entries.
"""

from __future__ import annotations

from .tour import Results, TourStep

__all__ = ["PAPER"]

CURVED = "PIEZO1-Curved"
OPEN = "S2472E-Intermediate"


def _states(results: Results) -> str:
    """What the paper deposited, and how much of it recomputes."""
    import collections

    from .analysis import liu2025
    from .io.registry import load_registry
    registry = load_registry()
    counts = collections.Counter(p.status for p in liu2025.PANELS)
    held = [(name, pdb, registry.get(pdb)) for name, pdb
            in liu2025.STATES.items()]
    listed = ", ".join(f"{pdb} {r.resolution} Å" for _, pdb, r in held if r)
    return (f"All four of their states are in this catalogue: {listed}. Of "
            f"the {len(liu2025.PANELS)} figure panels catalogued here, "
            f"<b>{counts['replicated']}</b> recompute from the coordinates, "
            f"{counts['analogue']} have an analogue that is a different "
            f"quantity, and {counts['not_replicable']} need experimental "
            f"data this project does not hold — mostly patch clamp.")


def _axis(results: Results) -> str:
    """Figure 2b: the pore axis shortens as the channel opens."""
    from .analysis.liu2025_panels import axis_length, load_state
    here = axis_length(load_state(OPEN))
    there = axis_length(load_state(CURVED))
    return (f"R2295 to E2537 along the pore axis: <b>{there:.1f} Å</b> "
            f"curved, <b>{here:.1f} Å</b> intermediate-open, against the "
            f"110 Å and 100 Å the paper states. The channel gets shorter as "
            f"it opens, and the measurement is a projection onto the "
            f"three-fold axis rather than a straight line, because that is "
            f"what their figure measures.")


def _gate(results: Results) -> str:
    """Figure 2e: the gate's side chains, not its backbone."""
    import itertools

    import numpy as np

    from .analysis.liu2025_panels import (load_state, residue_atoms,
                                          v2476_diagonal)
    here = v2476_diagonal(load_state(OPEN))
    there = v2476_diagonal(load_state(CURVED))

    def backbone(state):
        per_chain = residue_atoms(load_state(state), 2476, ("CA",))
        centres = [v.mean(axis=0) for v in per_chain.values()]
        return float(np.mean([np.linalg.norm(a - b) for a, b
                              in itertools.combinations(centres, 2)]))

    return (f"The V2476 side-chain diagonal opens from <b>{there:.1f} Å</b> "
            f"to <b>{here:.1f} Å</b> between the curved and intermediate "
            f"states, against their 7 Å and 14 Å. A hydrated Na<sup>+</sup> "
            f"needs 9–12 Å, so this is the step that makes the gate passable. "
            f"The C-alphas of the same residue go "
            f"{backbone(CURVED):.1f} → {backbone(OPEN):.1f} Å, so the side "
            f"chains clear {here - backbone(OPEN) + backbone(CURVED) - there:+.1f} Å "
            f"more than the backbone alone. The labels on the model are "
            f"single CG1–CG1 pairs, not the three-copy mean.")


def _spring(results: Results) -> str:
    """Figure 2f: which residue faces the vestibule changes on opening."""
    from .analysis.liu2025_panels import load_state, spring_linker_span
    here = spring_linker_span(load_state(OPEN))
    there = spring_linker_span(load_state(CURVED))
    return (f"The spring linker's F2460 sits <b>{there['F2460']:.1f} Å</b> "
            f"apart across protomers in the curved state (their 9 Å), and on "
            f"opening the residue facing the vestibule becomes Y2464 at "
            f"<b>{here['Y2464']:.1f} Å</b> (their 17 Å). The helix turns, so "
            f"tracking one residue through both states would have missed "
            f"it.")


def _cap(results: Results) -> str:
    """Figures 3f and 3h: the cap's own gate separates."""
    from .analysis.liu2025_panels import cap_gate_loop_span, load_state
    here = cap_gate_loop_span(load_state(OPEN))
    there = cap_gate_loop_span(load_state(CURVED))
    return (f"Between neighbouring subunits, A2328–P2382 widens from "
            f"<b>{there['A2328-P2382']:.1f} Å</b> to "
            f"<b>{here['A2328-P2382']:.1f} Å</b> (their 4.3 → 16.2) and "
            f"D2326–E2383 from <b>{there['D2326-E2383']:.1f} Å</b> to "
            f"<b>{here['D2326-E2383']:.1f} Å</b> (their 4.8 → 12.8). The cap "
            f"has a gate of its own, above the membrane, and it opens too.")


def _route(results: Results) -> str:
    """Figure 5: the ions do not go down the middle."""
    from .analysis.liu2025_panels import load_state, pore_radius_profile
    structure = load_state(OPEN)
    axial = pore_radius_profile(structure, pathway="axial")
    lateral = pore_radius_profile(structure, pathway="lateral")
    return (f"In the intermediate-open state the straight axial route still "
            f"pinches to <b>{axial['bottleneck_A']:.2f} Å</b>, while the "
            f"lateral route measures <b>{lateral['bottleneck_A']:.2f} Å</b> "
            f"at its narrowest. Their Figure 5 makes the same point from "
            f"coarse-grained simulation: the current goes out sideways. The "
            f"lateral number is an upper bound — the portal itself is not "
            f"modelled, so the radius quoted is the pore's at that height.")


def _curvature(results: Results) -> str:
    """Figure 6: where this project's answer and the paper's part company."""
    from .analysis.liu2025_panels import curvature_radius, load_state
    curved = curvature_radius(load_state(CURVED))
    opened = curvature_radius(load_state(OPEN))
    return (f"The sphere fitted here gives <b>{curved['radius_nm']:.1f} nm</b> "
            f"for the curved state, against their 10–12 nm and Guo & "
            f"MacKinnon's 10.2 nm, and <b>{opened['radius_nm']:.1f} nm</b> "
            f"for the intermediate, against their 32 nm. A sphere fit "
            f"saturates as the dome flattens, so take the curved number and "
            f"treat the flat ones as a lower bound. The disagreement is "
            f"reported rather than tuned away.")


PAPER = [
    TourStep(
        key="states", title="1 · Four states of one channel, all deposited",
        structure="7WLT", style="cartoon", color_by="chain",
        measure=_states,
        try_this="Open [[Structure ▸ Choose a structure]] and its state filter: curved, "
                 "intermediate and flattened entries are listed separately.",
        body="""
<p>Liu et al. 2025 asked how PIEZO1 gets from curved to open, and answered it
with a mutant, S2472E, that holds the channel in an intermediate state long
enough to be solved.</p>
<p>Reading the paper next to the coordinates turns each figure into something
you can rotate and re-measure. [[Learn ▸ Liu 2025 figures]] lists every
panel with what this project can and cannot do with it.</p>"""),
    TourStep(
        key="axis", title="2 · Figure 2b: opening shortens the channel 13 Å",
        structure="8IXO", style="cartoon", color_by="domain",
        highlight=(2295, 2537), zoom=True, isolate=14.0, measure=_axis,
        try_this="Zoom out once with the scroll wheel to see where these two "
                 "residues sit: the cap above, the vestibule below.",
        body="""
<p>The paper's first measurement of the transition is the length of the
conduction path itself, from the cap constriction at R2295 to the cytosolic
neck at E2537.</p>
<p>Gold marks both residues in all three copies. The number below is
recomputed from these coordinates, not read off the figure.</p>"""),
    TourStep(
        key="gate", title="3 · Figure 2e: the gate's side chains swing apart",
        structure="8IXO", style="sticks", color_by="element",
        highlight=(2476,), zoom=True, isolate=14.0,
        pairs=(("A/2476:CG1", "B/2476:CG1"), ("B/2476:CG1", "C/2476:CG1")),
        measure=_gate,
        try_this="Switch Style back to Cartoon and the gate disappears: the "
                 "thing that moves is not in the ribbon.",
        body="""
<p>This is the close-up the paper's Figure 2e is: three valine side chains
meeting on the three-fold axis, drawn as sticks with the distances between
them labelled on the model.</p>
<p>A valine's furthest atoms are CG1 and CG2, so those are what is
measured.</p>"""),
    TourStep(
        key="spring", title="4 · Figure 2f: the spring turns as it compresses",
        structure="8IXO", style="sticks", color_by="element",
        highlight=(2460, 2464), zoom=True, isolate=14.0,
        pairs=(("A/2464:OH", "B/2464:OH"),), measure=_spring,
        try_this="Load 7WLT and come back with Back then Next: the ring that "
                 "faces the lumen is a different one.",
        body="""
<p>Below the gate, the inner helix is kinked into what the paper calls a
spring. Compressing it rotates the helix, so the residue presented to the
vestibule changes between states.</p>
<p>Both residues are drawn; the label is the Y2464 hydroxyl separation.</p>"""),
    TourStep(
        key="cap", title="5 · Figures 3f and 3h: the cap has a gate too",
        structure="8IXO", style="sticks", color_by="element",
        highlight=(2326, 2328, 2382, 2383), zoom=True, isolate=14.0,
        pairs=(("A/2328:CB", "B/2382:CG"), ("A/2326:CG", "B/2383:CD")),
        measure=_cap,
        try_this="Turn the model so you look down the axis from outside the "
                 "cell: this is the door an ion meets first.",
        body="""
<p>Above the membrane, loops from neighbouring subunits close over the
entrance. They separate in the intermediate state, which is why the paper
treats the cap as a second gate rather than a lid.</p>
<p>Both labelled distances are measured <b>between subunits</b>: within one
chain the same residue pair is a different quantity.</p>"""),
    TourStep(
        key="route", title="6 · Figure 5: the current leaves sideways",
        structure="8IXO", style="cartoon", color_by="domain",
        run="pore", show=("pore_surface",), measure=_route,
        try_this="Turn the model side-on and look for the gaps between the "
                 "cap and the membrane: that is where the ions go.",
        body="""
<p>An open channel whose axis is still 1 Å wide sounds like a contradiction.
It is not: the conduction path turns outward through portals below the cap,
and the paper's simulations show the ions taking it.</p>
<p>The viewer measures both routes, and says which one it measured.</p>"""),
    TourStep(
        key="curvature", title="7 · Figure 6: where our number disagrees",
        structure="8IXO", style="cartoon", color_by="domain",
        run="dome", measure=_curvature,
        try_this="Measure the dome on 7WLT, then on 7WLU: the flat state is "
                 "where a sphere fit stops meaning much.",
        body="""
<p>The paper reports the dome flattening through 10–12, 14, 32 and 117 nm of
curvature radius across its four states. This project's sphere fit agrees on
the curved state and saturates on the flat ones.</p>
<p>A disagreement between a published number and a recomputed one is a result
in itself: it tells you which of the two the next argument can lean on.</p>"""),
]
