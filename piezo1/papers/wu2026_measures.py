"""Recomputing what Wu et al. 2026's review figures assert.

A review's figures are drawings, so most of what this file does is turn a
drawn claim into a measurement on the entry the review itself cites, or say
plainly that the drawing has no structure behind it — the inactivated state
being the clearest case.
"""

from __future__ import annotations

import numpy as np

from ..tour import Results

__all__ = ["architecture", "topology", "states", "disease", "pharmacology",
           "bilayer", "screening"]

ENTRY = "8YEZ"


def architecture(results: Results) -> str:
    """Figure 1a: the review's own structure picture, measured."""
    structure = results.get("structure")
    record = results.get("record")
    if structure is None:
        return "load 8YEZ to see this number"
    chain = sorted(structure.chains)[0]
    on_screen = structure.mask_ca() & (structure.chain == chain)
    predicted = _predicted_mask(structure)
    measured = int((on_screen & ~predicted).sum())
    filled = int((on_screen & predicted).sum())
    resolution = f"{record.resolution} Å" if record else "its deposited"
    return (f"The review's Figure 1a is this entry: human PIEZO1 at "
            f"{resolution} resolution, which <b>measures {measured:,}</b> "
            f"residues per copy of the 2,521 in the sequence"
            + (f" — the {filled:,} also on screen are AlphaFold's, not the "
               f"review's picture" if filled else "")
            + ". Everything the review says about the propeller, the cap and "
              "the pore can be checked against measured coordinates here; "
              "what it says about the distal blade cannot, because the "
              "experiment did not resolve those residues.")


def _predicted_mask(structure):
    """Per-atom "AlphaFold put this here", all False for a deposited entry."""
    from ..structure.full_length import is_full_length, predicted_mask

    if is_full_length(structure):
        return predicted_mask(structure)
    return np.zeros(structure.n_atoms, dtype=bool)


def topology(results: Results) -> str:
    """Figure 1b: the 38-transmembrane topology of one subunit."""
    from ..core.annotations import load_annotations

    annotations = load_annotations("human")
    helices = {tm for domain in annotations.domains
               for tm in (domain.extra.get("transmembrane") or ())}
    blade = {tm for domain in annotations.domains
             if domain.category == "blade"
             for tm in (domain.extra.get("transmembrane") or ())}
    return (f"<b>{len(helices)}</b> transmembrane helices per subunit, "
            f"<b>{len(blade)}</b> of them in the nine blade repeats and the "
            f"rest around the pore — the number in the review's topology "
            f"diagram, counted here from the curated domain table rather "
            f"than from the drawing. Press Ctrl+Shift+T to see them boxed "
            f"four at a time, as the repeats they belong to.")


def states(results: Results) -> str:
    """Figure 2: closed, open and inactivated — two of which exist."""
    from ..io.registry import load_registry

    registry = load_registry()
    held = []
    for pdb, label in (("7WLT", "curved/closed"), ("8IXO", "intermediate"),
                       ("11ZC", "flattened")):
        record = registry.get(pdb)
        if record is not None and record.available:
            held.append(f"{pdb} ({label}, {record.resolution} Å)")
    return (f"The review draws three states: closed, open and inactivated. "
            f"The first two have deposited structures, and this catalogue "
            f"holds {len(held)} entries along that path — "
            f"{', '.join(held)} — while the "
            f"<b>inactivated state has none</b>, anywhere: it is defined by "
            f"a current that decays, not by a solved conformation. The "
            f"viewer can show you the first two and will not invent the "
            f"third.")


def disease(results: Results) -> str:
    """Figure 4: the variants the review names, located."""
    from ..core.annotations import load_annotations

    structure = results.get("structure")
    if structure is None:
        return "load 8YEZ to see this number"
    annotations = load_annotations("human")
    named = (2456, 2488)
    out = []
    for position in named:
        variants = annotations.variants_at(position)
        resolved = (structure.res_seq == position).any()
        domain = annotations.domain_at(position)
        out.append(f"{position} ({len(variants)} curated, "
                   f"{'modelled' if resolved else 'not modelled'} here, "
                   f"{domain.name if domain else 'no annotated domain'})")
    gof = annotations.variants_by_class("GoF")
    return (f"The review's two worked examples sit at residues "
            f"{'; '.join(out)}. Across the whole curated set there are "
            f"<b>{len(gof)}</b> gain-of-function entries, each with the "
            f"paper that reported it, and [[Annotate ▸ Variants]] filters to them. "
            f"Dehydrated hereditary stomatocytosis is a gain of function: "
            f"the channel works too well, not too little.")


