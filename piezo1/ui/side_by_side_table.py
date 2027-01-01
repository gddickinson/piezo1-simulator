"""The difference table as the reader reads it: three tabs and a banner.

The numbers come from :mod:`piezo1.ui.difference_table`, which aggregates the
overlay controller's own superposition; nothing is computed here. What this
file decides is what a reader is shown **first**, and the answer is: the
finding, then which numbering each side is read in, then the domains, then the
residues, then the two pore profiles.

The numbering banner is above the tabs rather than beside them on purpose. Two
entries in different numbering must not be compared residue by residue without
saying so, and a caveat a reader has to scroll to is a caveat they will act
without. When the pair cannot be converted at all the per-residue tabs are
empty and the banner says why, rather than the tabs being quietly absent.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QHeaderView, QLabel,
                             QTableWidget, QTableWidgetItem, QTabWidget,
                             QVBoxLayout, QWidget)

from .theme import follow, ink, tone

__all__ = ["DifferenceView"]

#: How many per-residue rows are shown. The table holds every position; a
#: 2,000-row widget is slower to draw than it is useful, and the rows are
#: sorted largest-first so the cut falls where nothing is being looked for.
#: Interface geometry, not a measured quantity.
RESIDUE_ROWS_SHOWN = 300


class DifferenceView(QWidget):
    """Headline, numbering banner, and the per-domain, per-residue and pore tabs."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        box = QVBoxLayout(self)
        box.setContentsMargins(6, 6, 6, 6)

        self.headline = QLabel("no comparison yet")
        self.headline.setWordWrap(True)
        self.headline.setTextFormat(Qt.TextFormat.RichText)
        follow(self.headline)
        box.addWidget(self.headline)

        self.numbering = QLabel("")
        self.numbering.setWordWrap(True)
        self.numbering.setTextFormat(Qt.TextFormat.RichText)
        follow(self.numbering)
        box.addWidget(self.numbering)

        self.notes = QLabel("")
        self.notes.setWordWrap(True)
        tone(self.notes, "muted", "font-size:11px;")
        box.addWidget(self.notes)

        self.tabs = QTabWidget()
        self.domain_table = _table(["Domain", "Category", "Residues",
                                    "Mean Å", "Median Å", "Largest Å",
                                    "At residue"])
        self.residue_table = _table(["Residue (left)", "Residue (right)",
                                     "Displacement Å", "Domain", "Numbering"])
        self.pore_table = _table(["z along axis Å", "Left radius Å",
                                  "Right radius Å", "Right − left Å"])
        self.tabs.addTab(self.domain_table, "By domain")
        self.tabs.addTab(self.residue_table, "By residue")
        self.tabs.addTab(self.pore_table, "Pore profile of each")
        box.addWidget(self.tabs, 1)

        self.pore_summary = QLabel("")
        self.pore_summary.setWordWrap(True)
        tone(self.pore_summary, "muted", "font-size:11px;")
        box.addWidget(self.pore_summary)

    # ------------------------------------------------------------- filling

    def clear_all(self, message: str = "no comparison yet") -> None:
        self.headline.setText(message)
        self.numbering.setText("")
        self.notes.setText("")
        self.pore_summary.setText("")
        for table in (self.domain_table, self.residue_table, self.pore_table):
            table.setRowCount(0)
        # The tab keeps the last pair's count otherwise: an empty table headed
        # "300 of 1274 shown" reads as a comparison that found nothing.
        self.tabs.setTabText(1, "By residue")

    def set_table(self, table) -> None:
        """Show one :class:`~piezo1.ui.difference_table.DifferenceTable`."""
        self.headline.setText(f"<b>{table.headline()}</b>")
        colour = ink("good") if table.comparable else ink("bad")
        if table.reference_species != table.mobile_species:
            colour = ink("warn")
        self.numbering.setText(
            f"<span style='color:{colour}'>{table.numbering_statement()}"
            f"</span>")
        self.notes.setText(
            " ".join(table.notes) if table.notes else
            f"Fitted by the {table.fit_mode} superposition, from the same "
            f"code the Superpose a structure panel uses.")

        _fill(self.domain_table, table.domain_rows())
        _fill(self.residue_table, table.residue_rows(limit=RESIDUE_ROWS_SHOWN))
        _fill(self.pore_table,
              [[f"{z:.1f}", f"{a:.2f}", f"{b:.2f}", f"{b - a:+.2f}"]
               for z, a, b in table.pore.rows])
        self.pore_summary.setText(table.pore.summary())
        self.tabs.setTabText(
            1, f"By residue ({min(len(table.residues), RESIDUE_ROWS_SHOWN)} "
               f"of {len(table.residues)} shown)")


def _table(headers: list[str]) -> QTableWidget:
    widget = QTableWidget(0, len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(
        QAbstractItemView.SelectionBehavior.SelectRows)
    widget.verticalHeader().setVisible(False)
    widget.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch)
    return widget


def _fill(widget: QTableWidget, rows: list[list[str]]) -> None:
    widget.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            item = QTableWidgetItem(str(text))
            item.setTextAlignment(Qt.AlignmentFlag.AlignLeft
                                  | Qt.AlignmentFlag.AlignVCenter)
            widget.setItem(r, c, item)
