"""Close-ups: the sites that do the work, with their side chains and bonds.

Six places where a few atoms decide what the channel does — the gate, the
acidic ring, an inter-subunit salt bridge, a lipid-binding cluster, a bound
lipid, and a proposed drug pocket. Each step frames the site, draws the side
chains, labels the distances on the model, and says what the entry can and
cannot support.

Distances are recomputed from the loaded coordinates when the step runs.
"""

from __future__ import annotations

import itertools

from .tour import DEFAULT_GHOST_REST, Results, TourStep

__all__ = ["SITES"]


def _centres(structure, number, names):
    """Side-chain centre of one residue in each copy that resolves it."""
    import numpy as np

    out = {}
    for chain in sorted(structure.chains):
        mask = ((structure.res_seq == number)
                & (structure.chain == chain)
                & np.isin(structure.atom_name, list(names)))
        if mask.any():
            out[str(chain)] = structure.xyz[mask].mean(axis=0)
    return out


def _diagonal(structure, number, names):
    """Mean distance between the three copies' side chains, in Angstrom."""
    import numpy as np

    centres = list(_centres(structure, number, names).values())
    if len(centres) < 2:
        return None
    return float(np.mean([np.linalg.norm(a - b) for a, b
                          in itertools.combinations(centres, 2)]))


def _gate(results: Results) -> str:
    """How wide the three gate side chains leave the path."""
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    sizes = {"I2447": _diagonal(structure, 2447, ("CD1", "CG1", "CG2")),
             "V2450": _diagonal(structure, 2450, ("CG1", "CG2")),
             "F2454": _diagonal(structure, 2454, ("CZ", "CE1", "CE2"))}
    listed = ", ".join(f"{k} <b>{v:.1f} Å</b>" for k, v in sizes.items())
    return (f"Side-chain diagonals across the three copies: {listed}. A "
            f"hydrated Na<sup>+</sup> needs 9–12 Å, so V2450 at "
            f"{sizes['V2450']:.1f} Å is the constriction. The gate is "
            f"hydrophobic, which means it can block a path wide enough to "
            f"pass an ion simply by refusing to stay wet. The two labels on "
            f"the model are single CG1–CG1 pairs, which is why they read a "
            f"little under the three-copy mean.")


def _acidic(results: Results) -> str:
    """Where the negative charges sit relative to the conduction axis."""
    import numpy as np

    from .structure.superpose import detect_c3_axis
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    axis = detect_c3_axis([structure.xyz[structure.mask_ca()
                                         & (structure.chain == c)]
                           for c in sorted(structure.chains)])
    direction = np.asarray(axis.direction, float)
    direction /= np.linalg.norm(direction)
    point = np.asarray(axis.point, float)
    out = []
    for number in (2461, 2469, 2470, 2117):
        mask = ((structure.res_seq == number)
                & np.isin(structure.atom_name, ("OE1", "OE2", "OD1", "OD2")))
        if mask.any():
            radius = np.mean([np.linalg.norm(np.cross(direction, x - point))
                              for x in structure.xyz[mask]])
            out.append(f"E{number} <b>{radius:.1f} Å</b>")
    return (f"Carboxylate oxygens, measured from the three-fold axis: "
            f"{', '.join(out)}. Four glutamates in each of three copies put "
            f"twelve negative charges around the path, all facing inward. "
            f"Cation selectivity here is electrostatic — a negative tube "
            f"rather than a filter that sizes the ion.")


def _bridge(results: Results) -> str:
    """One charge pair, between subunits, at a disease position."""
    from .analysis.interactions import detect_interactions
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    found = detect_interactions(structure, structure.res_seq == 2456,
                                structure.res_seq == 2117)
    across = [i for i in found
              if getattr(i, "distance", None) is not None]
    if not across:
        return "neither residue is resolved in this entry"
    closest = min(across, key=lambda i: i.distance)
    return (f"R2456 and E2117 make <b>{len(found)}</b> contacts here, the "
            f"closest at <b>{closest.distance:.2f} Å</b> — and they are on "
            f"<b>different subunits</b>: this arginine reaches across to its "
            f"neighbour's glutamate. R2456H, a gain-of-function variant in "
            f"hereditary xerocytosis, replaces that arginine with a "
            f"histidine, which is at most partly protonated at cytosolic pH. "
            f"A weakened inter-subunit pair is the mechanism this geometry "
            f"suggests; it is a model-based expectation, not a measurement.")


