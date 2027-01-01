"""Whether a pore conducts, with both criteria read off the route ions take.

**The rule.**

    Both criteria are judged on the CONDUCTION PATH. Residues an ion never
    passes cannot dewet its route, and a constriction it never meets cannot
    block it. On the axial pathway the path is the whole axis.

    A pore conducts when neither criterion refuses it.

**What changed, and what it costs.** Until 2027-01-01 the hydrophobic gate was
read off the whole axis on every pathway, on the ground that Rao et al.'s 0.55
cutoff is a sum over a whole channel's lining. Their paper does not say so: it
scores "the pore-lining residues of a given channel", gives no stretch, and
does not mention side openings. George decided that the lining is judged on the
route. The route scores were already known when that was decided.

===========================  ============  ============
score                        axial         lateral
===========================  ============  ============
7WLT                         1.00          0.16
6B3R                         1.51          0.00
8IXO                         0.98          0.00
===========================  ============  ============

The intermediate-open 8IXO now conducts, as Liu et al.'s Figure 5D says it
should. The price is that **the lining refuses no entry on the lateral route**:
the highest route score is 0.16. Nine of 15 curved entries then conduct, 7WLT
among them, where the paper counts about zero ions.

**Why the curved entries get through.** The route starts below the cap, so the
model never asks whether the side entrance is open. It is the entrance that
differs: its two loops (A2328-P2382) stand about 5 A apart in 7WLT and 16 A
in 8IXO. :func:`side_entrance` measures it and every lateral verdict states it.
It is reported beside the verdict, not used in it: the flattened 7WLU has the
closed spacing too, and the paper counts about 10 ions through it.

The Round 84d lateral conductances stay superseded: they were computed before
the pore search and the wetting score were corrected.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

__all__ = ["RULE", "ConductionVerdict", "conduction_verdict",
           "side_entrance"]

RULE = (
    "hydrophobic gate and steric occlusion both judged on the conduction path, "
    "because a residue the ions never pass cannot stop them; Rao et al.'s "
    "cutoff was set on whole channels and is applied here to a route"
)

#: Liu et al. 2025, Figure 3: the A2328-P2382 spacing with the cap gate closed
#: (PIEZO1-Curved) and open (S2472E-Intermediate), Angstrom.
ENTRANCE_CLOSED_A, ENTRANCE_OPEN_A = 4.3, 16.2


def side_entrance(structure) -> tuple[float, str]:
    """The cap gate's loop spacing, and the published state it is nearer to.

    NaN and an empty string where the loops are not resolved. A description,
    not a criterion: no verdict depends on it.
    """
    from ..core.annotations import load_annotations
    from ..core.numbering_check import piezo1_numbering
    from .liu2025_panels import pair_distance

    numbering = piezo1_numbering(structure)
    if numbering is None:
        return float("nan"), ""
    # The paper's numbers are mouse; a human entry has its own, 16 lower here.
    number = {d["human"]: d[numbering] for d in
              load_annotations(numbering).group("cap_gate_loops").detail}
    # The atoms the published distance uses; C-alpha where there are no side
    # chains, as in 11ZC.
    for atoms in (("CG", "CB"), ("CA",)):
        gap = pair_distance(structure, number[2312], number[2366],
                            ("CB", "CA"), atoms, across_protomers=True)
        if gap is not None:
            break
    else:
        return float("nan"), ""
    nearer_open = abs(gap - ENTRANCE_OPEN_A) < abs(gap - ENTRANCE_CLOSED_A)
    return gap, "open" if nearer_open else "closed"


@dataclass
class ConductionVerdict:
    """The verdict on one route, with the whole-axis score kept beside it."""

    conductive: bool
    #: The wetting prediction over the route's own lining.
    wetting: object = None
    #: The same over the whole axis. The same object on the axial pathway.
    axis_wetting: object = None
    #: The chosen route.
    path: object = None
    #: Narrowest radius on the route, Angstrom — not on the full axis.
    steric_radius: float = float("nan")
    reasons: list = field(default_factory=list)
    #: The side entrance's loop spacing (Angstrom) and nearer published state.
    entrance: tuple = (float("nan"), "")
    #: The measured side openings (:class:`piezo1.analysis.portals.SidePortals`)
    #: on a lateral route, ``None`` on the axial one, where they are not used.
    portals: object = None

    @property
    def hydrophobic_gate(self) -> bool:
        return bool(getattr(self.wetting, "hydrophobic_gate", False))

    @property
    def sterically_occluded(self) -> bool:
        from .hydration import WATER_RADIUS_NM

        return bool(np.isfinite(self.steric_radius)
                    and self.steric_radius / 10.0 < WATER_RADIUS_NM)

    def summary(self) -> str:
        """Both halves and the route they were read on. Never abbreviated."""
        route = getattr(self.path, "pathway", "?").replace("_", " ")
        score = getattr(self.wetting, "score", float("nan"))
        text = (f"score {score:.2f} and narrowest "
                f"{self.steric_radius / 10:.3f} nm on the {route} route")
        if self.axis_wetting is not self.wetting:
            text += f" (score {self.axis_wetting.score:.2f} on the full axis)"
        text += f" -> {'conductive' if self.conductive else 'non-conductive'}"
        if self.reasons:
            text += " (" + " + ".join(self.reasons) + ")"
        return text

    def portal_note(self) -> str:
        """What the openings the route uses measure. Empty on the axial route."""
        if self.portals is None:
            return ""
        if self.portals.refused:
            return f"side openings not measured ({self.portals.refused})"
        entry, exit_ = self.portals.entry, self.portals.exit
        return (f"widest sphere through the cap gates {entry.radius:.2f} A and "
                f"through the intracellular portals {exit_.radius:.2f} A "
                f"(steric ceilings, {self.portals.numbering} numbering)")

    def entrance_note(self) -> str:
        """What the lateral route leaves out. Empty where it does not apply."""
        gap, state = self.entrance
        if not state:
            return ""
        ignored = (", which this model ignores"
                   if state == "closed" and self.conductive else "")
        return (f"side entrance looks {state}{ignored} (cap gate loops "
                f"{gap:.1f} A apart; {ENTRANCE_CLOSED_A} closed and "
                f"{ENTRANCE_OPEN_A} open in Liu et al. 2025)")

    def for_solver(self):
        """This verdict in the shape `solve_pnp` gates on.

        Passing the raw full-axis prediction instead re-imposes the axial
        steric block on a route chosen to avoid it, and the solver returns
        0 pS for a pore this verdict says conducts.
        """
        from types import SimpleNamespace

        return SimpleNamespace(
            available=True,
            hydrophobic_gate=self.hydrophobic_gate,
            sterically_occluded=self.sterically_occluded,
            conductive=self.conductive,
            score=getattr(self.wetting, "score", float("nan")),
            summary=self.summary)

    def caveat(self) -> str:
        """The rule, the route's own limits and the side entrance."""
        parts = [RULE]
        if self.path is not None:
            parts.append(self.path.caveat())
        if self.portal_note():
            parts.append(self.portal_note())
        if self.entrance_note():
            parts.append(self.entrance_note())
        return " · ".join(parts)