def pharmacology(results: Results) -> str:
    """What is known about where each modulator acts."""
    from collections import Counter

    from ..core.ligands import load_ligands
    ligands = load_ligands()
    counts = Counter(ligand.site_evidence for ligand in ligands.ligands)
    potency = []
    for key in ("yoda1", "jedi1", "gsmtx4"):
        ligand = ligands.get(key)
        if ligand is None or not ligand.potency:
            continue
        value = ligand.potency
        # The assay, where it is not a channel measurement: GsMTx4's
        # 155 nM is a bilayer-partitioning Kd (Bae 2011), and the review
        # tables ~2 uM as its potency. Printing the two as bare numbers
        # invites a comparison between quantities that do not compare.
        assay = (value.get("assay") or "").strip()
        qualifier = (f" ({assay})" if assay and assay != "n/a"
                     and "bilayer" in assay.lower() else "")
        potency.append(f"{ligand.name} {value.get('measure')} "
                       f"{value.get('value')} {value.get('unit')}{qualifier}")
    return (f"{'; '.join(potency)}. The review tabulates a dozen more. What "
            f"the structures add is <b>where</b>, and there the record is "
            f"thin: of {len(ligands.ligands)} modulators held here, "
            f"{counts.get('mutagenesis', 0)} have a site from mutagenesis, "
            f"{counts.get('docking_md', 0)} from docking or MD, "
            f"{counts.get('none', 0)} none at all, and <b>none from a bound "
            f"structure</b>.")


def bilayer(results: Results) -> str:
    """Why some modulators have no pocket to show."""
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    from ..core.annotations import load_annotations

    annotations = load_annotations("human")
    helices = {tm for domain in annotations.domains
               for tm in (domain.extra.get("transmembrane") or ())}
    span = structure.bounding_box()
    width = float(np.max(span[1] - span[0])) / 10.0
    return (f"GsMTx4 and the fatty acids in the review's table do not bind a "
            f"pocket: they partition into the bilayer and change what the "
            f"membrane does to the protein. With <b>{len(helices)}</b> "
            f"transmembrane helices per subunit and a footprint "
            f"<b>{width:.0f} nm</b> across, PIEZO1 has an unusually large "
            f"area of contact with lipid, which is the structural reason a "
            f"bilayer-acting drug works on it at all. There is no pose to "
            f"draw for such a compound, and the viewer draws none.")


def screening(results: Results) -> str:
    """What an in-silico screen against this target could claim."""
    from ..analysis import docking, docking_calibration
    from ..core.ligands import load_ligands
    pockets = results.get("pockets")
    missing = docking.toolchain_available()
    calibrated, why = docking_calibration.target_is_calibrated()
    ligands = load_ligands()
    bound = [ligand for ligand in ligands.ligands
             if ligand.site_evidence == "bound_structure"]
    found = (f"<b>{len(pockets)}</b> cavities scored on this entry"
             if pockets else "the cavity scan has not been run on this entry")
    why = why.rstrip(".")
    return (f"{found}, and <b>{len(bound)}</b> of the "
            f"{len(ligands.ligands)} modulators held here have a site from a "
            f"bound structure. On this machine "
            f"{'the docking toolchain is complete' if missing is None else missing.reason}"
            f"; the recorded calibration redocks benzamidine into trypsin "
            f"to <b>0.37 Å</b>. The target is "
            f"<b>{'calibrated' if calibrated else 'not calibrated'}</b>: "
            f"{why}. A screen would therefore rank compounds "
            f"against a site nobody has seen occupied — useful for choosing "
            f"what to test, worthless as evidence that it binds.")
