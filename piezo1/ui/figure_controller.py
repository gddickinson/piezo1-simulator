"""Making a figure panel: ghosting, sticks, labels and annotations.

Everything the Figure section does lands here. The rule the whole module
keeps is that **a figure changes the picture and never the numbers**: it
ghosts, colours, labels and annotates, and every one of those is reversible
with one button. No analysis is run, no coordinate moves, and the status
line says which residues were affected so the picture can be audited
against the text that accompanies it.
"""

from __future__ import annotations

import numpy as np

from ..render.figure_style import PAPER_INK, residue_label
from .figure_annotations import (
    ANNOTATION_LABELS,
    ArrowNote,
    BoxNote,
    ColourBar,
    CurveNote,
    Dimension,
    EllipseNote,
    FigureAnnotations,
    RotationNote,
    ScreenText,
    TextNote,
)
from .labels import Label, anchor_for_selection

__all__ = ["FigureMixin", "FIGURE_SET"]

#: The label set paper-style residue labels join.
FIGURE_SET = "Figure labels"


class FigureMixin:
    """Mixed into MainWindow: the Figure section's handlers."""

    # ---------------------------------------------------------- the store

    def figure_notes(self) -> FigureAnnotations:
        if getattr(self, "_figure_notes", None) is None:
            self._figure_notes = FigureAnnotations()
        return self._figure_notes

    def refresh_figure(self) -> None:
        notes = self.figure_notes().items()
        self.viewport.set_figure_annotations(notes)
        self.viewport.update()
        panel = getattr(self, "figure_panel", None)
        if panel is not None:
            panel.show_notes(self.figure_notes())

    # ------------------------------------------------------- saved sessions

    def figure_notes_state(self) -> list[dict]:
        """The annotations as plain dictionaries, for the session file."""
        from dataclasses import asdict
        out = []
        for note in self.figure_notes().all():
            data = asdict(note)
            data["kind"] = note.kind
            out.append(data)
        return out

    def _restore_figure(self, session) -> None:
        """Put back the ghost, the sticks and the marks a session saved."""
        from . import figure_annotations as fa
        notes = self.figure_notes()
        notes.clear()
        for data in getattr(session, "figure_notes", ()) or ():
            cls = getattr(fa, str(data.get("kind", "")), None)
            if cls is None or not isinstance(data, dict):
                continue
            fields = {k: v for k, v in data.items() if k != "kind"}
            for key in ("colour", "offset", "margin", "a", "b"):
                if isinstance(fields.get(key), list):
                    fields[key] = tuple(fields[key])
            if isinstance(fields.get("points"), list):
                fields["points"] = tuple(tuple(p) for p in fields["points"])
            try:
                notes.add(cls(**fields))
            except TypeError:
                continue
        if self.view is not None:
            ghost = list(getattr(session, "ghost_residues", ()) or ())
            sticks = list(getattr(session, "sidechain_residues", ()) or ())
            colour = list(getattr(session, "sidechain_color", ()) or ())
            self.view.ghost_residues = frozenset(ghost) if ghost else None
            self.view.sidechain_residues = (frozenset(sticks) if sticks
                                            else None)
            self.view.sidechain_color = tuple(colour) if colour else None
            self.view.rebuild()
        key = getattr(session, "background", "")
        if key:
            self._set_background(key)
        self.refresh_figure()

    # ------------------------------------------------------------ ghosting

    def _selected_or_warn(self, what: str):
        residues = list(getattr(self, "selected_residues", []) or [])
        if not residues:
            self._set_status(f"select residues first — {what} is made from "
                             f"the selection")
            return None
        return residues

    def _ghost_selection(self) -> None:
        """Colour the selection, pale everything else: the paper's own move."""
        if self.view is None:
            return
        residues = self._selected_or_warn("the ghost")
        if residues is None:
            return
        self.view.ghost_residues = frozenset(int(r) for r in residues)
        self.view.ghost_chains = tuple(self.selection_chains or ())
        self.view.rebuild()
        self._hide_selection_marks()
        self.viewport.update()
        self._set_status(f"ghosted: {self.view.figure_summary()} — colour "
                         f"only, no measured value changes")

    def _clear_ghost(self) -> None:
        if self.view is None:
            return
        self.view.ghost_residues = None
        self.view.ghost_chains = ()
        self.view.rebuild()
        self.viewport.update()
        self._set_status("ghost cleared; every residue has its colour back")

    # --------------------------------------------------------- side chains

    def _show_sidechains(self, colour=None) -> None:
        """Sticks for the selection, over whatever else is drawn."""
        if self.view is None:
            return
        residues = self._selected_or_warn("a stick panel")
        if residues is None:
            return
        self.view.sidechain_residues = frozenset(int(r) for r in residues)
        self.view.sidechain_chains = tuple(self.selection_chains or ())
        self.view.sidechain_color = colour
        self.view.rebuild()
        # The selection spheres are a viewer aid, and the sticks are the
        # figure's own way of saying the same thing. Keeping both prints a
        # spotlight over every residue the panel names, so the spheres go
        # while `selected_residues` stays for the next figure action.
        self._hide_selection_marks()
        self.viewport.update()
        named = "the paper's yellow" if colour else "their own colours"
        self._set_status(
            f"{len(residues)} side chains as sticks in {named}, oxygens red "
            f"and nitrogens blue · {self.view.figure_summary()}")

    def _hide_selection_marks(self) -> None:
        """Drop the selection's own batches without losing the selection."""
        if self.view is None:
            return
        self.view.highlight = None
        for suffix in ("atoms", "bonds"):
            self.viewport.scene.remove(f"{self.view.name}:selection:{suffix}")
        self.viewport.scene.remove("feature:selection")

    def _clear_sidechains(self) -> None:
        if self.view is None:
            return
        self.view.sidechain_residues = None
        self.view.rebuild()
        self.viewport.update()
        self._set_status("side chains cleared")

    # -------------------------------------------------------------- labels

    def _label_selection_paper(self) -> None:
        """One label per selected residue, in the paper's own format.

        `F2494`, not `Phe 2494`: every stick panel in Saotome 2018 and in
        most structure papers writes a residue as one letter and a number,
        and a figure that mixes the two conventions reads as two figures.
        """
        if self.structure is None:
            return
        residues = self._selected_or_warn("a label")
        if residues is None:
            return
        store = self.label_store
        added = 0
        for res in residues:
            mask = self.structure.res_seq == int(res)
            if not mask.any():
                continue
            text = residue_label(self.structure.res_name[mask][0], int(res))
            added += store.add(
                FIGURE_SET,
                Label(text,
                      anchor_for_selection(res, self.selection_chains),
                      colour=PAPER_INK, offset=(0.0, -18.0)))
        self.refresh_labels()
        self._set_status(
            f"{added} residue label{'s' if added != 1 else ''} added in the "
            f"paper's format (one letter and the number); edit or remove "
            f"them under [[Annotate ▸ Labels]]")

    # --------------------------------------------------------- annotations

    def _selection_points(self):
        residues = list(getattr(self, "selected_residues", []) or [])
        if not residues or self.structure is None:
            return None
        mask = np.isin(self.structure.res_seq,
                       np.asarray(sorted(int(r) for r in residues)))
        if self.selection_chains:
            mask &= np.isin(self.structure.chain, list(self.selection_chains))
        if not mask.any():
            return None
        return self.structure.xyz[mask]

    def add_figure_note(self, kind: str, colour=(0, 0, 0), text: str = "",
                        ) -> bool:
        """Add one annotation of the chosen kind, from the selection."""
        notes = self.figure_notes()
        points = self._selection_points()
        if kind in ("dimension", "arrow"):
            if points is None or len(points) < 2:
                self._set_status(f"a {kind} needs a selection spanning two "
                                 f"places — select both ends first")
                return False
            a, b = self._extreme_pair(points)
            note = (Dimension(colour=colour, a=a, b=b, text=text)
                    if kind == "dimension"
                    else ArrowNote(colour=colour, a=a, b=b, text=text))
            notes.add(note)
            if kind == "dimension":
                self._set_status(
                    f"size bar: {note.measured():.1f} A between the two "
                    f"furthest-apart selected atoms"
                    + (f", written as {text!r}" if text else ""))
        elif kind in ("box", "ellipse"):
            if points is None:
                self._set_status("select what the box should enclose")
                return False
            corners = _corners(points)
            cls = BoxNote if kind == "box" else EllipseNote
            notes.add(cls(colour=colour, points=corners, label=text))
        elif kind == "curve":
            if points is None or len(points) < 2:
                self._set_status("a curve needs a selection to run through")
                return False
            notes.add(CurveNote(colour=colour,
                                points=_curve_points(points), label=text))
        elif kind == "text":
            if points is None:
                self._set_status("select what the text should point at")
                return False
            notes.add(TextNote(colour=colour,
                               xyz=tuple(float(v) for v in points.mean(axis=0)),
                               text=text or "label"))
        elif kind == "caption":
            notes.add(ScreenText(colour=colour, text=text or "caption"))
        elif kind == "rotation":
            notes.add(RotationNote(colour=colour, text=text or "180\u00b0"))
        elif kind == "colourbar":
            notes.add(self._colour_bar(colour))
        else:
            return False
        self.refresh_figure()
        if kind != "dimension":
            self._set_status(
                f"{dict(ANNOTATION_LABELS).get(kind, kind).lower()} added"
                + (f": {text!r}" if text else "")
                + f" · {self.figure_notes().describe()}")
        return True

    def _colour_bar(self, colour) -> ColourBar:
        """A legend for whatever the model is coloured by right now."""
        from ..render.representation_types import ColorBy
        view = self.view
        if view is not None and view.color_by is ColorBy.POTENTIAL:
            scale = getattr(getattr(self, "potential", None), "result", None)
            limit = float(getattr(scale, "scale", 20.0) or 20.0)
            return ColourBar(colour=colour, lo=-limit, hi=limit,
                             units="k_BT/e", ramp="potential")
        values = None if view is None else view.values
        if values is not None and np.isfinite(values).any():
            finite = np.asarray(values, dtype=float)
            finite = finite[np.isfinite(finite)]
            return ColourBar(colour=colour, lo=float(finite.min()),
                             hi=float(finite.max()), units="", ramp="grey")
        return ColourBar(colour=colour, lo=-20.0, hi=20.0, units="k_BT/e",
                         ramp="potential")

    def _clear_figure_notes(self) -> None:
        self.figure_notes().clear()
        self.refresh_figure()
        self._set_status("annotations cleared")

    @staticmethod
    def _extreme_pair(points: np.ndarray):
        """The two furthest-apart of some points, for a bar or an arrow."""
        centre = points.mean(axis=0)
        first = points[np.argmax(np.linalg.norm(points - centre, axis=1))]
        second = points[np.argmax(np.linalg.norm(points - first, axis=1))]
        return (tuple(float(v) for v in first), tuple(float(v) for v in second))


def _corners(points: np.ndarray) -> tuple:
    """The eight corners of the box holding these points.

    Corners rather than the points themselves so the drawn rectangle still
    encloses them when the model is turned: the extreme *atoms* in one view
    are not the extreme atoms in another.
    """
    lo = points.min(axis=0)
    hi = points.max(axis=0)
    out = []
    for x in (lo[0], hi[0]):
        for y in (lo[1], hi[1]):
            for z in (lo[2], hi[2]):
                out.append((float(x), float(y), float(z)))
    return tuple(out)


def _curve_points(points: np.ndarray, most: int = 24) -> tuple:
    """Thin a selection down to a drawable curve, keeping its ends."""
    if len(points) <= most:
        chosen = points
    else:
        idx = np.linspace(0, len(points) - 1, most).round().astype(int)
        chosen = points[idx]
    return tuple(tuple(float(v) for v in p) for p in chosen)
