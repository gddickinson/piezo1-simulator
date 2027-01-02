"""The candidate drug sites, as a table you can interrogate.

The registry is a *ranked list with controls attached*, and a plain table loses
the two things that make it readable: that ten rows are not ten leads (the
detector splits one cavity across several pockets), and that the order is the
detector's because the shape score lost to it. Both are stated here, above the
rows, where they cannot be scrolled past.

Three rules this panel keeps:

**The caveat travels with the selection.** Each row carries its own
``not_this`` naming what is weak about *that* row, and it is shown beside the
row rather than in a help topic. A drawn cavity is persuasive; the sentence
saying what it is not has to be as close to it as the picture.

**Re-sorting never hides the basis.** Sorting by volume or constraint is how
you interrogate a table, but the registry's own order is the detector's, and
one click restores it. A panel that let you sort by shape score and forget
that the score failed its control would be inviting the exact misreading the
document leads with.

**Nothing here computes.** The rows come from the shared ``sites`` analysis
through :class:`DrugSiteController`. This widget sorts and displays them.
"""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox,
                             QGroupBox, QHBoxLayout, QHeaderView, QLabel,
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)
from .reselect import answer_every_click
from .theme import tone

__all__ = ["SitePanel", "COLUMNS", "SORTS"]

#: (heading, payload key, how to format). The first is the registry's own
#: order and is what "Detector order" restores.
COLUMNS = (
    ("Rank", "rank", "{:d}"),
    ("Pocket", "pocket_index", "{:d}"),
    ("Cavity", "distinct_cavity", "cavity"),
    ("Lining", "n_lining", "{:d}"),
    ("Volume Å³", "volume_A3", "{:.0f}"),
    ("Shape rank", "shape_score_rank", "{:d}"),
    ("Null %ile", "gate_response_controlled_null_percentile", "{:.0f}"),
    ("Constraint", "constraint", "{:.2f}"),
    ("PIEZO2", "piezo2_conserved", "{:.2f}"),
)

#: Offered sorts. "Detector order" is first and is the default, because it is
#: the registry's actual basis; every other entry is a way of looking at the
#: same rows, not a better ranking.
SORTS = (
    ("Detector order (the registry's basis)", "rank", False),
    ("Volume, largest first", "volume_A3", True),
    ("Shape score rank", "shape_score_rank", False),
    ("Controlled null percentile", "gate_response_controlled_null_percentile",
     True),
    ("Evolutionary constraint", "constraint", True),
    ("PIEZO2 conservation", "piezo2_conserved", True),
)


