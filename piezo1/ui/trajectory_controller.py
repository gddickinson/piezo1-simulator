"""Plays a reader's own simulation and measures each frame of it.

The morph controller plays an *interpolation* between two deposited
endpoints; this plays frames somebody simulated, which is a different claim
and is labelled as one everywhere it appears: the clock over the view says
"frame 12 of 40 · from the file", never a fraction along a path, and never a
time, because the file says how many frames there are and not how far apart in
time they sit.

Frames are shown by replacing the drawn coordinates, not by adding a
displacement: the frames are the positions, so there is nothing to add them to.
That also means the trajectory's atom count has to match the structure on
screen exactly, which :mod:`piezo1.io.trajectory` checks before anything is
drawn.

Measuring is separate from playing and never happens during it. A pore profile
costs about a second a frame, so "Measure every frame" runs off the interface
thread, reports progress, can be stopped, and keeps what it has.
"""

from __future__ import annotations

import numpy as np
from PyQt6.QtCore import QThread, pyqtSignal

from .overlay_state import refuse

__all__ = ["TrajectoryController", "MeasureWorker"]


class MeasureWorker(QThread):
    """Measures frames without blocking the window."""

    progressed = pyqtSignal(int, int, str)
    finished_measuring = pyqtSignal(object)

    def __init__(self, structure, trajectory, dome: bool = True) -> None:
        super().__init__()
        self._structure = structure
        self._trajectory = trajectory
        self._dome = dome
        self._stop = False

    def stop(self) -> None:
        self._stop = True

    def run(self) -> None:                                # pragma: no cover
        from ..analysis.frame_measures import measure_frames

        def progress(done, total, measure):
            self.progressed.emit(done, total, measure.summary())

        measures = measure_frames(self._structure, self._trajectory,
                                  dome=self._dome, progress=progress,
                                  cancelled=lambda: self._stop)
        self.finished_measuring.emit(measures)


