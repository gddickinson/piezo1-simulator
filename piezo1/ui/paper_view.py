"""Apply a catalogued figure to the live viewer, and put the viewer back.

Not a mode, and not a second renderer. It writes to the same panels and
settings the reader writes to, so once a figure is applied every control
behaves exactly as it always does. That is the point of the feature: the
recreation is where looking *starts*, not a picture to stare at.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
)

from ..papers import PAPERS
from .theme import tone

__all__ = ["PaperViewController", "PaperViewDialog", "FIDELITY_UNSTATED",
           "FIGURE_SET"]

#: The label set a figure's own labels go into, so restoring can take
#: exactly those away and leave the reader's own labels alone.
FIGURE_SET = "Figure labels"

#: Shown when a figure stores no fidelity note. An empty note would read
#: as a verified match, which is the one thing this must not imply.
FIDELITY_UNSTATED = ("This view is set up for the figure's topic; it is "
                     "not claimed to reproduce the published panel.")


class PaperViewController:
    """Puts one figure's `Scene` on screen, reversibly."""

    def __init__(self, win) -> None:
        self.win = win
        self.current = None
        self._before: dict | None = None

    # --------------------------------------------------------------- apply

    def apply(self, figure) -> None:
        """Set the viewer to this figure, remembering what it replaced.

        A figure with no scene — a panel this project cannot recreate —
        is refused outright rather than half applied.
        """
        scene = getattr(figure, "scene", None)
        if scene is None:
            reason = str(getattr(figure, "reason", "") or "").strip()
            self.win._set_status(
                f"{figure.label}: {reason}" if reason
                else f"{figure.label} has no view to show")
            return

        # Applying a second figure must not overwrite the reader's own
        # view with the first figure's: the snapshot is taken once, and
        # released by restore().
        if self._before is None:
            self._before = self._snapshot()
        self.current = figure

        # The previous figure's labels are not this figure's. Left in
        # place they accumulate, and restore() would take away labels the
        # reader never saw arrive.
        self.win.label_store.clear(FIGURE_SET)

        # Hand the whole Scene to the tour controller rather than
        # applying a handful of its fields here. A Scene has fourteen,
        # and the walk-through route has always honoured all of them:
        # isolating the pore, highlighting the lining residues, running
        # the pore calculation, showing the surface. Setting only style
        # and colour here made the more prominent route show less of the
        # figure than the older one, for the same figure.
        self.win.tour.apply(self._step_for(figure))

        # A figure that names a published panel has just been rebuilt from
        # that panel's recipe, which carries its own background, camera and
        # labels — the ones drawn beside the printed panel in the
        # comparison window. The scene's looser versions would undo them.
        rebuilt = bool(getattr(figure, "panel", ""))
        if not rebuilt:
            if scene.background is not None:
                self._set_background(tuple(scene.background))

            if scene.labels:
                for label in scene.labels:
                    self.win.label_store.add(FIGURE_SET, label)
                self.win.refresh_labels()

            self._set_camera(scene)
            # Last, because the tour's close-up chooses a camera of its own
            # and a stored orientation is the figure's claim about the view.
            self._set_camera(scene)
        self.win._set_status(f"{figure.label}: {self.fidelity_note()}")

    @staticmethod
    def _step_for(figure):
        """The figure as a tour step — the same conversion the
        walk-through uses, so the two routes cannot drift apart."""
        from ..papers.base import walk_through

        class _OnePaper:
            figures = (figure,)

        return walk_through(_OnePaper())[0]

    def restore(self) -> None:
        """Put back what :meth:`apply` replaced."""
        state = self._before
        self.current = None
        self._before = None
        if state is None:
            return
        self.win.label_store.clear(FIGURE_SET)
        self.win.refresh_labels()
        setup = getattr(self.win, "panel_setup", None)
        if setup is not None and setup.current is not None:
            setup.restore()
        self._set_background(state["background"])
        self.win.structure_panel.set_state(style=state["style"] or None,
                                           color_by=state["color_by"] or None)
        if state.get("pdb") and getattr(self.win, "record", None) is not None \
                and self.win.record.pdb != state["pdb"]:
            self.win.load_structure(state["pdb"])
        scene = self.win.viewport.scene
        if scene is not None and state["camera"] is not None:
            from ..render.camera import Camera
            camera = Camera.from_dict(state["camera"])
            # to_dict() leaves out aspect and scene_radius because they
            # belong to the window, not the view. Restoring without them
            # leaves aspect at the dataclass default of 1.0 — the model
            # stretched until the reader resizes — and near/far computed
            # from a 200 Angstrom radius, which clips a large entry.
            camera.aspect = scene.camera.aspect
            camera.scene_radius = scene.camera.scene_radius
            scene.camera = camera
            self.win.viewport.update()

    # ------------------------------------------------------------- the note

    def fidelity_note(self) -> str:
        """How close this is to the published panel, never silence."""
        if self.current is None or self.current.scene is None:
            return ""
        return self.current.scene.fidelity or FIDELITY_UNSTATED

    # --------------------------------------------------------------- pieces

    def _snapshot(self) -> dict:
        view = getattr(self.win, "view", None)
        scene = self.win.viewport.scene
        record = getattr(self.win, "record", None)
        return {
            "pdb": getattr(record, "pdb", "") if record is not None else "",
            "style": view.style.value if view is not None else "",
            "color_by": view.color_by.value if view is not None else "",
            "background": tuple(self.win.viewport.settings.background),
            "camera": scene.camera.to_dict() if scene is not None else None,
        }

    def _set_background(self, rgba) -> None:
        """The viewport's RenderSettings, which the Scene shares by
        reference, so setting it here reaches the next clear()."""
        self.win.viewport.settings.background = tuple(rgba)
        self.win.viewport.update()

    def _set_camera(self, scene_spec) -> None:
        scene = self.win.viewport.scene
        if scene is None:
            return
        radius = float(getattr(scene.camera, "scene_radius", 0.0) or 0.0)
        camera = scene_spec.camera(scene_radius=radius,
                                   current=scene.camera.to_dict())
        if camera is None:
            return
        camera.aspect = scene.camera.aspect
        camera.scene_radius = scene.camera.scene_radius
        scene.camera = camera
        self.win.viewport.update()


