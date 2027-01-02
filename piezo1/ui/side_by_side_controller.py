"""Driving the side-by-side window: the fit, the two pictures, the table.

Everything scientific here is borrowed. The superposition is
:class:`piezo1.ui.overlay_controller.OverlayWorker`, run as a black box through
its own signals, so the RMSD, the protomer rematch and the per-residue
deviation in the table are the very numbers the Compare panel reports — there
is no second alignment in this project. The refusal that stops two entries in
different numbering being joined on residue number is
``OverlayController._numbering_refusal``, reused for the same reason: one rule,
stated in one place — and lifted, as there, for the three modes that do not use
deposited numbers as the join key: the aligned fit, the structural fit and the
core fit.

What this file owns is the arrangement: which pane holds which entry, that both
are drawn in the shared canonical frame so a shared camera pivot is meaningful,
and that the header over each pane names its entry and its numbering.

The fit and both pore profiles run on a worker thread. A trimer fit is not
instant and a pore profile is seconds; on the GUI thread the window would
freeze with no indication of why.
"""

from __future__ import annotations

import dataclasses

import numpy as np
from PyQt6.QtCore import QObject, QThread, pyqtSignal

from ..core.structure import Structure
from ..render.representations import ColorBy, MolecularView, Style
from .difference_table import PoreComparison, build_difference_table, measure_pore_pair
from .overlay_controller import OverlayController, OverlayWorker
from .stay_awake import hold as _stay_awake, release as _let_sleep

__all__ = ["SideBySideController", "PairWorker", "REFERENCE_COLOUR"]

#: The left pane's colour. Blue for the reference, matching this project's
#: figure contract and the companion palette's blue; the right pane reuses
#: :data:`OverlayController.DEFAULT_COLOUR`, the orange the superposed overlay
#: already uses, so the two features cannot colour the same thing differently.
REFERENCE_COLOUR = (0.50, 0.65, 0.90)


class PairWorker(QObject):
    """Superpose a pair and measure both pore profiles, off the GUI thread."""

    finished = pyqtSignal(object, object)         # OverlayResult, PoreComparison
    failed = pyqtSignal(str)

    def __init__(self, reference: Structure, mobile: Structure,
                 mode: str) -> None:
        super().__init__()
        self.reference = reference
        self.mobile = mobile
        self.mode = mode

    def run(self) -> None:
        results: list = []
        errors: list = []
        # OverlayWorker used as it is, through its own signals: a direct
        # connection inside one thread delivers before `run` returns, so this
        # is the published interface and not a reach into its internals.
        fit = OverlayWorker(self.reference, self.mobile, self.mode)
        fit.finished.connect(results.append)
        fit.failed.connect(errors.append)
        fit.run()
        if errors or not results:
            self.failed.emit(errors[0] if errors else
                             "the superposition returned no result")
            return
        try:
            pore = measure_pore_pair(self.reference, self.mobile)
        except Exception as exc:                  # reported, never fatal
            pore = PoreComparison(
                available=False,
                note=(f"pore profiles not measured: {type(exc).__name__}: "
                      f"{exc}"))
        self.finished.emit(results[0], pore)


