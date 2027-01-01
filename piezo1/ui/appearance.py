"""How the model is drawn: style, colouring, atom size and what is shown.

Split out of `main_window.py` at the 500-line limit. These are the handlers the
Model panel drives, and they share one property worth stating: **none of them
changes what is computed.** Hiding the lipids or the auxiliary subunit changes
the picture and nothing else — the analyses always run on the channel
protomers, whatever is currently visible.
"""

from __future__ import annotations

from ..render.colormaps import has_prediction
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
        self.view.rebuild()
        self._refresh_pick_mask()
        self.viewport.update()

    def _set_color(self, color: ColorBy) -> None:
        if self.view is None:
            return
        self.view.color_by = color
        self.view.rebuild()
        self.refresh_view_key()
        self.viewport.update()
        if color is ColorBy.PLDDT and not has_prediction(self.view.structure):
            self._set_status(
                "nothing here was predicted, so there is no pLDDT to colour "
                "by: grey is measured — B-factor has its own colouring")

    def _set_entities(self, visible) -> None:
        """Show or hide whole categories of content — lipid, detergent, the
        MDFIC auxiliary subunit — without touching the analyses, which always
        use the channel protomers regardless of what is drawn."""
        if self.view is None:
            return
        self.view.visible_entities = frozenset(visible)
        self.view.rebuild()
        self._refresh_pick_mask()
        self.viewport.update()
        hidden = [k for k in self.view.entity_map().present() if k not in visible]
        self._set_status("showing everything in the file" if not hidden
                         else f"hidden: {', '.join(hidden)}")

    def _set_ligands(self, on: bool) -> None:
        if self.view is None:
            return
        self.view.ligands_as_spheres = on
        self.view.rebuild()
        self._refresh_pick_mask()
        self.viewport.update()

    def _set_ligand_style(self, key: str) -> None:
        if self.view is None:
            return
        self.view.ligand_style = key
        self.view.rebuild()
        self.viewport.update()

    def _set_heteroatoms_by_element(self, on: bool) -> None:
        """Carbons keep the scheme, heteroatoms go to element colours."""
        if self.view is None:
            return
        self.view.heteroatoms_by_element = bool(on)
        self.view.rebuild()
        self.viewport.update()

    def _set_radius(self, scale: float) -> None:
        if self.viewport.scene is not None:
            self.viewport.scene.radius_scale = scale
            self.viewport.update()