class PaperViewDialog(QDialog):
    """Pick a catalogued figure, put it on screen, and put the view back."""

    def __init__(self, win, parent=None) -> None:
        super().__init__(parent or win)
        self.win = win
        self.setWindowFlag(Qt.WindowType.Tool, True)
        self.setWindowTitle("Read a figure in 3-D")
        self.resize(560, 460)

        layout = QVBoxLayout(self)
        intro = QLabel(
            "Each entry sets the viewer up for one published panel. Once it "
            "is on screen every control still works: turn it, zoom in, "
            "recolour it, measure it.")
        intro.setWordWrap(True)
        tone(intro, "muted", "font-size:11px;")
        layout.addWidget(intro)

        self.figures = [fig for paper in PAPERS for fig in paper.figures
                        if fig.scene is not None]
        self.list = QListWidget()
        for paper in PAPERS:
            for fig in paper.figures:
                if fig.scene is None:
                    continue
                self.list.addItem(f"{paper.short}  {fig.label} — {fig.title}"
                                  if hasattr(paper, "short")
                                  else f"{fig.label} — {fig.title}")
        self.list.itemDoubleClicked.connect(
            lambda _item: self.apply_selected())
        self.list.currentRowChanged.connect(self._figure_changed)
        layout.addWidget(self.list, 1)

        self.note = QLabel()
        self.note.setWordWrap(True)
        tone(self.note, "soft", "font-size:11px;")
        layout.addWidget(self.note)

        row = QHBoxLayout()
        self.apply_button = QPushButton("Show this figure")
        self.apply_button.clicked.connect(self.apply_selected)
        row.addWidget(self.apply_button)
        self.compare_button = QPushButton("Compare with the printed panel…")
        self.compare_button.setToolTip(
            "Your own copy of the published panel beside this viewer's\n"
            "picture of the same coordinates, at the same height and the\n"
            "panel's printed proportions.")
        self.compare_button.clicked.connect(self.compare_selected)
        row.addWidget(self.compare_button)
        self.restore_button = QPushButton("Put my view back")
        self.restore_button.clicked.connect(self.restore)
        row.addWidget(self.restore_button)
        layout.addLayout(row)
        self._figure_changed()

    def selected(self):
        row = self.list.currentRow()
        return self.figures[row] if 0 <= row < len(self.figures) else None

    def _figure_changed(self, *_args) -> None:
        """Only a figure that names a published panel can be compared."""
        figure = self.selected()
        self.compare_button.setEnabled(bool(getattr(figure, "panel", "")))

    def compare_selected(self) -> None:
        """Open the side-by-side comparison on this figure's panel."""
        figure = self.selected()
        key = str(getattr(figure, "panel", "") or "")
        if not key:
            self.note.setText(
                "This figure is not one of the catalogued panels, so there "
                "is nothing to set beside it.")
            return
        self.win._show_panel_compare(key)

    def apply_selected(self) -> None:
        figure = self.selected()
        if figure is None:
            self.note.setText("Choose a figure first.")
            return
        self.win.paper_view.apply(figure)
        self.note.setText(self.win.paper_view.fidelity_note())

    @staticmethod
    def _step_for(figure):
        """The figure as a tour step — the same conversion the
        walk-through uses, so the two routes cannot drift apart."""
        from ..papers.base import walk_through

        class _OnePaper:
            figures = (figure,)

        return walk_through(_OnePaper())[0]

    def restore(self) -> None:
        self.win.paper_view.restore()
        self.note.setText("Your own view is back.")
