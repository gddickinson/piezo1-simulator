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

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)

from .feature_map import FEATURES, KEYWORDS, Feature
from .find_commands import Command, commands_matching
from .find_residues import residue_query
from .theme import tone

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
            "A feature, a menu entry, or a residue number — pore, open my "
            "structure, 2456…")
        self.query.textChanged.connect(self._refill)
        # Typing happens here, so the keys that act on the list have to work
        # from here: the hint below promises Enter, and it reached nothing.
        self.query.returnPressed.connect(self._open_current)
        self.query.installEventFilter(self)
        layout.addWidget(self.query)

        self.results = QListWidget()
        self.results.itemActivated.connect(self._on_activated)
        self.results.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        layout.addWidget(self.results)

        self.hint = QLabel("↑ ↓ choose; Enter opens the feature; Esc closes "
                           "this.")
        tone(self.hint, "muted")
        layout.addWidget(self.hint)

        self._refill("")

    # ------------------------------------------------------------ the keys

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt naming)
        """Up and Down move the list while the cursor stays in the box."""
        steps = {Qt.Key.Key_Down: 1, Qt.Key.Key_Up: -1,
                 Qt.Key.Key_PageDown: 8, Qt.Key.Key_PageUp: -8}
        if (watched is self.query and event.type() == QEvent.Type.KeyPress
                and event.key() in steps and self.results.count()):
            row = self.results.currentRow() + steps[event.key()]
            self.results.setCurrentRow(
                max(0, min(row, self.results.count() - 1)))
            return True
        return super().eventFilter(watched, event)

    def _open_current(self) -> None:
        item = self.results.currentItem()
        if item is not None:
            self._on_activated(item)

    # ------------------------------------------------------------ matching

    def filter(self, text: str) -> tuple[Feature, ...]:
        """Features matching ``text``, case ignored, name before summary."""
        needle = text.strip().lower()
        if not needle:
            return FEATURES
        by_label = [f for f in FEATURES if needle in f.label.lower()]
        by_rest = [f for f in FEATURES if f not in by_label
                   and (needle in f.group.lower()
                        or needle in f.summary.lower()
                        or needle in KEYWORDS.get(f.key, ""))]
        return tuple(by_label + by_rest)

    def rows(self, text: str) -> tuple[tuple[str, object], ...]:
        """Everything the query finds, in the order it is listed.

        Three kinds, because a reader does not know which kind the thing they
        want is: a registered feature, a menu entry outside the six task
        groups (File, View, Options, Help), and a residue number. The residue
        comes first when the query is one — somebody typing 2456 wants that
        residue, not the nine features whose summaries contain the digits.
        """
        found: list[tuple[str, object]] = []
        residue = residue_query(text)
        if residue is not None:
            found.append(("residue", residue))
        found += [("feature", f) for f in self.filter(text)]
        found += [("command", c) for c in commands_matching(text)]
        return tuple(found)

    @staticmethod
    def row_text(feature: Feature) -> str:
        """What one result reads as: where it lives, then what it is."""
        shortcut = f"  ({feature.shortcut})" if feature.shortcut else ""
        return f"{feature.path}{shortcut}"

    # ------------------------------------------------------------- showing

    def _refill(self, text: str) -> None:
        self.results.clear()
        for kind, thing in self.rows(text):
            if kind == "feature":
                item = QListWidgetItem(self.row_text(thing))
                item.setToolTip(thing.summary)
                item.setData(Qt.ItemDataRole.UserRole, f"feature:{thing.key}")
            elif kind == "command":
                item = QListWidgetItem(thing.path)
                item.setToolTip(thing.summary)
                item.setData(Qt.ItemDataRole.UserRole,
                             f"command:{thing.menu_label}")
            else:
                item = QListWidgetItem(thing.row_text())
                item.setToolTip(thing.summary())
                item.setData(Qt.ItemDataRole.UserRole,
                             f"residue:{thing.typed()}")
            self.results.addItem(item)
        if self.results.count():
            self.results.setCurrentRow(0)
        else:
            nothing = QListWidgetItem(
                f"Nothing here is called “{text.strip()}”.")
            nothing.setFlags(Qt.ItemFlag.NoItemFlags)
            self.results.addItem(nothing)

    def _on_activated(self, item: QListWidgetItem) -> None:
        from .feature_map import feature_by_key
        from .find_commands import COMMANDS
        key = str(item.data(Qt.ItemDataRole.UserRole) or "")
        kind, _, rest = key.partition(":")
        if kind == "feature":
            feature = feature_by_key(rest)
            if feature is not None:
                self.activate(feature)
        elif kind == "command":
            command = next((c for c in COMMANDS if c.menu_label == rest), None)
            if command is not None:
                self.run_command(command)
        elif kind == "residue":
            from .find_residues import residue_query
            self.show_residue(residue_query(rest) or residue_query(
                str(self.query.text())))

    def run_command(self, command: Command) -> None:
        """Press the menu entry the row names.

        A command *is* its action — there is no panel to take the reader to —
        so unlike a feature this presses it. The index it is resolved through
        is the one the menu bar is pinned to by test, so a row naming an entry
        that no longer exists cannot silently do nothing.
        """
        if command.submenu:
            self.accept()
            self._window.show_menu(command.menu, command.menu_label)
            return
        action = self._window.actions_by_label.get(command.menu_label)
        if action is None:
            self._window._set_status(
                f"{command.menu_label} is not in this build")
            return
        self.accept()
        action.trigger()

    def show_residue(self, query) -> None:
        """Select one residue by number and say what the file holds there.

        The numbering is the loaded entry's own, which is the numbering the
        status line and every panel report: a reader typing 2456 while a mouse
        entry is up means that entry's 2456.
        """
        if query is None:
            return
        self.accept()
        self._window.select_residue_number(
            query.number, expected=query.wild_type, mutant=query.mutant)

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
