"""The two side openings of PIEZO1, measured on a loaded entry.

Liu et al. 2025 (Neuron 113:590-604, PMID 39719701) describe ions entering the
cap vestibule through three lateral cap gates and leaving the inner vestibule
through intracellular lateral portals, with the top of the cap and the
cytoplasmic neck closed in every structure they looked at. The lateral
conduction pathway in :mod:`piezo1.physics.conduction_path` takes that route as
given and cuts the axial profile at the two curated constrictions.

This measures the openings themselves, so the route can be refused. Each band
is bounded by curated residues with the paper as their source — the cap gate
and its loops above, the transmembrane gate and the CTD constriction below —
and :func:`piezo1.structure.lateral_portal.portal_aperture` reports the widest
sphere that can travel from the axis out to bulk solvent inside it.

The number is a steric ceiling on one band of heights, not a barrier and not a
current. What it adds is the ability to say no: a band with no path out wider
than the grid step cannot carry the lateral route, whatever the pore radius
between the two bands says.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..parameters import PARAMETERS as _P

__all__ = ["SidePortals", "side_portals", "band_heights", "band_geometry"]

#: Entry is bounded by the cap gate (T2316-Y2319 human) and the loops that
#: close over it (D2310/A2312, P2366/E2367); exit by the transmembrane gate
#: (I2447/V2450/F2454) and the CTD constriction (M2467/F2468, P2510/E2511).
ENTRY_GROUPS = ("cap_gate", "cap_gate_loops")
EXIT_GROUPS = ("hydrophobic_gate", "ctd_constriction")


@dataclass(frozen=True)
class SidePortals:
    """Both side openings of one entry, each with its band and its caveat."""

    entry: object = None                 # PortalAperture or None
    exit: object = None
    numbering: str = ""
    refused: str = ""

    def conductive(self, ion_radius_a: float) -> bool:
        """Whether BOTH openings pass a sphere of that radius. Steric only."""
        if self.refused or self.entry is None or self.exit is None:
            return False
        return (self.entry.passes(ion_radius_a)
                and self.exit.passes(ion_radius_a))

    def narrowest(self) -> float:
        """The smaller of the two apertures, Angstrom; NaN when unmeasured."""
        if self.entry is None or self.exit is None:
            return float("nan")
        return min(self.entry.radius, self.exit.radius)

    def summary(self) -> str:
        if self.refused:
            return f"side portals not measured: {self.refused}"
        return (f"entry {self.entry.radius:.2f} A, exit "
                f"{self.exit.radius:.2f} A ({self.numbering} numbering); "
                f"{self.entry.caveat()}")


def band_geometry(structure, axis, groups, numbering: str,
                  pad: float | None = None, margin: float | None = None):
    """``(z_lo, z_hi, exit_radius)`` for the opening those groups bound.

    The heights are the span the residues occupy, padded, because a portal's
    mouth is wider than the residues named as its edge. The exit radius is
    their own radial extent plus ``margin``: the question is whether a sphere
    can get past *this* wall, and a larger radius asks a different question —
    on PIEZO1 it asks whether the sphere can also leave between the blades.

    ``None`` when none of them is resolved, which is refused rather than
    guessed around.
    """
    pad = _P.value("portal.band_pad") if pad is None else pad
    margin = _P.value("portal.wall_margin") if margin is None else margin
    from ..core.annotations import load_annotations

    annotations = load_annotations(numbering)
    wanted: set[int] = set()
    for group_id in groups:
        group = annotations.group(group_id)
        if group is None:
            continue
        for entry in group.detail:
            number = entry.get(numbering)
            if number is not None:
                wanted.add(int(number))
    if not wanted:
        return None
    mask = np.isin(structure.res_seq, sorted(wanted))
    if not mask.any():
        return None
    xyz = structure.xyz[mask].astype(float)
    heights = axis.project(xyz)
    return (float(heights.min() - pad), float(heights.max() + pad),
            float(axis.radial(xyz).max() + margin))


def band_heights(structure, axis, groups, numbering: str,
                 pad: float | None = None) -> tuple[float, float] | None:
    """Just the heights of :func:`band_geometry`, for callers that want them."""
    geometry = band_geometry(structure, axis, groups, numbering, pad=pad)
    return None if geometry is None else geometry[:2]


def side_portals(structure, axis=None, numbering: str = "",
                 **kwargs) -> SidePortals:
    """Measure the cap-gate opening and the intracellular portal opening."""
    from ..core.numbering_check import piezo1_numbering
    from ..structure.lateral_portal import portal_aperture
    from ..structure.protomers import protomer_blocks
    from ..structure.superpose import detect_c3_axis

    numbering = numbering or (piezo1_numbering(structure) or "")
    if not numbering:
        return SidePortals(refused="the entry's numbering could not be read, "
                                   "so the bounding residues cannot be named")
    if axis is None:
        try:
            blocks, _chains = protomer_blocks(structure)
            axis = detect_c3_axis(blocks)
        except Exception as exc:
            return SidePortals(
                numbering=numbering,
                refused=f"no three-fold axis could be detected ({exc})")

    bands = {}
    for name, groups in (("entry", ENTRY_GROUPS), ("exit", EXIT_GROUPS)):
        band = band_geometry(structure, axis, groups, numbering)
        if band is None:
            return SidePortals(
                numbering=numbering,
                refused=f"none of the residues bounding the {name} band "
                        f"({', '.join(groups)}) is resolved in this entry")
        bands[name] = band

    measured = {}
    for name, (z_lo, z_hi, exit_radius) in bands.items():
        measured[name] = portal_aperture(
            structure, axis, z_lo, z_hi,
            bulk_radius=kwargs.pop("bulk_radius", exit_radius)
            if name == "entry" else exit_radius, **kwargs)
    return SidePortals(entry=measured["entry"], exit=measured["exit"],
                       numbering=numbering)
