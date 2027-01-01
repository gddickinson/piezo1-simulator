"""**The six group panels** — what each task's panel is made of.

One panel per group in :data:`piezo1.ui.feature_map.GROUPS`, each an accordion
of named sections. The sections are the panels that already existed: this file
rearranges the interface, it does not reimplement any of it. Where a panel
carried inner tabs, its *pages* become sections, so nothing is two tab strips
deep; the panel object itself stays exactly what it was, the hub the window
wires its signals to.

Two rules this file exists to keep:

**The drawing toggles are the menu actions themselves.** A checkbox wired
alongside a menu entry gives two answers to what is being drawn, and the one on
screen can disagree with the one in the menu. Each toggle here is a
``QToolButton`` with the real ``QAction`` as its default action, so there is one
piece of state with two views of it.

**A window too wide for a column stays a window.** Sequences is 1100 px wide
and the topology diagram 1180; reflowing either into a 350 px panel would cost
days and produce something unusable on the laptops this is for. Those features
appear as a labelled button that opens the window they always opened.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QLabel,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..accordion import Accordion
from ..feature_map import GROUPS, features_in
from ..theme import tone
from .selection_panel import SelectionPanel

__all__ = ["GroupPanel", "build_group_panels"]


class GroupPanel(Accordion):
    """One task group's panel: its sections, its launchers, its toggles."""

    def __init__(self, group: str, parent=None) -> None:
        super().__init__(parent)
        self.group = group
        self._launchers: dict[str, QPushButton] = {}
        self._controls: dict[str, QToolButton] = {}

    # ------------------------------------------------------------ building

    def add_launcher(self, label: str, summary: str, callback,
                     shortcut: str = "") -> QPushButton:
        """A section whose content is a button that opens a window."""
        button = QPushButton(f"Open {label}…")
        button.setToolTip(f"{summary}\n\nOpens its own window"
                          + (f" ({shortcut})" if shortcut else ""))
        button.clicked.connect(lambda _=False: callback())
        holder = QWidget()
        box = QVBoxLayout(holder)
        box.setContentsMargins(8, 4, 8, 8)
        box.addWidget(button)
        self.add_section(label, holder)
        self._launchers[label] = button
        return button

    def add_toggles(self, title: str, actions: dict[str, object], *,
                    open: bool = False, clear=None, hint: str = "") -> None:
        """A section of toggles, each driving a real menu action.

        `clear` is the action that removes all of them, shown as a button
        above the list, and `hint` a line saying how the toggles work.
        """
        holder = QWidget()
        box = QVBoxLayout(holder)
        box.setContentsMargins(8, 4, 8, 8)
        box.setSpacing(2)
        if hint:
            line = QLabel(hint)
            line.setWordWrap(True)
            tone(line, "muted", "font-size:11px;")
            box.addWidget(line)
        if clear is not None:
            remove = QPushButton(clear.text().replace("&", ""))
            remove.setToolTip(clear.toolTip())
            remove.clicked.connect(clear.trigger)
            box.addWidget(remove)
            self._launchers[remove.text()] = remove
        for label, action in actions.items():
            button = QToolButton()
            button.setDefaultAction(action)      # one action, two views
            button.setToolButtonStyle(
                Qt.ToolButtonStyle.ToolButtonTextOnly)
            button.setCheckable(action.isCheckable())
            # Named so the theme can fill it while it is on: unstyled, a
            # pressed toggle looked the same as the rest and nothing on
            # screen said that pressing it again would remove the drawing.
            button.setObjectName("drawToggle")
            box.addWidget(button)
            self._controls[label] = button
        self.add_section(title, holder, open=open)

    # ------------------------------------------------------------- reading

    def launcher(self, label: str) -> QPushButton | None:
        return self._launchers.get(label)

    def control_for(self, label: str) -> QToolButton | None:
        return self._controls.get(label)


def _toggles(win, labels: tuple[str, ...]) -> dict[str, object]:
    """The real actions behind a set of menu labels, those that exist."""
    found = {}
    for label in labels:
        action = win.actions_by_label.get(label)
        if action is not None:
            found[label] = action
    return found


#: Which drawing toggles belong to the Structure panel, in menu order.
DRAWN_ON_THE_STRUCTURE = (
    "Ion flux animation", "Contacts", "Colour by my own table",
    "Colour by evolutionary constraint",
    "Colour by electrostatics", "Micelle density (modelled)",
    "Planar membrane (one protomer)", "Dome surface", "Pore surface",
    "Pockets", "Candidate drug sites", "Allosteric path",
    "Calcium nanodomain", "Full-length model")


