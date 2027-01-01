"""Density drawn the way Figure 1 of a cryo-EM paper draws it.

The wire mesh in :mod:`piezo1.ui.density_controller` is for *evidence in a
pocket*: a small box, the model visible through it. A cryo-EM paper's first
figure is the opposite picture — the whole map as a solid surface, often two
of them at once: the reconstruction at a working contour, and a second,
much lower contour that encloses the detergent micelle as a translucent
shell around the transmembrane region.

Saotome 2018's Figures 1a and 1b are exactly that: a solid surface in two
colours (modelled density teal, unmodelled yellow) inside a pale grey
micelle shell. This module draws both, and nothing it draws is a
measurement: a contour is a dial, and which part of a map is "the micelle"
is the reader's reading of it, stated in the status line as the sigma that
produced it.
"""

from __future__ import annotations

import numpy as np

from .overlay_state import untick

__all__ = ["SURFACE_COLOURS", "MICELLE_SIGMA", "MICELLE_OPACITY",
           "MAX_TRIANGLES", "DensityFigureMixin"]

#: The colours a map surface is offered in, the first three being the ones
#: Saotome 2018 uses for modelled density, unmodelled density and the
#: micelle shell.
SURFACE_COLOURS = (
    ("teal", (0.30, 0.72, 0.72)),
    ("yellow", (0.92, 0.85, 0.30)),
    ("grey", (0.72, 0.74, 0.78)),
    ("magenta", (0.93, 0.26, 0.72)),
    ("blue", (0.33, 0.52, 0.86)),
    ("salmon", (0.95, 0.56, 0.47)),
)

#: Where a detergent micelle shows up: far below the contour that shows
#: protein, because detergent is disordered and averages away. A dial, not
#: a constant — the status line always says which value drew the picture.
MICELLE_SIGMA = 0.8

#: The shell is drawn see-through, because its whole job is to be something
#: the protein is seen inside.
MICELLE_OPACITY = 0.28

#: A whole map at a low contour is tens of millions of triangles. Above
#: this the reader is told the count and asked to coarsen, rather than
#: being handed a frozen window.
MAX_TRIANGLES = 1_200_000


#: The menu entry for each batch, so its tick can follow what is drawn.
SURFACE_LABELS = {
    "density_solid": "Show the whole map as a solid surface",
    "density_micelle": "Show the detergent micelle shell",
}


class DensityFigureMixin:
    """Mixed into DensityController: whole-map surfaces and the micelle."""

    #: Names of the batches this writes, so both can be removed together.
    SOLID = "density_solid"
    MICELLE = "density_micelle"

    def surface_colour(self, key: str = "teal") -> tuple:
        return dict(SURFACE_COLOURS).get(key, SURFACE_COLOURS[0][1])

    def show_solid(self, sigma: float | None = None, colour: str = "teal",
                   step: int = 2, opacity: float = 1.0) -> bool:
        """The whole map as a solid surface at one contour.

        `step` is the marching-cubes stride: 2 draws a map at half the
        sampling in each direction, which is an eighth of the triangles and
        the difference between a figure that turns and one that does not.
        It coarsens the drawn surface, never the map.
        """
        if self.map is None or self.win.viewport.scene is None:
            self.win._set_status("open a density map first "
                                 "(Structure ▸ Open a density map…)")
            return False
        level = MICELLE_SIGMA if sigma is None else float(sigma)
        verts, faces = self.map.surface(sigma=level, step=step)
        if len(faces) == 0:
            self.win._set_status(
                f"no density at {level:g} sigma anywhere in the map")
            return False
        if len(faces) > MAX_TRIANGLES:
            self.win._set_status(
                f"{len(faces):,} triangles at {level:g} sigma, over the "
                f"{MAX_TRIANGLES:,} this draws — raise the contour or the "
                f"step (now {step})")
            return False
        rgb = self.surface_colour(colour)
        name = self.MICELLE if opacity < 1.0 else self.SOLID
        self._upload_mesh(name, verts, faces, rgb, opacity)
        self.win.viewport.update()
        self.win._set_status(
            f"map surface at {level:g} sigma in {colour}: {len(faces):,} "
            f"triangles at step {step}, opacity {opacity:g} — a contour is "
            f"a dial, not a measurement")
        return True

    def show_micelle(self, sigma: float = MICELLE_SIGMA,
                     colour: str = "grey", step: int = 3) -> bool:
        """The low-contour shell a detergent micelle makes around the map.

        Nothing here identifies detergent. It draws the map at a contour
        low enough to enclose the disordered material around the
        transmembrane region, which is what the published panels show and
        label as the micelle.
        """
        return self.show_solid(sigma=sigma, colour=colour, step=step,
                               opacity=MICELLE_OPACITY)

    # A menu entry hands its slot the tick. Connected straight to the two
    # methods above it was read as a contour: the micelle was drawn at 1.0
    # sigma rather than 0.8, unticking drew it again at 0, and neither
    # surface could be taken down.

    def toggle_solid(self, on: bool) -> None:
        """The menu entry for the whole-map surface, on and off."""
        self._toggle(on, self.SOLID,
                     lambda: self.show_solid(sigma=self.sigma))

    def toggle_micelle(self, on: bool) -> None:
        """The menu entry for the micelle shell, on and off."""
        self._toggle(on, self.MICELLE, self.show_micelle)

    def _toggle(self, on: bool, name: str, draw) -> None:
        if not on:
            self._remove(name)
        elif not draw():
            # The status line already says why; the tick must not claim it.
            untick(self.win, SURFACE_LABELS[name])

    def _remove(self, name: str) -> None:
        scene = self.win.viewport.scene
        if scene is not None:
            scene.remove(name)
            self.win.viewport.update()

    def clear_surfaces(self) -> None:
        for name in (self.SOLID, self.MICELLE):
            self._remove(name)
            untick(self.win, SURFACE_LABELS[name])

    # ------------------------------------------------------------- drawing

    def _upload_mesh(self, name: str, verts, faces, rgb, opacity: float
                     ) -> None:
        """Hand a marching-cubes surface to the scene, with its normals."""
        verts = np.asarray(verts, dtype=np.float32)
        faces = np.asarray(faces, dtype=np.int32)
        normals = _vertex_normals(verts, faces)
        colors = np.tile(np.asarray(rgb, dtype=np.float32), (len(verts), 1))
        batch = self.win.viewport.scene.mesh(name, two_sided=True)
        batch.upload(verts, normals, colors, faces.reshape(-1))
        batch.alpha = float(opacity)


def _vertex_normals(verts: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Smooth normals by area-weighted accumulation over the faces.

    Marching cubes gives normals too, but only for the surface it just
    built; accumulating here keeps this working for any triangle soup and
    costs one pass over the faces.
    """
    normals = np.zeros_like(verts, dtype=np.float32)
    a, b, c = verts[faces[:, 0]], verts[faces[:, 1]], verts[faces[:, 2]]
    face_normals = np.cross(b - a, c - a)
    for column in range(3):
        np.add.at(normals, faces[:, column], face_normals)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    lengths[lengths == 0.0] = 1.0
    return (normals / lengths).astype(np.float32)
