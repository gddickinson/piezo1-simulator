"""The line and surface representations, as a mixin on the molecular view.

Split from :mod:`piezo1.render.representations` at the 500-line limit along
the seam the new styles created: everything here draws something that is not
a sphere, a cylinder or a ribbon — lines, wireframes, dots and the contoured
surfaces behind them — and all of it depends on the view's entity filter and
colours rather than on how the view is put together.
"""

from __future__ import annotations

import numpy as np

from .representation_types import Style

__all__ = ["LinesAndSurfaceMixin"]


class LinesAndSurfaceMixin:
    """Mixed into :class:`~piezo1.render.representations.MolecularView`."""

    def _build_lines(self, colors: np.ndarray) -> None:
        """Bonds, or the C-alpha trace, as plain line segments."""
        st = self.structure
        if self.style is Style.TRACE_LINES:
            starts, ends, ca, cb = [], [], [], []
            for tr in self.traces:
                for seg in self._segments(tr):
                    if len(seg) < 2:
                        continue
                    xyz = tr.xyz[seg]
                    col = colors[tr.indices[seg]]
                    starts.append(xyz[:-1])
                    ends.append(xyz[1:])
                    ca.append(col[:-1])
                    cb.append(col[1:])
            if not starts:
                return
            batch = self.scene.lines(f"{self.name}:lines")
            batch.width = self.atom_spec.line_width
            batch.upload(np.vstack(starts), np.vstack(ends),
                         np.vstack(ca), np.vstack(cb))
            return

        mask = self._entity_filter(np.ones(st.n_atoms, dtype=bool))
        pairs = self._bond_pairs(mask)
        if pairs is None:
            return
        batch = self.scene.lines(f"{self.name}:lines")
        batch.width = self.atom_spec.line_width
        # Each bond is two segments meeting at its midpoint, so a bond
        # between two colours changes colour where the cylinder impostor
        # would change it rather than fading across its whole length.
        mid = 0.5 * (st.xyz[pairs[:, 0]] + st.xyz[pairs[:, 1]])
        batch.upload(np.vstack([st.xyz[pairs[:, 0]], mid]),
                     np.vstack([mid, st.xyz[pairs[:, 1]]]),
                     np.vstack([colors[pairs[:, 0]], colors[pairs[:, 1]]]),
                     np.vstack([colors[pairs[:, 0]], colors[pairs[:, 1]]]))


    def _surface_key(self, colors=None):
        """What makes one cached surface different from another.

        The colours are part of it. Without them a surface built under one
        colouring was handed back under the next, so a panel that asked for
        the paper's domain colours, or for the potential map, got whatever
        the panel before it had been painted in.
        """
        spec = self.surface_spec
        mask = self._entity_filter(~self.structure.hetero)
        tint = (hash(np.asarray(colors, dtype=np.float32).tobytes())
                if colors is not None else 0)
        return (spec.kind, spec.grid, spec.level, spec.sigma_scale,
                spec.probe, int(mask.sum()), id(self.structure), tint), mask

    def surface_is_current(self) -> bool:
        """Whether the cached surface is the one these settings ask for.

        True as well when there are too few atoms to contour, because then
        there is nothing for a worker to do.
        """
        key, mask = self._surface_key(self.atom_colors())
        return bool(mask.sum() < 4
                    or (self._surface is not None and self._surface[0] == key))

    def rebuild_surface_data(self):
        """Compute the surface if it is not already cached, and return it.

        **No OpenGL happens here**, which is the point: this is what a worker
        thread runs, and a GL call from a thread that does not own the
        context is undefined behaviour rather than an error message.
        """
        from .surface import build_surface
        colors = self.atom_colors()
        key, mask = self._surface_key(colors)
        if mask.sum() < 4:
            return None
        cached = self._surface
        if cached is not None and cached[0] == key:
            return cached[1]
        result = build_surface(self.structure.xyz[mask],
                               self.structure.vdw_radii()[mask],
                               colors[mask], self.surface_spec)
        self._surface = (key, result)
        return result

    def _build_surface(self, colors: np.ndarray) -> None:
        """A molecular surface, solid, as a wireframe or as dots.

        The contour is cached on the view: the three finishes are one
        computation seen three ways, and switching between them must not
        cost three seconds each time.
        """
        from .surface import mesh_edges, surface_dots
        result = self.rebuild_surface_data()
        if result is None:
            return
        spec = self.surface_spec
        mesh = result.mesh
        if not mesh.n_vertices:
            return
        if spec.finish == "dots":
            pts, cols = surface_dots(mesh, spec.dot_density)
            batch = self.scene.points(f"{self.name}:surface_dots")
            batch.size = self.atom_spec.dot_size
            batch.upload(pts, cols)
        elif spec.finish == "mesh":
            a, b, ca, cb = mesh_edges(mesh)
            batch = self.scene.lines(f"{self.name}:surface_mesh")
            batch.width = self.atom_spec.line_width
            batch.upload(a, b, ca, cb)
        else:
            batch = self.scene.mesh(f"{self.name}:surface", two_sided=True)
            batch.upload(mesh.positions, mesh.normals, mesh.colors,
                         mesh.indices)
            batch.alpha = float(spec.opacity)

    def surface_summary(self) -> str | None:
        """What the cached surface cost, for the status line."""
        return None if self._surface is None else self._surface[1].summary()