def _basic(results: Results) -> str:
    """A lipid-binding cluster, and how far it is from any resolved lipid."""
    import numpy as np

    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    amines = (np.isin(structure.res_seq, [2166, 2167, 2168, 2169])
              & (structure.atom_name == "NZ"))
    ligands = structure.mask_ligands()
    nearest = (min(np.min(np.linalg.norm(structure.xyz[ligands] - x, axis=1))
                   for x in structure.xyz[amines])
               if ligands.any() and amines.any() else None)
    where = (f"the nearest resolved lipid atom is <b>{nearest:.0f} Å</b> away"
             if nearest is not None else "no lipid is resolved here")
    return (f"Four lysines, <b>{int(amines.sum())}</b> charged amines over "
            f"the three copies, pointing at the inner leaflet. PIP2 is "
            f"proposed to bind here from coarse-grained simulation, and in "
            f"this entry {where} — so the cluster is a prediction you can "
            f"mutate, not a contact anyone has seen.")


def _lipid(results: Results) -> str:
    """A real, resolved lipid, and the bonds holding it."""
    from .analysis.interactions import detect_interactions
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    ligands = structure.mask_ligands()
    if not ligands.any():
        return "this entry has no resolved lipid; try 7WLT"
    found = detect_interactions(structure, ligands, structure.mask_protein())
    bonds = sorted(found, key=lambda i: i.distance)
    shortest = bonds[0]
    return (f"<b>{len(found)}</b> hydrogen bonds hold this entry's resolved "
            f"lipids, the shortest at <b>{shortest.distance:.2f} Å</b>. The "
            f"labelled one is an arginine gripping a phosphate — the same "
            f"chemistry as the predicted PIP2 cluster, but here it is in the "
            f"map rather than in a simulation.")


def _pocket(results: Results) -> str:
    """A proposed drug site whose side chains are not modelled."""
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    import numpy as np

    from .core.ligands import load_ligands
    residues = (1718, 2075, 2078)
    names, centres = [], []
    for number in residues:
        mask = structure.res_seq == number
        if not mask.any():
            continue
        names.append(f"{structure.res_name[mask][0]}{number}")
        centres.append(structure.xyz[mask & (structure.chain == "A")]
                       .mean(axis=0))
    spread = max(float(np.linalg.norm(a - b)) for a, b
                 in itertools.combinations(centres, 2)) if len(centres) > 1 \
        else float("nan")
    yoda = load_ligands().get("yoda1")
    return (f"The pocket is lined by {', '.join(names)} — three small side "
            f"chains, spanning <b>{spread:.0f} Å</b> within one subunit, "
            f"which is part of why there is room here at all. Yoda1 is "
            f"{float(yoda.molecular_weight):.0f} Da. The site's evidence is "
            f"<b>{yoda.site_evidence.replace('docking_md', 'docking and MD')}"
            f"</b>: a pose, not a contact in a map.")


