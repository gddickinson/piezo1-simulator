"""Frames of someone else's simulation, read without trusting them.

A student or a collaborator arrives with a trajectory: a multi-model PDB or
mmCIF written by a simulation, or an array of coordinates exported from one.
This reads either into frames the viewer can play, and **refuses** rather than
guesses whenever the file does not say what it needs to say.

The refusals are the substance of the module. A trajectory whose frames hold
different numbers of atoms is not a trajectory; an array whose second axis does
not match the structure on screen is not that structure's motion; a file with
one model is a structure, not a simulation, and saying so is more useful than
playing a single frame. Each refusal names the number that failed the check.

What it does not do: it does not read XTC, DCD or TRR, whose formats this
project has no reader for and will not guess at; it does not superpose frames
onto each other (a drift in the whole assembly is part of the simulation, and
removing it silently would change what the reader sees); and it does not
interpolate. Every frame shown is a frame that was in the file.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

__all__ = ["Trajectory", "TrajectoryError", "read_trajectory",
           "frames_from_array", "COORDINATE_SUFFIXES", "MODEL_SUFFIXES"]

#: Arrays of coordinates, which need a structure to belong to.
COORDINATE_SUFFIXES = (".npy", ".npz")

#: Coordinate files that carry their own atoms, and so stand alone.
MODEL_SUFFIXES = (".pdb", ".pdb.gz", ".ent", ".cif", ".cif.gz", ".mmcif",
                  ".mmcif.gz")


class TrajectoryError(ValueError):
    """A file that cannot be read as frames, with the reason in the message."""


@dataclass(frozen=True)
class Trajectory:
    """Frames of one simulation, in the order the file holds them."""

    #: ``(n_frames, n_atoms, 3)`` in Angstrom, as read.
    coordinates: np.ndarray
    #: Where they came from, for the provenance line on any result.
    source: str = ""
    #: The model numbers or frame indices the file gave them.
    labels: tuple = ()
    #: Anything worth saying about the read that is not a refusal.
    notes: tuple = field(default_factory=tuple)
    #: True when the labels are model numbers out of a PDB or mmCIF. An
    #: array's labels are positions in the array and calling them models
    #: would invent a provenance the file does not have.
    from_models: bool = False

    @property
    def n_frames(self) -> int:
        return int(self.coordinates.shape[0])

    @property
    def n_atoms(self) -> int:
        return int(self.coordinates.shape[1])

    def frame(self, index: int) -> np.ndarray:
        return np.asarray(self.coordinates[int(index)], dtype=np.float32)

    def drift(self) -> float:
        """How far the whole assembly's centre moves, Angstrom, first to last.

        Reported rather than removed: a reader watching a dome flatten needs to
        know whether the box itself is moving under it.
        """
        centres = self.coordinates.mean(axis=1)
        return float(np.linalg.norm(centres[-1] - centres[0]))

    def largest_step(self) -> float:
        """The largest distance any atom moves between consecutive frames.

        A simulation sampled too coarsely to animate shows up here: above a
        few Angstrom the motion between frames is a jump, not a movement, and
        the viewer says so instead of drawing it smoothly.
        """
        if self.n_frames < 2:
            return 0.0
        steps = np.linalg.norm(np.diff(self.coordinates, axis=0), axis=2)
        return float(steps.max())

    def summary(self) -> str:
        return (f"{self.n_frames} frames of {self.n_atoms} atoms from "
                f"{Path(self.source).name or 'an array'}; the assembly's "
                f"centre moves {self.drift():.1f} A from first to last and "
                f"the largest single-atom step between frames is "
                f"{self.largest_step():.1f} A")


def frames_from_array(array, structure=None, source: str = "") -> Trajectory:
    """Frames from an ``(n_frames, n_atoms, 3)`` array.

    With a ``structure``, the atom count must match it exactly: an array that
    describes a different selection — C-alphas only, say — cannot be applied to
    the atoms on screen, and applying it to the first n of them would move the
    model into nonsense while looking like it worked.
    """
    coordinates = np.asarray(array, dtype=np.float32)
    if coordinates.ndim != 3 or coordinates.shape[2] != 3:
        raise TrajectoryError(
            f"coordinates must have shape (frames, atoms, 3); this array is "
            f"{coordinates.shape}")
    if coordinates.shape[0] < 2:
        raise TrajectoryError(
            f"{coordinates.shape[0]} frame in the array: a simulation needs "
            f"at least two, and one frame is a structure — open it as one")
    if structure is not None and coordinates.shape[1] != len(structure.xyz):
        raise TrajectoryError(
            f"the array holds {coordinates.shape[1]} atoms and the structure "
            f"on screen has {len(structure.xyz)}; they cannot be the same "
            f"atoms, so the frames are not this structure's motion")
    return Trajectory(coordinates=coordinates, source=str(source),
                      labels=tuple(range(1, coordinates.shape[0] + 1)))


def _frames_from_models(path: Path) -> Trajectory:
    """Frames from the models of a multi-model PDB or mmCIF."""
    from .cif_reader import read_structure_file

    atoms = read_structure_file(path, model=None)
    models = np.asarray(atoms.get("pdbx_PDB_model_num",
                                  np.array([], dtype="U4")))
    xyz = np.asarray(atoms["xyz"], dtype=np.float32)
    if not len(models) or len(models) != len(xyz):
        raise TrajectoryError(
            f"{path.name} does not label its atoms with a model number, so "
            f"its frames cannot be told apart")

    order, counts = [], {}
    for label in models:
        if label not in counts:
            order.append(label)
            counts[label] = 0
        counts[label] += 1
    if len(order) < 2:
        raise TrajectoryError(
            f"{path.name} holds one model of {counts[order[0]]} atoms: that "
            f"is a structure, not a simulation — open it with File ▸ Open")

    sizes = {counts[label] for label in order}
    if len(sizes) != 1:
        smallest, largest = min(sizes), max(sizes)
        raise TrajectoryError(
            f"{path.name}'s models hold different numbers of atoms "
            f"({smallest} to {largest} across {len(order)} models), so they "
            f"are not frames of one system")

    frames = np.stack([xyz[models == label] for label in order])
    notes = ()
    names = np.asarray(atoms.get("label_atom_id", []))
    if len(names) == len(models):
        first = names[models == order[0]]
        if any(not np.array_equal(first, names[models == label])
               for label in order[1:]):
            notes = ("the models list their atoms in different orders; the "
                     "frames are played as written, which will look wrong",)
    return Trajectory(coordinates=frames, source=str(path), notes=notes,
                      labels=tuple(str(label) for label in order),
                      from_models=True)


def read_trajectory(path, structure=None) -> Trajectory:
    """Read frames from ``path``; raise :class:`TrajectoryError` if it cannot.

    A ``.npy`` or ``.npz`` holds coordinates alone and needs the structure on
    screen to belong to; a PDB or mmCIF carries its own atoms.
    """
    path = Path(path)
    if not path.exists():
        raise TrajectoryError(f"{path} does not exist")
    name = path.name.lower()
    if name.endswith(COORDINATE_SUFFIXES):
        loaded = np.load(path, allow_pickle=False)
        if hasattr(loaded, "files"):                      # an .npz archive
            keys = list(loaded.files)
            wanted = [k for k in ("coordinates", "xyz", "positions", "frames")
                      if k in keys]
            if not wanted and len(keys) != 1:
                raise TrajectoryError(
                    f"{path.name} holds {len(keys)} arrays ({', '.join(keys)})"
                    f" and none is named coordinates, xyz, positions or "
                    f"frames, so which one is the trajectory is a guess")
            loaded = loaded[wanted[0] if wanted else keys[0]]
        return frames_from_array(loaded, structure, source=str(path))
    if name.endswith(MODEL_SUFFIXES):
        return _frames_from_models(path)
    raise TrajectoryError(
        f"{path.name} is not a kind of file this reads: frames come from a "
        f"multi-model PDB or mmCIF, or from a .npy/.npz of coordinates. "
        f"Binary trajectory formats (XTC, DCD, TRR) are not read here — "
        f"export the frames as models first.")
