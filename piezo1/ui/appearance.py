"""How the model is drawn: style, colouring, atom size and what is shown.

Split out of `main_window.py` at the 500-line limit. These are the handlers the
Model panel drives, and they share one property worth stating: **none of them
changes what is computed.** Hiding the lipids or the auxiliary subunit changes
the picture and nothing else — the analyses always run on the channel
protomers, whatever is currently visible.
"""

from __future__ import annotations

from ..render.colormaps import has_prediction
from ..render.representation_types import RIBBON_STYLES
from ..render.representations import ColorBy, Style
from .panels.structure_panel import COLOR_LABELS, STYLE_LABELS

__all__ = ["AppearanceMixin"]


class AppearanceMixin:
    """Style, colour, atom size and entity visibility. Mixed into MainWindow."""

    def _current_style(self) -> Style:
        return STYLE_LABELS[self.structure_panel.style_combo.currentIndex()][1]

    def _current_color(self) -> ColorBy:
        return COLOR_LABELS[self.structure_panel.color_combo.currentIndex()][1]

    def _refresh_pick_mask(self) -> None:
        """Keep picking in step with what is drawn.

        Called by every handler that changes visibility. Without it a hidden
        category stays pickable, and a click identifies an invisible lipid in
        front of the visible helix the user aimed at — the same
        confident-wrong-answer class the feature picks were built to avoid.
        """
        if getattr(self, "viewport", None) is None:
            return
        self.viewport.set_pick_mask(
            None if self.view is None else self.view.pickable_mask())

    def _set_style(self, style: Style) -> None:
        if self.view is None:
            return
        self.view.style = style
        # Several buttons change the style; the chooser says which is drawn.
        self.structure_panel.set_state(style=style.value, announce=False)
        self._rebuild_for_style(None)
        self._refresh_pick_mask()
        self.viewport.update()

    def _set_color(self, color: ColorBy) -> None:
        if self.view is None:
            return
        # Paper colours are painted over every scheme, so left in place they
        # made this chooser, and every other colouring, change nothing.
        self.view.color_override = None
        self.view.color_by = color
        self._rebuild_for_style(None)
        self.refresh_view_key()
        self.viewport.update()
        # Said for every scheme: an explanation of the last one must not
        # outlive it.
        name = next((label for label, mode in COLOR_LABELS if mode is color),
                    str(color))
        self._set_status(self._why_one_colour() or f"coloured by: {name}")

    def _why_one_colour(self) -> str:
        """Why the chosen scheme paints everything alike here, or "".

        A scheme that turns the model one flat colour without a word reads as
        broken, or worse, as a measurement that came out the same everywhere.
        """
        view = self.view
        if view.color_by in (ColorBy.PLDDT, ColorBy.PROVENANCE) \
                and not has_prediction(view.structure):
            if view.color_by is ColorBy.PLDDT:
                return ("nothing here was predicted, so there is no pLDDT to "
                        "colour by: grey is measured — B-factor has its own "
                        "colouring")
            return ("everything drawn here was measured, so it is all one "
                    "colour — AlphaFold's parts are coloured once "
                    "[[Structure ▸ Model]] ▸ Completeness adds them")
        if view.color_by is ColorBy.VALUE and view.values is None:
            return ("no computed value is on the model yet — colour by one "
                    "from [[Measure ▸ Residue maps]] or [[Measure ▸ Dome and "
                    "modes]]")
        if view.color_by is ColorBy.ELEMENT and (
                view.style in RIBBON_STYLES | {Style.TRACE_LINES}):
            return ("a ribbon follows the C-alphas, so every part of it is "
                    "carbon — choose Sticks or Spheres to see the elements")
        return ""

    def _set_entities(self, visible) -> None:
        """Show or hide whole categories of content — lipid, detergent, the
        MDFIC auxiliary subunit — without touching the analyses, which always
        use the channel protomers regardless of what is drawn."""
        if self.view is None:
            return
        self.view.visible_entities = frozenset(visible)
        self._rebuild_for_style(None)
        self._refresh_pick_mask()
        self.viewport.update()
        hidden = [k for k in self.view.entity_map().present() if k not in visible]
        self._set_status("showing everything in the file" if not hidden
                         else f"hidden: {', '.join(hidden)}")

    def _set_ligands(self, on: bool) -> None:
        if self.view is None:
            return
        self.view.ligands_as_spheres = on
        self._rebuild_for_style(None)
        self._refresh_pick_mask()
        self.viewport.update()

    def _set_ligand_style(self, key: str) -> None:
        if self.view is None:
            return
        self.view.ligand_style = key
        self._rebuild_for_style(None)
        self.viewport.update()

    def _set_heteroatoms_by_element(self, on: bool) -> None:
        """Carbons keep the scheme, heteroatoms go to element colours."""
        if self.view is None:
            return
        self.view.heteroatoms_by_element = bool(on)
        self._rebuild_for_style(None)
        self.viewport.update()
        if on and self.view.style in RIBBON_STYLES | {Style.TRACE_LINES}:
            self._set_status("a ribbon follows the C-alphas and has no "
                             "heteroatoms to colour — choose Sticks or "
                             "Spheres to see them")

    def _set_radius(self, scale: float) -> None:
        if self.viewport.scene is not None:
            self.viewport.scene.radius_scale = scale
            self.viewport.update()
