"""Recomputing Saotome et al. 2018's numbers on 6B3R.

Each function answers one published panel from the deposited coordinates and
says, in the same sentence, what the paper states. Split from the figure
records so both files stay readable and under the size limit.
"""

from __future__ import annotations

import itertools

import numpy as np

from ..tour import Results

__all__ = ["architecture", "repeats", "pore_profile", "pore_lining",
           "inner_gate", "cytosolic_gate", "anchor_contact", "lipid_pocket",
           "disease_map", "docking_attempt", "gating_schematic",
           "hydrophobic_belt", "amphipathic"]

#: Mouse numbering throughout: 6B3R is mouse Piezo1 and so is the paper.
GATE = (2493, 2494)
CYTOSOLIC = (2536, 2537)
ANCHOR_PAIR = (2133, 2482)
#: Saotome's Piezo repeats A, B and C are the three nearest the pore, which
#: this project's domain table calls THU9, THU8 and THU7.
REPEATS = {"A": "THU9", "B": "THU8", "C": "THU7"}


def _structure(results: Results):
    return results.get("structure")


def _side_chain_diagonal(structure, number: int, names: tuple[str, ...]):
    """Mean separation of one residue's side chains across the three copies."""
    centres = []
    for chain in sorted(structure.chains):
        mask = ((structure.res_seq == number) & (structure.chain == chain)
                & np.isin(structure.atom_name, list(names)))
        if mask.any():
            centres.append(structure.xyz[mask].mean(axis=0))
    if len(centres) < 2:
        return None
    return float(np.mean([np.linalg.norm(a - b) for a, b
                          in itertools.combinations(centres, 2)]))


def architecture(results: Results) -> str:
    """Figure 1d,e: what the deposited model actually contains."""
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    chains = {c: int((structure.mask_ca() & (structure.chain == c)).sum())
              for c in sorted(structure.chains)}
    protein = {c: n for c, n in chains.items() if n > 100}
    first = min(protein, key=lambda c: c)
    numbers = structure.res_seq[structure.mask_ca()
                                & (structure.chain == first)]
    return (f"Three copies of <b>{chains[first]:,}</b> modelled residues, "
            f"numbered {int(numbers.min())}–{int(numbers.max())} of mouse "
            f"Piezo1's 2,547. The paper calls this the <b>core</b>: the "
            f"propeller's distal blades were too flexible to model, so what "
            f"you are looking at is roughly the inner half of the protein, "
            f"with {len(chains) - len(protein)} short unassigned chains "
            f"modelled as poly-alanine blade fragments.")


def repeats(results: Results) -> str:
    """Figure 2d: the Piezo repeats are copies of one fold.

    The paper superposes the three repeats structurally, and so does this now:
    combinatorial extension through ``structure.align``, which finds the
    correspondence rather than being handed one. Both numbers are given,
    because they answer different questions — the superposition says the fold
    recurs, the sequence identity says how little of the sequence had to.
    """
    from ..analysis.homology import align_pair
    from ..core.annotations import load_annotations
    from ..structure.align import align_structures
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    annotations = load_annotations("mouse")
    chain = sorted({c for c in structure.chains
                    if (structure.mask_ca()
                        & (structure.chain == c)).sum() > 100})[0]
    spans, sequences, bounds = {}, {}, {}
    for label, name in REPEATS.items():
        domain = next((d for d in annotations.domains
                       if d.name.startswith(name)), None)
        if domain is None:
            continue
        mask = (structure.mask_ca() & (structure.chain == chain)
                & (structure.res_seq >= domain.start)
                & (structure.res_seq <= domain.end))
        spans[label] = int(mask.sum())
        bounds[label] = (int(domain.start), int(domain.end))
        sequences[label] = _span_sequence(structure, chain,
                                          domain.start, domain.end)
    identities, fits = [], []
    for first, second in itertools.combinations(sorted(sequences), 2):
        identity = align_pair(sequences[first], sequences[second])[0]
        identities.append(f"{first}–{second} <b>{identity:.0%}</b>")
        alignment = align_structures(
            structure, structure, chain, chain,
            bounds.get(first), bounds.get(second))
        if alignment is not None:
            fits.append(f"{first}–{second} <b>{alignment.rmsd:.1f} Å</b> over "
                        f"{alignment.aligned} residues "
                        f"(TM {alignment.tm_score:.2f})")
    widths = ", ".join(f"{k} {v}" for k, v in sorted(spans.items()))
    if not fits:
        return (f"The three Piezo repeats nearest the pore are modelled over "
                f"{widths} residues in one copy, but no two of them could be "
                f"aligned structurally in this entry.")
    return (f"The three Piezo repeats nearest the pore, modelled over "
            f"{widths} residues in one copy, superpose at "
            f"{'; '.join(fits)}, found without being told what corresponds, "
            f"by combinatorial extension (Shindyalov &amp; Bourne 1998) scored "
            f"as a TM-score (Zhang &amp; Skolnick 2004). What recurs is a core "
            f"of 47 to 86 residues, not a whole repeat: only B–C reaches the "
            f"conventional 0.5 fold boundary, and that is with CE's "
            f"superposition rather than TM-align's own, so each TM-score is a "
            f"lower bound. Over the same spans the three share "
            f"{', '.join(identities)} sequence identity, so the repetition the "
            f"paper reads off the blade is in shape rather than in sequence.")


