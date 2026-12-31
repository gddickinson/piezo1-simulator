"""The amino-acid chart: twenty rows, grouped by class, with the viewer's
own colours so a residue on screen can be looked up by its colour."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QDialog,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from .amino_acids import CLASS_NOTES, rows

__all__ = ["AminoAcidDialog"]

# No "Class" column: the grouping header already says it, and the space
# is better spent on the side-chain description, which was being elided.
_HEADERS = ("", "1", "3", "Name", "Hydropathy", "Side chain")


class AminoAcidDialog(QDialog):
    """A reference a reader can leave open beside the model."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("The twenty amino acids")
        #: The 3-D pop-up, made the first time one is asked for.
        self.viewer = None
        self.setWindowFlag(Qt.WindowType.Tool, True)
        self.resize(860, 620)

        layout = QVBoxLayout(self)
        note = QLabel(
            "Grouped by side-chain class, in the colours the 3-D view paints "
            "them under Colour by ▸ Residue type. Hydropathy is "
            "Kyte-Doolittle: positive is apolar, negative is polar.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#8a919e; font-size:11px;")
        layout.addWidget(note)

        self.table = QTableWidget(0, len(_HEADERS))
        self.table.setHorizontalHeaderLabels(_HEADERS)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self._fill()
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            5, QHeaderView.ResizeMode.Stretch)
        for column in range(5):
            header.setSectionResizeMode(
                column, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self.table, 1)
        # A chart teaches the names; seeing the shape is what makes a
        # residue memorable. Double-click, or the button, opens it.
        self.table.itemDoubleClicked.connect(
            lambda _item: self.show_selected_in_3d())

        self.view_button = QPushButton("Show in 3-D")
        self.view_button.setToolTip(
            "Open the selected amino acid as a turnable ball-and-stick "
            "model, built from the PDB's idealised geometry")
        self.view_button.clicked.connect(self.show_selected_in_3d)
        layout.addWidget(self.view_button)

        # The two columns answer different questions and sometimes disagree,
        # which a reader will notice at tryptophan before they notice
        # anything else. Say it rather than let it look like an error.
        caveat = QLabel(
            "Class and hydropathy do not always agree: tryptophan is grouped "
            "with the hydrophobic residues but scores −0.9, and cysteine is "
            "grouped with the polar ones but scores +2.5. The grouping is by "
            "what the side chain <i>is</i>; Kyte-Doolittle scores how it "
            "partitions between water and oil.")
        caveat.setWordWrap(True)
        caveat.setStyleSheet("color:#8a919e; font-size:10px;")
        layout.addWidget(caveat)

    def _fill(self) -> None:
        seen: set[str] = set()
        for acid in rows():
            if acid.klass not in seen:
                seen.add(acid.klass)
                self._add_class_row(acid.klass)
            self._add_acid_row(acid)

    def _add_class_row(self, klass: str) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        item = QTableWidgetItem(
            f"{klass.capitalize()} — {CLASS_NOTES[klass]}")
        font = item.font()
        font.setBold(True)
        item.setFont(font)
        self.table.setItem(row, 0, item)
        self.table.setSpan(row, 0, 1, len(_HEADERS))

    def _add_acid_row(self, acid) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)

        swatch = QTableWidgetItem("")
        swatch.setBackground(QColor.fromRgbF(*acid.colour))
        swatch.setToolTip("The colour this residue is drawn in")
        self.table.setItem(row, 0, swatch)

        for column, text in enumerate(
                (acid.one, acid.three, acid.name,
                 f"{acid.hydropathy:+.1f}", acid.note), start=1):
            item = QTableWidgetItem(text)
            if column == 4:
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight
                                      | Qt.AlignmentFlag.AlignVCenter)
            self.table.setItem(row, column, item)

    def selected_code(self) -> str | None:
        """The three-letter code of the selected row, if it is an acid.

        A class heading spans the row and carries no code, so selecting
        one opens nothing rather than the wrong residue.
        """
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 2)
        code = item.text().strip() if item is not None else ""
        return code or None

    def show_selected_in_3d(self) -> None:
        """Open (or re-use) the pop-up on the selected amino acid."""
        code = self.selected_code()
        if code is None:
            return
        if self.viewer is None:
            from .amino_acid_3d import AminoAcid3DDialog
            self.viewer = AminoAcid3DDialog(self)
        self.viewer.show_residue(code)

    def body_text(self) -> str:
        """Everything the chart says, for tests and a quick read."""
        out = [self.findChildren(QLabel)[-1].text()]
        for row in range(self.table.rowCount()):
            for column in range(self.table.columnCount()):
                item = self.table.item(row, column)
                if item is not None and item.text():
                    out.append(item.text())
        return " ".join(out)