def build_group_panels(win) -> dict[str, GroupPanel]:
    """Assemble one panel per group from the panels the window already has.

    Expects the window's panels, controllers and menus to exist: the toggles
    are the menu's own actions, so the menu bar is built first.
    """
    panels = {group: GroupPanel(group) for group in GROUPS}

    # ------------------------------------------------------------ Structure
    structure = panels["Structure"]
    structure.add_section("Model", win.structure_panel, open=True)
    # How the shapes are drawn, beside what is drawn. Its own section rather
    # than more rows in Model: a reader changing the picture's style is not
    # choosing a structure, and the two were already a screenful apart.
    structure.add_section("Rendering", win.render_style_panel)
    structure.add_toggles("Draw on the structure",
                          _toggles(win, DRAWN_ON_THE_STRUCTURE),
                          clear=win.actions_by_label["Remove everything drawn"],
                          hint="A filled button is on. Press it again to "
                               "remove that one.")

    # ------------------------------------------------------------- Annotate
    annotate = panels["Annotate"]
    # Titled as the registry names them: "Sites" alone would be ambiguous
    # beside the candidate drug sites in another group.
    annotate_titles = {"Domains": "Domains", "Sites": "Functional sites",
                       "Variants": "Variants"}
    for key, page in win.annotation_panel.pages.items():
        annotate.add_section(annotate_titles[key], page, open=key == "Domains")
    # The explanation every section writes into. It sat beside the tab widget
    # rather than in it, so consuming the pages alone would have dropped every
    # description, source, confidence and PMID the panel reports.
    # The user's own selections, after the project's curated ones: a group is
    # made out of whatever a domain, site, variant or click selected.
    win.selection_panel = SelectionPanel(win)
    annotate.add_section("Selections", win.selection_panel)
    annotate.add_section("Labels", win.label_panel)
    # Figure making sits beside labelling, because that is what it is: the
    # marks a published panel carries, made from the same selection.
    annotate.add_section("Figure", win.figure_panel)
    annotate.add_footer(win.annotation_panel.info)
    annotate.add_launcher(
        "Sequences",
        "The entry's sequence, with human and mouse numbering side by side.",
        win._show_sequences, "Ctrl+Shift+S")
    annotate.add_launcher(
        "Topology diagram",
        "One protomer's membrane topology, after Guo & MacKinnon 2017.",
        win._show_topology, "Ctrl+Shift+T")

    # -------------------------------------------------------------- Measure
    measure = panels["Measure"]
    measure.add_section("Distances and angles", win.measure_panel, open=True)
    measure_titles = {"Pore": "Pore profile", "Pockets": "Pockets",
                      "Residue maps": "Residue maps"}
    for key, page in win.analysis_panel.pages.items():
        measure.add_section(measure_titles[key], page)
    measure.add_section("Dome and modes", win.physics_panel)

    # -------------------------------------------------------------- Compare
    panels["Compare"].add_section("Reference image over the view",
                                  win.reference_panel)
    panels["Compare"].add_section("Superpose a structure", win.overlay_panel,
                                 open=True)

    # ------------------------------------------------------- Tags & ligands
    panels["Tags & ligands"].add_section("Candidate drug sites",
                                         win.site_panel, open=True)

    # ---------------------------------------------------------------- Learn
    learn = panels["Learn"]
    learn.add_section("Tutorials", win.tour_panel, open=True)
    # Beside the tutorials because it is the same job from the other side:
    # a tutorial is somebody else's sequence of views, a storyboard is yours.
    learn.add_section("Storyboard", win.storyboard_panel)
    learn.add_launcher(
        "Read a paper in 3-D",
        "A published paper's figures rebuilt here, each marked with what this "
        "project can and cannot do with it.", win._show_papers, "Ctrl+Shift+P")
    learn.add_launcher(
        "Ask Claude",
        "A Claude session inside the viewer, by whichever route you have.",
        win._show_assistant, "Ctrl+Shift+K")
    learn.add_launcher(
        "Feature guide",
        "What each part of the viewer is for, and what its results must not "
        "be read as.", win._show_help, "F1")

    for group in GROUPS:
        assert panels[group].section_titles(), group
        assert features_in(group), group
    return panels
