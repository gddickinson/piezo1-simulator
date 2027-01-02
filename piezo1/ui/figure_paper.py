"""The recipes that reproduce a published panel, and the domains they use.

Split from :mod:`piezo1.ui.figure_controller` so that the general tools —
ghost, sticks, labels, marks — stay separate from one paper's conventions.
What belongs here is anything that answers "how did *they* draw it": the
domain colours of Saotome 2018, the membrane's Out and In, and the one
button that puts the window into a white-page figure state.
"""

from __future__ import annotations

import numpy as np

from ..render.figure_style import (
    SAOTOME_COLOURS,
    SAOTOME_EXTRA_RANGES,
    SAOTOME_SOURCE,
    domain_label_colour,
)
from ..render.representation_types import Style
from .figure_annotations import TextNote

__all__ = ["PaperFigureMixin"]


class PaperFigureMixin:
    """Mixed into MainWindow beside :class:`FigureMixin`."""

    def domain_residues(self, domain_id: str) -> list[int]:
        """Modelled residues of one domain, in the loaded entry's numbering.

        Ranges come from the project's curated `domains.json`, except the
        Piezo repeats and the latch, which only the paper states; those are
        converted from its mouse numbering like any other range.
        """
        species = (self.record.numbering_species if self.record else "human")
        if domain_id in SAOTOME_EXTRA_RANGES:
            lo, hi = SAOTOME_EXTRA_RANGES[domain_id]
            if not str(species).startswith("mouse"):
                lo, hi = self._to_species(lo, species), self._to_species(hi,
                                                                         species)
            if lo is None or hi is None:
                return []
        else:
            found = [d for d in self.annotations.domains if d.id == domain_id]
            if not found or found[0].start is None:
                return []
            lo, hi = found[0].start, found[0].end
        drawn = set(int(r) for r in self.structure.res_seq)
        return [r for r in range(int(lo), int(hi) + 1) if r in drawn]

    def _to_species(self, mouse_res: int, species: str):
        """Mouse residue number in the loaded entry's numbering, or None."""
        from ..core.sequence import load_numbering_map
        try:
            table = load_numbering_map()
        except Exception:                                 # pragma: no cover
            return None
        # The human/mouse offset is not constant — it runs from 0 to +26
        # across the chain — so this is the alignment, never arithmetic.
        return table.convert(int(mouse_res), "mouse")

    def _label_domain(self, domain_id: str, text: str = "") -> None:
        """A domain's name, in the domain's own colour, on the domain."""
        if self.structure is None or self.view is None:
            return
        residues = self.domain_residues(domain_id)
        if not residues:
            self._set_status(f"{domain_id} is not modelled in "
                             f"{self.structure.name}")
            return
        mask = np.isin(self.structure.res_seq, np.asarray(sorted(residues)))
        xyz = tuple(float(v) for v in self.structure.xyz[mask].mean(axis=0))
        colour = domain_label_colour(domain_id)
        self.figure_notes().add(TextNote(
            colour=tuple(int(round(255 * c)) for c in colour),
            xyz=xyz, text=text or self.domain_name(domain_id),
            size=13, bold=False))
        self.refresh_figure()
        self._set_status(f"{domain_id} labelled on "
                         f"{len(residues)} modelled residues")

    def domain_name(self, domain_id: str) -> str:
        """The domain's own name, as the curated annotation writes it.

        "CTD", not "Ctd": a figure that renames the thing it points at is
        a figure the reader has to translate.
        """
        for domain in getattr(self.annotations, "domains", ()):
            if domain.id == domain_id:
                return domain.name
        spoken = {"repeat_a": "Piezo repeat A", "repeat_b": "Piezo repeat B",
                  "repeat_c": "Piezo repeat C", "latch": "Latch",
                  "ctd": "CTD"}
        return spoken.get(domain_id, domain_id.replace("_", " ").title())

    def _membrane_labels(self) -> None:
        """"Out" and "In" against the two leaflets, as the panels write it.

        The two planes are the fitted bilayer the planar-membrane overlay
        draws, so the words sit where that fit puts the leaflets and move
        with it. They are a reading of the structure's transmembrane
        surface, not a measured boundary.
        """
        from ..parameters import PARAMETERS as _P
        controller = getattr(self, "planar_membrane", None)
        if controller is None or self.structure is None:
            return
        if getattr(controller, "comparison", None) is None:
            # The words go where the fit puts the leaflets, so the fit has
            # to exist before they can be placed.
            from ..structure.planarity import planarity
            record = self.record
            reference = record.numbering_species if record else "human"
            try:
                controller.comparison = planarity(self.structure, reference)
            except Exception as exc:
                self._set_status(f"no membrane fit for this entry: "
                                 f"{type(exc).__name__}: {exc}")
                return
        try:
            fit, points = controller._fit_and_points()
        except Exception as exc:
            self._set_status(f"no membrane fit for this entry: "
                             f"{type(exc).__name__}: {exc}")
            return
        normal = np.asarray(fit.normal, dtype=float)
        centre = np.asarray(fit.point, dtype=float)
        half = 0.5 * float(_P.value("membrane.thickness")) * 10.0
        # Which side is "out" is the side the extracellular cap is on, not
        # the sign the plane fit happened to come back with.
        cap = self.domain_residues("cap")
        if cap:
            mask = np.isin(self.structure.res_seq, np.asarray(sorted(cap)))
            side = float((self.structure.xyz[mask].mean(axis=0) - centre)
                         @ normal)
            if side < 0:
                normal = -normal
        notes = self.figure_notes()
        for text, sign in (("Out", +1.0), ("In", -1.0)):
            xyz = centre + sign * half * normal
            notes.add(TextNote(colour=(0, 0, 0), xyz=tuple(float(v) for v in xyz),
                               text=text, size=13, bold=True, leader=False,
                               offset=(0.0, -8.0)))
        self.refresh_figure()
        self._set_status(
            f"Out and In placed on the fitted bilayer, "
            f"{2 * half:.0f} A apart ({len(points)} transmembrane surface "
            f"points fitted)")

    # -------------------------------------------------------- the recipes

    def figure_source(self) -> str:
        """What the paper palette is and is not, for the status line."""
        return SAOTOME_SOURCE

    #: Background, preset, style and lighting from before figure mode, or None.
    _before_figure = None

    def _paper_colours(self, whole_helices: bool = False) -> None:
        """Colour the domains the way the paper's own panels colour them.

        With `whole_helices`, a domain grows to the ends of the helices its
        residues sit in — what Figure 1d shows for the inner and outer
        helices, which it draws right across the membrane.
        """
        if self.view is None or self.structure is None:
            return
        colours = np.array(self.view.atom_colors(), dtype=np.float32)
        painted = 0
        named: list[str] = []
        grown = {}
        if whole_helices:
            from .panel_geometry import extended_domains
            grown = extended_domains(self, tuple(SAOTOME_COLOURS))
        for domain_id, rgb in SAOTOME_COLOURS.items():
            residues = sorted(grown.get(domain_id,
                                        self.domain_residues(domain_id)))
            if not residues:
                continue
            mask = np.isin(self.structure.res_seq,
                           np.asarray(sorted(residues)))
            colours[mask] = np.asarray(rgb, dtype=np.float32)
            painted += int(mask.sum())
            named.append(domain_id)
        if not painted:
            self._set_status("none of the paper's named domains is modelled "
                             "in this entry")
            return
        self.view.color_override = colours
        self.view.rebuild()
        self.viewport.update()
        self._set_status(
            f"{len(named)} domains in the paper's colours on {painted} atoms "
            f"({', '.join(sorted(named))}) · {SAOTOME_SOURCE}")

    def _clear_paper_colours(self) -> None:
        if self.view is None:
            return
        self.view.color_override = None
        self.view.rebuild()
        self.viewport.update()
        self._set_status("back to the chosen colour scheme")

    def _figure_mode(self, on: bool = True) -> None:
        """White page, paper shapes, flat shading, black labels.

        Leaving it puts back the page, shapes, style and lighting the reader
        had, rather than the ones the viewer ships with.
        """
        if on:
            if self._before_figure is None:
                self._before_figure = (self.background_key(),
                                       self.render_preset_key(),
                                       self._current_style(),
                                       self.shading_mode())
            self._set_background("white")
            self._apply_preset("paper")
            self._set_style(Style.CARTOON)
            self._set_shading(1)
            self._set_status(
                "figure mode: white page, coiled helices and flat arrows, "
                "matte shading and black labels — the picture only, no "
                "measured value changes")
        else:
            page, shapes, style, light = self._before_figure or (
                "midnight", "viewer", self._current_style(), 0)
            self._before_figure = None
            self._set_background(page)
            self._apply_preset(shapes)
            self._set_style(style)
            self._set_shading(light)
            self._set_status("back to the screen view")

