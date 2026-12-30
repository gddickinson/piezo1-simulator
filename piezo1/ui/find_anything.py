"""**Find anything** — every feature by name, with where it lives.

This is the answer to "where did it go?", and the reason the redesign could move
things at all. Anyone who learned the old layout knows a feature by its name,
not by its new group, so typing two letters of the name has to be enough.

It lists the registry, so a feature that exists is findable here whether it sits
in a panel section, a menu entry or a window of its own — and a feature that is
*not* in the registry cannot be found, which is one more reason the registry is
pinned to the real menu bar by test.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)

from .feature_map import FEATURES, Feature

__all__ = ["FindAnything"]


class FindAnything(QDialog):
    """A filter over every registered feature."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self.setWindowTitle("Find anything")
        self.resize(520, 420)
        self._window = window

        layout = QVBoxLayout(self)
        self.query = QLineEdit()
        self.query.setPlaceholderText(
            "Type part of a feature's name — pore, sequence, tag…")
        self.query.textChanged.connect(self._refill)
        layout.addWidget(self.query)

        self.results = QListWidget()
        self.results.itemActivated.connect(self._on_activated)
        layout.addWidget(self.results)

        self.hint = QLabel("Enter opens the feature; Esc closes this.")
        self.hint.setStyleSheet("color:#8b93a1;")
        layout.addWidget(self.hint)

        self._refill("")

    # ------------------------------------------------------------ matching

    def filter(self, text: str) -> tuple[Feature, ...]:
        """Features matching ``text``, case ignored, name before summary."""
        needle = text.strip().lower()
        if not needle:
            return FEATURES
        by_label = [f for f in FEATURES if needle in f.label.lower()]
        by_rest = [f for f in FEATURES if f not in by_label
                   and (needle in f.group.lower()
                        or needle in f.summary.lower())]
        return tuple(by_label + by_rest)

    @staticmethod
    def row_text(feature: Feature) -> str:
        """What one result reads as: where it lives, then what it is."""
        shortcut = f"  ({feature.shortcut})" if feature.shortcut else ""
        return f"{feature.path}{shortcut}"

    # ------------------------------------------------------------- showing

    def _refill(self, text: str) -> None:
        self.results.clear()
        for feature in self.filter(text):
            item = QListWidgetItem(self.row_text(feature))
            item.setToolTip(feature.summary)
            item.setData(Qt.ItemDataRole.UserRole, feature.key)
            self.results.addItem(item)
        if self.results.count():
            self.results.setCurrentRow(0)

    def _on_activated(self, item: QListWidgetItem) -> None:
        from .feature_map import feature_by_key
        feature = feature_by_key(item.data(Qt.ItemDataRole.UserRole))
        if feature is not None:
            self.activate(feature)

    def activate(self, feature: Feature) -> None:
        """Take the reader to the feature. Never run it.

        This answers "where did it go?", so it selects the group, opens the
        section and stops. It used to trigger the feature's menu action, which
        for three rows is a computation — "Candidate drug sites" warns in its
        own tooltip that the first run takes about two minutes. Only a window
        or a dialog is opened, because for those the feature *is* the window.
        """
        window = self._window
        window.rail.select(feature.group)
        panel = window.group_panels[feature.group]
        for title in (feature.label, feature.menu_label):
            if title and title in panel.section_titles():
                panel.set_open(title, True)
                break
        if feature.where == "window" and feature.menu_label:
            action = window.actions_by_label.get(feature.menu_label)
            if action is not None and not action.isCheckable():
                action.trigger()
        self.accept()
