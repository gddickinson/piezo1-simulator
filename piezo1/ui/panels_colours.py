"""Colour names a panel recipe may use, resolved to what the viewer wants.

One table, read by both the recipes and the figure panel's own combo boxes,
so "yellow carbons" means the same yellow in a recipe as it does when a
reader picks it by hand.
"""

from __future__ import annotations

from .panels.figure_panel import NOTE_COLOURS

__all__ = ["STICK_COLOURS", "MARK_COLOURS", "rgb255"]

#: Carbon colours a recipe can name. ``their own colour`` is None, which
#: leaves each atom the colour its domain already has and repaints only the
#: heteroatoms — the convention every stick panel in Saotome 2018 follows.
STICK_COLOURS: dict[str, tuple[float, float, float] | None] = {
    "their own colour": None,
    **{label.lower(): tuple(c / 255.0 for c in rgb)
       for label, rgb in NOTE_COLOURS},
}

#: Mark colours, 0-255, as the annotations store them.
MARK_COLOURS: dict[str, tuple[int, int, int]] = {
    label.lower(): rgb for label, rgb in NOTE_COLOURS}
#: Grey is not a mark colour a reader picks, but the paper writes "Cap" in
#: it, so a recipe can name it.
MARK_COLOURS["grey"] = (128, 128, 128)


def rgb255(name: str) -> tuple[int, int, int]:
    """A mark colour by name, black when the name is not one of ours."""
    return MARK_COLOURS.get(str(name).lower(), (0, 0, 0))