class SideBySideController:
    """Opens the window, runs the comparison, fills both panes and the table."""

    def __init__(self, window) -> None:
        self.win = window
        self.view = None
        self._views: dict = {}
        self._thread: QThread | None = None
        self._worker: PairWorker | None = None
        self._link = None
        self._mobile: Structure | None = None
        self._mobile_species = "human"
        #: The last table built, for a test and for anything that wants the
        #: numbers the window is showing rather than a second computation.
        self.table = None
        #: The fit those numbers came from, kept for the same reason: which
        #: mode ran, and on what pairing, is part of what the window is saying.
        self.result = None

    # ------------------------------------------------------------ lifecycle

    def open(self) -> None:
        """Show the window, with the loaded entry already in the left pane."""
        if self.win.structure is None:
            self.win._set_status(
                "load a structure first — the left-hand pane is whatever is "
                "loaded")
            return
        if self.view is None:
            from .camera_link import CameraLink
            from .side_by_side import SideBySideWindow

            self.view = SideBySideWindow(self.win)
            self.view.compare_requested.connect(self.compare)
            self.view.closing.connect(self.close)
            for viewport in self.view.panes():
                viewport.scene_ready.connect(
                    lambda _scene: self._draw_reference())
            self._link = CameraLink(self.view.panes())
            self.view.link_toggled.connect(self._link.set_enabled)
        self.view.set_choices(self.win.registry.entries,
                              exclude=self.win.record.pdb
                              if self.win.record else "")
        self._name_panes()
        self.view.show()
        self.view.raise_()
        self._draw_reference()

    def close(self) -> None:
        """Drop the worker and both scenes; the contexts are the panes' own."""
        self.cleanup()
        for key, view in list(self._views.items()):
            try:
                view.clear()
            except Exception:
                pass
            self._views.pop(key, None)

    def cleanup(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
            self._thread = None
            self._worker = None
        _let_sleep(self)

    # -------------------------------------------------------------- naming

    def _name_panes(self, detail: str = "") -> None:
        record = self.win.record
        self.view.set_header(
            "left", record.pdb if record else (self.win.structure.name or ""),
            record.numbering_species if record else "human")
        self.view.set_header(
            "right", self._mobile.name if self._mobile is not None else "",
            self._mobile_species, detail)

    # ------------------------------------------------------------- drawing

    def _draw(self, key: str, structure: Structure, species: str,
              colour: tuple) -> None:
        viewport = self.view.viewports[key]
        scene = viewport.scene
        if scene is None:
            return
        old = self._views.pop(key, None)
        if old is not None:
            old.clear()
        view = MolecularView(scene, structure, name=f"side:{key}")
        view.set_species(species)
        # Backbone rather than cartoon: two trimers in two contexts at once,
        # and the comparison is about where the chain runs, not about which
        # secondary structure each segment is in.
        view.style = Style.BACKBONE
        view.color_by = ColorBy.UNIFORM
        view.uniform_color = colour
        view.ligands_as_spheres = False
        view.rebuild()
        self._views[key] = view
        viewport.update()

    def _draw_reference(self) -> None:
        if self.view is None or self.win.structure is None:
            return
        record = self.win.record
        self._draw("left", self.win.structure,
                   record.numbering_species if record else "human",
                   REFERENCE_COLOUR)
        scene = self.view.viewports["left"].scene
        if scene is not None and "left" in self._views:
            scene.extent = self.win.structure.xyz
            scene.frame_all()
            if self._link is not None:
                self._link.sync_from(0)

    # ---------------------------------------------------------- comparison

    def compare(self, pdb: str, mode: str = "protomer") -> None:
        """Superpose ``pdb`` onto the loaded entry and build the table."""
        if self.view is None or self.win.structure is None:
            return
        if self._thread is not None:
            self.view.set_status("a comparison is already running")
            return
        record = self.win.registry.get(pdb)
        if record is None or not record.available:
            self.view.set_status(f"{pdb} is not available locally")
            return
        try:
            mobile = Structure.from_file(record.path)
        except Exception as exc:
            self.view.set_status(f"{pdb} failed to load: {exc}")
            return
        # The same framing the primary got, or a shared camera pivot points
        # one pane at empty space.
        mobile, _frame = self.win._standardise(mobile, record)

        if mode not in ("core", "structural", "aligned"):
            refusal = self.win.overlay._numbering_refusal(pdb, mobile)
            if refusal:
                # The previous pair has to leave the screen with its table.
                # A refusal printed under the last comparison's picture reads
                # as a refusal *about that picture*.
                self._drop_right()
                self.view.set_status(refusal)
                self.view.table_view.clear_all(refusal)
                return

        self._mobile = mobile
        self._mobile_species = record.numbering_species
        self._name_panes("deposited coordinates, not yet superposed")
        self.view.set_status(f"superposing {pdb} and measuring both pores…")

        self._thread = QThread()
        self._worker = PairWorker(self.win.structure, mobile, mode)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_ready)
        self._worker.failed.connect(self._on_failed)
        _stay_awake(self)             # macOS naps a covered window
        self._thread.start()

    def _drop_right(self) -> None:
        """Take the previous pair out of the right pane and off the header."""
        view = self._views.pop("right", None)
        if view is not None:
            view.clear()
        self._mobile = None
        self._mobile_species = "human"
        self.table = None
        self.result = None
        self._name_panes()
        viewport = self.view.viewports["right"] if self.view else None
        if viewport is not None:
            viewport.update()

    def _on_failed(self, message: str) -> None:
        self.cleanup()
        self._drop_right()
        if self.view is not None:
            self.view.set_status(f"comparison failed — {message}")
            self.view.table_view.clear_all(f"comparison failed — {message}")

    def _on_ready(self, result, pore) -> None:
        self.cleanup()
        if self.view is None:
            return
        moved = dataclasses.replace(
            result.structure,
            xyz=((result.structure.xyz - result.centroid) @ result.rotation.T
                 + result.translation).astype(np.float32))
        self._draw("right", moved, self._mobile_species,
                   OverlayController.DEFAULT_COLOUR)
        self._name_panes(f"superposed by the {result.meta.get('mode', '')} fit")
        if self._link is not None:
            self._link.sync_from(0)

        record = self.win.record
        table = build_difference_table(
            result,
            reference_name=record.pdb if record else (self.win.structure.name or ""),
            mobile_name=result.structure.name or "",
            reference_species=record.numbering_species if record else "human",
            mobile_species=self._mobile_species,
            pore=pore)
        self.view.table_view.set_table(table)
        self.view.set_status(result.summary())
        self.table = table
        self.result = result
