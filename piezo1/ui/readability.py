"""Two preferences that decide whether the window can be read at all.

Kept out of :mod:`piezo1.ui.preferences`, which is 462 lines and would pass the
project's 500-line limit, and kept together because they answer the same
question from two directions: whether what is on screen reaches the reader.

**Text size.** The interface was drawn at 11-13 pt against a 1680x1000 layout.
On a 4K laptop panel at the platform's own scaling that is small, and on a
projector at the back of a teaching room it is unreadable. The scale multiplies
the application font *and* the 3-D overlay's own font together, so the readouts
over the viewport do not stay small while the panels grow.

**The accessible palette.** Three of this viewer's categorical colour sets
separate categories by red against green, which separates them for about one
man in twelve. The replacement set, and the simulation that measures both, are
in :mod:`piezo1.render.accessible`; this is the switch and what it repaints.

Neither is a scientific parameter: a point size and a colour assignment change
nothing that is measured, and the status line says so when either is changed.
"""

from __future__ import annotations

__all__ = ["ReadabilityMixin", "TEXT_SCALES", "BASE_POINT_SIZE"]

#: The point size the layout was designed at. Interface geometry.
BASE_POINT_SIZE = 13

#: What the reader can choose, as (key, label). Percentages rather than point
#: sizes: the platform's own font may not be 13 pt, and the scale is applied to
#: whatever it is.
TEXT_SCALES = (
    # "Normal (100%)", not "Normal": the Options menu already holds a spin
    # speed called Normal, and two entries of one name in one menu make any
    # search by label — a reader's, Find's or a test's — ambiguous.
    ("1.0", "Normal (100%)"),
    ("1.15", "Larger (115%)"),
    ("1.3", "Large (130%) — for a 4K panel"),
    ("1.6", "Largest (160%) — for a projector"),
)


class ReadabilityMixin:
    """The text-size and colour-blind-safe preferences, and their effects."""

    # ------------------------------------------------------------- text

    def text_scale(self) -> float:
        value = float(self.settings.value("options/text_scale", 1.0,
                                          type=float) or 1.0)
        return value if any(float(k) == value for k, _l in TEXT_SCALES) else 1.0

    def _set_text_scale(self, key: str) -> None:
        try:
            value = float(key)
        except (TypeError, ValueError):
            return
        if not any(float(k) == value for k, _l in TEXT_SCALES):
            return
        self.settings.setValue("options/text_scale", value)
        self._apply_text_scale()
        self.size_panel()
        self._set_status(
            f"text at {value:.0%} of the size the layout was designed at — "
            f"panels, menus and the readouts over the 3-D view together. "
            f"Nothing measured changes.")

    def _apply_text_scale(self) -> None:
        """Resize the application font and the viewport's own readouts."""
        from PyQt6.QtWidgets import QApplication

        from .theme import set_text_scale

        scale = self.text_scale()
        app = QApplication.instance()
        if app is not None:
            font = app.font()
            base = getattr(self, "_base_point_size", 0) or font.pointSizeF()
            if base <= 0:
                base = BASE_POINT_SIZE
            self._base_point_size = base
            font.setPointSizeF(base * scale)
            app.setFont(font)
            set_text_scale(app, scale, self.ui_theme())
        # The overlay paints its own text at 11 pt * font_scale, so leaving it
        # alone would grow the panels and keep the readouts small.
        hud = getattr(getattr(self, "viewport", None), "hud", None)
        settings = getattr(hud, "settings", None)
        if settings is not None:
            settings.font_scale = scale
        self.viewport.update()

    # ---------------------------------------------------------- colours

    def accessible_palette(self) -> bool:
        return bool(self.settings.value("options/accessible_palette", False,
                                        type=bool))

    def _set_accessible_palette(self, on: bool) -> None:
        from ..render.accessible import set_accessible

        self.settings.setValue("options/accessible_palette", bool(on))
        set_accessible(bool(on))
        self._repaint_categories()
        if on:
            self._set_status(
                "colour-blind-safe palette on: contact kinds and extra "
                "structures are drawn in Okabe & Ito's qualitative eight. "
                "Under the Vienot-Brettel-Mollon projection the closest pair "
                "a deuteranope would see goes from 0.030 to 0.210 for the "
                "contact kinds — a salt bridge and a pi-stack were the same "
                "colour — and from 0.188 to 0.268 for extra structures. A "
                "disulfide is no longer yellow and is still the thickest "
                "line at 0.22 A. Nothing measured changes.")
        else:
            self._set_status(
                "default palette on: a salt bridge and a pi-stack 0.030 "
                "apart for a deuteranope, which is the same colour to about "
                "one man in twelve")

    def _apply_accessible_palette(self) -> None:
        """Put the stored preference into force, at startup."""
        from ..render.accessible import set_accessible

        set_accessible(self.accessible_palette())

    def _repaint_categories(self) -> None:
        """Redraw whatever is already on screen in the palette now chosen."""
        contacts = getattr(self, "contacts", None)
        if contacts is not None and getattr(contacts, "result", None) is not None:
            contacts._build()
        for pdb in list(getattr(self, "_companions", dict)() or {}):
            structure = self._companions()[pdb].structure
            species = self._companions()[pdb].species
            self.remove_companion(pdb)
            self.add_companion(pdb, structure=structure, species=species)
        self.viewport.update()
