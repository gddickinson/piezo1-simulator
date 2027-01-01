"""The Learn menu's teaching entries: the doors, the glossary, the tutorials.

Added here rather than in ``menus_groups.py``, which is at the project's size
limit, and grouped because the three answer the same question at different
moments: where to start, what a word means, and what to work through.
"""

from __future__ import annotations

from .menus_styles import build_tutorial_menu

__all__ = ["build_learn_extras"]


def build_learn_extras(win, menu, _action) -> None:
    """The start screen, the glossary and the Tutorials submenu, in that order."""
    _action(menu, "&Where to start\u2026", win._show_start_screen, "",
            "The four doors the viewer opens with: new to PIEZO1, holding a\n"
            "structure, holding a list of residues, reading a paper. Each\n"
            "one opens the thing that answers it — a tutorial at the right\n"
            "step, the file-opening chapter, the box where a residue number\n"
            "selects that residue, or a paper's figures rebuilt here.")
    _action(menu, "&Glossary\u2026", lambda: win._show_glossary(), "",
            "Every term this viewer uses, each in one plain sentence with\n"
            "the number it has, and a Show me that marks it on the model,\n"
            "draws it, recolours by it, or takes you to the control that\n"
            "measures it. Hovering a term in a tutorial step gives the same\n"
            "sentence without opening this.")
    menu.addSeparator()
    build_tutorial_menu(win, menu, _action)
