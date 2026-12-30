"""**Every menu action, by the text the user reads.**

Two things need it, and both need it to be the *same* index. The group panels
put drawing toggles on screen by reusing the real ``QAction`` rather than a
checkbox wired beside it, and the registry check asks whether every entry in the
six group menus is a registered feature. Both work from the label a user would
say out loud, so the accelerator ampersands come off here and nowhere else.

Its own module, small, because ``menus.py`` was already past the project's
500-line limit when this was written.
"""

from __future__ import annotations

from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QMenu

__all__ = ["index_actions", "walk_menu", "plain"]


def plain(label: str) -> str:
    """A menu label as the user reads it, without the accelerator marks."""
    return label.replace("&&", "\u0000").replace("&", "").replace("\u0000", "&")


def walk_menu(menu: QMenu):
    """Every non-separator action in a menu and its submenus, depth first."""
    for action in menu.actions():
        if action.isSeparator():
            continue
        submenu = action.menu()
        if submenu is not None:
            yield from walk_menu(submenu)
        else:
            yield action


def index_actions(window) -> dict[str, QAction]:
    """Every action on the window's menu bar, keyed by its plain label.

    A label used twice keeps the first action found, which is the one higher
    up the menu bar; the registry check is what notices a genuine duplicate.
    """
    index: dict[str, QAction] = {}
    for top in window.menuBar().actions():
        menu = top.menu()
        if menu is None:
            continue
        for action in walk_menu(menu):
            index.setdefault(plain(action.text()), action)
    return index
