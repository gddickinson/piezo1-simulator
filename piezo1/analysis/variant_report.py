"""Where a reader's own variants sit on the entry on screen, residue by residue.

Five questions about one position, answered from what this project already
holds rather than from anything re-derived here:

* **Which element.** ``domains.json`` through :meth:`Annotations.domain_at`,
  plus the named sub-elements inside it and any curated functional group the
  residue belongs to.
* **How far from the gate.** The gate is the curated ``hydrophobic_gate``
  group — human I2447/V2450/F2454, mouse I2473/V2476/F2480, sourced to Yang
  et al. 2025 — located through :mod:`piezo1.analysis.pore_regions`, which is
  also where the project decides *which numbering a file is in*. The distance
  is the closest heavy-atom approach between the queried residue and any
  resolved gate residue.
* **Resolved or in a gap.** A residue number the entry does not model is not
  the same as one past the end of what it models, and a variant report that
  says "not found" for both hides which.
* **How conserved.** The ``piezo_genes`` census's per-residue deep JSD over
  174 genome-backed PIEZO1 loci, read through
  :func:`piezo1.core.family.load_constraint`. A mouse entry is converted
  through the alignment map, never by an offset.
* **What is already known nearby.** The project's own curated variants within
  ``variant_report.neighbour_radius_A`` of the queried residue's closest
  heavy atom, with the distance to each.

**Every row carries its numbering.** That is the one thing a variant report
cannot leave to the reader: the same three digits name different residues in
human and mouse PIEZO1, the offset between them reaches 26, and a list read in
the wrong one lands on a real, wrong position rather than on nothing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..core.annotations import annotation_gap, is_annotated, load_annotations
from ..core.structure import AA3TO1
from ..parameters import PARAMETERS as _P
from .pore_regions import GATE_GROUP, gate_numbering
from .variant_list import Unplaceable, VariantQuery

__all__ = ["Placement", "VariantReport", "place_variants", "report_rows",
           "as_result"]


@dataclass(frozen=True)
class Placement:
    """One variant placed on one entry, with what could not be answered."""

    text: str
    residue: int
    numbering: str
    wild_type: str = ""
    mutant: str = ""
    #: What the coordinates hold at this number, or "" when nothing does.
    letter_here: str = ""
    letter_agrees: bool | None = None
    resolved: bool = False
    #: "resolved", "in a gap", or "outside the modelled range".
    coverage: str = ""
    domain: str = ""
    domain_id: str = ""
    sub_elements: tuple[str, ...] = ()
    groups: tuple[str, ...] = ()
    distance_to_gate_A: float | None = None
    constraint: float | None = None
    constraint_percentile: float | None = None
    curated_here: tuple[str, ...] = ()
    nearby: tuple[tuple[str, float], ...] = ()
    note: str = ""


@dataclass
class VariantReport:
    """Every placement, every refusal, and what the entry could not answer."""

    structure: str = ""
    numbering: str = ""
    placed: list[Placement] = field(default_factory=list)
    unplaceable: list[Unplaceable] = field(default_factory=list)
    gate_residues: tuple[int, ...] = ()
    gate_resolved: tuple[int, ...] = ()
    modelled_range: tuple[int, int] | None = None
    constraint_note: str = ""
    refusal: str = ""

    def summary(self) -> str:
        if self.refusal:
            return self.refusal
        resolved = sum(1 for p in self.placed if p.resolved)
        gated = sum(1 for p in self.placed
                    if p.distance_to_gate_A is not None)
        return (
            f"{len(self.placed)} of {len(self.placed) + len(self.unplaceable)} "
            f"entries in the list were placed on {self.structure} in "
            f"{self.numbering} numbering, {len(self.unplaceable)} were not; "
            f"{resolved} of {len(self.placed)} are resolved in these "
            f"coordinates and {gated} could be measured to the gate")


def _present(structure) -> dict[int, str]:
    """Residue number -> one-letter code, over protein atoms only."""
    protein = structure.mask_protein() & ~structure.hetero
    out: dict[int, str] = {}
    for number, name in zip(structure.res_seq[protein],
                            structure.res_name[protein]):
        out.setdefault(int(number), AA3TO1.get(str(name), "X"))
    return out


def _constraint_track(numbering: str):
    """The census track and how to read a number of this entry's into it."""
    from ..core.family import load_constraint
    from ..core.sequence import mouse_to_human

    track = load_constraint("PIEZO1")
    if numbering == "human":
        return track, (lambda resi: track.value(resi)), (
            f"deep JSD over {track.n_orthologues} PIEZO1 orthologues "
            f"({track.accession}), read directly at human numbering")

    def through_the_map(resi: int):
        human = mouse_to_human(resi)
        return None if human is None else track.value(human)

    return track, through_the_map, (
        f"deep JSD over {track.n_orthologues} PIEZO1 orthologues "
        f"({track.accession}); this entry's mouse numbers are converted "
        f"through the alignment map, never by an offset")


