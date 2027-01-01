"""Turn one viewport and the other turns with it.

Two structures shown side by side are only a comparison while the two cameras
agree. A reader who rotates the left pane and then the right by hand is
comparing two different projections and cannot tell a real difference from a
few degrees of parallax — which is precisely the error a side-by-side view is
meant to remove.

So the link copies the whole camera state, not the rotation alone: the pivot
and the distance as well. Copying the pivot is only correct because both panes
draw structures **in the shared canonical frame**, with the second superposed
onto the first by
:class:`piezo1.ui.overlay_controller.OverlayWorker`; two entries in their own
deposited frames sit up to 100 Å apart and a shared pivot would point one
camera at empty space. The window that owns the link is responsible for that,
and says on screen which structure is which.

The link is two-way and guarded against re-entry: without the guard, pane A
writing to pane B emits B's own move and writes back to A, which on a trackpad
drag is an endless ping-pong between two slightly different quaternions.
"""

from __future__ import annotations

import numpy as np

__all__ = ["CameraLink"]


class CameraLink:
    """Keeps several viewports' cameras identical while it is enabled."""

    def __init__(self, viewports: list) -> None:
        self.viewports = list(viewports)
        self._enabled = True
        self._busy = False
        for index, viewport in enumerate(self.viewports):
            signal = getattr(viewport, "camera_moved", None)
            if signal is not None:
                signal.connect(lambda i=index: self.sync_from(i))

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, on: bool) -> None:
        """Turn the link on or off; turning it on re-syncs from the first pane.

        Re-syncing on the way in rather than waiting for the next drag: a link
        that says "linked" over two panes pointing different ways is worse than
        either state, which is the same rule the multi-structure option follows.
        """
        self._enabled = bool(on)
        if self._enabled:
            self.sync_from(0)

    def sync_from(self, index: int) -> None:
        """Copy pane ``index``'s camera onto every other pane."""
        if not self._enabled or self._busy:
            return
        if not 0 <= index < len(self.viewports):
            return
        source = self.viewports[index].scene
        if source is None:
            return
        self._busy = True
        try:
            for other, viewport in enumerate(self.viewports):
                if other == index or viewport.scene is None:
                    continue
                self.copy_camera(source.camera, viewport.scene.camera)
                viewport.update()
        finally:
            self._busy = False

    @staticmethod
    def copy_camera(source, target) -> None:
        """Rotation, pivot, distance and projection — the whole state."""
        target.rotation = np.array(source.rotation, dtype=float)
        target.pivot = np.array(source.pivot, dtype=float)
        target.distance = float(source.distance)
        target.orthographic = bool(getattr(source, "orthographic", False))

    def agree(self, tolerance: float = 1e-6) -> bool:
        """Whether every pane's camera really holds the same state.

        The link's own check, for a test to call: a signal that is connected
        and does nothing would leave two panes out of step while the interface
        claimed they were linked.
        """
        scenes = [v.scene for v in self.viewports if v.scene is not None]
        if len(scenes) < 2:
            return True
        first = scenes[0].camera
        for camera in scenes[1:]:
            cam = camera.camera
            if not np.allclose(np.asarray(cam.rotation, dtype=float),
                               np.asarray(first.rotation, dtype=float),
                               atol=tolerance):
                return False
            if not np.allclose(np.asarray(cam.pivot, dtype=float),
                               np.asarray(first.pivot, dtype=float),
                               atol=tolerance):
                return False
            if abs(float(cam.distance) - float(first.distance)) > tolerance:
                return False
        return True
