"""Colouring the model by a table the reader brought.

The viewer could colour a PIEZO1 model by six quantities it computes itself and
by nothing anybody measured elsewhere — so a student with a conservation score
per residue, a cohort's variant counts or a mutagenesis result could look at
this protein in three dimensions and not at their own data on it.

What this controller adds is the join, and the join is where the mistake lives:
a table is read **by residue number**, and a table in human numbering painted
onto a mouse entry puts every value 22 to 24 residues away from where it
belongs. So before anything is painted the table is held against the structure
(:func:`piezo1.io.residue_table.check_against`) and the disagreement is
reported: how many of its residue numbers this entry models, how many of its
residue letters the coordinates agree with, and — at under 67 % agreement over
ten or more letters — a refusal to paint at all until the reader insists.

A residue the table does not mention is drawn **mid-grey**, not at the bottom of
the colour scale, so "you did not measure this one" cannot be read as "this one
scored low".
"""

from __future__ import annotations

import numpy as np
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from ..io.residue_table import check_against, read_residue_table
from ..render.representation_types import ColorBy

__all__ = ["OwnDataController"]


class OwnDataController:
    """Reads a reader's table, checks it against the entry, and paints it."""

    def __init__(self, window) -> None:
        self.win = window
        self.table = None
        self.check = None
        self.column = ""
        self._on = False

    @property
    def visible(self) -> bool:
        return self._on

    def reset(self) -> None:
        """Forget the colouring without repainting: the entry is being replaced.

        The table itself is kept — it is the reader's file, not a measurement
        of the old entry — but the check is not: it describes the structure
        being discarded, and its agreement figures would end up on the status
        line over a different one.
        """
        self._on = False
        self.check = None

    # ------------------------------------------------------------- loading

    def load_file(self) -> None:
        """Ask for a table and read it."""
        path, _ = QFileDialog.getOpenFileName(
            self.win, "Open a table of residues and values", "",
            "Tables (*.csv *.tsv *.txt *.xlsx)")
        if path:
            self.load(path)

    def load(self, path) -> bool:
        """Read ``path``, check it against the entry, and report. True if usable."""
        win = self.win
        try:
            table = read_residue_table(path)
        except Exception as exc:
            QMessageBox.warning(win, "That table could not be read",
                                f"{path}\n\n{exc}")
            win._set_status(f"the table was not read: {exc}")
            return False
        self.table = table
        self.column = table.value_columns[0] if table.value_columns else ""
        if win.structure is None:
            win._set_status(f"{table.summary()} — load a structure to colour it")
            return True
        self.check = check_against(table, win.structure, self._numbering())
        win._set_status(f"{table.summary()} · {self.check.summary()}")
        return bool(self.check.matched)

    def _numbering(self) -> str:
        record = self.win.record
        return getattr(record, "numbering_species", "human") if record else "human"

    # ------------------------------------------------------------ painting

    def columns(self) -> tuple[str, ...]:
        return self.table.value_columns if self.table is not None else ()

    def show(self, on: bool, column: str = "") -> bool:
        """Paint ``column`` on the model, or take the colouring off."""
        win = self.win
        if not on:
            self._on = False
            if win.view is not None:
                win.view.color_by = win._current_color()
                win.view.values = None
                win.view.rebuild()
                win.viewport.update()
            return True
        if self.table is None:
            self._refuse("open a table first — [[Structure ▸ Open a table of "
                         "residues and values]]")
            return False
        if win.view is None or win.structure is None:
            self._refuse("load a structure first")
            return False
        if column:
            self.column = column
        values = self.table.columns.get(self.column)
        if not values:
            self._refuse(f"the table has no column “{self.column}”")
            return False

        self.check = check_against(self.table, win.structure, self._numbering())
        refusal = ""
        if not self.check.matched:
            refusal = (f"none of the table's {self.check.n_in_table} residue "
                       f"numbers is modelled in this entry — "
                       f"{self.check.summary()}")
        elif self.check.looks_like_another_numbering:
            refusal = self.check.summary()
        if refusal:
            # A refusal takes the previous table's colouring OFF. Left on, the
            # model would still be painted by the table before this one while
            # the status line says the new one was refused — a picture nothing
            # on screen contradicts, which is this project's recurring fault.
            if self._on:
                self.show(False)
            self._refuse(f"REFUSED: {refusal}")
            return False

        win.view.values = self.per_atom(values)
        win.view.color_override = None
        win.view.color_by = ColorBy.VALUE
        win.view.rebuild()
        win.viewport.update()
        self._on = True
        win._set_status(self.status_line())
        return True

    def _refuse(self, message: str) -> None:
        """Say why nothing was painted, and put the toggle back."""
        from .overlay_state import refuse
        refuse(self.win, "Colour by my own table", message)

    def per_atom(self, values: dict[int, float]) -> np.ndarray:
        """One value per atom, ``nan`` where the table says nothing.

        ``nan`` rather than the column minimum, which is what the project's
        own scalars use: a reader's table covers the residues they measured,
        and painting the rest at the floor would claim a measurement for every
        residue in the file.
        """
        st = self.win.structure
        assert st is not None
        top = int(st.res_seq.max()) + 2
        lookup = np.full(top, np.nan, dtype=np.float64)
        for residue, value in values.items():
            if 0 <= residue < top:
                lookup[residue] = value
        return lookup[np.clip(st.res_seq, 0, top - 1)]

    # ----------------------------------------------------------- reporting

    def status_line(self) -> str:
        """Whose numbers these are, over what range, and what they miss."""
        table, check = self.table, self.check
        if table is None or check is None:
            return "no table is loaded"
        values = np.array(list(table.columns[self.column].values()), dtype=float)
        painted = len(check.matched)
        return (
            f"NOT MEASURED HERE: “{self.column}” from {table.path.name}, "
            f"{painted} of {check.n_in_table} residue numbers painted in "
            f"{check.numbering} numbering · {values.min():.4g} to "
            f"{values.max():.4g}, median {np.median(values):.4g} · the colour "
            f"scale is fitted to THIS table's 2nd-98th percentile, so two "
            f"tables are not comparable by colour · "
            f"{len(check.not_modelled)} residue numbers are not modelled here "
            f"and {len(check.letter_mismatches)} of {check.n_letters_checked} "
            f"checked letters disagree with the coordinates · a residue the "
            f"table does not mention is MID-GREY, not low")
