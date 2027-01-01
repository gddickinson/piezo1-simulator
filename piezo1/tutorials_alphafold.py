"""**Measured or predicted?** — the four steps about what is experiment here.

Split from :mod:`piezo1.tutorials` at the length limit, along the seam that
made it the longest block: every step in it is about the Completeness
selector, which changes what every other number in the application is
measured on. The measure functions that only these steps use moved with them;
:func:`_numbering` is the one exception, since the "Look up a variant"
tutorial asks the same question of a different step and imports it back.
"""

from __future__ import annotations

from .tour import Results, TourStep, _pore

__all__ = ["ALPHAFOLD", "_numbering"]


def _numbering(results: Results) -> str:
    from .core.sequence import human_to_mouse
    return (f"Human R2456 is mouse R<b>{human_to_mouse(2456)}</b>. The offset "
            f"changes along the protein, so look the number up rather than "
            f"adding a constant.")


def _resolved(results: Results) -> str:
    """How much of the chain the deposited entry actually resolves."""
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    chain = sorted(structure.chains)[0]
    mask = structure.mask_ca() & (structure.chain == chain)
    numbers = sorted(int(r) for r in structure.res_seq[mask])
    gaps = sum(1 for a, b in zip(numbers, numbers[1:]) if b - a > 1)
    return (f"This entry resolves <b>{len(numbers)}</b> residues of each copy, "
            f"the first at <b>{numbers[0]}</b> and the last at "
            f"<b>{numbers[-1]}</b>, in {gaps + 1} pieces. Everything before "
            f"residue {numbers[0]}, and everything in those {gaps} internal "
            f"gaps, is missing from the experiment.")


def _filled(results: Results) -> str:
    """What the graft added, counted on the model that is on screen."""
    model = results.get("full_length")
    structure = results.get("structure")
    if model is None or structure is None:
        return 'set Completeness to "+ AlphaFold (full length)" to see this'
    from .structure.full_length import GAP_KEY, predicted_mask

    chain = sorted(model.seams)[0]
    seam = int(model.seams[chain])
    ca = structure.mask_ca() & (structure.chain == chain)
    predicted = predicted_mask(structure)
    blade = ca & predicted & (structure.res_seq < seam)
    skipped = sum(last - first + 1 for c, first, last
                  in model.meta.get("skipped", ()) if c == chain)
    return (f"Per copy: <b>{int((ca & ~predicted).sum())}</b> residues "
            f"measured, <b>{int(blade.sum())}</b> predicted in the outer "
            f"blade (orange), <b>{int((ca & predicted).sum() - blade.sum())}"
            f"</b> predicted in "
            f"{len(structure.meta.get(GAP_KEY, {}).get(chain, []))} internal "
            f"gaps (teal). Another {skipped} are left out: too long a gap to "
            f"fill honestly. The blade joins the experiment at residue {seam} "
            f"to {model.seam_rmsd[chain]:.1f} Å.")


def _confidence(results: Results) -> str:
    """AlphaFold's own confidence, where it is being relied on."""
    model = results.get("full_length")
    structure = results.get("structure")
    if model is None or structure is None:
        return 'set Completeness to "+ AlphaFold (full length)" to see this'
    from .structure.full_length import predicted_mask

    chain = sorted(model.seams)[0]
    ca = structure.mask_ca() & (structure.chain == chain)
    blade = ca & predicted_mask(structure) & (
        structure.res_seq < int(model.seams[chain]))
    confident = float((structure.b_factor[blade] >= 70).mean())
    worst = max(model.global_rmsd.values(), default=float("nan"))
    return (f"<b>{confident:.0%}</b> of the predicted blade clears pLDDT 70, "
            f"AlphaFold's own confidence threshold. Where the prediction and "
            f"this experiment both cover the chain they differ by "
            f"<b>{worst:.0f} Å</b>, so a blade that joins well at the seam is "
            f"placed, not checked.")


ALPHAFOLD = [
    TourStep(
        key="missing", title="1 · What the experiment did not see",
        structure="8YEZ", style="cartoon", color_by="domain",
        measure=_resolved,
        try_this="Look at the outer end of each blade: the chain simply "
                 "stops.",
        body="""
<p><b>Absent is not wrong, and nothing on screen marks it.</b> Parts
of PIEZO1 move too much to appear in a cryo-EM map, so they are simply
not in the file.</p>
<ul>
<li><b>The outer end of each blade</b> &mdash; the chain stops
mid-air.</li>
<li><b>Short stretches inside the chain</b> &mdash; the cartoon closes
over them as if nothing were missing.</li>
</ul>"""),
    TourStep(
        key="filled", title="2 · AlphaFold fills in the rest",
        structure="8YEZ", style="cartoon", color_by="provenance", fill="full",
        measure=_filled,
        try_this="Change Colour by back to Domain, and notice that the join "
                 "becomes invisible.",
        body="""
<p><b>The two filled kinds are not equally safe.</b> Coloured by
where each atom came from:</p>
<ul>
<li><b>Grey</b> &mdash; measured.</li>
<li><b>Teal</b>, internal gaps &mdash; measured structure on both
sides holds them in place.</li>
<li><b>Orange</b>, the outer blade &mdash; attached at one end only, so
a guess that grows worse towards the tip.</li>
</ul>
<p>Yours to switch: <b>Completeness</b>, in [[Structure ▸ Model]].</p>"""),
    TourStep(
        key="confidence", title="3 · How much to trust the prediction",
        structure="8YEZ", style="cartoon", color_by="plddt", fill="full",
        measure=_confidence, cites=("hybrid.plddt_confident",),
        try_this="Follow one blade outwards: blue near the join, orange at "
                 "the tip.",
        body="""
<p><b>Confidence falls towards the blade tips</b> &mdash; which is
exactly where a tag site would sit.</p>
<ul>
<li><b>Blue</b> &mdash; AlphaFold is confident.</li>
<li><b>Orange</b> &mdash; it is not.</li>
<li><b>Grey</b> &mdash; measured, and left uncoloured on purpose: a
cryo-EM B-factor is not a pLDDT and must not be read as one.</li>
</ul>"""),
    TourStep(
        key="cost", title="4 · What it changes, and when not to use it",
        structure="8YEZ", style="cartoon", color_by="provenance", fill="full",
        run="pore", measure=_pore,
        cites=("pore.ion_radius", "hydration.closed_cutoff"),
        try_this="Set Completeness back to Deposited only, then press Next "
                 "and Back to see the pore change.",
        body="""
<p><b>Every measurement runs on whatever is loaded, and cannot tell
the two apart.</b> The pore below is measured on the filled model; the
other tutorials measure it on the deposited one.</p>
<ul>
<li><b>Filled</b> &mdash; for where things are: a tag site, a loop,
the whole shape.</li>
<li><b>Deposited</b> &mdash; for numbers.</li>
</ul>
<p>Either way, say which you used.</p>"""),
]
