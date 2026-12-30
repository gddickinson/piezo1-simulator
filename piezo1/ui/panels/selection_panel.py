"""The Selections section: keep a selection, style it, ghost the rest.

A selection used to be one at a time and always gold spheres. This is where a
user keeps one under a name, chooses how it looks, and fades the rest of the
structure so an interior site can be seen at all. The groups themselves are in
`ui.selection_groups`; this is only the controls over them.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QAbstractItemView, QColorDialog, QComboBox,
                             QHBoxLayout, QHeaderView, QLabel, QPushButton,
                             QSlider, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)

from ..residue_paint import STYLES

__all__ = ["SelectionPanel"]

#: Columns of the group table.
_NAME, _COUNT, _STYLE, _COLOUR, _SHOWN = range(5)


class SelectionPanel(QWidget):
    """Controls over the window's selection groups."""

    def __init__(self, window) -> None:
        super().__init__()
        self.win = window
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        self.keep_button = QPushButton("Keep the current selection")
        self.keep_button.setToolTip(
            "Store what is selected as a named group, so it stays drawn while "
            "you select something else. Click a residue in the 3-D view, or "
            "pick a domain, site or variant, then keep it.")
        self.keep_button.clicked.connect(self.keep_current)
        layout.addWidget(self.keep_button)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Group", "Residues", "Drawn as", "Colour", "Shown"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(_NAME, QHeaderView.ResizeMode.Stretch)
        self.table.setMinimumHeight(110)
        self.table.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.table)

        row = QHBoxLayout()
        self.remove_button = QPushButton("Remove")
        self.remove_button.setToolTip("Forget the selected group")
        self.remove_button.clicked.connect(self.remove_selected)
        row.addWidget(self.remove_button)
        self.clear_button = QPushButton("Remove all")
        self.clear_button.clicked.connect(self.remove_all)
        row.addWidget(self.clear_button)
        layout.addLayout(row)

        ghost = QHBoxLayout()
        ghost.addWidget(QLabel("Rest of the structure"))
        self.ghost_slider = QSlider(Qt.Orientation.Horizontal)
        self.ghost_slider.setRange(0, 100)
        self.ghost_slider.setValue(100)
        self.ghost_slider.setToolTip(
            "How solid everything outside your groups is drawn. Below 100% it "
            "is still there — still an outline, still clickable — but you can "
            "see through it to a site inside the pore.")
        self.ghost_slider.valueChanged.connect(self.set_rest_opacity)
        ghost.addWidget(self.ghost_slider, 1)
        self.ghost_value = QLabel("100%")
        ghost.addWidget(self.ghost_value)
        layout.addLayout(ghost)

        self._loading = False

    # ------------------------------------------------------------- keeping

    def keep_current(self) -> None:
        """Store what is selected now, under the selection's own name."""
        residues = list(getattr(self.win, "selected_residues", []) or [])
        if not residues:
            self.win._set_status(
                "nothing to keep — select a residue in the 3-D view, or pick a "
                "domain, site or variant, first")
            return
        name = self._unique(getattr(self.win, "selection_label", "")
                            or "selection")
        self.win.selection_groups.groups.add(name, residues)
        self.win.selection_groups.redraw()
        self.refresh()
        self.win._set_status(
            f"kept {len(residues)} residues as “{name}” — it stays drawn while "
            f"you select something else")

    def _unique(self, name: str) -> str:
        groups = self.win.selection_groups.groups
        if name not in groups:
            return name
        n = 2
        while f"{name} ({n})" in groups:
            n += 1
        return f"{name} ({n})"

    # ------------------------------------------------------------- editing

    def set_style_of(self, name: str, style: str) -> None:
        self.win.selection_groups.groups.restyle(name, style)
        self.win.selection_groups.redraw()
        self.refresh()

    def set_colour_of(self, name: str, colour) -> None:
        self.win.selection_groups.groups.recolour(name, colour)
        self.win.selection_groups.redraw()
        self.refresh()

    def set_rest_opacity(self, percent: int) -> None:
        self.ghost_value.setText(f"{int(percent)}%")
        self.win.selection_groups.set_rest_opacity(int(percent) / 100.0)

    def remove_selected(self) -> None:
        for name in self._selected_names():
            self.win.selection_groups.groups.remove(name)
        self.win.selection_groups.redraw()
        self.refresh()

    def remove_all(self) -> None:
        self.win.selection_groups.groups.clear()
        self.win.selection_groups.redraw()
        self.refresh()

    def _selected_names(self) -> list[str]:
        rows = {index.row() for index in self.table.selectedIndexes()}
        return [self.table.item(row, _NAME).text() for row in sorted(rows)
                if self.table.item(row, _NAME) is not None]

    def _pick_colour(self, name: str) -> None:
        group = self.win.selection_groups.groups[name]
        start = QColor.fromRgbF(*group.colour)
        chosen = QColorDialog.getColor(start, self, f"Colour for “{name}”")
        if chosen.isValid():
            self.set_colour_of(name, (chosen.redF(), chosen.greenF(),
                                      chosen.blueF()))

    # -------------------------------------------------------------- display

    def refresh(self) -> None:
        """Rebuild the table from the groups."""
        groups = list(self.win.selection_groups.groups)
        self._loading = True
        self.table.setRowCount(len(groups))
        for row, group in enumerate(groups):
            name = QTableWidgetItem(group.name)
            name.setToolTip("Double-click to rename")
            self.table.setItem(row, _NAME, name)

            count = QTableWidgetItem(str(len(group.residues)))
            count.setFlags(count.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, _COUNT, count)

            combo = QComboBox()
            for key, spec in STYLES.items():
                combo.addItem(spec.label, key)
            combo.setCurrentIndex(list(STYLES).index(group.style))
            combo.currentIndexChanged.connect(
                lambda _i, n=group.name, c=combo:
                self.set_style_of(n, c.currentData()))
            self.table.setCellWidget(row, _STYLE, combo)

            swatch = QPushButton()
            r, g, b = (int(round(v * 255)) for v in group.colour)
            swatch.setStyleSheet(
                f"background:rgb({r},{g},{b}); border:1px solid #262c3a;")
            swatch.setToolTip("Choose this group's colour")
            swatch.clicked.connect(lambda _c=False, n=group.name:
                                   self._pick_colour(n))
            self.table.setCellWidget(row, _COLOUR, swatch)

            shown = QTableWidgetItem()
            shown.setFlags(shown.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            shown.setCheckState(Qt.CheckState.Checked if group.visible
                                else Qt.CheckState.Unchecked)
            self.table.setItem(row, _SHOWN, shown)
        self._loading = False

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if self._loading:
            return
        groups = self.win.selection_groups.groups
        names = [g.name for g in groups]
        if item.row() >= len(names):
            return
        name = names[item.row()]
        if item.column() == _SHOWN:
            groups.set_visible(
                name, item.checkState() == Qt.CheckState.Checked)
            self.win.selection_groups.redraw()
        elif item.column() == _NAME and item.text() and item.text() != name:
            groups.rename(name, item.text())
            self.refresh()
