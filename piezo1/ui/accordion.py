"""**Sections stacked, never tabbed.**

The interface this replaces asked a user to find tabs inside tabs: five docks
tabified onto each other, four of them invisible, and several of those carrying
their own ``QTabWidget`` with three more pages behind it. A feature two tab
strips deep is a feature nobody finds.

An accordion answers the specific complaint. A collapsed section still shows its
name, so scrolling a panel tells you what the group can do even when every
section is shut — which a tab strip, showing one label at a time in nine
pixels of chrome, never did.

Nothing here animates. The sections open and close at once, because a panel
that moves while being read is harder to use than one that does not, and
because the render thread has better uses.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QFrame,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

__all__ = ["Accordion"]

#: Interface geometry, not a scientific parameter: see
#: ``parameter_audit_exemptions``.
HEADER_HEIGHT = 26
SECTION_GAP = 2
#: The fewest characters a chooser keeps visible when its panel is narrow.
COMBO_CHARACTERS = 5


def let_shrink(combo: QComboBox) -> None:
    """Let a chooser be narrower than its longest entry.

    Qt's default makes the longest entry the chooser's minimum width, and that
    minimum passes up through the layout: one long entry name pushed the whole
    Structure panel 127 px past the edge of its dock. The opened list still
    shows every entry in full.
    """
    combo.setSizeAdjustPolicy(
        QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(COMBO_CHARACTERS)
    combo.setSizePolicy(QSizePolicy.Policy.Expanding,
                        combo.sizePolicy().verticalPolicy())
    view = combo.view()
    if view is not None:
        view.setTextElideMode(Qt.TextElideMode.ElideNone)


class Accordion(QScrollArea):
    """A column of named, collapsible sections."""

    section_toggled = pyqtSignal(str, bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        # Only when the dock is dragged narrower than a section can go. Switched
        # off outright it left the cut part of a panel with no way to reach it.
        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self._body = QWidget()
        self._layout = QVBoxLayout(self._body)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(SECTION_GAP)
        self._layout.addStretch(1)
        self.setWidget(self._body)

        self._headers: dict[str, QToolButton] = {}
        self._sections: dict[str, QWidget] = {}
        self._order: list[str] = []
        self._footers: list[QWidget] = []

    # ------------------------------------------------------------- building

    def add_section(self, title: str, widget: QWidget, *,
                    open: bool = False) -> QToolButton:
        """Add a section, and return the header that opens it."""
        header = QToolButton()
        # Named, so the theme styles it as a heading and not as a button.
        header.setObjectName("sectionHeader")
        # An ampersand would be read as a shortcut marker and not drawn.
        header.setText(title.replace("&", "&&"))
        header.setCheckable(True)
        header.setChecked(open)
        header.setMinimumHeight(HEADER_HEIGHT)
        header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        header.setArrowType(Qt.ArrowType.DownArrow if open
                            else Qt.ArrowType.RightArrow)
        header.setSizePolicy(QSizePolicy.Policy.Expanding,
                             QSizePolicy.Policy.Fixed)
        header.toggled.connect(
            lambda on, key=title: self._on_toggled(key, on))

        for combo in widget.findChildren(QComboBox):
            let_shrink(combo)

        # Before the stretch, so the sections stay at the top.
        index = self._layout.count() - 1
        self._layout.insertWidget(index, header)
        self._layout.insertWidget(index + 1, widget)
        # setVisible AFTER the reparent, never before. A widget that was a
        # QTabWidget page carries WA_WState_ExplicitShowHide; hiding it before
        # insertWidget reparents it leaves that flag set, showChildren skips
        # it, and the section shows a heading with nothing under it until the
        # user collapses and expands by hand. Every page these panels consume
        # came from a tab widget, so this was not a corner case.
        widget.setVisible(open)

        self._headers[title] = header
        self._sections[title] = widget
        self._order.append(title)
        return header

    # -------------------------------------------------------------- reading

    def section_titles(self) -> tuple[str, ...]:
        """Every section's name, in the order they were added."""
        return tuple(self._order)

    def header_for(self, title: str) -> QToolButton | None:
        return self._headers.get(title)

    def section_for(self, title: str) -> QWidget | None:
        return self._sections.get(title)

    def is_open(self, title: str) -> bool:
        header = self._headers.get(title)
        return bool(header and header.isChecked())

    def add_footer(self, widget: QWidget) -> None:
        """Pin a widget below every section, always visible.

        For what a panel carried beside its sections rather than in one — the
        annotation explanation, which all three sections write into. It is not
        a section: it has no header and never collapses, because a reader who
        collapsed it would stop being told what they just clicked.
        """
        self._layout.addWidget(widget)
        self._footers.append(widget)

    def footers(self) -> tuple[QWidget, ...]:
        return tuple(self._footers)

    # -------------------------------------------------------------- opening

    def set_open(self, title: str, on: bool = True) -> None:
        header = self._headers.get(title)
        if header is not None:
            header.setChecked(on)

    def _on_toggled(self, title: str, on: bool) -> None:
        header = self._headers[title]
        header.setArrowType(Qt.ArrowType.DownArrow if on
                            else Qt.ArrowType.RightArrow)
        self._sections[title].setVisible(on)
        self.section_toggled.emit(title, on)
