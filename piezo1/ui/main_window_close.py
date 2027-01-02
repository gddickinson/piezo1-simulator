"""The window's About box, its Escape key and its shutdown.

Split out of :mod:`piezo1.ui.main_window` at the project's 500-line limit.
These three are the end of the window's life rather than its construction,
and the shutdown order in ``closeEvent`` is the part worth reading on its own:
a worker left running while the interpreter tears the GL contexts down is the
two-threads-in-LAPACK crash the test fixtures guard against.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox

__all__ = ["WindowLifecycleMixin"]


class WindowLifecycleMixin:
    """About, Escape and close, for :class:`MainWindow`."""

    def _about(self) -> None:
        QMessageBox.about(
            self, "PIEZO1 Dynamic Structural Simulator",
            "<h3>PIEZO1 Dynamic Structural Simulator</h3>"
            "<p>An interactive, physics-driven model of the PIEZO1 "
            "mechanosensitive ion channel.</p>"
            "<p>Structures from the RCSB PDB; sequence and features from "
            "UniProt; predicted structure from AlphaFold DB. Every annotation "
            "carries its provenance — see the panels for sources.</p>")

    def keyPressEvent(self, event) -> None:      # noqa: N802 (Qt naming)
        """Escape leaves presentation mode.

        Without it a user who enters full screen with the menu bar hidden has
        no visible way out, which on some window managers means force-quitting.
        """
        if (event.key() == Qt.Key.Key_Escape and self.presentation.active):
            self._toggle_fullscreen()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        if self.settings.value("options/remember_layout", True, type=bool):
            self.docks.save(self.settings)
        # Figure mode's white page is for the figure, not for the next session.
        # Nor is a published panel's, left up when its window was closed.
        panel = self.panel_setup._before
        page = (self._before_figure[0] if self._before_figure is not None
                else panel["background"] if panel is not None else None)
        if page is not None:
            self.settings.setValue("options/background", page)
        # A child window is not told when this one closes. Only worth holding
        # the exit for when the question may be changing files.
        asking = getattr(self, "_assistant_window", None)
        if asking is not None and asking.may_be_editing:
            asking.close()
        self.physics.cleanup()
        self.analysis.cleanup()
        self.overlay.cleanup()
        # Its worker holds two structures and runs a pore profile; leaving it
        # running while the interpreter tears the GL contexts down is the
        # two-threads-in-LAPACK crash the test fixtures already guard against.
        self.side_by_side.cleanup()
        # Off the screen first: a surface takes seconds to finish.
        self.hide()
        self._stop_surface()
        if self.viewport.scene is not None:
            self.viewport.makeCurrent()
            self.viewport.scene.release()
        super().closeEvent(event)
