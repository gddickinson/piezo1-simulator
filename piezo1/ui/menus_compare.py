"""The Compare menu's side-by-side entry.

In its own module rather than in :mod:`piezo1.ui.menus_groups` because that
file stands at the project's 500-line limit exactly, and the rule is to split
before writing rather than to grow past it. The seam is a real one: every other
entry in the Compare menu opens a **result window** built from an analysis that
has already run, while this opens a second pair of 3-D viewports — a different
kind of thing, with a GL context of its own.
"""

from __future__ import annotations

__all__ = ["add_compare_entries"]


def add_compare_entries(win, menus: dict, _action) -> None:
    """Add what the Compare menu gained after the six menus were built."""
    menu = menus.get("Compare")
    if menu is None:
        return
    menu.addSeparator()
    _action(menu, "Two structures side by si&de…", win.side_by_side.open, "",
            "Two entries in two viewports that turn together, with the "
            "difference between them as a table:\n"
            "per residue, per curated domain, and the pore profile of each "
            "beside the other.\n"
            "The superposition is the one [[Compare ▸ Superpose a "
            "structure]] performs, run by the same\n"
            "code, so the RMSD and the per-residue deviation are the same "
            "numbers.\n"
            "EACH PANE NAMES ITS NUMBERING. Two entries read in different "
            "numbering are joined\n"
            "through this project's curated human-mouse alignment, never by "
            "an offset, and a pair\n"
            "with no curated conversion is reported as not comparable residue "
            "by residue.")