#: How far either side of the narrowest slice the true minimum is looked for,
#: and how finely. Arithmetic, not physics: one slice is 1 A by default.
_REFINE_A, _REFINE_STEPS = 1.0, 21


def _narrowest(structure, path) -> float:
    """The route's smallest radius at any height, not only at a slice.

    5Z10 read 1.46-1.50 A depending on where the slices fell, either side of
    the 1.5 A a water molecule needs.
    """
    from ..structure.pore import radius_at

    z = np.asarray(path.profile.z, dtype=float)
    radius = np.asarray(path.profile.radius, dtype=float)
    if not len(radius):
        return float("nan")
    at = z[int(np.argmin(radius))]
    heights = np.linspace(max(at - _REFINE_A, z.min()),
                          min(at + _REFINE_A, z.max()), _REFINE_STEPS)
    return float(min(radius.min(),
                     radius_at(structure, path.profile, heights).min()))


def _portal_reasons(portals, pathway_uses: dict) -> list:
    """Refusals the measured openings force, with the number that forces each.

    The criterion is the one the axial route already applies along the pore:
    a sphere the size of a water molecule must fit. An opening narrower than
    that cannot pass a hydrated ion either, whatever the radius between the
    two openings is. A measurement that was refused forces nothing — an
    unknown is not a closure — and says so in the note instead.
    """
    from .hydration import WATER_RADIUS_NM

    if portals is None or portals.refused:
        return []
    water = WATER_RADIUS_NM * 10.0
    reasons = []
    for name, (aperture, label) in pathway_uses.items():
        if aperture is None:
            continue
        if not aperture.open_to_bulk:
            reasons.append(
                f"the {label} are sealed: no path out of the vestibule "
                f"wider than the {aperture.grid_step:.2f} A search step "
                f"between z = {aperture.band[0]:.1f} and "
                f"{aperture.band[1]:.1f} A")
        elif aperture.radius < water:
            reasons.append(
                f"the {label} pass only a {aperture.radius:.2f} A sphere, "
                f"below the {water:.2f} A radius of a water molecule")
    return reasons


