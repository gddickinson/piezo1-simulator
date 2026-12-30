"""Drawing a set of residues on top of the model, in one of three styles.

Extracted from `component_controller`, which had the only copy, when selection
groups needed the same thing: a user's named group and a curated component are
both "these residues, drawn this way, in this colour", and two implementations
of that would drift.

The bond rule is the part worth keeping in view: bonds are drawn **within a
residue only**. A bond between two residues would read as a contact, which
`interaction_controller` draws by published criteria — two overlays claiming
the same thing by different rules is the duplication this project bans.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

__all__ = ["STYLES", "StyleSpec", "residue_bonds", "paint_residues",
           "BOND_RADIUS", "STICK_JOINT_RADIUS"]

#: Radius of a drawn bond, and of the joint spheres that make sticks meet
#: cleanly without reading as balls.
BOND_RADIUS = 0.28
STICK_JOINT_RADIUS = 0.28
#: Ball radius in ball-and-stick: large enough to read as an atom, small
#: enough that the stick is still visible through it.
BALL_RADIUS = 0.55
#: Two heavy atoms closer than this are bonded. Covers every bond length in a
#: protein side chain with margin, and is short enough not to join atoms that
#: merely sit near each other.
_BOND_CUTOFF = 1.9


@dataclass(frozen=True)
class StyleSpec:
    label: str
    draws_bonds: bool


#: How a group of residues can be drawn. The keys are stored in sessions, so
#: they are not renamed; the labels are what the user reads.
STYLES: dict[str, StyleSpec] = {
    "spheres": StyleSpec("Spheres (van der Waals)", False),
    "sticks": StyleSpec("Sticks", True),
    "ball_and_stick": StyleSpec("Ball and stick", True),
}


def residue_bonds(structure, mask: np.ndarray):
    """Heavy-atom bonds within each selected residue, as start/end points."""
    index = np.flatnonzero(mask)
    if len(index) < 2:
        return (np.zeros((0, 3), np.float32),) * 2
    xyz = structure.xyz[index].astype(np.float64)
    residue = structure.res_seq[index]
    chain = structure.chain[index]

    starts: list = []
    ends: list = []
    for res, ch in set(zip(residue.tolist(), chain.tolist())):
        here = np.flatnonzero((residue == res) & (chain == ch))
        if len(here) < 2:
            continue
        points = xyz[here]
        gap = np.linalg.norm(points[:, None, :] - points[None, :, :], axis=2)
        a, b = np.where(np.triu(gap < _BOND_CUTOFF, k=1))
        starts.extend(points[a])
        ends.extend(points[b])
    if not starts:
        return (np.zeros((0, 3), np.float32),) * 2
    return (np.asarray(starts, np.float32), np.asarray(ends, np.float32))


def paint_residues(scene, structure, mask: np.ndarray, *, name: str,
                   style: str, colour, alpha: float = 1.0) -> int:
    """Draw the masked atoms as `name:atoms` (and `name:bonds`), return the count.

    Replaces whatever those two batch names held, so calling it again restyles
    in place rather than stacking a second copy on the first.
    """
    spec = STYLES.get(style)
    if spec is None:
        raise ValueError(f"unknown residue style: {style!r}")
    scene.remove(f"{name}:atoms")
    scene.remove(f"{name}:bonds")
    if not mask.any():
        return 0

    xyz = structure.xyz[mask].astype(np.float32)
    if style == "spheres":
        radii = structure.vdw_radii()[mask].astype(np.float32)
    elif style == "sticks":
        radii = np.full(len(xyz), STICK_JOINT_RADIUS, np.float32)
    else:
        radii = np.full(len(xyz), BALL_RADIUS, np.float32)

    rgb = np.asarray(colour, np.float32).reshape(1, 3)
    atoms = scene.spheres(f"{name}:atoms")
    atoms.upload(xyz, radii, np.tile(rgb, (len(xyz), 1)))
    atoms.alpha = float(alpha)

    if spec.draws_bonds:
        starts, ends = residue_bonds(structure, mask)
        if len(starts):
            bonds = scene.cylinders(f"{name}:bonds")
            bonds.upload(starts, ends,
                         np.full(len(starts), BOND_RADIUS, np.float32),
                         np.tile(rgb, (len(starts), 1)))
            bonds.alpha = float(alpha)
    return int(mask.sum())
