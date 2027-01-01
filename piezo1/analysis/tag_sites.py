"""A tag at a residue the reader names, measured in every state at once.

**There is no structure of any PIEZO1-tag fusion.** Nothing here is a
measurement of where a tag is; it is a measurement of where a sphere of a
stated radius of gyration *can* be, given the channel's own coordinates and a
tether of a stated length. Every number below inherits that: they say what the
coordinates allow, not what a tagged channel does.

What a planner has to answer, and what each answer is measured with:

* **How exposed is the site** — solvent accessibility of that residue summed
  over the assembled trimer (:func:`piezo1.analysis.measure.sasa`, Shrake-
  Rupley), divided by the Gly-X-Gly maximum for its amino acid
  (:data:`piezo1.analysis.features.MAX_ASA`). A buried residue cannot carry a
  tag at all, whatever the envelope says.
* **Where the site sits** — signed distance from the membrane mid-plane, which
  is the least-squares plane through the transmembrane band of all three
  protomers (:func:`piezo1.structure.planarity.planarity`), and perpendicular
  distance from the three-fold axis
  (:meth:`piezo1.structure.superpose.SymmetryAxis.radial`).
* **How much room the tag has** — the accessible volume of
  :func:`piezo1.structure.fusion.accessible_volume`, the same construction the
  HaloTag fusion model uses, with the tag body given this planner's radius of
  gyration instead of HaloTag's.
* **Resolved or in a gap** — whether the residue has a C-alpha in the
  well-resolved chains of *that* entry, and when it does not, which resolved
  residues flank the gap and how long the gap is.

Every state the catalogue holds is reported, never one. The question a tag
plan has to survive is gating: a site with 300 nm^3 of room in the curved
state and none in the flattened state is a site that fights the conformational
change, and a single-state answer cannot show that.

**Numbering.** The reader names a *human* PIEZO1 residue number. Each entry is
located in its own numbering through
:func:`piezo1.analysis.f1715_coverage.locate_residue`, never by an offset: the
human-to-mouse shift is not constant and reaches 26 residues.

**The sign convention.** Distances from the mid-plane are positive towards the
extracellular side. The sign is taken from the canonical frame, where +z is
extracellular by construction, and **not** from the detected three-fold axis,
whose direction comes out as -z on an already-framed structure as readily as
+z (the trap documented in :mod:`piezo1.structure.fusion`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.spatial import cKDTree

from ..config import REF_DIR
from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from ..structure.frame import apply_frame, canonical_transform
from ..structure.fusion import accessible_volume
from ..structure.planarity import planarity
from ..structure.protomers import well_resolved_chains
from ..structure.superpose import detect_c3_axis
from ..structure.protomers import protomer_blocks
from .f1715_coverage import NumberingRefused, locate_residue, side_chain_complete
from .features import MAX_ASA
from .measure import sasa
from .site_survey import STATE_LABELS, STATES

__all__ = ["TagBody", "SiteInState", "SitePlan", "tag_body", "site_in_state",
           "plan_tag_site", "available_states", "framed_entry",
           "PLACEMENT_IS_A_MODEL"]

#: Said on every result, because it is the only sentence that makes the rest
#: readable. Repeated rather than referenced: a number copied out of a table
#: takes its caveat with it only if the caveat is in the table.
PLACEMENT_IS_A_MODEL = (
    "PLACEMENT IS A MODEL. No structure of a PIEZO1-tag fusion exists. The "
    "tag is a sphere of its stated radius of gyration on a tether of its "
    "stated length, and the envelope reported here is where that sphere fits "
    "without overlapping the channel — not where a tag is. Only the tag "
    "body's position is clash-tested; the tether's own path is not, so a "
    "BURIED site can still show a large envelope that no linker could reach "
    "through. Read the exposure before the volume.")


@dataclass
class TagBody:
    """A tag as the clash test sees it: a radius and an attachment offset.

    Two numbers, because that is all
    :func:`piezo1.structure.fusion.accessible_volume` reads off a tag. Giving
    it this instead of a :class:`~piezo1.structure.fusion.HaloTag` is what lets
    a reader plan a tag whose structure nobody has downloaded, or no tag at all
    (``anchor_to_centre = 0``, a dye on the linker itself).
    """

    radius_of_gyration: float = field(
        default_factory=lambda: _P.value("tagplan.tag_radius_of_gyration"))
    anchor_to_centre: float = field(
        default_factory=lambda: _P.value("tagplan.tag_anchor_to_centre"))

    def summary(self) -> str:
        return (f"tag body: radius of gyration {self.radius_of_gyration:.1f} A, "
                f"attachment point {self.anchor_to_centre:.1f} A from its centre")


def tag_body(radius_of_gyration: float | None = None,
             anchor_to_centre: float | None = None,
             measured: bool = True) -> TagBody:
    """The tag the planner places, measured from 6U32 where that is available.

    With ``measured`` and PDB 6U32 downloaded, the radius of gyration and the
    attachment offset are read off those coordinates by
    :func:`piezo1.structure.fusion.load_halotag` — 17.6 A and 19.9 A. Without
    the file they come from the registry, which holds the same two numbers
    measured the same way. Either argument given explicitly wins over both.

    **Nothing reported by default calls this.** :class:`TagBody` reads the
    registry, so a plan reproduces on a machine that has never downloaded
    6U32; this helper exists to check the registered values against the
    coordinates they came from. The two differ in the fourth digit — 17.5923 A
    measured against 17.59 registered — which moves the 7WLT envelope at human
    2456 from 1,632 clash-free positions to 1,630.
    """
    if radius_of_gyration is None or anchor_to_centre is None:
        if measured:
            try:
                from ..structure.fusion import load_halotag
                tag = load_halotag()
                radius_of_gyration = (tag.radius_of_gyration
                                      if radius_of_gyration is None
                                      else radius_of_gyration)
                anchor_to_centre = (tag.anchor_to_centre
                                    if anchor_to_centre is None
                                    else anchor_to_centre)
            except (FileNotFoundError, ValueError, IndexError):
                pass
    kwargs = {}
    if radius_of_gyration is not None:
        kwargs["radius_of_gyration"] = float(radius_of_gyration)
    if anchor_to_centre is not None:
        kwargs["anchor_to_centre"] = float(anchor_to_centre)
    return TagBody(**kwargs)


@dataclass
class SiteInState:
    """One named residue, in one deposited entry, as a tag site."""

    entry: str
    state: str
    numbering: str = ""
    residue_in_entry: int | None = None
    residue_name: str = ""
    chain: str = ""
    resolved: bool = False
    resolved_in_all_protomers: bool = False
    side_chain_resolved: bool = False
    gap_before: int | None = None
    gap_after: int | None = None
    gap_length: int | None = None
    relative_sasa: float = float("nan")
    absolute_sasa: float = float("nan")      # A^2
    distance_to_midplane: float = float("nan")   # A, + extracellular
    bilayer_half_thickness: float = float("nan")  # A
    distance_to_axis: float = float("nan")       # A
    accessible_positions: int = 0
    accessible_volume: float = float("nan")      # nm^3
    occluded_fraction: float = float("nan")
    centroid_clearance: float = float("nan")     # A
    reach: float = float("nan")                  # A
    refusal: str = ""

    @property
    def exposed(self) -> bool:
        """Relative accessibility above the registered buried/exposed cut."""
        if not np.isfinite(self.relative_sasa):
            return False
        return bool(self.relative_sasa >= _P.value("tagplan.exposed_relative_sasa"))

    @property
    def in_the_bilayer(self) -> bool:
        """Within half a bilayer of the fitted mid-plane, so tagging it would
        put the tag in lipid rather than in water."""
        if not (np.isfinite(self.distance_to_midplane)
                and np.isfinite(self.bilayer_half_thickness)):
            return False
        return bool(abs(self.distance_to_midplane)
                    <= self.bilayer_half_thickness)

    @property
    def has_room(self) -> bool:
        return self.accessible_positions > 0

    @property
    def gap_kind(self) -> str:
        """Which kind of unmodelled position this is, in words.

        An internal gap, the stretch before the first modelled residue and the
        stretch after the last are three different facts about a construct, and
        reporting all three as "a gap of None residues" was the first draft's
        mistake: a terminus has no length because it has no far end.
        """
        if self.resolved:
            return ""
        if self.gap_before is None and self.gap_after is None:
            return "the entry models no residue at all"
        if self.gap_before is None:
            return f"before the first modelled residue ({self.gap_after})"
        if self.gap_after is None:
            return f"after the last modelled residue ({self.gap_before})"
        return (f"inside a gap of {self.gap_length} unmodelled residues, "
                f"between {self.gap_before} and {self.gap_after}")

    def summary(self) -> str:
        if self.refusal:
            return f"{self.entry} ({self.state}): {self.refusal}"
        if not self.resolved:
            return (f"{self.entry} ({self.state}): residue "
                    f"{self.residue_in_entry} is NOT MODELLED — "
                    f"{self.gap_kind}; nothing can be measured at a position "
                    f"the entry does not hold")
        burial = ("" if self.exposed else
                  " — BURIED, so the volume below assumes a linker that could "
                  "reach out through the protein, which is not tested")
        return (f"{self.entry} ({self.state}): {self.residue_name}"
                f"{self.residue_in_entry} is {self.relative_sasa:.0%} exposed, "
                f"{self.distance_to_midplane:+.0f} A from the membrane "
                f"mid-plane and {self.distance_to_axis:.0f} A from the pore "
                f"axis; the tag has {self.accessible_volume:.0f} nm^3 over "
                f"{self.accessible_positions} positions, "
                f"{self.occluded_fraction:.0%} of its reach blocked{burial}")

    def row(self) -> dict:
        """The state as one flat row, for a table or a CSV."""
        return {"entry": self.entry, "state": self.state,
                "numbering": self.numbering,
                "residue_in_entry": self.residue_in_entry,
                "residue": self.residue_name,
                "resolved": self.resolved,
                "resolved_in_all_protomers": self.resolved_in_all_protomers,
                "side_chain_resolved": self.side_chain_resolved,
                "gap_length": self.gap_length,
                "not_modelled_because": self.gap_kind,
                "relative_sasa": self.relative_sasa,
                "sasa_A2": self.absolute_sasa,
                "exposed": self.exposed,
                "distance_to_midplane_A": self.distance_to_midplane,
                "in_the_bilayer": self.in_the_bilayer,
                "distance_to_pore_axis_A": self.distance_to_axis,
                "tag_reach_A": self.reach,
                "accessible_positions": self.accessible_positions,
                "accessible_volume_nm3": self.accessible_volume,
                "occluded_fraction": self.occluded_fraction,
                "clearance_at_centroid_A": self.centroid_clearance,
                "room_for_the_tag": self.has_room,
                "refusal": self.refusal}


@dataclass
class SitePlan:
    """One human residue number as a tag site, across every state measured."""

    residue: int                       # human numbering
    states: list[SiteInState] = field(default_factory=list)
    tag: TagBody = field(default_factory=TagBody)
    linker_residues: int = 0
    meta: dict = field(default_factory=dict)

    @property
    def measured(self) -> list[SiteInState]:
        return [s for s in self.states if s.resolved and not s.refusal]

    def survives_gating(self) -> bool:
        """Room for the tag in **every** state that could be measured.

        The question a single state cannot answer. False when any measured
        state leaves the tag no clash-free position, and False when no state
        could be measured at all — an unanswered question is not a pass.
        """
        return bool(self.measured) and all(s.has_room for s in self.measured)

    def volume_range(self) -> tuple[float, float]:
        values = [s.accessible_volume for s in self.measured
                  if np.isfinite(s.accessible_volume)]
        return (min(values), max(values)) if values else (float("nan"),) * 2

    def summary(self) -> str:
        measured = self.measured
        if not measured:
            return (f"human {self.residue}: no state could be measured "
                    f"({len(self.states)} tried)")
        low, high = self.volume_range()
        verdict = ("room in every state measured" if self.survives_gating()
                   else "NO room in at least one state")
        return (f"human {self.residue}: {len(measured)} of {len(self.states)} "
                f"states measured, tag envelope {low:.0f}-{high:.0f} nm^3, "
                f"{verdict} — {PLACEMENT_IS_A_MODEL}")


def available_states(entries=None) -> list[str]:
    """Catalogue entries that are downloaded, in the catalogue's own order.

    The four gating states come from :data:`piezo1.analysis.site_survey.STATES`
    rather than from a list of this module's own, so the planner and the cavity
    sweep cannot come to disagree about which entries the states are.
    """
    wanted = list(STATES if entries is None else entries)
    return [e for e in wanted
            if (REF_DIR / "structures" / f"{e}.cif").exists()]


def framed_entry(entry: str) -> Structure:
    """The entry in the canonical frame: axis on z, cytosolic side at -z."""
    from .f1715_procedure import load_entry
    structure = load_entry(entry)
    return apply_frame(structure, canonical_transform(structure))


def _gap_around(structure: Structure, chain: str, residue: int
                ) -> tuple[int | None, int | None, int | None]:
    """The resolved residues flanking an unmodelled position, and the span."""
    modelled = np.unique(structure.res_seq[
        structure.mask_ca() & ~structure.hetero & (structure.chain == chain)])
    below = modelled[modelled < residue]
    above = modelled[modelled > residue]
    before = int(below.max()) if len(below) else None
    after = int(above.min()) if len(above) else None
    if before is None or after is None:
        return before, after, None
    return before, after, int(after - before - 1)


def _relative_sasa(structure: Structure, chain: str, residue: int
                   ) -> tuple[float, float]:
    """(fraction of the Gly-X-Gly maximum, absolute A^2) for one residue.

    Computed on the **assembled trimer**, because a tag site at a protomer
    interface is only buried when the other protomers are there, and a
    per-protomer accessibility would call it exposed.
    """
    protein = structure.mask_protein() & ~structure.hetero
    result = sasa(structure, mask=protein)
    sub = structure.subset(protein)
    pick = np.flatnonzero((sub.residue_seq == residue)
                          & (sub.residue_chain == chain))
    if not len(pick):
        return float("nan"), float("nan")
    index = int(pick[0])
    area = float(result.residue[index])
    maximum = MAX_ASA.get(str(sub.residue_name[index]))
    return (area / maximum if maximum else float("nan")), area


def _midplane(structure: Structure, numbering: str):
    """The trimer's transmembrane plane, with its normal pointing out of the cell.

    Returns ``(PlaneFit, oriented normal, half the bilayer thickness)`` or
    ``None`` when the entry resolves too little of the band to fit one.
    """
    try:
        comparison = planarity(structure, numbering)
    except (ValueError, FileNotFoundError, KeyError):
        return None
    normal = np.asarray(comparison.trimer.normal, dtype=float)
    # The canonical frame puts the extracellular side at +z, so the normal is
    # flipped to agree with it. The detected three-fold axis is NOT used: its
    # sign is not fixed and comes out -z on framed entries.
    if normal[2] < 0.0:
        normal = -normal
    half = 0.5 * _P.value("membrane.thickness") * 10.0
    return comparison.trimer, normal, half


def site_in_state(entry: str, human_residue: int, tag: TagBody | None = None,
                  linker_residues: int | None = None,
                  spacing: float | None = None) -> SiteInState:
    """Measure one named residue as a tag site in one deposited entry."""
    tag = tag or TagBody()
    state = SiteInState(entry=entry, state=STATE_LABELS.get(entry, entry))
    try:
        structure = framed_entry(entry)
    except (FileNotFoundError, OSError) as exc:
        state.refusal = f"not downloaded ({exc})"
        return state
    try:
        number = locate_residue(structure, int(human_residue))
    except NumberingRefused as exc:
        state.refusal = str(exc)
        return state
    from ..core.numbering_check import piezo1_numbering
    state.numbering = piezo1_numbering(structure) or ""
    state.residue_in_entry = int(number)

    chains = well_resolved_chains(structure)
    if len(chains) < 3:
        state.refusal = (f"{len(chains)} well-resolved protomer chains; a tag "
                         f"envelope needs the assembled trimer around the site")
        return state
    chain = chains[0]
    here = (structure.mask_ca() & ~structure.hetero
            & (structure.chain == chain) & (structure.res_seq == number))
    present = [c for c in chains
               if (structure.mask_ca() & ~structure.hetero
                   & (structure.chain == c) & (structure.res_seq == number)).any()]
    state.resolved_in_all_protomers = len(present) == len(chains)
    if not here.any():
        before, after, length = _gap_around(structure, chain, number)
        state.gap_before, state.gap_after, state.gap_length = before, after, length
        return state

    state.resolved = True
    state.chain = str(chain)
    state.residue_name = str(structure.res_name[here][0])
    state.side_chain_resolved = side_chain_complete(structure, chain, number)
    state.relative_sasa, state.absolute_sasa = _relative_sasa(
        structure, chain, number)

    anchor = structure.xyz[here][0].astype(np.float64)
    plane = _midplane(structure, state.numbering or "human")
    if plane is not None:
        fit, normal, half = plane
        state.distance_to_midplane = float(
            (anchor - np.asarray(fit.point, dtype=float)) @ normal)
        state.bilayer_half_thickness = float(half)
    blocks, _ = protomer_blocks(structure)
    if len(blocks) >= 3:
        state.distance_to_axis = float(
            detect_c3_axis(blocks).radial(anchor[None, :])[0])

    volume = accessible_volume(structure, anchor, tag,
                               linker_residues=linker_residues,
                               spacing=spacing)
    state.reach = float(volume.reach)
    state.accessible_positions = len(volume)
    state.accessible_volume = float(volume.volume)
    state.occluded_fraction = float(volume.occluded_fraction)
    if len(volume):
        protein = structure.mask_protein() & ~structure.hetero
        tree = cKDTree(structure.xyz[protein].astype(np.float64))
        state.centroid_clearance = float(tree.query(volume.centroid)[0])
    return state


def plan_tag_site(human_residue: int, entries=None, tag: TagBody | None = None,
                  linker_residues: int | None = None,
                  spacing: float | None = None) -> SitePlan:
    """Measure one site in every downloaded state of the catalogue.

    ``entries`` defaults to the four gating states the cavity sweep uses; any
    entry not downloaded is dropped by :func:`available_states` rather than
    reported as a refusal, because a file nobody fetched is not a finding.
    """
    tag = tag or TagBody()
    linker = int(_P.value("fusion.linker_residues")
                 if linker_residues is None else linker_residues)
    states = [site_in_state(entry, human_residue, tag=tag,
                            linker_residues=linker, spacing=spacing)
              for entry in available_states(entries)]
    return SitePlan(
        residue=int(human_residue), states=states, tag=tag,
        linker_residues=linker,
        meta={"tag": tag.summary(),
              "linker_residues": linker,
              "per_residue_extension_A": _P.value("fusion.residue_extension"),
              "clash_clearance_A": _P.value("fusion.clash_clearance"),
              "exposed_above": _P.value("tagplan.exposed_relative_sasa"),
              "note": PLACEMENT_IS_A_MODEL})
