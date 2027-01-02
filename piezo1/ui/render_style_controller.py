"""Applying a rendering style to the view, with the surface in a worker.

Everything the Rendering section emits lands here. Two rules it keeps:

* **A surface is computed off the GUI thread.** Contouring the whole trimer
  is two to four seconds, and a frozen window during it is the defect this
  project has just spent a round removing.
* **A style change never changes a number.** Nothing here touches the
  structure, the analyses or the colours; it changes shapes and radii, and
  says so on the status line.
"""

from __future__ import annotations

from dataclasses import replace

from PyQt6.QtCore import QObject, QThread, pyqtSignal

from ..render.representation_types import Style
from ..render.style_spec import PRESETS, SHADING_MODES, preset

__all__ = ["RenderStyleMixin", "SurfaceWorker"]


class SurfaceWorker(QObject):
    """Contours a molecular surface on a thread of its own."""

    done = pyqtSignal(object, str)
    failed = pyqtSignal(str)

    def __init__(self, view) -> None:
        super().__init__()
        self.view = view

    def run(self) -> None:
        try:
            self.view.rebuild_surface_data()
        except MemoryError as exc:
            self.failed.emit(str(exc))
            return
        except Exception as exc:                       # pragma: no cover
            self.failed.emit(f"the surface could not be built: {exc}")
            return
        self.done.emit(None, self.view.surface_summary() or "")


class RenderStyleMixin:
    """Mixed into MainWindow: the handlers for the Rendering section."""

    def _apply_preset(self, key: str) -> None:
        if self.view is None:
            return
        chosen = preset(key)
        self.view.preset_key = chosen.key
        self.view.cartoon_spec = chosen.cartoon
        self.view.atom_spec = chosen.atoms
        self._refresh_style_panel()
        self._rebuild_for_style(f"drawing in the {chosen.label} style")

    def _set_cartoon_field(self, field: str, value) -> None:
        if self.view is None:
            return
        self.view.cartoon_spec = replace(self.view.cartoon_spec,
                                         **{field: value})
        self._rebuild_for_style(f"cartoon: {field.replace('_', ' ')} "
                                f"is now {value}")

    def _set_surface_field(self, field: str, value) -> None:
        if self.view is None:
            return
        self.view.surface_spec = replace(self.view.surface_spec,
                                         **{field: value})
        if self.view.style is Style.SURFACE:
            self._rebuild_for_style(None)
        else:
            self._set_status(f"surface: {field} is now {value}; choose "
                             f"Molecular surface to draw it")

    def _set_shading(self, index: int) -> None:
        scene = getattr(self.viewport, "scene", None)
        if scene is None:
            return
        scene.shading = int(index)
        self.viewport.update()
        label = SHADING_MODES[int(index)][1]
        self._set_status(f"shading: {label.lower()} — lighting only, no "
                         f"number changes")

    # ------------------------------------------------------------- rebuilding

    def _rebuild_for_style(self, message: str | None) -> None:
        """Redraw, sending a surface to a worker and everything else inline.

        A surface already computed is redrawn inline too: changing it from
        solid to mesh is the same contour drawn another way.
        """
        if self.view is None:
            return
        if (self.view.style is Style.SURFACE
                and not self.view.surface_is_current()):
            self._start_surface(message)
            return
        self.view.rebuild()
        self.viewport.update()
        if message:
            self._set_status(message)

    def _start_surface(self, message: str | None) -> None:
        if getattr(self, "_surface_thread", None) is not None:
            # Remembered rather than refused. Refused, the chooser showed the
            # new setting over a surface still drawn with the old one.
            self._surface_again = True
            self._set_status("finishing the surface before this one — yours "
                             "is built next")
            return
        self._surface_again = False
        spec = self.view.surface_spec
        self._set_status(f"building the {spec.kind} surface at "
                         f"{spec.grid:.1f} A — the window stays usable…")
        thread = QThread(self)
        worker = SurfaceWorker(self.view)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.done.connect(lambda _x, text: self._surface_ready(text))
        worker.failed.connect(self._surface_failed)
        for signal in (worker.done, worker.failed):
            signal.connect(thread.quit)
        thread.finished.connect(self._surface_finished)
        self._surface_thread = thread
        self._surface_worker = worker
        thread.start()

    def _surface_ready(self, summary: str) -> None:
        if self.view is None or self.view.style is not Style.SURFACE:
            return
        if not self.view.surface_is_current():
            # The settings, the colours or the structure moved on while this
            # one was being built. Redrawing here would contour the new one on
            # the GUI thread, so it goes back to the worker.
            self._surface_again = True
            return
        self.view.rebuild()
        self.viewport.update()
        self._set_status(summary or "surface drawn")
        if getattr(self, "render_style_panel", None) is not None:
            self.render_style_panel.set_summary(summary)

    def _surface_failed(self, message: str) -> None:
        from .overlay_state import refuse
        refuse(self, "Molecular surface", message)
        if getattr(self, "render_style_panel", None) is not None:
            self.render_style_panel.set_summary(message)

    def _surface_finished(self) -> None:
        thread = getattr(self, "_surface_thread", None)
        if thread is not None:
            thread.deleteLater()
        self._surface_thread = None
        self._surface_worker = None
        if getattr(self, "_surface_again", False):
            self._surface_again = False
            self._rebuild_for_style(None)

    def _stop_surface(self) -> None:
        """Wait for a surface being built. Qt aborts if its thread is deleted
        while running, which closing the window mid-build did."""
        self._surface_again = False
        thread = getattr(self, "_surface_thread", None)
        if thread is not None:
            thread.quit()
            thread.wait()

    def _restore_render_style(self, session) -> None:
        """Put back the shapes a session was saved with.

        Field by field rather than wholesale, so a session written before a
        field existed still opens: the missing fields keep the preset's own
        value instead of the whole spec being dropped.
        """
        if self.view is None:
            return
        chosen = preset(getattr(session, "render_preset", "viewer"))
        self.view.preset_key = chosen.key
        cartoon, atoms = chosen.cartoon, chosen.atoms
        fields = {k: v for k, v in (getattr(session, "cartoon_spec", {}) or {}).items()
                  if k in type(cartoon).__dataclass_fields__}
        self.view.cartoon_spec = replace(cartoon, **fields)
        self.view.atom_spec = atoms
        surface = self.view.surface_spec
        sfields = {k: v for k, v in (getattr(session, "surface_spec", {}) or {}).items()
                   if k in type(surface).__dataclass_fields__}
        self.view.surface_spec = replace(surface, **sfields)
        self._set_shading(int(getattr(session, "shading", 0) or 0))
        self._refresh_style_panel()

    def _refresh_style_panel(self) -> None:
        panel = getattr(self, "render_style_panel", None)
        if panel is None or self.view is None:
            return
        panel.show_spec(self.view.preset_key, self.view.cartoon_spec,
                        self.view.surface_spec)

    def preset_labels(self) -> list[str]:
        """Every preset's label, for the menu and the tests."""
        return [p.label for p in PRESETS.values()]
