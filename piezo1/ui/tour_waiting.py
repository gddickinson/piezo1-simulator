"""Waiting for a tour step's computation, and the guards around it.

Split out of :mod:`piezo1.ui.tour_controller` at the project's 500-line limit.
These are the parts that deal with a step whose result is not there yet: the
test of what is still missing, the poll that waits for it, the refusal to
start a second computation while one is running, and the clean-up of other
structures that would make a measurement ambiguous.
"""

from __future__ import annotations

import time

from PyQt6.QtCore import QTimer

#: How often the poll looks again while a step's computation runs.
POLL_MS = 150

#: How long a step waits for its computation before it gives up and says so.
#: It lives here, with the poll that reads it: splitting the controller left
#: it behind in the other file once, and the poll raised NameError the first
#: time a chapter waited.
GIVE_UP_S = 120.0

__all__ = ["GIVE_UP_S", "TourWaitingMixin"]


class TourWaitingMixin:
    """The waiting half of :class:`TourController`."""

    def _waiting(self, step) -> bool:
        return ((step.run == "pore" and self.win.analysis.pore is None)
                or (step.run == "pockets" and not self.win.analysis.pockets)
                or (step.run == "modes" and self.win.modes is None))

    def _poll(self, step, started: float) -> None:
        """Report when the threaded analysis lands, however long it takes.

        Triggered again each time, because an analysis still running for the
        previous structure refuses a new one, and its own result is dropped
        when it arrives: moving on quickly left the step with no answer.
        """
        if self.step is not step:
            return
        if not self._waiting(step):
            self._finish(step)
        elif time.monotonic() - started > GIVE_UP_S:
            self.win.tour_panel.set_measurement(
                "This measurement did not finish. The status bar says why.")
        else:
            if not self._busy(step.run):
                self._trigger(step.run)
            QTimer.singleShot(POLL_MS, lambda: self._poll(step, started))

    def _busy(self, what: str) -> bool:
        owner = (self.win.analysis if what in ("pore", "pockets")
                 else self.win.physics)
        return owner._thread is not None

    # ------------------------------------------------------------- reporting

    def _forget_other_structures(self) -> None:
        if self._own_for is not self.win.structure:
            self._own = {}
            self._own_for = self.win.structure

    def collect(self) -> dict:
        """What is known about the structure on screen, and nothing else."""
        self._forget_other_structures()
        win = self.win
        live = {"modes": win.modes, "pore": win.analysis.pore,
                "hydration": win.analysis.hydration, "fusion": win.fusion.model,
                # What is on screen, which a step reporting on the model
                # itself — how much of it is predicted — has to read.
                "structure": win.structure, "full_length": win.full_length,
                "record": win.record, "pockets": win.analysis.pockets}
        return {**self._own, **{k: v for k, v in live.items() if v is not None}}
