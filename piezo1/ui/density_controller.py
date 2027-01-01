"""Draw a cryo-EM map as the chicken-wire mesh structure papers use.

Saotome 2018 draws density twice, and both times as wire over a solid
model: Figure 3d's yellow mesh below the pore, where density the model
does not explain is the evidence for a 'cytosolic plug', and Figure 4a
and d's magenta mesh in a pocket, where the density has the shape of a
lipid nobody could sequence. Wire rather than a solid surface because
the point is to see the model through it — a solid isosurface at the
same contour hides what it is evidence about.

**The map is not ours and the contour is not a fact.** The surface is
marching cubes at the sigma the reader chose, drawn where the map says,
and sigma is the map's own standard deviations so the number means the
same thing as it does in the paper. Whether a blob is a lipid is the
paper's claim, not this drawing's.

**It is cropped, always.** A whole PIEZO1 map at a low contour is an
opaque shell with millions of wire segments inside it. Density is drawn
in a box around a selection or a point, which is what every panel that
works actually shows.
"""

from __future__ import annotations

import numpy as np

from .density_figure import DensityFigureMixin
from .overlay_state import refuse

__all__ = ["DensityController", "NAME", "DEFAULT_SIGMA", "DEFAULT_RADIUS",
           "MESH_COLOUR", "MAX_SEGMENTS"]

NAME = "density"

#: Contour, in the map's own standard deviations. The papers' panels sit
#: in this region; it is a dial, not a constant.
DEFAULT_SIGMA = 3.0

#: Half-width of the box drawn around the chosen point, in Angstroms.
#: Saotome's lipid-pocket panels cover roughly this much.
DEFAULT_RADIUS = 12.0

#: Magenta, as Figure 4a and d use. Not in the project's blue/orange
#: scheme on purpose: density is evidence of a different kind from
#: anything the model shows, and sharing a colour with the model would
#: say it was the same sort of thing.
MESH_COLOUR = (0.93, 0.26, 0.72)

#: Above this many segments the drawing stops being wire and starts
#: being fog, and the frame rate goes with it. The reader is told the
#: count and asked for a tighter box or a higher contour rather than
#: being given a quietly truncated mesh.
MAX_SEGMENTS = 120_000


class DensityController(DensityFigureMixin):
    """Owns the wireframe density under View -> Density."""

    def __init__(self, window) -> None:
        self.win = window
        self.map = None
        self.sigma = DEFAULT_SIGMA
        self.radius = DEFAULT_RADIUS
        #: Where the box goes when something other than the reader's own
        #: selection decides it — a published panel's pocket, say. None
        #: falls back to the selection and then the pivot.
        self.focus_point = None
        self._drawn = False

    # ------------------------------------------------------------- loading

    def load(self, path) -> bool:
        """Read a map file. Returns whether it worked."""
        from ..structure.density import read_map
        try:
            self.map = read_map(path)
        except Exception as exc:
            self.map = None
            self.win._set_status(
                f"could not read the map: {type(exc).__name__}: {exc}")
            return False
        mean, std = self.map.stats
        self.win._set_status(
            f"{self.map.source}: {'x'.join(str(n) for n in self.map.data.shape)} "
            f"samples at {self.map.voxel_size[0]:.2f} A, "
            f"mean {mean:.4g}, sigma {std:.4g}")
        return True

    # ------------------------------------------------------------ drawing

    @property
    def visible(self) -> bool:
        return self._drawn

    def show(self, on: bool) -> None:
        if not on:
            self.clear()
            return
        if self.map is None:
            refuse(self.win, "Show density as wire mesh",
                   "no density map is open, so nothing was drawn — "
                   "Structure ▸ Open a density map… reads an MRC or EMDB map")
            return
        if self.win.viewport.scene is None:
            self.win._set_status("load a structure first")
            return
        self._draw()

    def clear(self) -> None:
        scene = self.win.viewport.scene
        if scene is not None and self._drawn:
            scene.remove(NAME)
        self._drawn = False
        self.clear_surfaces()
        self.win.viewport.update()

    def set_sigma(self, sigma: float) -> None:
        self.sigma = float(sigma)
        if self._drawn:
            self._draw()

    def set_radius(self, radius: float) -> None:
        self.radius = float(radius)
        if self._drawn:
            self._draw()

    # ---------------------------------------------------------------------

    def centre(self) -> np.ndarray | None:
        """Where to put the box: the selection, else the view's pivot.

        The selection is the better answer whenever there is one — the
        reader asking about density is asking about something they have
        already pointed at.
        """
        if self.focus_point is not None:
            return np.asarray(self.focus_point, dtype=float)
        structure = self.win.structure
        selected = list(getattr(self.win, "selected_residues", []) or [])
        if structure is not None and selected:
            where = np.isin(structure.res_seq, selected)
            if where.any():
                return np.asarray(structure.xyz[where].mean(axis=0),
                                  dtype=float)
        scene = self.win.viewport.scene
        if scene is not None:
            return np.asarray(scene.camera.pivot, dtype=float)
        return None

    def _draw(self) -> None:
        from ..structure.density import mesh_edges

        centre = self.centre()
        if centre is None:
            self.win._set_status("nothing to centre the density box on")
            return
        box = self.map.cropped(centre=centre, radius=self.radius)
        verts, faces = box.surface(sigma=self.sigma)
        if len(faces) == 0:
            self.clear()
            self.win._set_status(
                f"no density at {self.sigma:g} sigma within "
                f"{self.radius:g} A of the box centre")
            return

        starts, ends = mesh_edges(verts, faces)
        if len(starts) > MAX_SEGMENTS:
            self.clear()
            self.win._set_status(
                f"{len(starts):,} wire segments at {self.sigma:g} sigma — "
                f"too many to draw. Raise the contour or shrink the box.")
            return

        scene = self.win.viewport.scene
        colour = np.tile(np.array(MESH_COLOUR, np.float32),
                         (len(starts), 1))
        radii = np.full(len(starts), 0.09, np.float32)
        scene.cylinders(NAME).upload(starts, ends, radii, colour, colour)
        self._drawn = True
        self.win.viewport.update()
        self.win._set_status(
            f"density at {self.sigma:g} sigma: {len(starts):,} segments in a "
            f"{2 * self.radius:g} A box")
