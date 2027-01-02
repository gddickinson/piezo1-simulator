"""The worksheet window: the reader's own column beside the viewer's.

One row per task. The left columns say what to do and what to write down; the
reader types into **Your answer**; pressing *Take the viewer's answer* fills
**The viewer measured** from what the application has actually computed, which
is nothing at all until the reader has run that measurement. A row the viewer
cannot answer — "name one measurement the unresolved part would change" — says
so, because the point of those rows is that they are the reader's.

The sheet leaves the application two ways: Markdown to print and write on, and
CSV with the project's ordinary provenance header, so the entry, the numbering
and the parameter state travel with the numbers.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)

from ..investigations import Investigation, worksheet_markdown, worksheet_rows
from .theme import tone

__all__ = ["InvestigationWindow"]

#: Columns, in the order a reader fills them.
COLUMNS = ("Step", "Do this", "Record", "Your answer", "The viewer measured")


class InvestigationWindow(QWidget):
    """One investigation, its tasks and the worksheet they fill."""

    def __init__(self, investigation: Investigation, controller,
                 parent=None) -> None:
        # A window of its own, parented so it closes with the application.
        super().__init__(parent, Qt.WindowType.Window)
        self.investigation = investigation
        self.controller = controller
        self.setWindowTitle(f"Investigation — {investigation.question}")
        self.resize(1000, 620)

        layout = QVBoxLayout(self)
        head = QLabel(f"<b>{investigation.question}</b><br>"
                      f"{investigation.aim}")
        head.setWordWrap(True)
        layout.addWidget(head)

        entries = QLabel("Worked on " + ", ".join(investigation.entries)
                         + ". Each row names the control that answers it; "
                         "the viewer's column stays empty until you have run "
                         "that measurement on the entry the row is about.")
        entries.setWordWrap(True)
        tone(entries, "muted")
        layout.addWidget(entries)

        self.table = QTableWidget(len(investigation.tasks), len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table, 1)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self._fill()

        if investigation.closing:
            closing = QLabel("<b>When the sheet is full.</b> "
                             + investigation.closing)
            closing.setWordWrap(True)
            layout.addWidget(closing)

        buttons = QHBoxLayout()
        self.take = QPushButton("Take the viewer's answers")
        self.take.setToolTip(
            "Fill the right-hand column from what this application has "
            "computed so far. A row whose measurement has not been run comes "
            "back empty rather than guessed.")
        self.take.clicked.connect(self.controller.take_answers)
        buttons.addWidget(self.take)

        self.save_md = QPushButton("Save the worksheet…")
        self.save_md.setToolTip("Markdown, to print and write on.")
        self.save_md.clicked.connect(self._save_markdown)
        buttons.addWidget(self.save_md)

        self.save_csv = QPushButton("Save as CSV…")
        self.save_csv.setToolTip(
            "The same rows with the project's provenance header: the entry, "
            "its numbering, the parameter state and the date.")
        self.save_csv.clicked.connect(self._save_csv)
        buttons.addWidget(self.save_csv)
        buttons.addStretch(1)
        layout.addLayout(buttons)

        self.status = QLabel("")
        tone(self.status, "muted")
        layout.addWidget(self.status)

    # ------------------------------------------------------------- filling

    def _fill(self) -> None:
        rows = worksheet_rows(self.investigation, self.controller.answers,
                              self.mine())
        for n, (task, row) in enumerate(zip(self.investigation.tasks, rows)):
            self._set(n, 0, str(row["step"]))
            self._set(n, 1, row["do this"] + "\n" + row["control"])
            self._set(n, 2, row["record"])
            mine = QTableWidgetItem(row["your answer"])
            mine.setFlags(mine.flags() | Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(n, 3, mine)
            measured = row["the viewer's answer"]
            if measured == "" and task.answer is None:
                measured = "— yours to write"
            self._set(n, 4, measured)
        self.table.resizeRowsToContents()

    def _set(self, row: int, column: int, text: str) -> None:
        item = QTableWidgetItem(text)
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, column, item)

    def mine(self) -> dict:
        """What the reader has typed, by task key."""
        out = {}
        for n, task in enumerate(self.investigation.tasks):
            item = self.table.item(n, 3)
            if item is not None and item.text().strip():
                out[task.key] = item.text().strip()
        return out

    def refresh(self) -> None:
        self._fill()
        filled = sum(1 for t in self.investigation.tasks
                     if t.key in self.controller.answers)
        answerable = sum(1 for t in self.investigation.tasks
                         if t.answer is not None)
        yours = len(self.investigation.tasks) - answerable
        loaded = self.controller.structure_name() or "nothing"
        waiting = sorted({t.entry for t in self.investigation.tasks
                          if t.entry and t.key not in self.controller.answers})
        text = (f"{filled} of the {answerable} rows this viewer can answer "
                f"are filled, and {yours} "
                f"{'row is' if yours == 1 else 'rows are'} yours alone. "
                f"Loaded: {loaded}.")
        if waiting:
            text += (" Rows about " + ", ".join(waiting)
                     + " stay empty until that entry is on screen.")
        self.status.setText(text)

    # ------------------------------------------------------------- saving

    def _save_markdown(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Save the worksheet", f"{self.investigation.key}.md",
            "Markdown (*.md)")
        if not path:
            return
        text = worksheet_markdown(
            self.investigation, self.controller.answers, self.mine(),
            structure_name=self.controller.structure_name())
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        self.status.setText(f"written: {path}")

    def _save_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Save the worksheet as CSV",
            f"{self.investigation.key}.csv", "CSV (*.csv)")
        if not path:
            return
        from .result_csv import write_csv

        rows = worksheet_rows(self.investigation, self.controller.answers,
                              self.mine())
        n = write_csv(path, f"Investigation: {self.investigation.question}",
                      rows, structure_name=self.controller.structure_name(),
                      species=self.controller.numbering())
        self.status.setText(f"written: {path} ({n} rows)")
