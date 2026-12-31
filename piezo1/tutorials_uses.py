"""Six things to do with the viewer in your own project.

Distances you can cite, a lipid's contacts counted, the shape change between
two states measured, one residue's context assembled, a figure that carries its
own scale bar and provenance, and a movie that says what it is. Every number is
computed when the step runs.
"""

from __future__ import annotations

from .tour import Results, TourStep

__all__ = ["USES"]

GATE_GROUP = "Transmembrane hydrophobic gate"


def _gate_centroid(structure, annotations):
    """Where the hydrophobic gate sits, averaged over the three copies."""
    import numpy as np

    group = next(g for g in annotations.residue_groups
                 if g.label == GATE_GROUP)
    mask = structure.mask_ca() & np.isin(structure.res_seq, list(group.residues))
    return structure.xyz[mask].mean(axis=0), int(mask.sum())


def _distance(results: Results) -> str:
    """A distance anyone can re-measure by clicking the same two atoms."""
    import numpy as np

    from .core.annotations import load_annotations
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    centre, n = _gate_centroid(structure, load_annotations("human"))
    chain = sorted(structure.chains)[0]
    ca = structure.mask_ca() & (structure.chain == chain)
    last = structure.res_seq[ca].max()
    tail = structure.xyz[ca & (structure.res_seq == last)][0]
    far = float(np.linalg.norm(tail - centre))
    return (f"From the gate ({n} marked atoms over three copies) to residue "
            f"{last}, this entry's last resolved residue and the nearest thing "
            f"to a C-terminal tag site: <b>{far / 10:.1f} nm</b>. Measure it "
            f"yourself with two clicks; the table exports to CSV with both "
            f"atom names in it.")


def _ligand(results: Results) -> str:
    """What a resolved lipid touches, counted by kind of interaction."""
    from .analysis.interactions import detect_interactions
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    ligands = structure.mask_ligands()
    if not ligands.any():
        return "this entry has no resolved ligand; try 7WLT"
    found = detect_interactions(structure, ligands, structure.mask_protein())
    counts = found.counts()
    listed = ", ".join(f"{n}&nbsp;{kind.replace('_', ' ')}"
                       + ("s" if n != 1 else "")
                       for kind, n in sorted(counts.items(), key=lambda kv: -kv[1]))
    names = sorted(set(structure.res_name[ligands]))
    return (f"{len(names)} kinds of resolved non-protein molecule here "
            f"({', '.join(names)}), making <b>{len(found)}</b> contacts with "
            f"the protein: {listed}. These are detected from the coordinates "
            f"by distance and geometry, so the same test runs on any ligand "
            f"you place.")


def _shape(results: Results) -> str:
    """How much the protein moves between two deposited states."""
    import numpy as np

    from .config import STRUCTURE_DIR
    from .core.structure import Structure
    from .structure.superpose import superpose
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    other = Structure.from_file(STRUCTURE_DIR / "7WLU.cif")
    chain_a = sorted(structure.chains)[0]
    chain_b = sorted(other.chains)[0]
    a = structure.mask_ca() & (structure.chain == chain_a)
    b = other.mask_ca() & (other.chain == chain_b)
    shared = np.intersect1d(structure.res_seq[a], other.res_seq[b])
    xa = structure.xyz[a][np.isin(structure.res_seq[a], shared)]
    xb = other.xyz[b][np.isin(other.res_seq[b], shared)]
    fitted, moved = superpose(xa, xb)
    step = np.linalg.norm(fitted - xb, axis=1)
    blade = step[shared < 1950].mean()
    pore = step[shared >= 2200].mean()
    return (f"Over the {len(shared)} residues both entries resolve in one "
            f"copy, curved 7WLT and flattened 7WLU differ by "
            f"<b>{moved:.1f} Å</b> RMSD after superposition: "
            f"<b>{blade:.1f} Å</b> on average in the blade below residue "
            f"1950, <b>{pore:.1f} Å</b> in the pore and C-terminal domain "
            f"above 2200. A morph between them is an interpolation "
            f"between two experiments, not a trajectory, and every frame of "
            f"the exported movie says so.")


def _residue(results: Results) -> str:
    """Everything the project holds about one position, in one place."""
    import numpy as np

    from .core.annotations import load_annotations
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    annotations = load_annotations("human")
    centre, _ = _gate_centroid(structure, annotations)
    position = 2456
    ca = structure.mask_ca() & (structure.res_seq == position)
    if not ca.any():
        return f"residue {position} is not resolved in this entry"
    away = float(np.linalg.norm(structure.xyz[ca][0] - centre)) / 10
    domain = annotations.domain_at(position)
    variants = annotations.variants_at(position)
    where = domain.name if domain is not None else "no annotated domain"
    return (f"Residue {position} sits in {where}, <b>{away:.1f} nm</b> from "
            f"the gate, and "
            f"carries <b>{len(variants)}</b> curated substitutions. Type any "
            f"number into [[Annotate ▸ Variants]] for the same four answers "
            f"about a position you care about.")


