"""Frames are read or refused by name, and a refusal carries its numbers.

The reader's job is to tell a trajectory from something that merely looks like
one. Each refusal below names the check that failed and the count that failed
it, because "could not read the file" sends a student looking in the wrong
place. The measurements on top of it are checked against the same functions a
deposited entry goes through, so a curve over a trajectory and a number in
docs/SCIENCE.md are the same quantity.
"""

from __future__ import annotations

import gzip

import numpy as np
import pytest

from piezo1.io.trajectory import (TrajectoryError, frames_from_array,
                                  read_trajectory)


def write_models(path, frames, atoms_per_frame=None, first_model=1,
                 atom_name="CA"):
    """A multi-model PDB holding ``frames`` of C-alphas."""
    lines = []
    for n, frame in enumerate(frames, start=first_model):
        lines.append(f"MODEL     {n:4d}")
        for i, (x, y, z) in enumerate(frame[:atoms_per_frame or len(frame)],
                                      start=1):
            lines.append(
                f"ATOM  {i:5d}  {atom_name:<3s} ALA A{i:4d}    "
                f"{x:8.3f}{y:8.3f}{z:8.3f}  1.00  0.00           C")
        lines.append("ENDMDL")
    path.write_text("\n".join(lines) + "\n")
    return path


@pytest.fixture
def three_frames():
    rng = np.random.default_rng(3)
    base = rng.normal(0.0, 12.0, (40, 3))
    return np.stack([base, base + 0.5, base + 1.0]).astype(np.float32)


# --------------------------------------------------------------- reading


def test_a_multi_model_pdb_reads_as_its_models(tmp_path, three_frames):
    path = write_models(tmp_path / "run.pdb", three_frames)
    trajectory = read_trajectory(path)
    assert trajectory.n_frames == 3
    assert trajectory.n_atoms == 40
    assert trajectory.labels == ("1", "2", "3")
    assert np.allclose(trajectory.frame(0), three_frames[0], atol=1e-3)


def test_a_gzipped_model_file_reads_too(tmp_path, three_frames):
    plain = write_models(tmp_path / "run.pdb", three_frames)
    path = tmp_path / "run2.pdb.gz"
    path.write_bytes(gzip.compress(plain.read_bytes()))
    assert read_trajectory(path).n_frames == 3


def test_one_model_is_refused_as_a_structure(tmp_path, three_frames):
    path = write_models(tmp_path / "one.pdb", three_frames[:1])
    with pytest.raises(TrajectoryError) as exc:
        read_trajectory(path)
    assert "one model of 40 atoms" in str(exc.value)
    assert "File" in str(exc.value), "it must say where to open it instead"


def test_models_of_different_sizes_are_refused_with_both_counts(tmp_path,
                                                               three_frames):
    wide = write_models(tmp_path / "a.pdb", three_frames[:1]).read_text()
    narrow = write_models(tmp_path / "b.pdb", three_frames[:1], 30,
                          first_model=2).read_text()
    path = tmp_path / "ragged.pdb"
    path.write_text(wide + narrow)
    with pytest.raises(TrajectoryError) as exc:
        read_trajectory(path)
    assert "30 to 40" in str(exc.value)


def test_an_array_reads_and_must_match_the_structure(three_frames):
    trajectory = frames_from_array(three_frames, None, source="memory")
    assert trajectory.n_frames == 3

    class Fake:
        xyz = np.zeros((7, 3))

    with pytest.raises(TrajectoryError) as exc:
        frames_from_array(three_frames, Fake())
    assert "40 atoms" in str(exc.value) and "7" in str(exc.value)


def test_a_single_frame_array_is_refused(three_frames):
    with pytest.raises(TrajectoryError) as exc:
        frames_from_array(three_frames[:1])
    assert "1 frame" in str(exc.value)


def test_a_wrongly_shaped_array_is_refused():
    with pytest.raises(TrajectoryError) as exc:
        frames_from_array(np.zeros((3, 40, 2)))
    assert "(3, 40, 2)" in str(exc.value)


def test_an_npz_with_several_arrays_refuses_to_guess(tmp_path, three_frames):
    path = tmp_path / "two.npz"
    np.savez(path, a=three_frames, b=three_frames)
    with pytest.raises(TrajectoryError) as exc:
        read_trajectory(path)
    assert "2 arrays" in str(exc.value)

    named = tmp_path / "named.npz"
    np.savez(named, coordinates=three_frames, notes=np.zeros(3))
    assert read_trajectory(named).n_frames == 3


def test_a_binary_trajectory_format_is_refused_by_name(tmp_path):
    path = tmp_path / "run.xtc"
    path.write_bytes(b"\x00" * 16)
    with pytest.raises(TrajectoryError) as exc:
        read_trajectory(path)
    assert "XTC" in str(exc.value)


def test_a_missing_file_says_so(tmp_path):
    with pytest.raises(TrajectoryError) as exc:
        read_trajectory(tmp_path / "nothing.pdb")
    assert "does not exist" in str(exc.value)


# ------------------------------------------------------ what it reports


def test_drift_and_step_are_reported_not_removed(three_frames):
    trajectory = frames_from_array(three_frames)
    # Every atom moves +0.5 in each coordinate per frame: the centre moves
    # sqrt(3) * 1.0 = 1.73 A over two steps, and the largest step is
    # sqrt(3) * 0.5 = 0.87 A.
    assert trajectory.drift() == pytest.approx(1.732, abs=0.01)
    assert trajectory.largest_step() == pytest.approx(0.866, abs=0.01)
    assert "1.7 A from first to last" in trajectory.summary()


def test_frames_out_of_order_are_noted_rather_than_sorted(tmp_path,
                                                          three_frames):
    """Atoms listed in a different order in one model is a note, not a fix."""
    first = write_models(tmp_path / "a.pdb", three_frames[:1]).read_text()
    second = write_models(tmp_path / "b.pdb", three_frames[1:2],
                          first_model=2, atom_name="CB").read_text()
    path = tmp_path / "mixed.pdb"
    path.write_text(first + second)
    trajectory = read_trajectory(path)
    assert trajectory.notes and "different orders" in trajectory.notes[0]
