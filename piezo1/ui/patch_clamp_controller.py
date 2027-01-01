"""Load your own recording's summary, fit it, and put it beside the model.

The viewer computes a conductance and a half-activation and shows the
published ones; what it could not do was take the reader's own numbers, so the
comparison a patch-clamp experimenter actually wants — *my slope against
yours* — had to be done on paper.

Two columns are enough. Voltage and current give a slope conductance, pressure
and open probability give a Boltzmann, and which protocol a file holds is read
off its headers (:mod:`piezo1.io.patch_table`) rather than chosen here.

The fit runs in the worker with the model, because the model half of the I-V
comparison is the drift-diffusion solver over the measured pore: about three
seconds on a deposited entry, which is three seconds of a frozen window if it
runs inline. The result goes to the ordinary result window, so it carries the
provenance stamp and the **Save as CSV** route like every other table here,
and its **Explore** button draws the fit beside the published band.
"""

from __future__ import annotations

from PyQt6.QtWidgets import QFileDialog, QMessageBox

__all__ = ["PatchClampController"]


class PatchClampController:
    """Reads a patch-clamp summary, fits it, and reports the comparison."""

    def __init__(self, window) -> None:
        self.win = window
        self.series = None
        self.result = None

    # ---------------------------------------------------------------- entry

    def load_file(self) -> None:
        """Ask for a summary file and run it. The control the menu points at."""
        path, _ = QFileDialog.getOpenFileName(
            self.win, "Open your patch-clamp summary", "",
            "Tables (*.csv *.tsv *.txt *.xlsx)")
        if path:
            self.load(path)

    def load(self, path) -> bool:
        """Read ``path``, fit it, and show the comparison. True if it ran."""
        from ..io.patch_table import read_patch_table

        win = self.win
        try:
            series = read_patch_table(path)
        except Exception as exc:
            QMessageBox.warning(win, "That summary could not be read",
                                f"{path}\n\n{exc}")
            win._set_status(f"the patch-clamp summary was not read: {exc}")
            return False
        self.series = series

        structure = win.structure
        species = win.record.numbering_species if win.record else "human"
        title = ("Your I-V, beside the model and the published conductance"
                 if series.kind == "iv" else
                 "Your pressure response, beside the published midpoint")
        win._set_status(series.summary())

        def run():
            from ..analysis.patch_clamp import patch_summary
            data = patch_summary(series, structure, species)
            self.result = data
            return data

        # The same runner every other slow analysis uses, so two of them
        # cannot be in flight at once and a result that arrives after the
        # entry changed is discarded rather than shown under the new name.
        started = win._runner().start("patch_clamp", title, run,
                                      win._show_result)
        if not started:
            win._set_status("another analysis is still running — try again "
                            "when it finishes")
        return started