def conduction_verdict(structure, profile, pathway: str = "axial", grid=None,
                       portals=True) -> ConductionVerdict:
    """Apply the rule above to one structure.

    ``pathway="axial"`` makes the two profiles the same object, so the answer
    is **bit-identical** to reading `predict_wetting(...).conductive` directly
    — every number recorded before this module existed is reproduced. A test
    asserts that on every downloaded entry rather than on one.
    """
    from ..physics.conduction_path import conduction_path
    from .hydration import load_grid, predict_wetting, restrict_to

    grid = grid if grid is not None else load_grid()
    path = conduction_path(structure, profile, pathway)
    whole = predict_wetting(structure, profile, grid=grid)

    if path.is_axial:
        radius = np.asarray(path.profile.radius, dtype=float)
        steric = float(radius.min()) if len(radius) else float("nan")
        wetting, entrance = whole, (float("nan"), "")
    else:
        steric = _narrowest(structure, path)
        z = path.profile.z
        wetting = restrict_to(whole, float(z.min()), float(z.max()), steric)
        entrance = (side_entrance(structure)
                    if path.dropped_entry else (float("nan"), ""))

    measured = None
    if not path.is_axial and portals:
        from .portals import side_portals

        measured = side_portals(structure)

    verdict = ConductionVerdict(
        conductive=False, wetting=wetting, axis_wetting=whole, path=path,
        steric_radius=steric, entrance=entrance, portals=measured)
    if not getattr(wetting, "available", False):
        verdict.reasons.append(
            getattr(wetting, "verdict", "wetting unavailable"))
        return verdict

    if measured is not None:
        # Only the openings this route actually uses: a route that keeps the
        # axial entry is not answerable for the cap gates.
        verdict.reasons.extend(_portal_reasons(measured, {
            "entry": (measured.entry if path.dropped_entry else None,
                      "cap gates"),
            "exit": (measured.exit if path.dropped_exit else None,
                     "intracellular portals")}))
    if verdict.hydrophobic_gate:
        verdict.reasons.append(
            f"hydrophobic gate: the lining would dewet (score "
            f"{wetting.score:.2f} > cutoff)")
    if verdict.sterically_occluded:
        verdict.reasons.append(
            f"sterically occluded: the route narrows to "
            f"{steric:.2f} A, below the radius of a water molecule")
    verdict.conductive = not verdict.reasons
    return verdict
