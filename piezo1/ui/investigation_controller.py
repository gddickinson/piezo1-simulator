"""Running a guided investigation in the window, and filling its worksheet.

The controller owns one thing the investigation itself cannot: **what this
application has measured so far**. It reads the pore profile, the dome and the
wetting score off the window exactly where every other result window reads
them, hands them to the investigation's own answer functions, and puts what
comes back in the sheet.

It never computes. A row whose measurement has not been run comes back empty,
with the control that runs it named in the row, because a worksheet that
quietly filled itself would teach the reader nothing about where numbers come
from.
"""

from __future__ import annotations

from PyQt6.QtWidgets import QInputDialog

from ..investigations import INVESTIGATIONS, investigation_by_key

__all__ = ["InvestigationController"]


class InvestigationController:
    """Opens an investigation's window and keeps its measured answers."""

    def __init__(self, window) -> None:
        self.win = window
        self.investigation = None
        self.window = None
        #: task key -> (value, unit), as the task's own answer returned it.
        self.answers: dict = {}

    # ------------------------------------------------------------- opening

    def choose(self) -> None:
        """Ask which investigation, then open it. The one menu entry."""
        labels = [i.question for i in INVESTIGATIONS]
        picked, ok = QInputDialog.getItem(
            self.win, "Guided investigations",
            "Each one is a question, the steps that answer it, and a "
            "worksheet you can print or export:", labels, 0, False)
        if not ok or not picked:
            return
        key = next(i.key for i in INVESTIGATIONS if i.question == picked)
        self.open(key)

    def open(self, key: str) -> None:
        """Open one investigation by key, keeping any answers already taken."""
        investigation = investigation_by_key(key)
        if investigation is None:
            self.win._set_status(f"no investigation called {key}")
            return
        if investigation is not self.investigation:
            self.answers = {}
        self.investigation = investigation
        from .investigation_window import InvestigationWindow

        if self.window is not None:
            self.window.close()
        self.window = InvestigationWindow(investigation, self, self.win)
        self.window.show()
        self.take_answers()
        self.win._set_status(
            f"investigation: {investigation.question} — "
            f"{len(investigation.tasks)} steps, worked on "
            f"{', '.join(investigation.entries)}")

    # -------------------------------------------------------- the answers

    def results(self) -> dict:
        """What this application has computed, by the name tasks ask for."""
        analysis = getattr(self.win, "analysis", None)
        panel = getattr(self.win, "physics_panel", None)
        return {
            "structure": getattr(self.win, "structure", None),
            "pore": getattr(analysis, "pore", None),
            "wetting": getattr(analysis, "hydration", None),
            "dome": getattr(panel, "dome_result", None),
        }

    def take_answers(self) -> int:
        """Fill the viewer's column from what it holds. Returns how many."""
        if self.investigation is None:
            return 0
        results = self.results()
        loaded = self.structure_name().upper()
        taken = 0
        for task in self.investigation.tasks:
            if task.answer is None:
                continue
            # A row about 7WLU may not be filled from 7WLT's measurement.
            # Without this the sheet would show one entry's dome twice and
            # the reader would subtract a number from itself.
            if task.entry and loaded and task.entry.upper() not in loaded:
                continue
            value = task.answer(results)
            if value is not None:
                self.answers[task.key] = value
                taken += 1
        if self.window is not None:
            self.window.refresh()
        return taken

    # ------------------------------------------------------- what it is on

    def structure_name(self) -> str:
        """The entry on screen, named as every other result window names it."""
        structure = getattr(self.win, "structure", None)
        return str(getattr(structure, "name", "") or "") if structure else ""

    def numbering(self) -> str:
        """Measured off the coordinates, not read from the catalogue record."""
        from ..core.numbering_check import piezo1_numbering

        structure = getattr(self.win, "structure", None)
        if structure is None:
            return ""
        return piezo1_numbering(structure) or ""

    def reset(self) -> None:
        """A new structure does not invalidate the sheet, only the column."""
        self.answers = {}
        if self.window is not None:
            self.window.refresh()
