"""Cryo-EM density maps, and the chicken-wire isosurfaces papers draw them as.

Structure papers show density for two reasons, and both appear in
Saotome 2018. Figure 3d puts a yellow mesh below the pore where there
is density the model does not explain — the 'cytosolic plug'. Figure 4a
and d put a magenta mesh in a pocket where the density has the shape of
a lipid nobody could sequence. In each case the mesh is the evidence and
the cartoon beside it is the interpretation, which is exactly why the
two are drawn differently: wire you can see through, over a solid model.

**Contours are in sigma**, the map's own standard deviations above its
mean. That is the unit the papers quote, and the only one comparable
between maps: a raw value of 0.03 means nothing without the map it came
from.

**Density is cropped before it is drawn.** A whole PIEZO1 map at a low
contour is an opaque shell that hides everything inside it, and its
wireframe runs to millions of segments. The panels that work are small
boxes around one feature, so :meth:`DensityMap.cropped` comes before
:meth:`DensityMap.surface` in every sensible use.

**Nothing here interprets a map.** The surface is marching cubes at the
level asked for; which level is honest, and whether a blob is a lipid,
are the reader's judgements and the paper's claims, not this module's.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

__all__ = ["DensityMap", "read_map", "mesh_edges"]


@dataclass
class DensityMap:
    """A map's samples, with the geometry needed to place them in space.

    `data` is indexed [z, y, x], as MRC stores it. `origin` is the
    position in Angstroms of sample [0, 0, 0], and `voxel_size` the
    spacing along x, y and z, so a sample's position is
    ``origin + index[::-1] * voxel_size``.
    """

    data: np.ndarray
    voxel_size: np.ndarray
    origin: np.ndarray
    source: str = ""
    #: The whole map's mean and standard deviation, kept so a crop
    #: contours at the same level as the map it came from. Computed
    #: from the crop instead, "3 sigma" would mean a different density
    #: in every box — and a box of empty map would raise a surface out
    #: of its own noise.
    stats: tuple[float, float] | None = None

    def __post_init__(self) -> None:
        if self.stats is None:
            self.stats = ((float(self.data.mean()), float(self.data.std()))
                          if self.data.size else (0.0, 0.0))

    # ------------------------------------------------------------- contour

    def level_for_sigma(self, sigma: float) -> float:
        """The raw value `sigma` standard deviations above the mean."""
        mean, std = self.stats
        return float(mean + float(sigma) * std)

    def surface(self, sigma: float = 3.0,
                step: int = 1) -> tuple[np.ndarray, np.ndarray]:
        """Marching-cubes isosurface at `sigma`, in Angstroms.

        A contour above the map's maximum returns an empty surface
        rather than raising: the contour is a dial the reader turns, and
        turning it past the data is an answer ("nothing is this strong"),
        not a fault.
        """
        empty = (np.zeros((0, 3), dtype=np.float32),
                 np.zeros((0, 3), dtype=np.int32))
        if self.data.size == 0 or min(self.data.shape) < 2:
            return empty
        level = self.level_for_sigma(sigma)
        if not (self.data.min() < level < self.data.max()):
            return empty

        from skimage import measure
        verts, faces, _normals, _vals = measure.marching_cubes(
            self.data, level=level, step_size=max(1, int(step)))
        # marching_cubes indexes [z, y, x]; put it back in x, y, z.
        xyz = verts[:, ::-1] * self.voxel_size + self.origin
        return xyz.astype(np.float32), faces.astype(np.int32)

    # ---------------------------------------------------------------- crop

    def cropped(self, centre, radius: float) -> DensityMap:
        """The cube of side 2*`radius` around `centre`, in Angstroms.

        A box outside the map yields an empty map rather than an error:
        asking about a place the map does not cover is a question with
        the answer "no density here".
        """
        centre = np.asarray(centre, dtype=float)
        lo = np.floor((centre - radius - self.origin) / self.voxel_size)
        hi = np.ceil((centre + radius - self.origin) / self.voxel_size)
        # data is [z, y, x]; the bounds above are x, y, z.
        shape = np.asarray(self.data.shape[::-1])
        lo = np.clip(lo, 0, shape).astype(int)
        hi = np.clip(hi, 0, shape).astype(int)
        if np.any(hi <= lo):
            return DensityMap(np.zeros((0, 0, 0), dtype=np.float32),
                              self.voxel_size, self.origin, self.source,
                              self.stats)
        block = self.data[lo[2]:hi[2], lo[1]:hi[1], lo[0]:hi[0]]
        return DensityMap(np.ascontiguousarray(block), self.voxel_size,
                          self.origin + lo * self.voxel_size, self.source,
                          self.stats)


def read_map(path) -> DensityMap:
    """Read an MRC or CCP4 map.

    Both formats share the header this reads, which is why one function
    covers EMDB's `.map` and the `.mrc` most processing software writes.
    """
    import mrcfile

    path = Path(path)
    with mrcfile.open(str(path), permissive=True) as handle:
        # A copy, not a view: mrcfile hands back a read-only memmap
        # that closes with the file, and marching cubes needs a
        # writable array.
        data = np.array(handle.data, dtype=np.float32, copy=True)
        voxel = np.array([handle.voxel_size.x, handle.voxel_size.y,
                          handle.voxel_size.z], dtype=float)
        header = handle.header
        origin = np.array([float(header.origin.x), float(header.origin.y),
                           float(header.origin.z)])
        # Most EMDB maps leave origin at zero and carry the offset in
        # nxstart/nystart/nzstart instead; without this they land at the
        # wrong place beside the model.
        if not origin.any():
            origin = np.array([float(header.nxstart), float(header.nystart),
                               float(header.nzstart)]) * voxel
    voxel[voxel <= 0] = 1.0
    return DensityMap(data, voxel, origin, source=path.name)


def mesh_edges(verts, faces) -> tuple[np.ndarray, np.ndarray]:
    """The triangle edges of a surface, each one once.

    What makes the drawing chicken wire rather than a solid shell. Each
    edge is returned once however many triangles share it: a closed
    surface shares every edge between two faces, so keeping duplicates
    would draw the whole mesh twice.
    """
    verts = np.asarray(verts)
    faces = np.asarray(faces)
    if len(faces) == 0 or len(verts) == 0:
        empty = np.zeros((0, 3), dtype=np.float32)
        return empty, empty.copy()
    pairs = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]],
                            faces[:, [2, 0]]])
    pairs = np.sort(pairs, axis=1)
    pairs = np.unique(pairs, axis=0)
    return (verts[pairs[:, 0]].astype(np.float32),
            verts[pairs[:, 1]].astype(np.float32))