def place_variants(structure, queries, unplaceable=(), numbering=None
                   ) -> VariantReport:
    """Place each query on ``structure``. Refuses rather than guessing."""
    numbering = numbering or gate_numbering(structure)
    report = VariantReport(structure=getattr(structure, "name", "structure"),
                           numbering=numbering or "unreadable",
                           unplaceable=list(unplaceable))
    if numbering is None:
        report.refusal = (
            "this entry's numbering is not one this project can read a PIEZO1 "
            "residue number in — a paralogue, a non-vertebrate PIEZO, or a "
            "splice numbering. Placing the list by number would put every "
            "variant on a real, wrong residue.")
        return report
    if not is_annotated(numbering):
        report.refusal = annotation_gap(numbering)
        return report

    ann = load_annotations(numbering)
    present = _present(structure)
    if present:
        report.modelled_range = (min(present), max(present))

    group = ann.group(GATE_GROUP)
    report.gate_residues = tuple(sorted(group.residues)) if group else ()
    report.gate_resolved = tuple(r for r in report.gate_residues
                                 if r in present)

    protein = structure.mask_protein() & ~structure.hetero
    xyz = structure.xyz[protein]
    res_seq = structure.res_seq[protein]
    gate_xyz = xyz[np.isin(res_seq, np.asarray(report.gate_resolved or [0],
                                               dtype=res_seq.dtype))] \
        if report.gate_resolved else np.empty((0, 3), dtype=float)

    track, lookup, report.constraint_note = _constraint_track(numbering)
    finite = track.values[~np.isnan(track.values)]

    curated = [(v, int(v.position)) for v in ann.variants
               if v.position is not None]
    radius = float(_P.value("variant_report.neighbour_radius_A"))

    for query in queries:
        report.placed.append(_place(query, numbering, present, xyz, res_seq,
                                    gate_xyz, ann, lookup, finite, curated,
                                    radius, report.modelled_range))
    return report


