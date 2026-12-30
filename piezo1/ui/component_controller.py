"""Showing one part of the assembly, with the residues that matter on it.

A PIEZO1 trimer fills the viewport with blades. Almost every question is about
one part of it, and this draws that part: the backbone of the chosen component
in whatever representation is selected, and the curated residues on it as
ball-and-stick on top.

**It hides, it does not subset.** The structure object is untouched and every
analysis still runs on the whole assembly — the pore profile, the dome, the
modes. That separation is deliberate: this project's rule is that what is drawn
never decides what is computed, and a component selector that quietly changed
the input to the dome fit would be the most confusing possible way to break it.
The status line says which component is shown for the same reason.

The residues drawn on top come from the same curated groups the analyses read,
so a highlighted residue is one the annotation names and not one this module
chose. Where a component's own domains do not contain a highlighted residue —
the PIP2 lysines sit just outside THU9 — the residue is added to the backbone
rather than left floating.
"""

from __future__ import annotations

import numpy as np
from .residue_paint import (BALL_RADIUS, BOND_RADIUS, STYLES,
                            paint_residues)

__all__ = ["ComponentController", "HIGHLIGHT_COLOR", "HIGHLIGHT_RADIUS",
           "BOND_RADIUS", "HIGHLIGHT_STYLES"]

NAME = "component"

#: Warm gold, deliberately unlike the domain palette and unlike the ion stream:
#: these are annotation, not structure and not a rate.
HIGHLIGHT_COLOR = (1.0, 0.78, 0.28)

#: Angstrom. Ball-and-stick sized rather than van der Waals, so a side chain
#: reads as a side chain and does not swallow the backbone behind it.
#: Kept as a name other modules import; the number lives with the painter.
HIGHLIGHT_RADIUS = BALL_RADIUS

#: How the *curated component* residues are drawn. These stay gold — here the
#: colour is what says "annotation, not structure", because the residues are
#: the project's own curation and not the user's choice. A user's own selection
#: group carries its own colour (`selection_groups`), and starts gold for the
#: same reason. None of these changes which residues are highlighted.
HIGHLIGHT_STYLES = tuple((key, spec.label) for key, spec in STYLES.items())


class ComponentController:
    """Draws one named component and the curated residues on it."""

    def __init__(self, window) -> None:
        self.win = window
        self.key = "whole"
        self.selection = None
        #: A key from HIGHLIGHT_STYLES.
        self.highlight_style = "ball_and_stick"

    def set_style(self, key: str) -> None:
        """Restyle the highlighted residues. Changes nothing about which."""
        if key not in {k for k, _label in HIGHLIGHT_STYLES}:
            return
        self.highlight_style = key
        if self.selection is not None:
            self._draw()

    # ------------------------------------------------------------ lifecycle

    def show(self, key: str) -> None:
        """Switch to a component. ``whole`` puts everything back."""
        from ..structure.components import component_masks

        structure = getattr(self.win, "structure", None)
        if structure is None:
            self._set_status("load a structure first")
            return

        self.key = key
        try:
            self.selection = component_masks(structure, key)
        except KeyError as exc:
            self._set_status(str(exc))
            return

        self._apply()
        self._draw()
        self._announce()

    def clear(self) -> None:
        """Remove the drawn residues, leaving the model as it was."""
        scene = getattr(self.win.viewport, "scene", None)
        if scene is not None:
            for name in list(getattr(scene, "batches", {})):
                if name.startswith(NAME):
                    scene.remove(name)

    def refresh(self) -> None:
        """Re-apply after a reload, so a component survives changing entry."""
        if self.key != "whole":
            self.show(self.key)

    # --------------------------------------------------------------- drawing

    def _apply(self) -> None:
        """Restrict the molecular view to the component's residues."""
        view = getattr(self.win, "view", None)
        if view is None or self.selection is None:
            return
        selection = self.selection
        view.set_visible_residues(None if selection.component.is_whole
                                  else selection.residues)
        # The hidden residues must stop answering clicks too: a component
        # hides, it does not subset, and a pick of an invisible blade atom in
        # front of the visible pore module would identify off-screen atoms.
        refresh = getattr(self.win, "_refresh_pick_mask", None)
        if callable(refresh):
            refresh()

    def _draw(self) -> None:
        self.clear()
        scene = getattr(self.win.viewport, "scene", None)
        structure = getattr(self.win, "structure", None)
        if scene is None or structure is None or self.selection is None:
            return
        paint_residues(scene, structure, self.selection.highlight,
                       name=NAME, style=self.highlight_style,
                       colour=HIGHLIGHT_COLOR)
        self.win.viewport.update()

    # ------------------------------------------------------------ reporting

    def _announce(self) -> None:
        if self.selection is None:
            return
        text = self.selection.summary()
        if self.selection.note:
            text += " · " + self.selection.note
        if not self.selection.component.is_whole:
            text += (" · hidden, not removed: every analysis still runs on the "
                     "whole assembly")
        self._set_status(text)

    def _set_status(self, text: str) -> None:
        setter = getattr(self.win, "_set_status", None)
        if callable(setter):
            setter(text)