def _figure(results: Results) -> str:
    """What leaves the viewer, and what travels with it."""
    from .core.export import COLUMN_RANGE
    structure = results.get("structure")
    n = structure.n_residues if structure is not None else 0
    low, high = COLUMN_RANGE
    return (f"<b>File → Export coloured structure</b> writes one value per "
            f"residue — here {n:,} of them — into the B-factor column of a "
            f"PDB, which is how a number gets into PyMOL or ChimeraX. Values "
            f"outside {low:g} to {high:g} are refused rather than truncated, "
            f"and unscored atoms get occupancy 0.00 so they stay selectable. "
            f"The screenshot carries its own scale bar, and an amber banner "
            f"whenever part of what is drawn is prediction.")


def _movie(results: Results) -> str:
    """The animations that ship, and the one that is a measurement."""
    from .render.flux import timebase_for_structure
    structure = results.get("structure")
    if structure is None:
        return "load a structure to see this number"
    base = timebase_for_structure(structure)
    if not base.conducting:
        return (f"This entry's pore is closed, so the ion animation draws "
                f"nothing and says why: {base.reason}. Load 11ZC for a "
                f"stream. The shipped animations — the gating morph, the "
                f"gate, an elastic mode, the pore lipid, PIP2, Yoda1 and "
                f"R2456H — render to GIF or MP4 by "
                f"<b>scripts/make_animations.py</b>, every frame captioned.")
    return (f"This pore passes <b>{base.current_pA:.1f} pA</b>, and the "
            f"animation runs {base.slowdown:,.0f}× slow because a channel "
            f"passes about 10<sup>7</sup> ions a second. The shipped "
            f"animations — the gating morph, the gate, an elastic mode, the "
            f"pore lipid, PIP2, Yoda1 and R2456H — render to GIF or MP4 by "
            f"<b>scripts/make_animations.py</b>, every frame captioned.")


USES = [
    TourStep(
        key="measure", title="1 · Measure anything you can click",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight_group=GATE_GROUP, measure=_distance,
        try_this="Open [[Measure ▸ Distances and angles]], choose <i>distance</i>, press <i>Start picking</i>, and click two "
                 "atoms. Then press it again and pick two more.",
        body="""
<p>Click-to-measure gives distances and angles between any two atoms, keeps
them in a table and exports that table as CSV.</p>
<p>This is the fastest way to turn \"is that far?\" into a number you can put
in a figure legend — and to find out that the answer depends on which entry
you asked.</p>"""),
    TourStep(
        key="ligand", title="2 · What a bound molecule touches",
        structure="7WLT", style="cartoon", color_by="domain",
        show=("contacts",), measure=_ligand,
        try_this="Change the ligand style in [[Structure ▸ Model]] between "
                 "spheres and sticks to see the lipid's shape.",
        body="""
<p>7WLT has lipids resolved in the map, and the viewer detects their contacts
with the protein from the coordinates: hydrogen bonds, salt bridges,
hydrophobic contacts, π-stacking.</p>
<p>The same detector runs on anything you load — a docked pose, a modelled
lipid, a second protein — so an interface can be compared before and
after.</p>"""),
    TourStep(
        key="shape", title="3 · How much the protein moved",
        structure="7WLT", style="cartoon", color_by="domain",
        measure=_shape,
        try_this="[[Measure ▸ Dome and modes]] on this entry, then load 7WLU and "
                 "do it again. The two numbers are the shape change.",
        body="""
<p>Two states of the same protein, superposed, give one number for how far it
travelled and a per-residue map of where.</p>
<p>The dome radius, the dome depth and the excess membrane area are the same
comparison in units a membrane biologist can use.</p>"""),
    TourStep(
        key="residue", title="4 · One residue, with everything known about it",
        structure="8YEZ", style="cartoon", color_by="domain",
        highlight=(2456,), measure=_residue,
        try_this="Click any residue on the model: the status bar names it, "
                 "its domain and any group it belongs to.",
        body="""
<p>For a position you care about, the viewer assembles its domain, its
curated variants, its conservation and its distance to the gate, in the
numbering of the entry you are looking at.</p>
<p>What it will not do is tell you whether a substitution is harmful: five
pre-registered attempts to predict that from structure all came out null, and
the viewer reports those nulls rather than a score.</p>"""),
    TourStep(
        key="figure", title="5 · A figure that carries its own provenance",
        structure="8YEZ", style="cartoon", color_by="domain",
        measure=_figure,
        try_this="Press [[Annotate ▸ Topology diagram]], which exports "
                 "a PNG at twice the screen size.",
        body="""
<p>Everything on screen is meant to be a figure panel: the scale bar, the
orientation gnomon and the prediction banner are drawn into the image, so a
screenshot cannot lose the thing that qualifies it.</p>
<p>Numbers leave as CSV, as a Markdown or JSON report with each value's
source, or in a PDB's B-factor column for your own session.</p>"""),
    TourStep(
        key="movie", title="6 · A movie for the talk",
        structure="11ZC", style="cartoon", color_by="domain",
        run="pore", show=("ion_flux",), measure=_movie,
        try_this="Let the ions run for a few seconds, then turn the model "
                 "side-on and watch where they enter.",
        body="""
<p>Morphs between two states, a normal mode's motion, and ions crossing at
the rate the computed current sets — all render to GIF or MP4 with burnt-in
captions.</p>
<p>The ion stream is gated by the wetting verdict, so a closed structure
shows no ions and the reason instead. A movie that would be wrong does not
play.</p>"""),
]