SITES = [
    TourStep(
        key="gate", title="1 · The gate is three side chains, not a hole",
        structure="8YEZ", style="sticks", color_by="element",
        highlight=(2447, 2450, 2454), zoom=True, isolate=12.0, ghost_rest=DEFAULT_GHOST_REST,
        pairs=(("A/2450:CG1", "B/2450:CG1"), ("B/2450:CG1", "C/2450:CG1")),
        measure=_gate,
        try_this="Rotate until you look straight down the axis: the three "
                 "side chains close the path like an iris.",
        body="""
<p>Everything about gating comes down to this: three copies of the same
hydrophobic residue meeting on the axis, with the distances between them
labelled on the model.</p>
<p>Switch to Cartoon and they vanish — which is why a ribbon picture cannot
settle a gating argument.</p>"""),
    TourStep(
        key="acidic", title="2 · A ring of negative charge picks the ion",
        structure="8YEZ", style="sticks", color_by="element",
        highlight=(2117, 2461, 2469, 2470), zoom=True, isolate=12.0, ghost_rest=DEFAULT_GHOST_REST, measure=_acidic,
        try_this="[[Structure ▸ Colour by electrostatics]], then look at the "
                 "vestibule: the whole path is red.",
        body="""
<p>Selectivity for cations is electrostatic, not a filter: glutamates line
the vestibule and the path an ion takes is negative all the way down.</p>
<p>These four positions are curated from three papers, each named in the
[[Annotate ▸ Functional sites]].</p>"""),
    TourStep(
        key="bridge", title="3 · A disease residue holding two subunits together",
        structure="8YEZ", style="sticks", color_by="element",
        highlight=(2117, 2456), zoom=True, isolate=12.0, ghost_rest=DEFAULT_GHOST_REST,
        pairs=(("A/2456:NH1", "C/2117:OE1"),), measure=_bridge,
        try_this="Click the arginine, then the glutamate: the status bar "
                 "names the chain each one is on.",
        body="""
<p>R2456H is one of the best-known PIEZO1 variants, and here is what the
residue does: its guanidinium reaches across the subunit interface to a
glutamate on the neighbour.</p>
<p>A gain-of-function change at an inter-subunit contact is a mechanical
story, and the label on the model is its distance.</p>"""),
    TourStep(
        key="basic", title="4 · A charge pocket for a lipid nobody has seen",
        structure="8YEZ", style="sticks", color_by="element",
        highlight=(2166, 2167, 2168, 2169), zoom=True, isolate=12.0, ghost_rest=DEFAULT_GHOST_REST, measure=_basic,
        try_this="Turn the view so the membrane is horizontal: all four "
                 "lysines point the same way, into the inner leaflet.",
        body="""
<p>Positive side chains pointing at a leaflet full of negative lipid is the
classic signature of a lipid-binding site, and simulations put PIP2 here.</p>
<p>The viewer draws the charges and tells you what is actually in the map at
that spot, which is the difference between a site and a hypothesis.</p>"""),
    TourStep(
        key="lipid", title="5 · A lipid in the map, with its bonds measured",
        structure="7WLT", style="sticks", color_by="element",
        ligand_style="ball_and_stick",
        highlight=(2035,), zoom=True, isolate=12.0, ghost_rest=DEFAULT_GHOST_REST,
        pairs=(("A/2035:NH2", "A/2606:O2P"),), measure=_lipid,
        try_this="[[Structure ▸ Contacts]] draws every contact in the entry at "
                 "once; turn it on to see how many there are.",
        body="""
<p>7WLT resolves lipids, so their contacts are measurable rather than
modelled. The labelled bond is an arginine's NH2 to a phosphate oxygen.</p>
<p>Any ligand you load gets the same treatment: the detector works from
geometry and knows nothing about what the molecule is.</p>"""),
    TourStep(
        key="pocket", title="6 · The Yoda1 pocket, with no side chains in it",
        structure="8YEZ", style="sticks", color_by="element",
        highlight=(1718, 2075, 2078), zoom=True, isolate=12.0, ghost_rest=DEFAULT_GHOST_REST, measure=_pocket,
        try_this="Click the three residues in turn, then look at what "
                 "surrounds them: the pocket is a gap between two helices.",
        body="""
<p>This is the pocket Yoda1 is proposed to occupy, drawn at the scale a
docking pose would be judged at: a fenestration between the beam and the
repeat-A region, lined by small residues.</p>
<p>Nothing has been seen bound here. The viewer marks the site, names the
evidence behind it, and leaves the claim where the evidence puts it.</p>"""),
]