class SitePanel(QWidget):
    """Choose a candidate site and ask things of it."""

    compute_requested = pyqtSignal()
    row_selected = pyqtSignal(object)
    cavity_requested = pyqtSignal(object)
    state_requested = pyqtSignal(str)
    annotation_requested = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self._rows: list[dict] = []
        self._shown: list[dict] = []

        layout = QVBoxLayout(self)

        self.compute_button = QPushButton("Rank candidate sites (~2 min)")
        self.compute_button.setToolTip(
            "Detect cavities in all four gating states and attach every "
            "control. Runs off the GUI thread.")
        self.compute_button.clicked.connect(self.compute_requested)
        layout.addWidget(self.compute_button)

        #: The counts, above the rows. Ten rows are not ten leads.
        self.summary_label = QLabel("no candidate sites computed yet")
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label)

        controls = QHBoxLayout()
        self.sort_box = QComboBox()
        for label, _, _ in SORTS:
            self.sort_box.addItem(label)
        self.sort_box.currentIndexChanged.connect(self._rebuild)
        controls.addWidget(self.sort_box, 1)
        self.distinct_only = QCheckBox("Distinct cavities only")
        self.distinct_only.setToolTip(
            "Hide rows the detector split off an earlier cavity. They are "
            "kept in the registry because its order is the ranking, but they "
            "are not independent candidates.")
        self.distinct_only.stateChanged.connect(self._rebuild)
        controls.addWidget(self.distinct_only)
        layout.addLayout(controls)

        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([c[0] for c in COLUMNS])
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents)
        self.table.itemSelectionChanged.connect(self._on_selection)
        answer_every_click(self.table, self._on_selection)
        layout.addWidget(self.table, 1)

        #: The selected row's own caveat. Always visible, never collapsible.
        self.caveat_label = QLabel("")
        self.caveat_label.setWordWrap(True)
        tone(self.caveat_label, "warn")
        layout.addWidget(self.caveat_label)

        self.cavity_button = QPushButton("Show this cavity on the model")
        self.cavity_button.setToolTip(
            "Re-detects at the stored benchmark-chosen settings — the same "
            "run the row came from, not the registry defaults.")
        self.cavity_button.setEnabled(False)
        self.cavity_button.clicked.connect(
            lambda: self.cavity_requested.emit(self.current_row()))
        layout.addWidget(self.cavity_button)

        self.states_box = QGroupBox("Volume by gating state")
        self.states_layout = QVBoxLayout(self.states_box)
        self.states_box.setToolTip(
            "A cavity absent in a state is 0; a cavity whose state could not "
            "be measured is unavailable, and the two are not the same.")
        layout.addWidget(self.states_box)

        self.annotation_box = QGroupBox("Overlapping curated annotation")
        self.annotation_layout = QVBoxLayout(self.annotation_box)
        self.annotation_box.setToolTip(
            "A pointer to what to read, not evidence: resolved lipids "
            "contact much of the transmembrane region, so overlap there is "
            "generous and says nothing about a site.")
        layout.addWidget(self.annotation_box)

        layout.addStretch(1)

    # ------------------------------------------------------------ filling

    def set_busy(self, busy: bool, kind: str = "") -> None:
        self.compute_button.setEnabled(not busy)
        self.cavity_button.setEnabled(not busy and self.current_row() is not None)
        if busy:
            self.summary_label.setText(f"running {kind}…")

    def set_rows(self, rows, summary: str = "") -> None:
        self._rows = [dict(r) for r in rows]
        self.summary_label.setText(summary or "no candidate sites computed yet")
        self._clear_detail()
        self._rebuild()

    def _rebuild(self) -> None:
        rows = list(self._rows)
        if self.distinct_only.isChecked():
            rows = [r for r in rows if r.get("distinct_cavity")]
        _, key, descending = SORTS[max(0, self.sort_box.currentIndex())]
        # An unavailable quantity sorts last whichever way the column runs,
        # rather than reading as a zero or as the best row in the table.
        rows.sort(key=lambda r: (r.get(key) is None,
                                 -(r.get(key) or 0) if descending
                                 else (r.get(key) or 0)))
        self._shown = rows

        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, (_, key_, fmt) in enumerate(COLUMNS):
                self.table.setItem(i, j, QTableWidgetItem(_cell(row, key_, fmt)))

    # ----------------------------------------------------------- selection

    def current_row(self) -> dict | None:
        index = self.table.currentRow()
        if 0 <= index < len(self._shown):
            return self._shown[index]
        return None

    def _on_selection(self) -> None:
        row = self.current_row()
        self.cavity_button.setEnabled(row is not None)
        if row is None:
            self._clear_detail()
            return
        self.caveat_label.setText(
            f"Row {row.get('rank')}: {row.get('not_this', '')}")
        self._fill_states(row)
        self._fill_annotation(row)
        self.row_selected.emit(row)

    def _clear_detail(self) -> None:
        self.caveat_label.setText("")
        _empty(self.states_layout)
        _empty(self.annotation_layout)

    def _fill_states(self, row: dict) -> None:
        _empty(self.states_layout)
        for state, volume in sorted((row.get("state_volumes_A3") or {}).items()):
            line = QHBoxLayout()
            if volume is None:
                text = f"{state}: unavailable"
            elif volume == 0:
                text = f"{state}: absent"
            else:
                text = f"{state}: {volume:.0f} Å³"
            line.addWidget(QLabel(text), 1)
            button = QPushButton("show")
            button.setToolTip(f"Draw {state} beside the loaded entry")
            button.clicked.connect(
                lambda _=False, s=state: self.state_requested.emit(s))
            line.addWidget(button)
            self.states_layout.addLayout(line)

    def _fill_annotation(self, row: dict) -> None:
        _empty(self.annotation_layout)
        overlap = list(row.get("annotation_overlap") or [])
        if not overlap:
            self.annotation_layout.addWidget(
                QLabel("none — this row shares no residue with a curated "
                       "group or a resolved lipid"))
            return
        for name in overlap:
            button = QPushButton(name)
            button.setToolTip("Highlight this curated group, to see whether "
                              "the overlap is meaningful or incidental")
            button.clicked.connect(
                lambda _=False, n=name: self.annotation_requested.emit(n))
            self.annotation_layout.addWidget(button)


def _cell(row: dict, key: str, fmt: str) -> str:
    """One cell. Unavailable is never rendered as a number."""
    if fmt == "cavity":
        return "distinct" if row.get(key) else f"= row {row.get('same_cavity_as')}"
    value = row.get(key)
    if value is None:
        return "—"
    try:
        return fmt.format(int(value) if fmt.endswith("d") else float(value))
    except (TypeError, ValueError):
        return str(value)


def _empty(layout) -> None:
    """Remove every child, widgets and nested layouts alike.

    A widget in a *nested* layout survives `takeAt` on the outer one, which
    `test_ui_explore` caught in the Explore panel: the row looked rebuilt and
    the old buttons were still live underneath.
    """
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
        child = item.layout()
        if child is not None:
            _empty(child)
            child.setParent(None)
