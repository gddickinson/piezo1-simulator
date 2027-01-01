"""The pore and the dome of one frame of a simulation.

Playing a trajectory shows motion; this says what the motion did. For each
frame the same two measurements the viewer makes on a deposited entry — the
pore's narrowest radius and where it is, and the dome's height and radius —
are made on that frame's coordinates, through the same functions, so a curve
over a trajectory is comparable with the numbers recorded for the deposited
structures rather than being a second scale that happens to look similar.

Each frame costs a pore profile, about a second on a PIEZO1 trimer, so nothing
here is computed during playback: :func:`measure_frames` is given a frame list
and reports progress, and the viewer runs it off the interface thread.

Two things are deliberately not done. The axis is **re-detected on every
frame** rather than held fixed from the first, because a conduction radius
measured about a stale axis is a number about the wrong line; the cost is that
a frame whose protomers have drifted out of three-fold symmetry is refused,
and the refusal is reported for that frame instead of a radius. And no frame is
interpolated: a measurement belongs to a frame that was in the file.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

__all__ = ["FrameMeasure", "measure_frame", "measure_frames", "MEASURE_FIELDS"]

#: The columns a measured trajectory exports as, in order.
MEASURE_FIELDS = ("frame", "label", "bottleneck_radius_A", "bottleneck_z_A",
                  "bottleneck_residues", "dome_depth_A", "dome_curvature_nm",
                  "dome_footprint_A", "dome_excess_area_nm2", "dome_caution",
                  "refused")


@dataclass
class FrameMeasure:
    """One frame's numbers, or the reason it has none."""

    frame: int
    label: str = ""
    bottleneck_radius: float = float("nan")
    bottleneck_z: float = float("nan")
    bottleneck_residues: tuple = ()
    #: Peak-to-trough height of the membrane dome, Angstrom.
    dome_depth: float = float("nan")
    #: Radius of curvature of the mid-membrane surface, nm. A flat dome reads
    #: low here and ``dome_caution`` says so — the same caution the viewer
    #: prints beside a deposited entry's radius.
    dome_curvature: float = float("nan")
    dome_footprint: float = float("nan")
    #: Area the bilayer would gain if the dome flattened, nm^2.
    dome_excess_area: float = float("nan")
    dome_caution: str = ""
    refused: str = ""

    def row(self) -> dict:
        return {
            "frame": self.frame,
            "label": self.label,
            "bottleneck_radius_A": self.bottleneck_radius,
            "bottleneck_z_A": self.bottleneck_z,
            "bottleneck_residues": " ".join(
                str(r) for r in self.bottleneck_residues),
            "dome_depth_A": self.dome_depth,
            "dome_curvature_nm": self.dome_curvature,
            "dome_footprint_A": self.dome_footprint,
            "dome_excess_area_nm2": self.dome_excess_area,
            "dome_caution": self.dome_caution,
            "refused": self.refused,
        }

    def summary(self) -> str:
        if self.refused:
            return f"frame {self.label or self.frame}: {self.refused}"
        text = (f"frame {self.label or self.frame}: pore "
                f"{self.bottleneck_radius:.2f} A at z = "
                f"{self.bottleneck_z:.1f} A")
        if np.isfinite(self.dome_depth):
            text += (f", dome {self.dome_depth / 10:.1f} nm deep over a "
                     f"{self.dome_footprint / 10:.1f} nm footprint, radius of "
                     f"curvature {self.dome_curvature:.1f} nm"
                     f"{' (reads low: too flat for a sphere fit)' if self.dome_caution else ''}")
        return text


def _with_coordinates(structure, xyz):
    """``structure`` with ``xyz`` in place of its own coordinates."""
    import copy

    moved = copy.copy(structure)
    moved.xyz = np.asarray(xyz, dtype=np.float32)
    return moved


def measure_frame(structure, xyz, frame: int = 0, label: str = "",
                  dome: bool = True) -> FrameMeasure:
    """Measure one frame's pore and dome. Never raises: it refuses."""
    from ..structure.pore import pore_profile
    from ..structure.protomers import protomer_blocks
    from ..structure.superpose import detect_c3_axis

    moved = _with_coordinates(structure, xyz)
    measure = FrameMeasure(frame=frame, label=label or str(frame))
    try:
        blocks, _chains = protomer_blocks(moved)
        axis = detect_c3_axis(blocks)
    except Exception as exc:
        measure.refused = (f"no three-fold axis in this frame, so there is no "
                           f"line to measure a pore about ({exc})")
        return measure
    try:
        profile = pore_profile(moved, axis)
        measure.bottleneck_radius = float(profile.bottleneck_radius)
        measure.bottleneck_z = float(profile.bottleneck_z)
        measure.bottleneck_residues = tuple(profile.bottleneck_lining()[:6])
    except Exception as exc:
        measure.refused = f"the pore could not be profiled ({exc})"
        return measure
    if not dome:
        return measure
    try:
        from ..core.numbering_check import piezo1_numbering
        from ..structure.geometry import measure_dome, tm_surface_points

        numbering = piezo1_numbering(moved)
        if not numbering:
            measure.refused = (
                "pore measured; the dome was not, because the membrane "
                "surface is taken from the transmembrane residues of a named "
                "numbering and this frame's could not be read")
            return measure
        surface = tm_surface_points(moved, numbering)[0]
        shape = measure_dome(blocks, surface)
        measure.dome_depth = float(shape.dome_depth)
        measure.dome_curvature = float(shape.radius_of_curvature) / 10.0
        measure.dome_footprint = float(shape.footprint_radius)
        measure.dome_excess_area = float(shape.excess_area) / 100.0
        measure.dome_caution = shape.caution
    except Exception as exc:
        measure.refused = (f"pore measured; the dome was not "
                           f"({type(exc).__name__}: {exc})")
    return measure


def measure_frames(structure, trajectory, frames=None, dome: bool = True,
                   progress=None, cancelled=None) -> list:
    """Measure every frame in ``frames`` (default: all of them).

    ``progress(done, total, measure)`` is called after each frame and
    ``cancelled()`` is consulted before each, so a reader who started this on a
    500-frame trajectory can stop it and keep what it has.
    """
    indices = (list(range(trajectory.n_frames)) if frames is None
               else [int(f) for f in frames])
    out = []
    for done, index in enumerate(indices, start=1):
        if cancelled is not None and cancelled():
            break
        label = (trajectory.labels[index]
                 if index < len(trajectory.labels) else str(index + 1))
        measure = measure_frame(structure, trajectory.frame(index),
                                frame=index, label=str(label), dome=dome)
        out.append(measure)
        if progress is not None:
            progress(done, len(indices), measure)
    return out
