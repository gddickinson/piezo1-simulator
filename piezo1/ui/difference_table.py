"""What two superposed structures differ by, residue by residue and domain by domain.

:mod:`piezo1.ui.overlay_controller` already fits one structure onto another and
reports the RMSD and a per-residue deviation. It does not say *where* the
difference is in terms a reader can act on: 19.7 Å RMSD over 1,274 C-alphas is
one number for a 280 Å propeller, and the question is always which part moved.

So this aggregates that controller's own result — it re-implements no
alignment, no superposition and no deviation — into a table with three parts:

* **per residue**, the deviation the fit produced, in the reference's numbering;
* **per domain**, the mean, median and largest deviation inside each curated
  domain, with the residue the largest sits on;
* **the pore profile of each structure beside the other**, on the overlap of
  their two conduction axes, with both bottlenecks.

**Numbering is stated, never assumed.** Residue numbers correspond only within
one numbering system: human PIEZO1 is 2521 aa and mouse Piezo1 2547, and the
offset between them is not constant. The table therefore names the numbering
each side is read in, and when the two differ it carries every reference
residue's counterpart from :func:`piezo1.core.sequence.load_numbering_map` —
the project's curated global alignment — rather than from an offset, and marks
every such row as converted. A pair this project has no conversion for (a
paralogue, an unannotated protein) is reported as **not comparable residue by
residue**, with the reason, instead of being given numbers that look right.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

__all__ = ["ResidueDifference", "DomainDifference", "PoreComparison",
           "DifferenceTable", "build_difference_table", "measure_pore_pair",
           "CONVERTIBLE"]

#: The pair whose conversion is committed to the repository as a cached map
#: rather than aligned on demand. Every other pair of committed references is
#: aligned when it is asked for; a numbering that is not a committed reference
#: at all is refused residue-by-residue rather than converted by guesswork.
CONVERTIBLE = frozenset({"human", "mouse"})


@dataclass
class ResidueDifference:
    """One position, and how far the second structure sits from the first."""

    reference_residue: int
    displacement: float
    domain: str = ""
    #: The same position in the *mobile* entry's numbering. ``None`` when the
    #: curated alignment has no counterpart there — an insertion in one of the
    #: two — which is exactly the case an offset would get silently wrong.
    mobile_residue: int | None = None
    converted: bool = False


@dataclass
class DomainDifference:
    """One curated domain's share of the difference."""

    name: str
    category: str
    n_residues: int
    mean: float
    median: float
    maximum: float
    at_residue: int

    def row(self) -> list[str]:
        return [self.name, self.category, str(self.n_residues),
                f"{self.mean:.2f}", f"{self.median:.2f}",
                f"{self.maximum:.2f}", str(self.at_residue)]


@dataclass
class PoreComparison:
    """Both pore profiles, on the overlap of their own conduction axes."""

    available: bool = False
    note: str = ""
    reference_bottleneck: float = 0.0
    reference_bottleneck_z: float = 0.0
    mobile_bottleneck: float = 0.0
    mobile_bottleneck_z: float = 0.0
    #: ``(z, reference_radius, mobile_radius)`` on the shared grid.
    rows: list[tuple[float, float, float]] = field(default_factory=list)

    def summary(self) -> str:
        if not self.available:
            return self.note or "pore profiles not measured"
        delta = self.mobile_bottleneck - self.reference_bottleneck
        return (f"bottleneck {self.reference_bottleneck:.2f} Å at z = "
                f"{self.reference_bottleneck_z:.1f} Å against "
                f"{self.mobile_bottleneck:.2f} Å at z = "
                f"{self.mobile_bottleneck_z:.1f} Å — the second is "
                f"{abs(delta):.2f} Å "
                f"{'wider' if delta > 0 else 'narrower'}, both measured on "
                f"each entry's own three-fold axis over "
                f"{len(self.rows)} shared slices")