class TrajectoryController:
    """Owns the loaded trajectory, the playback and the per-frame table."""

    NONE_OPEN = ("no simulation is open — [[Structure ▸ Play a simulation of "
                 "your own]] reads one")

    def __init__(self, window) -> None:
        self.win = window
        self.trajectory = None
        self.measures: list = []
        self.index = 0
        self._base = None          # the coordinates the structure arrived with
        self._worker = None
        self._playing = False

    # ------------------------------------------------------------ loading

    def reset(self) -> None:
        """Forget the trajectory and put the structure's own frame back."""
        self.play(False)
        if self._base is not None and self.win.view is not None:
            self.win.view.update_coords(self._base)
            self.win.viewport.update()
        self.trajectory = None
        self.measures = []
        self.index = 0
        self._base = None

    def load_file(self) -> bool:
        """Ask for a file and read it. The chooser names what can be read."""
        from PyQt6.QtWidgets import QFileDialog

        path, _filter = QFileDialog.getOpenFileName(
            self.win, "Open a simulation of your own", "",
            "Frames (*.pdb *.pdb.gz *.ent *.cif *.cif.gz *.mmcif *.npy "
            "*.npz);;All files (*)")
        return self.load(path) if path else False

    def toggle_play(self, on=None) -> None:
        """Menu entry: a checkable action hands in its new state."""
        if self.trajectory is None and on:
            refuse(self.win, "Play the simulation", self.NONE_OPEN)
            return
        self.play(not self._playing if on is None else bool(on))

    def load(self, path) -> bool:
        """Read ``path`` as frames of the structure on screen."""
        from ..io.trajectory import TrajectoryError, read_trajectory

        if self.win.structure is None:
            self.win._set_status("open a structure first: a trajectory is "
                                 "frames of the atoms already on screen")
            return False
        try:
            trajectory = read_trajectory(path, self.win.structure)
        except TrajectoryError as exc:
            self.win._set_status(f"not played: {exc}")
            return False
        if trajectory.n_atoms != len(self.win.structure.xyz):
            self.win._set_status(
                f"not played: the file holds {trajectory.n_atoms} atoms a "
                f"frame and the structure on screen has "
                f"{len(self.win.structure.xyz)}")
            return False

        self.reset()
        self.trajectory = trajectory
        self._base = (np.array(self.win.view.structure.xyz, dtype=np.float32)
                      if self.win.view is not None else None)
        self.show_frame(0)
        note = (" · " + trajectory.notes[0]) if trajectory.notes else ""
        hud = getattr(self.win.viewport, "hud", None)
        if hud is not None and not getattr(hud.settings, "clock", False):
            # Otherwise the frame number is computed and never seen, and the
            # reader has no way to tell frame 3 from frame 30.
            note += (" · the frame counter is drawn by the clock overlay, "
                     "which is off: turn on 'Animation time counter' in "
                     "Options ▸ Display options… (Ctrl+D)")
        self.win._set_status(trajectory.summary() + note)
        return True

    # ------------------------------------------------------------ playing

    def show_frame(self, index: int) -> None:
        if self.trajectory is None or self.win.view is None:
            return
        self.index = int(np.clip(index, 0, self.trajectory.n_frames - 1))
        self.win.view.update_coords(self.trajectory.frame(self.index))
        hud = getattr(self.win.viewport, "hud", None)
        if hud is not None:
            label = (self.trajectory.labels[self.index]
                     if self.index < len(self.trajectory.labels) else "")
            named = (f"  (model {label})"
                     if label and self.trajectory.from_models else "")
            hud.set_clock(
                f"frame {self.index + 1} of {self.trajectory.n_frames}{named}",
                "from the file, not interpolated and not a time axis")
        self.win.viewport.update()

    def step(self, by: int = 1) -> None:
        if self.trajectory is None:
            self.win._set_status(self.NONE_OPEN)
        else:
            self.show_frame((self.index + by) % self.trajectory.n_frames)

    def play(self, on: bool) -> None:
        """Step through the frames in order, looping, at the display rate."""
        self.win.viewport.clear_animations()
        self._playing = bool(on) and self.trajectory is not None
        if not self._playing:
            hud = getattr(self.win.viewport, "hud", None)
            if hud is not None and self.trajectory is None:
                hud.set_clock("")
            return

        held = {"t": 0.0}

        def stepper(dt: float) -> bool:
            # A frame every 1/12 s: fast enough to read as motion, slow enough
            # that a 40-frame trajectory is not over before it is seen. The
            # rate is the viewer's, not the simulation's — the file carries no
            # time step, which is why the clock says frames and not seconds.
            held["t"] += dt
            if held["t"] >= 1.0 / 12.0:
                held["t"] = 0.0
                self.step(1)
            return True

        self.win.viewport.add_animation(stepper)

    # ---------------------------------------------------------- measuring

    def measure(self, dome: bool = True) -> bool:
        """Measure every frame, off the interface thread."""
        if self.trajectory is None:
            self.win._set_status("no simulation is loaded to measure")
            return False
        if self._worker is not None and self._worker.isRunning():
            self.win._set_status("already measuring; press again to stop")
            self._worker.stop()
            return False
        self.play(False)
        worker = MeasureWorker(self.win.structure, self.trajectory, dome)
        worker.progressed.connect(self._on_progress)
        worker.finished_measuring.connect(self._on_measured)
        self._worker = worker
        self.win._set_status(
            f"measuring {self.trajectory.n_frames} frames, about a second "
            f"each; the window stays usable and Measure again stops it")
        worker.start()
        return True

    def _on_progress(self, done: int, total: int, summary: str) -> None:
        self.win._set_status(f"frame {done} of {total} — {summary}")

    def _on_measured(self, measures) -> None:
        self.measures = list(measures)
        self._worker = None
        self.show_result()

    def result_rows(self) -> list:
        return [m.row() for m in self.measures]

    def show_result(self) -> None:
        """The table, with its own refusals in it and a CSV button."""
        from ..analysis.frame_measures import MEASURE_FIELDS

        if not self.measures:
            self.win._set_status("nothing measured yet")
            return
        radii = [m.bottleneck_radius for m in self.measures
                 if np.isfinite(m.bottleneck_radius)]
        refused = [m for m in self.measures if m.refused]
        lines = [
            f"frames measured: {len(self.measures)}",
            (f"narrowest pore radius {min(radii):.2f} to {max(radii):.2f} A"
             if radii else "no frame yielded a pore radius"),
            f"frames with a refusal: {len(refused)} of {len(self.measures)}",
            f"source: {self.trajectory.source or 'an array'}",
        ]
        if refused:
            lines.append(f"first refusal: {refused[0].summary()}")
        data = {"summary": lines,
                "columns": list(MEASURE_FIELDS),
                "rows": self.result_rows()}
        self.win._show_result("simulation.frames",
                              "Simulation, frame by frame", data)