def _span_sequence(structure, chain: str, start: int, end: int) -> str:
    """One-letter sequence of the modelled residues in a span."""
    from ..core.structure import AA3TO1
    mask = (structure.mask_ca() & (structure.chain == chain)
            & (structure.res_seq >= start) & (structure.res_seq <= end))
    order = np.argsort(structure.res_seq[mask])
    names = structure.res_name[mask][order]
    return "".join(AA3TO1.get(str(n), "X") for n in names)


def pore_profile(results: Results) -> str:
    """Figure 3c: the pore radius along the axis."""
    profile = results.get("pore")
    if profile is None:
        return "run [[Measure ▸ Pore profile]] to see these numbers"
    return (f"The narrowest point of the conduction path is "
            f"<b>{profile.bottleneck_radius:.2f} Å</b> in radius. The paper "
            f"plots the same quantity — van der Waals radius against distance "
            f"along the pore axis — and reads its constrictions at the inner "
            f"helix and at the cytosolic end, which are the next two steps.")


def pore_lining(results: Results) -> str:
    """Figure 3d: which residues line the path."""
    from ..core.annotations import load_annotations
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    groups = load_annotations("mouse").residue_groups
    lining = next(g for g in groups if g.label == "Pore-lining residues")
    resolved = [r for r in sorted(lining.residues)
                if (structure.res_seq == r).any()]
    return (f"<b>{len(resolved)}</b> of the {len(lining.residues)} curated "
            f"pore-lining residues are modelled here: "
            f"{', '.join(str(r) for r in resolved)}. Gold marks them in all "
            f"three copies. The paper labels the same positions and shows a "
            f"'cytosolic plug' of unassigned density below them, which this "
            f"project cannot draw: density is not in a coordinate file.")


def inner_gate(results: Results) -> str:
    """Figure 3e: the M2493 and F2494 constriction."""
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    met = _side_chain_diagonal(structure, GATE[0], ("SD", "CE"))
    phe = _side_chain_diagonal(structure, GATE[1], ("CZ", "CE1", "CE2"))
    return (f"Across the three copies, M2493's side chains sit "
            f"<b>{met:.1f} Å</b> apart and F2494's rings <b>{phe:.1f} Å</b>. "
            f"A hydrated Na<sup>+</sup> needs 9–12 Å, so this is a closed "
            f"gate. In the paper's recordings F2494A inactivates "
            f"significantly more slowly than wild type, while M2493A leaves "
            f"permeation unchanged and only the double mutant is "
            f"non-functional — experiments this project cannot run and does "
            f"not simulate.")


