"""Whole chains drawn solid by a tutorial step, and taking them off again."""

from __future__ import annotations

import numpy as np

__all__ = ["TourMarks"]


class TourMarks:
    """Mixin for the tour controller: needs ``win`` and ``_marks``."""

    def clear_marks(self) -> None:
        """Remove the solid chains a tutorial step drew."""
        scene = self.win.viewport.scene
        for name in self._marks:
            if scene is not None:
                scene.remove(name)
        self._marks.clear()

    def _draw_marks(self, marks) -> None:
        """Whole chains as solid spheres: how a tag stands out from a blade."""
        st, scene = self.win.structure, self.win.viewport.scene
        if st is None or scene is None:
            return
        for i, mark in enumerate(marks):
            mask = np.isin(st.chain, mark.chains)
            n = int(mask.sum())
            if not n:
                continue
            name = f"tutorial:mark{i}"
            scene.spheres(name).upload(
                st.xyz[mask], st.vdw_radii()[mask],
                np.tile(np.float32(mark.color), (n, 1)),
                np.zeros(n, np.float32))
            self._marks.append(name)
        self.win.viewport.update()
