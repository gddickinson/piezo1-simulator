"""The task rail, the panel dock and the second panel beside it.

Split out of `main_window.py` at the project's 500-line limit, along the seam
the redesign created: choosing which group of controls is on screen is one
concern, and the window shell around the viewport is another.

The second panel is the part worth explaining. One panel at a time is what
makes the rail legible, but reading an annotation while taking a measurement
is real use, so one group can be moved into a dock of its own. It is *moved*,
not copied — a widget has one parent — which is why the rail then shows the
remaining groups and the stack gets the panel back when the dock closes.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QDockWidget, QStackedWidget

from .docks import ALL_AREAS, FULL_FEATURES
from .feature_map import GROUPS
from .menu_index import index_actions
from .panels.groups import build_group_panels
from .task_rail import TaskRail

__all__ = ["TaskPanelsMixin"]


def dock_title(group: str) -> str:
    """A task group's name as a window title.

    Qt reads a single & as a mnemonic marker and drops it from what it
    draws, so "Tags & ligands" arrived on screen as "Tags  ligands".
    """
    return group.replace("&", "&&")


class TaskPanelsMixin:
    """Builds the rail and the panel dock, and manages a second panel."""

    def toggle_view_key(self, on: bool) -> None:
        """Show or hide the colour key over the 3-D view."""
        self.view_key.setVisible(bool(on))
        if on:
            self.refresh_view_key()

    def refresh_view_key(self) -> None:
        """Put the key on the scheme the model is actually drawn with."""
        key = getattr(self, "view_key", None)
        if key is None or key.isHidden() or self.view is None:
            return
        key.show_mode(self.view.color_by, self.view, self.structure)

    def _build_task_rail(self) -> None:
        """One dock, one group panel at a time, chosen from the rail."""
        self.group_panels = build_group_panels(self)

        self.panel_stack = QStackedWidget()
        for group in GROUPS:
            self.panel_stack.addWidget(self.group_panels[group])

        self.panel_dock = QDockWidget("Structure", self)
        self.panel_dock.setObjectName("dock_panels")
        self.panel_dock.setAllowedAreas(ALL_AREAS)
        self.panel_dock.setFeatures(FULL_FEATURES)
        self.panel_dock.setWidget(self.panel_stack)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,
                           self.panel_dock)
        self.docks.docks["panels"] = self.panel_dock

        self.rail = TaskRail(self)
        self.addToolBar(Qt.ToolBarArea.RightToolBarArea, self.rail)
        self.rail.group_selected.connect(self._on_group_selected)
        self.rail.select(GROUPS[0])

        self.size_panel()

        self.second_dock = None
        self._second_group = ""
        self._fill_panels_menu()

    def size_panel(self) -> None:
        """The panel's opening width, wider for larger text but never more
        than two fifths of the window: the model is what it sits beside."""
        width = min(400, max(self.width() // 4, 360)) * self.text_scale()
        self.resizeDocks([self.panel_dock],
                         [int(min(width, max(self.width() * 2 // 5, 360)))],
                         Qt.Orientation.Horizontal)

    def _fill_panels_menu(self) -> None:
        """Put the six groups into View ▸ Panels, now that the dock exists.

        The submenu is built with the rest of the menu bar, before this method
        has made any of it, so it had nothing to list and opened with a stray
        separator. Each entry selects its group; a second entry opens it beside
        the first.
        """
        menu = getattr(self, "panels_menu", None)
        if menu is None:
            return
        first = menu.actions()[0] if menu.actions() else None
        for group in GROUPS:
            # Doubled, or Qt reads the ampersand as a mnemonic and draws
            # "Tags ligands".
            action = QAction(group.replace("&", "&&"), self)
            action.setToolTip(f"Show the {group} panel")
            action.triggered.connect(
                lambda _checked=False, g=group: self.rail.select(g))
            menu.insertAction(first, action)
        beside = QAction("Open a second panel beside this one…", self)
        beside.setToolTip(
            "Keep one group on screen while the rail shows another — "
            "reading an annotation while taking a measurement")
        beside.triggered.connect(self._ask_second_panel)
        menu.insertAction(first, beside)
        menu.insertSeparator(first)
        self.actions_by_label = index_actions(self)

    # ------------------------------------------------- a second panel

    def _ask_second_panel(self) -> None:
        """Offer the groups that are not already the one in the rail."""
        from PyQt6.QtWidgets import QInputDialog
        choices = [g for g in GROUPS if g != self.rail.current()]
        group, chosen = QInputDialog.getItem(
            self, "Open a second panel",
            "Keep which group on screen as well?", choices, 0, False)
        if chosen and group:
            self.open_second_panel(group)

    def open_second_panel(self, group: str) -> None:
        """Move one group's panel into a dock of its own, beside the first.

        One panel at a time is what makes the rail legible, but it must not
        make two-panel work impossible. The panel is moved, not copied — a
        widget has one parent — so the rail reports it as being in its own
        window until it is put back.
        """
        if group not in self.group_panels:
            raise KeyError(group)
        if self.second_dock is not None:
            self.close_second_panel()
        panel = self.group_panels[group]
        if self.second_dock is None:
            self.second_dock = QDockWidget(group, self)
            self.second_dock.setObjectName("dock_panels_second")
            self.second_dock.setAllowedAreas(ALL_AREAS)
            self.second_dock.setFeatures(FULL_FEATURES)
            self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,
                               self.second_dock)
            self.docks.docks["panels_second"] = self.second_dock
            self.second_dock.visibilityChanged.connect(
                lambda visible: None if visible else self.close_second_panel())
        self.second_dock.setWindowTitle(
            f"{dock_title(group)} (second panel)")
        self.panel_stack.removeWidget(panel)
        self.second_dock.setWidget(panel)
        panel.show()
        self.second_dock.show()
        self._second_group = group
        # The rail must not try to show a panel that is no longer in the stack.
        if self.rail.current() == group:
            others = [g for g in GROUPS if g != group]
            self.rail.select(others[0])

    def close_second_panel(self) -> None:
        """Put the second panel back in the stack where the rail can show it."""
        if self.second_dock is None or not self._second_group:
            return
        group, self._second_group = self._second_group, ""
        panel = self.group_panels[group]
        self.second_dock.setWidget(None)
        panel.setParent(self.panel_stack)
        self.panel_stack.insertWidget(GROUPS.index(group), panel)
        panel.setVisible(self.rail.current() == group)
        dock, self.second_dock = self.second_dock, None
        self.docks.docks.pop("panels_second", None)
        self.removeDockWidget(dock)
        dock.deleteLater()

    def _on_group_selected(self, group: str) -> None:
        """Show that group's panel, and say so in the dock's title."""
        panel = self.group_panels[group]
        self.panel_stack.setCurrentWidget(panel)
        self.panel_dock.setWindowTitle(dock_title(group))
        if not self.panel_dock.isVisible():
            self.panel_dock.show()