def cytosolic_gate(results: Results) -> str:
    """Figure 3f: the P2536 and E2537 constriction."""
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    pro = _side_chain_diagonal(structure, CYTOSOLIC[0], ("CG", "CB"))
    glu = _side_chain_diagonal(structure, CYTOSOLIC[1], ("OE1", "OE2"))
    return (f"At the cytosolic end, P2536 measures <b>{pro:.1f} Å</b> across "
            f"the three copies and E2537's carboxylates <b>{glu:.1f} Å</b>. "
            f"A second constriction below the gate is why the pore profile "
            f"has two minima, and why a channel can be open at one and shut "
            f"at the other.")


def anchor_contact(results: Results) -> str:
    """Figure 4b,c: the anchor domain's grip on the inner helix."""
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    acid = ((structure.res_seq == ANCHOR_PAIR[0])
            & np.isin(structure.atom_name, ("OE1", "OE2")))
    base = ((structure.res_seq == ANCHOR_PAIR[1])
            & np.isin(structure.atom_name, ("NH1", "NH2", "NE")))
    if not acid.any() or not base.any():
        return "neither residue is resolved in this entry"
    gaps = np.linalg.norm(structure.xyz[acid][:, None, :]
                          - structure.xyz[base][None, :, :], axis=2)
    flat = int(np.argmin(gaps))
    here = str(structure.chain[acid][flat // gaps.shape[1]])
    there = str(structure.chain[base][flat % gaps.shape[1]])
    same = "the same subunit" if here == there else "neighbouring subunits"
    return (f"E2133 of the anchor and R2482 of the inner helix come within "
            f"<b>{gaps.min():.2f} Å</b>, on {same} ({here} and {there}). The "
            f"paper calls this an electrostatic interaction and the lever by "
            f"which the anchor governs the gate; at this separation it is a "
            f"contact, not a hydrogen bond — the side chains are modelled at "
            f"3.8 Å resolution.")


def lipid_pocket(results: Results) -> str:
    """Extended Data Figure 6e,f: the site, without the density."""
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    ligands = structure.mask_ligands()
    return (f"The paper reports a strong density peak between Piezo repeats "
            f"B and C, reads it as a lipid head group, and lists the side "
            f"chains around it. This entry deposits "
            f"<b>{int(ligands.sum())}</b> non-protein atoms, so the lipid "
            f"itself is <b>not</b> in the coordinates: what the viewer can "
            f"show is the pocket, and what it cannot show is the evidence "
            f"that something sits in it.")


def gain_of_function_positions() -> tuple[int, ...]:
    """Every curated gain-of-function position, in this entry's numbering.

    Read once when the catalogue is built, so the figure's highlight and the
    sentence under it count the same positions.
    """
    from ..core.annotations import load_annotations

    return tuple(sorted({v.position
                         for v in load_annotations("mouse").variants_by_class("GoF")
                         if v.position is not None}))


def disease_map(results: Results) -> str:
    """Figure 5a: where the gain-of-function variants are."""
    from ..core.annotations import load_annotations
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    annotations = load_annotations("mouse")
    gof = annotations.variants_by_class("GoF")
    positions = sorted({v.position for v in gof})
    resolved = [p for p in positions if (structure.res_seq == p).any()]
    return (f"<b>{len(resolved)}</b> of {len(positions)} curated "
            f"gain-of-function positions are modelled in this entry, marked "
            f"in gold. The paper's point is their spread: they are not "
            f"clustered at the gate but scattered through the blade, the "
            f"beam and the CTD, which is what you expect if the whole "
            f"propeller is the gating machine.")


def docking_attempt(results: Results) -> str:
    """What a docking run into this pocket would and would not be worth."""
    from ..analysis import docking, docking_calibration
    missing = docking.toolchain_available()
    calibrated, why = docking_calibration.target_is_calibrated()
    state = ("the toolchain is complete" if missing is None
             else f"this machine cannot run one — {missing.reason}")
    return (f"A docking run here: {state}. And the prior question is already "
            f"answered — the instrument redocks benzamidine into trypsin to "
            f"<b>0.37 Å</b>, inside the 2.0 Å limit, but the target is "
            f"<b>{'calibrated' if calibrated else 'not calibrated'}</b>: "
            f"{why} So a score for this pocket would be a number from a "
            f"working pipeline about a site nobody has seen occupied.")


def gating_schematic(results: Results) -> str:
    """Figure 5b-d: the arrows, replaced by two measured structures."""
    dome = results.get("dome")
    if dome is None:
        return "run [[Measure ▸ Measure dome]] to see these numbers"
    return (f"The curvature the paper draws arrows on is measurable here on a "
            f"later entry: radius of curvature <b>"
            f"{dome.radius_of_curvature / 10.0:.1f} nm</b>, dome depth "
            f"<b>{dome.dome_depth / 10.0:.1f} nm</b>, and "
            f"<b>{dome.excess_area / 100.0:.0f} nm²</b> of membrane area held "
            f"above the surface's own shadow. Flattening releases that excess "
            f"area, which is the work the tension does — the mechanism the "
            f"2018 schematic proposed and the 2022–2025 structures measured.")


def hydrophobic_belt(results: Results) -> str:
    """Figure 1c: the greasy stripe is bent, measured as helix midpoints."""
    from ..core.annotations import load_annotations
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    from ..structure.superpose import detect_c3_axis
    annotations = load_annotations("mouse")
    protomers = sorted({c for c in structure.chains
                        if (structure.mask_ca()
                            & (structure.chain == c)).sum() > 100})
    chain = protomers[0]
    # Along the three-fold axis, not along z: the viewer reorients what it
    # loads, and a spread measured down the screen's z would change by about
    # an angstrom depending on how the entry arrived.
    axis = detect_c3_axis([structure.xyz[structure.mask_ca()
                                         & (structure.chain == c)]
                           for c in protomers])
    direction = axis.direction / np.linalg.norm(axis.direction)
    mids, helices = [], 0
    for domain in annotations.domains:
        names = domain.extra.get("transmembrane") or ()
        if not names:
            continue
        mask = (structure.mask_ca() & (structure.chain == chain)
                & (structure.res_seq >= domain.start)
                & (structure.res_seq <= domain.end))
        if mask.sum() >= 20:
            mids.append(float(structure.xyz[mask].mean(axis=0) @ direction))
            helices += len(names)
    if len(mids) < 3:
        return "this entry models too few transmembrane helices to measure"
    spread = max(mids) - min(mids)
    return (f"This chain models <b>{len(mids)}</b> of the protein's "
            f"transmembrane units, <b>{helices}</b> helices in those "
            f"units, and their "
            f"centres are spread over <b>{spread:.0f} Å</b> along the "
            f"three-fold axis. A flat membrane protein would have them "
            f"within a bilayer's thickness of each other — the spread is "
            f"the bend the "
            f"paper's hydrophobic stripe follows, and the reason PIEZO1 "
            f"deforms the bilayer instead of sitting in it.")


def amphipathic(results: Results) -> str:
    """Extended Data Figure 6a-d: one greasy face, one polar face."""
    from ..analysis.hydropathy import KYTE_DOOLITTLE
    from ..core.annotations import load_annotations
    structure = _structure(results)
    if structure is None:
        return "load 6B3R to see this number"
    annotations = load_annotations("mouse")
    domain = next((d for d in annotations.domains
                   if d.name.startswith(REPEATS["A"])), None)
    if domain is None:
        return "this entry has no annotated Piezo repeat A"
    chain = sorted({c for c in structure.chains
                    if (structure.mask_ca()
                        & (structure.chain == c)).sum() > 100})[0]
    sequence = _span_sequence(structure, chain, domain.start, domain.end)
    scores = [KYTE_DOOLITTLE.get(letter, 0.0) for letter in sequence]
    greasy = [s for s in scores if s > 0]
    return (f"Repeat A's <b>{len(sequence)}</b> modelled residues are "
            f"<b>{len(greasy)}</b> hydrophobic to <b>{len(sequence)-len(greasy)}"
            f"</b> not, mean Kyte–Doolittle hydropathy "
            f"<b>{sum(scores)/len(scores):+.2f}</b> — a membrane unit by "
            f"composition, not by annotation. The paper's claim is finer than "
            f"a composition: that the membrane-parallel helix has one greasy "
            f"face and one polar one. Hydropathy colouring is how to check "
            f"that by eye here; this project measures no per-face split.")