@dataclass
class DifferenceTable:
    """Everything the pair differs by, with which side is which stated."""

    reference: str
    mobile: str
    reference_species: str
    mobile_species: str
    fit_mode: str
    rmsd: float
    n_common: int
    #: False when the two are in numbering systems this project cannot convert
    #: between; the per-residue and per-domain parts are then empty on purpose.
    comparable: bool = True
    numbering_route: str = ""
    residues: list[ResidueDifference] = field(default_factory=list)
    domains: list[DomainDifference] = field(default_factory=list)
    pore: PoreComparison = field(default_factory=PoreComparison)
    notes: list[str] = field(default_factory=list)

    # ------------------------------------------------------------ reading

    @property
    def max_displacement(self) -> float:
        return max((r.displacement for r in self.residues), default=0.0)

    @property
    def n_converted(self) -> int:
        return sum(1 for r in self.residues if r.converted)

    @property
    def n_unmatched(self) -> int:
        """Reference positions the curated alignment has no counterpart for."""
        return sum(1 for r in self.residues
                   if r.converted and r.mobile_residue is None)

    def headline(self) -> str:
        """The finding, with its numbers: which moved, how far, where."""
        if not self.residues:
            return (f"{self.mobile} against {self.reference}: RMSD "
                    f"{self.rmsd:.2f} Å over {self.n_common} C-alphas; no "
                    f"per-residue comparison ({self.numbering_route})")
        worst = max(self.residues, key=lambda r: r.displacement)
        top = self.domains[0] if self.domains else None
        text = (f"{self.mobile} sits {self.rmsd:.2f} Å from {self.reference} "
                f"over {self.n_common} C-alphas, and up to "
                f"{worst.displacement:.2f} Å at residue "
                f"{worst.reference_residue}"
                + (f" ({worst.domain})" if worst.domain else ""))
        if top is not None:
            text += (f"; the domain that moves most is {top.name} at "
                     f"{top.mean:.2f} Å mean over {top.n_residues} residues")
        return text

    def numbering_statement(self) -> str:
        """Which side is read in which numbering, and how they were joined."""
        same = self.reference_species == self.mobile_species
        text = (f"LEFT {self.reference} in {self.reference_species} numbering · "
                f"RIGHT {self.mobile} in {self.mobile_species} numbering")
        if same:
            return text + " — one numbering, so residue numbers correspond"
        return (text + f" — DIFFERENT NUMBERING: {self.numbering_route}. "
                f"{self.n_unmatched} of {len(self.residues)} reference "
                f"positions have no counterpart in that alignment")

    def residue_rows(self, limit: int = 0) -> list[list[str]]:
        """The per-residue part, largest displacement first."""
        ordered = sorted(self.residues, key=lambda r: -r.displacement)
        if limit:
            ordered = ordered[:limit]
        return [[str(r.reference_residue),
                 "—" if r.mobile_residue is None else str(r.mobile_residue),
                 f"{r.displacement:.2f}", r.domain or "—",
                 "converted" if r.converted else "same numbering"]
                for r in ordered]

    def domain_rows(self) -> list[list[str]]:
        return [d.row() for d in self.domains]


# --------------------------------------------------------------------------
# Building
# --------------------------------------------------------------------------

def _both_committed(first: str, second: str) -> bool:
    """Whether both numberings are reference sequences this project holds."""
    from ..core.numbering_check import REFERENCES

    return {first, second} <= set(REFERENCES)


def build_difference_table(result, reference_name: str, mobile_name: str,
                           reference_species: str = "human",
                           mobile_species: str = "human",
                           annotations=None,
                           pore: PoreComparison | None = None
                           ) -> DifferenceTable:
    """Aggregate one :class:`~piezo1.ui.overlay_controller.OverlayResult`.

    ``result.per_residue`` is keyed by the **reference's** residue numbers in
    every superposition mode the controller offers, so that is the basis used
    here and named in :meth:`DifferenceTable.numbering_statement`.
    """
    from ..core.annotations import load_annotations

    mode = str(result.meta.get("mode", "protomer"))
    table = DifferenceTable(
        reference=reference_name, mobile=mobile_name,
        reference_species=reference_species, mobile_species=mobile_species,
        fit_mode=mode, rmsd=float(result.rmsd), n_common=int(result.n_common),
        pore=pore or PoreComparison())

    convert = None
    if reference_species == mobile_species:
        table.numbering_route = "both entries read in one numbering"
    elif {reference_species, mobile_species} <= CONVERTIBLE:
        from ..core.sequence import numbering_map_for
        convert = numbering_map_for(reference_species, mobile_species)
        table.numbering_route = (
            "joined through the curated human-mouse global alignment "
            "(piezo1.core.sequence.load_numbering_map), never by an offset")
    elif _both_committed(reference_species, mobile_species):
        # Any two committed reference sequences can be aligned, so a paralogue
        # or an invertebrate piezo gets its per-residue rows too. What is
        # refused is a numbering this project holds no sequence for, where the
        # conversion could only be guessed.
        from ..core.sequence import numbering_map_for
        convert = numbering_map_for(reference_species, mobile_species)
        table.numbering_route = (
            f"joined through a global alignment of the committed "
            f"{reference_species} and {mobile_species} reference sequences "
            f"(piezo1.core.sequence.numbering_map_for), never by an offset; "
            f"identity {convert.identity:.3f} over {convert.aligned_length} "
            f"aligned positions")
    else:
        table.comparable = False
        table.numbering_route = (
            f"this project holds no curated conversion between "
            f"{reference_species} and {mobile_species} numbering, so no "
            f"residue-by-residue comparison is reported")
        table.notes.append(
            "The superposition's RMSD still stands: it was computed by "
            f"the {mode} fit, which does not join the two on residue number.")
        return table

    annotations = annotations or load_annotations(reference_species)
    categories: dict[str, str] = {}
    for residue, value in sorted(result.per_residue.items()):
        domain = annotations.domain_at(int(residue)) if annotations.annotated else None
        if domain is not None:
            categories[domain.name] = domain.category
        mobile_residue: int | None = int(residue)
        if convert is not None:
            mobile_residue = convert.convert(int(residue), reference_species)
        table.residues.append(ResidueDifference(
            reference_residue=int(residue), displacement=float(value),
            domain=domain.name if domain is not None else "",
            mobile_residue=mobile_residue, converted=convert is not None))

    table.domains = _by_domain(table.residues, categories)
    if not annotations.annotated:
        table.notes.append(
            f"No curated domains for {reference_species} numbering "
            f"({annotations.gap}), so the per-domain part is empty and the "
            f"per-residue part stands alone.")
    if mode == "aligned" and result.meta.get("cross_numbering"):
        # The table's rows are only as good as the pairing they were measured
        # on, and an alignment always produces a pairing.
        table.notes.append(
            f"Fitted on aligned residues: "
            f"{result.meta.get('same_residue', 0)} of {int(result.n_common)} "
            f"paired positions "
            f"({result.meta.get('agreement', 0.0):.1%}) are the same amino "
            f"acid in both entries.")
    if getattr(result, "reordered", False):
        table.notes.append(
            f"Protomers were rematched {tuple(result.protomer_order)}: by "
            f"chain label the fit would have been "
            f"{result.rmsd_by_label:.1f} Å instead of {result.rmsd:.2f} Å.")
    return table


