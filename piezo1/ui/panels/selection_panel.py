"""The Selections section: keep a selection, style it, ghost the rest.

A list of groups with **one editor below it**, rather than controls embedded in
every row. The first version put a combo box in each table row and rebuilt the
table whenever one changed, which destroyed the very widget whose signal was
running: in the running application, choosing a style did nothing. One editor,
built once, cannot do that — and a reader only has to understand one set of
controls, not one per row.

The groups themselves are in `ui.selection_groups`; this is the controls.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ..residue_paint import STYLES
from ..theme import tone

__all__ = ["SelectionPanel"]

_STYLE_KEYS = tuple(STYLES)


def _count(residues) -> str:
    return f"{len(residues)} residue{'' if len(residues) == 1 else 's'}"


class SelectionPanel(QWidget):
    """Keep selections as named groups and choose how each one looks."""

    def __init__(self, window) -> None:
        super().__init__()
        self.win = window
        self._loading = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        hint = QLabel("Select residues — click one in the 3-D view, or pick a "
                      "domain, site or variant — then keep them here.")
        hint.setWordWrap(True)
        tone(hint, "muted", "font-size:10px;")
        layout.addWidget(hint)

        self.keep_button = QPushButton("Keep as a named group")
        self.keep_button.setToolTip(
            "Store what is selected under a name, so it stays drawn — in its "
            "own style and colour — while you go on to select something "
            "else. Without this the selection is replaced by your next "
            "click. A group keeps the chains you clicked: a click on one "
            "protomer stays on that protomer.")
        self.keep_button.setEnabled(False)
        self.keep_button.clicked.connect(self.keep_current)
        layout.addWidget(self.keep_button)

        # What is selected right now, before anyone keeps it. Shown without
        # being asked: a panel that stays empty until a button is pressed
        # gives no sign that clicking in the 3-D view did anything.
        self.live = QLabel()
        self.live.setWordWrap(True)
        tone(self.live, "warn", "font-size:10px; padding:2px 0;")
        layout.addWidget(self.live)

        self.list = QListWidget()
        self.list.setMinimumHeight(84)
        self.list.setToolTip("Your groups. Pick one to change how it looks.")
        self.list.currentRowChanged.connect(lambda _row: self._load_editor())
        layout.addWidget(self.list)

        # ------------------------------------------------ the one editor
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(4)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Group name")
        self.name_edit.editingFinished.connect(self.rename_current)
        form.addRow("Name", self.name_edit)

        self.style_combo = QComboBox()
        for key in _STYLE_KEYS:
            self.style_combo.addItem(STYLES[key].label, key)
        self.style_combo.setToolTip(
            "How this group's residues are drawn, on top of the model.")
        self.style_combo.currentIndexChanged.connect(self._on_style_changed)
        form.addRow("Drawn as", self.style_combo)

        colour_row = QHBoxLayout()
        self.colour_button = QPushButton("Choose…")
        self.colour_button.setToolTip("This group's colour")
        self.colour_button.clicked.connect(self.pick_colour)
        colour_row.addWidget(self.colour_button, 1)
        self.colour_swatch = QLabel()
        self.colour_swatch.setFixedSize(26, 16)
        colour_row.addWidget(self.colour_swatch)
        holder = QWidget()
        holder.setLayout(colour_row)
        form.addRow("Colour", holder)

        self.shown_check = QCheckBox("Shown")
        self.shown_check.setChecked(True)
        self.shown_check.toggled.connect(self.set_shown)
        form.addRow("", self.shown_check)

        # A click lands on one protomer, which is what someone marking a
        # site on a single chain wants. The trimer is C3 symmetric, so the
        # same residue exists three times and a reader showing "the gate"
        # usually wants all three. Both, on one switch.
        self.all_chains_check = QCheckBox("In all chains")
        self.all_chains_check.setToolTip(
            "Draw this group on every protomer rather than only the one "
            "you clicked. The three chains are copies of the same "
            "sequence, so the residue exists in each.")
        self.all_chains_check.toggled.connect(self.set_all_chains)
        form.addRow("", self.all_chains_check)
        layout.addLayout(form)

        buttons = QHBoxLayout()
        self.remove_button = QPushButton("Remove")
        self.remove_button.clicked.connect(self.remove_current)
        buttons.addWidget(self.remove_button)
        self.clear_button = QPushButton("Remove all")
        self.clear_button.clicked.connect(self.remove_all)
        buttons.addWidget(self.clear_button)
        layout.addLayout(buttons)

        # ------------------------------------------------------- ghosting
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

        self.refresh()
        self.refresh_live()

    # ------------------------------------------------------------- keeping

    def live_row_text(self) -> str:
        """What the live selection says, empty when nothing is selected."""
        return self.live.text()

    def refresh_live(self) -> None:
        """Follow the selection as residues are clicked in and out of it."""
        residues = list(getattr(self.win, "selected_residues", []) or [])
        if not residues:
            self.live.setText("")
            self.keep_button.setEnabled(False)
            return
        chains = getattr(self.win, "selection_chains", None)
        where = (f"chain{'s' if len(chains) > 1 else ''} "
                 f"{', '.join(str(c) for c in chains)}"
                 if chains else "all chains")
        shown = ", ".join(str(r) for r in sorted(residues)[:8])
        if len(residues) > 8:
            shown += f", +{len(residues) - 8} more"
        word = "residue" if len(residues) == 1 else "residues"
        self.live.setText(
            f"Selected now: {len(residues)} {word} ({shown}) on {where}. "
            f"Ctrl-click to add or remove.")
        self.keep_button.setEnabled(True)

    def keep_current(self) -> None:
        """Store what is selected now, with the look it already has."""
        controller = self.win.selection_groups
        residues = list(getattr(self.win, "selected_residues", []) or [])
        if not residues:
            self.win._set_status(
                "nothing to keep — select a residue in the 3-D view, or pick "
                "a domain, site or variant, first")
            return
        name = self._unique(getattr(self.win, "selection_label", "")
                            or "selection")
        controller.groups.add(name, residues,
                              style=controller.current_style,
                              colour=controller.current_colour,
                              chains=getattr(self.win, "selection_chains",
                                             None))
        controller.reset_current_look()
        # The live selection is drawn over the group it became, so left up it
        # hid every change of style, colour or visibility made to the group.
        self.win._highlight([], "")
        controller.redraw()
        self.refresh(select=name)
        self.win._set_status(
            f"kept {_count(residues)} as “{name}” — it stays drawn while "
            f"you select something else")

    def keep_current_all_chains(self) -> None:
        """Keep the selection on every protomer rather than the one clicked.

        Keeps by the usual path so there is one place that names, styles
        and redraws a group, then widens the result.
        """
        before = set(self.win.selection_groups.groups.names())
        self.keep_current()
        made = set(self.win.selection_groups.groups.names()) - before
        if not made:
            return
        name = made.pop()
        self.win.selection_groups.groups.set_chains_of(name, None)
        self.win.selection_groups.redraw()
        self.refresh(select=name)
        self.win._set_status(
            f"kept “{name}” on all three chains")

    def _unique(self, name: str) -> str:
        groups = self.win.selection_groups.groups
        if name not in groups:
            return name
        n = 2
        while f"{name} ({n})" in groups:
            n += 1
        return f"{name} ({n})"

    # ------------------------------------------------------------- editing

    def current_name(self) -> str:
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else ""

    def _on_style_changed(self, index: int) -> None:
        if self._loading:
            return
        name = self.current_name()
        if name:
            self.set_style_of(name, _STYLE_KEYS[index])

    def set_style_of(self, name: str, style: str) -> None:
        self.win.selection_groups.groups.restyle(name, style)
        self.win.selection_groups.redraw()
        self._refresh_list_text()

    def set_colour_of(self, name: str, colour) -> None:
        self.win.selection_groups.groups.recolour(name, colour)
        self.win.selection_groups.redraw()
        self._show_swatch(colour)

    def set_colour(self, colour) -> None:
        name = self.current_name()
        if name:
            self.set_colour_of(name, colour)

    def pick_colour(self) -> None:
        name = self.current_name()
        if not name:
            return
        group = self.win.selection_groups.groups[name]
        chosen = QColorDialog.getColor(QColor.fromRgbF(*group.colour), self,
                                       f"Colour for “{name}”")
        if chosen.isValid():
            self.set_colour(
                (chosen.redF(), chosen.greenF(), chosen.blueF()))

    def set_shown(self, shown: bool) -> None:
        if self._loading:
            return
        name = self.current_name()
        if name:
            self.win.selection_groups.groups.set_visible(name, bool(shown))
            self.win.selection_groups.redraw()
            self._refresh_list_text()

    def set_all_chains(self, on: bool) -> None:
        """Spread the selected group to every protomer, or back to one.

        Going back needs the chain the selection came from; without one
        there is nothing to narrow to, so the group stays on all chains
        and the control says so rather than silently doing nothing.
        """
        if self._loading:
            return
        name = self.current_name()
        if not name:
            return
        groups = self.win.selection_groups
        if on:
            groups.groups.set_chains_of(name, None)
        else:
            chains = getattr(self.win, "selection_chains", None)
            if not chains:
                self._loading = True
                self.all_chains_check.setChecked(True)
                self._loading = False
                self.win._set_status(
                    "this group was not kept from a click, so there is no "
                    "single chain to narrow it to")
                return
            groups.groups.set_chains_of(name, chains)
        groups.redraw()
        self._refresh_list_text()
        covers = groups.groups.get(name).chains
        self.win._set_status(
            f"“{name}” now covers "
            + ("all three chains" if covers is None
               else f"chain{'s' if len(covers) > 1 else ''} "
                    f"{', '.join(covers)}"))

    def rename_current(self) -> None:
        name, new = self.current_name(), self.name_edit.text().strip()
        if not name or not new or new == name or new in \
                self.win.selection_groups.groups:
            return
        self.win.selection_groups.groups.rename(name, new)
        self.refresh(select=new)

    def remove_current(self) -> None:
        name = self.current_name()
        if name:
            self.win.selection_groups.groups.remove(name)
            self.win.selection_groups.redraw()
            self.refresh()

    def remove_all(self) -> None:
        self.win.selection_groups.groups.clear()
        self.win.selection_groups.redraw()
        self.refresh()

    def set_rest_opacity(self, percent: int) -> None:
        self.ghost_value.setText(f"{int(percent)}%")
        self.win.selection_groups.set_rest_opacity(int(percent) / 100.0)

    def show_rest_opacity(self, value: float) -> None:
        """Put the slider where the drawing is, without redrawing."""
        percent = int(round(value * 100))
        self.ghost_slider.blockSignals(True)
        self.ghost_slider.setValue(percent)
        self.ghost_slider.blockSignals(False)
        self.ghost_value.setText(f"{percent}%")

    # -------------------------------------------------------------- display

    def refresh(self, select: str = "") -> None:
        """Rebuild the list, then load the editor from whichever row is current."""
        groups = list(self.win.selection_groups.groups)
        self._loading = True
        self.list.clear()
        for group in groups:
            self.list.addItem(self._row_text(group))
            item = self.list.item(self.list.count() - 1)
            item.setData(Qt.ItemDataRole.UserRole, group.name)
        self._loading = False
        if groups:
            names = [g.name for g in groups]
            row = names.index(select) if select in names else len(names) - 1
            self.list.setCurrentRow(row)
        else:
            self._load_editor()

    @staticmethod
    def _row_text(group) -> str:
        shown = "" if group.visible else "  (hidden)"
        return (f"{group.name} — {_count(group.residues)}, "
                f"{STYLES[group.style].label.lower()}{shown}")

    def _refresh_list_text(self) -> None:
        for row in range(self.list.count()):
            item = self.list.item(row)
            name = item.data(Qt.ItemDataRole.UserRole)
            if name in self.win.selection_groups.groups:
                item.setText(
                    self._row_text(self.win.selection_groups.groups[name]))

    def _show_swatch(self, colour) -> None:
        r, g, b = (int(round(v * 255)) for v in colour)
        self.colour_swatch.setStyleSheet(
            f"background:rgb({r},{g},{b}); border:1px solid #262c3a;")

    def _load_editor(self) -> None:
        """Put the selected group into the editor, or disable it."""
        name = self.current_name()
        has = bool(name) and name in self.win.selection_groups.groups
        for widget in (self.name_edit, self.style_combo, self.colour_button,
                       self.shown_check, self.all_chains_check,
                       self.remove_button):
            widget.setEnabled(has)
        self._loading = True
        if has:
            group = self.win.selection_groups.groups[name]
            self.name_edit.setText(group.name)
            self.style_combo.setCurrentIndex(_STYLE_KEYS.index(group.style))
            self.shown_check.setChecked(group.visible)
            self.all_chains_check.setChecked(group.chains is None)
            self._show_swatch(group.colour)
        else:
            self.name_edit.clear()
            self.colour_swatch.setStyleSheet("")
        self._loading = False
