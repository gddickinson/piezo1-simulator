"""Paste a mutation list, get it placed on the entry on screen.

The reader arrives with a list and the viewer could take one variant at a time
through *Find anything*. A cohort is forty of them, and forty lookups is not a
report: it is forty chances to lose track of which ones the entry could not
answer for.

So the box takes the whole list at once and the window that comes back is the
ordinary result window — the same provenance stamp, the same **Save as CSV**,
so the table leaves with the structure, the numbering and the parameter state
written into its header. Every row carries the numbering it was read in,
because the same three digits name different residues in human and mouse
PIEZO1.

Nothing is dropped. A deletion, a three-letter HGVS string or a number past
the end of the chain comes back in its own block with the reason, so the
reader can see that 9 of 12 were placed **and** why the other three were not.
"""

from __future__ import annotations

from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QLabel,
                             QMessageBox, QPlainTextEdit, QVBoxLayout)

from ..analysis.variant_list import parse_variants, read_variant_file
from ..analysis.variant_report import as_result, place_variants
from .theme import tone

__all__ = ["VariantListDialog", "VariantReportController"]

#: Shown in the empty box. Three real forms, one of which cannot be placed —
#: so the reader meets the refusal before it surprises them on their own list.
PLACEHOLDER = "R2456H, M2225R, E756del\nor one per line"


class VariantListDialog(QDialog):
    """Somewhere to paste a list, or a way to reach a file of one."""

    def __init__(self, parent=None, numbering: str = "human") -> None:
        super().__init__(parent)
        self.setWindowTitle("Variant report from a list")
        self.resize(520, 340)
        self.path = ""

        layout = QVBoxLayout(self)
        head = QLabel(
            f"One per line, or separated by commas. Read in <b>{numbering}</b> "
            f"numbering — the numbering of the entry on screen.<br>"
            f"<tt>R2456H</tt>, <tt>R2456</tt> and <tt>2456</tt> are all "
            f"placed. A deletion, a three-letter HGVS name "
            f"(<tt>p.Arg2456His</tt>) or a number past the end of the chain "
            f"is reported as unplaceable <b>with its reason</b>, never "
            f"dropped.")
        head.setWordWrap(True)
        layout.addWidget(head)

        self.text = QPlainTextEdit()
        self.text.setPlaceholderText(PLACEHOLDER)
        layout.addWidget(self.text, 1)

        # Both numbers are read from where they live, not typed here: a
        # dialog that states 10 Å while the registry says 12 is a lie the
        # parameter audit cannot see, because it does not scan ui/.
        from ..core.family import load_constraint
        from ..parameters import PARAMETERS

        note = QLabel(
            f"Each placed position comes back with its domain, its closest "
            f"heavy-atom distance to the curated transmembrane gate, whether "
            f"these coordinates resolve it, its constraint over "
            f"{load_constraint('PIEZO1').n_orthologues} PIEZO1 orthologues, "
            f"and the curated variants within "
            f"{PARAMETERS.value('variant_report.neighbour_radius_A'):g} Å "
            f"of it.")
        note.setWordWrap(True)
        tone(note, "muted")
        layout.addWidget(note)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                                   | QDialogButtonBox.StandardButton.Cancel)
        open_button = buttons.addButton("Open a file…",
                                       QDialogButtonBox.ButtonRole.ActionRole)
        open_button.setToolTip(
            "A CSV, TSV or Excel list, read by the same reader that colours "
            "the model by your own table: the residue column is found by "
            "header name, or by being the one that reads as residue numbers.")
        open_button.clicked.connect(self._choose)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _choose(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open a list of variants", "",
            "Tables (*.csv *.tsv *.txt *.xlsx)")
        if path:
            self.path = path
            self.accept()


class VariantReportController:
    """Reads a list, places it on the entry, and shows the result window."""

    def __init__(self, window) -> None:
        self.win = window
        self.report = None

    def _numbering(self) -> str:
        """Which numbering the list will be read in — **measured**, not assumed.

        Read off the coordinates by
        :func:`piezo1.core.numbering_check.piezo1_numbering`, not taken from
        the registry record: the record says what the entry is catalogued as,
        and 6LQI is catalogued as human PIEZO1 while being deposited in the
        Piezo1.1 isoform's own numbering. A list read at those numbers lands
        on real, wrong residues. When the measurement refuses, the report
        refuses with it — :func:`place_variants` measures again and says so.
        """
        from ..core.numbering_check import piezo1_numbering

        structure = self.win.structure
        measured = piezo1_numbering(structure) if structure is not None \
            else None
        return measured or "human"

    # ---------------------------------------------------------------- entry

    def ask(self) -> None:
        """Open the box. The one control the menu points at."""
        if self.win.structure is None:
            self.win._set_status("load a structure first — a variant report "
                                 "is a report about one entry")
            return
        dialog = VariantListDialog(self.win, self._numbering())
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        if dialog.path:
            self.run_file(dialog.path)
        else:
            self.run_text(dialog.text.toPlainText())

    def run_text(self, text: str) -> bool:
        """Place a pasted list. False when there was nothing to place."""
        if not str(text).strip():
            self.win._set_status("no variants were given, so there is nothing "
                                 "to place")
            return False
        queries, refused = parse_variants(text, self._numbering())
        return self._show(queries, refused)

    def run_file(self, path) -> bool:
        """Place a list read from a file, through the shared table reader."""
        try:
            queries, refused = read_variant_file(path, self._numbering())
        except Exception as exc:
            QMessageBox.warning(self.win, "That list could not be read",
                                f"{path}\n\n{exc}")
            self.win._set_status(f"the variant list was not read: {exc}")
            return False
        return self._show(queries, refused)

    # --------------------------------------------------------------- report

    def _show(self, queries, refused) -> bool:
        structure = self.win.structure
        if structure is None:
            self.win._set_status("load a structure first")
            return False
        if not queries and not refused:
            self.win._set_status("no variants were given, so there is nothing "
                                 "to place")
            return False
        # No numbering passed: the report measures the entry itself, so a
        # structure this project cannot read by residue number is refused
        # there rather than placed at whatever the box said.
        self.report = place_variants(structure, queries, refused)
        self.win._show_result("variant_report",
                              "Your variant list, placed on this entry",
                              as_result(self.report))
        return True