def _by_domain(residues: list[ResidueDifference],
               categories: dict[str, str] | None = None
               ) -> list[DomainDifference]:
    """Aggregate per-residue displacement inside each curated domain.

    Sorted by mean displacement, largest first: the reader's question is which
    part moved, and an alphabetical list makes them find the answer themselves.
    """
    buckets: dict[str, list[ResidueDifference]] = {}
    for item in residues:
        if item.domain:
            buckets.setdefault(item.domain, []).append(item)
    out = []
    for name, members in buckets.items():
        values = np.array([m.displacement for m in members], dtype=float)
        worst = max(members, key=lambda m: m.displacement)
        out.append(DomainDifference(
            name=name, category=(categories or {}).get(name, ""),
            n_residues=len(members),
            mean=float(values.mean()), median=float(np.median(values)),
            maximum=float(values.max()), at_residue=worst.reference_residue))
    return sorted(out, key=lambda d: -d.mean)


def measure_pore_pair(reference, mobile) -> PoreComparison:
    """Both pore profiles, resampled onto the overlap of their own axes.

    Each profile is measured about that entry's **own** three-fold axis, by
    :func:`piezo1.structure.pore.pore_profile` at the registered slice step —
    not a second implementation — and the two are then put on one grid so the
    reader can read one against the other. The grid is the intersection of the
    two ranges, because outside it one of the two says nothing.
    """
    from ..structure.pore import pore_profile
    from ..structure.protomers import protomer_blocks
    from ..structure.superpose import detect_c3_axis

    profiles = {}
    for label, structure in (("reference", reference), ("mobile", mobile)):
        blocks, _residues = protomer_blocks(structure)
        if len(blocks) != 3:
            return PoreComparison(
                available=False,
                note=(f"the {label} entry resolves {len(blocks)} well-resolved "
                      f"protomers, and a three-fold axis needs three, so no "
                      f"pore profile is reported for either side"))
        profiles[label] = pore_profile(structure, detect_c3_axis(blocks))

    a, b = profiles["reference"], profiles["mobile"]
    low = max(float(a.z.min()), float(b.z.min()))
    high = min(float(a.z.max()), float(b.z.max()))
    if high <= low:
        return PoreComparison(
            available=False,
            note=("the two axial ranges do not overlap, so the profiles "
                  "cannot be put on one grid"))
    grid = np.linspace(low, high, 80)        # interface geometry: plot samples
    rows = [(float(z), float(ra), float(rb)) for z, ra, rb
            in zip(grid, np.interp(grid, a.z, a.radius),
                   np.interp(grid, b.z, b.radius))]
    return PoreComparison(
        available=True,
        reference_bottleneck=a.bottleneck_radius,
        reference_bottleneck_z=a.bottleneck_z,
        mobile_bottleneck=b.bottleneck_radius,
        mobile_bottleneck_z=b.bottleneck_z, rows=rows)