def _place(query: VariantQuery, numbering, present, xyz, res_seq, gate_xyz,
           ann, lookup, finite, curated, radius, modelled) -> Placement:
    residue = query.residue
    here = present.get(residue, "")
    resolved = residue in present
    if resolved:
        coverage = "resolved"
    elif modelled and modelled[0] <= residue <= modelled[1]:
        coverage = f"in a gap (this entry models {modelled[0]}-{modelled[1]})"
    elif modelled:
        coverage = (f"outside the modelled range (this entry models "
                    f"{modelled[0]}-{modelled[1]})")
    else:
        coverage = "this entry models no protein residues"

    agrees = None
    note = ""
    if query.wild_type and here and here != "X":
        agrees = here == query.wild_type
        if not agrees:
            note = (f"the list says {query.wild_type}{residue}; these "
                    f"coordinates hold {here}{residue}")

    domain = ann.domain_at(residue)
    own = [v.label for v, position in curated if position == residue]

    distance = None
    nearby: list[tuple[str, float]] = []
    if resolved:
        mine = xyz[res_seq == residue]
        if len(gate_xyz):
            distance = float(np.linalg.norm(
                mine[:, None, :] - gate_xyz[None, :, :], axis=2).min())
        # Keyed by label, not appended: the curated set holds one entry per
        # source, so E2117K is in it twice and listing it twice would read as
        # two neighbours at the same distance.
        closest: dict[str, float] = {}
        for variant, position in curated:
            if position == residue or position not in present:
                continue
            theirs = xyz[res_seq == position]
            gap = float(np.linalg.norm(
                mine[:, None, :] - theirs[None, :, :], axis=2).min())
            if gap <= radius:
                closest[variant.label] = min(closest.get(variant.label, gap),
                                             gap)
        nearby = sorted(((label, round(gap, 2))
                         for label, gap in closest.items()),
                        key=lambda item: (item[1], item[0]))
    elif not note:
        note = ("not resolved here, so no distance to the gate and no "
                "distance to a curated variant could be measured")

    value = lookup(residue)
    percentile = (None if value is None or not finite.size
                  else float(100.0 * (finite <= value).mean()))

    return Placement(
        text=query.text, residue=residue, numbering=numbering,
        wild_type=query.wild_type, mutant=query.mutant,
        letter_here=here, letter_agrees=agrees, resolved=resolved,
        coverage=coverage,
        domain=domain.name if domain else "",
        domain_id=domain.id if domain else "",
        sub_elements=tuple(d.name for d in ann.sub_elements_at(residue)),
        groups=tuple(g.label for g in ann.residue_groups
                     if residue in g.residues),
        distance_to_gate_A=None if distance is None else round(distance, 2),
        constraint=None if value is None else round(float(value), 4),
        constraint_percentile=(None if percentile is None
                               else round(percentile, 1)),
        curated_here=tuple(own), nearby=tuple(nearby), note=note)


def report_rows(report: VariantReport) -> list[dict]:
    """One row per placement, in the order the list gave them.

    Every row repeats the numbering. It is the same value on every row and it
    is still written on every row: a CSV gets filtered, sorted and pasted into
    another sheet, and the one column that must survive that is the one saying
    which protein's numbering these residue numbers are.
    """
    return [{
        "as written": p.text,
        "residue": p.residue,
        "numbering": p.numbering,
        "substitution": f"{p.wild_type}{p.residue}{p.mutant}".strip(),
        "residue in the coordinates": p.letter_here or "-",
        "letter agrees": ("" if p.letter_agrees is None
                          else ("yes" if p.letter_agrees else "NO")),
        "coverage": p.coverage,
        "domain": p.domain or "-",
        "sub-elements": "; ".join(p.sub_elements) or "-",
        "curated groups": "; ".join(p.groups) or "-",
        "distance to gate (A)": ("" if p.distance_to_gate_A is None
                                 else p.distance_to_gate_A),
        "constraint (deep JSD)": "" if p.constraint is None else p.constraint,
        "constraint percentile": ("" if p.constraint_percentile is None
                                  else p.constraint_percentile),
        "curated variants here": "; ".join(p.curated_here) or "-",
        "curated variants nearby": "; ".join(
            f"{label} {gap:.1f} A" for label, gap in p.nearby) or "-",
        "note": p.note,
    } for p in report.placed]


def as_result(report: VariantReport) -> dict:
    """The report as the result window shows it and the CSV writes it."""
    out: dict = {"summary": report.summary(), "numbering": report.numbering,
                 "structure": report.structure}
    if report.refusal:
        out["error"] = report.refusal
        out["could not be placed"] = [
            {"as written": u.text, "reason": u.reason,
             "numbering": u.numbering} for u in report.unplaceable]
        return out
    out["gate"] = {
        "curated residues": list(report.gate_residues),
        "resolved in this entry": list(report.gate_resolved),
        "note": ("distances are the closest heavy-atom approach to a resolved "
                 "gate residue" if report.gate_resolved else
                 "no curated gate residue is resolved in this entry, so no "
                 "distance to the gate could be measured for any variant"),
    }
    out["conservation"] = {"track": report.constraint_note}
    out["variants"] = report_rows(report)
    out["could not be placed"] = [
        {"as written": u.text, "reason": u.reason, "numbering": u.numbering}
        for u in report.unplaceable]
    return out
