"""GPU draw batches: impostor spheres, impostor cylinders and triangle meshes.

Each batch owns its OpenGL buffers and knows how to upload numpy arrays into
them. Uploading is separated from drawing so that an animation can push new
coordinates every frame without rebuilding vertex arrays.

All three batch types share the uniform block applied by
:class:`piezo1.render.scene.Scene`, so lighting and depth cueing stay
consistent between representations.

**An empty upload means "draw nothing", not an error.** ``ctx.buffer`` refuses
a zero-length payload — "the buffer cannot be empty" — and an animation whose
first frame is empty is the normal case, not a bug: the ion stream begins with
no ions in the pore and fills over the first tenth of a second. That exception
propagated out of the frame callback, which
:meth:`piezo1.ui.gl_widget.ViewportWidget._on_tick` catches by *unregistering
the animation*, so the stream died on frame one and every conducting structure
looked exactly like a shut one. ``render()`` already draws nothing at
``count == 0``, so the guard is to keep the buffer and stop.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

try:
    import moderngl
except ImportError:  # pragma: no cover - the GUI cannot run without it
    moderngl = None  # type: ignore[assignment]

__all__ = ["ShaderLibrary", "SphereBatch", "CylinderBatch", "MeshBatch",
           "LineBatch", "PointBatch", "Batch"]

SHADER_DIR = Path(__file__).resolve().parent / "shaders"


class ShaderLibrary:
    """Loads and caches GLSL programs from ``render/shaders``."""

    def __init__(self, ctx) -> None:
        self.ctx = ctx
        self._cache: dict[str, "moderngl.Program"] = {}

    def get(self, name: str):
        if name not in self._cache:
            vert = (SHADER_DIR / f"{name}.vert").read_text()
            frag = (SHADER_DIR / f"{name}.frag").read_text()
            self._cache[name] = self.ctx.program(vertex_shader=vert,
                                                 fragment_shader=frag)
        return self._cache[name]

    def release(self) -> None:
        for prog in self._cache.values():
            prog.release()
        self._cache.clear()


@dataclass
class Batch:
    """Common state for a drawable batch."""

    name: str = "batch"
    visible: bool = True
    count: int = 0
    ctx: object = field(default=None, repr=False)
    program: object = field(default=None, repr=False)
    vbo: object = field(default=None, repr=False)
    vao: object = field(default=None, repr=False)

    def set_uniforms(self, uniforms: dict) -> None:
        """Apply the shared uniform dictionary, skipping absent names."""
        prog = self.program
        if prog is None:
            return
        for key, value in uniforms.items():
            member = prog.get(key, None)
            if member is None:
                continue
            try:
                member.value = value
            except Exception:
                # A uniform optimised out of one program but present in another
                # is normal; never let it break the frame.
                pass

    def release(self) -> None:
        for obj in (self.vao, self.vbo):
            if obj is not None:
                try:
                    obj.release()
                except Exception:
                    pass
        self.vao = self.vbo = None
        self.count = 0


# --------------------------------------------------------------------------
# Spheres
# --------------------------------------------------------------------------

class SphereBatch(Batch):
    """Instanced sphere impostors: 4 vertices per atom, ray-cast per pixel."""

    #: interleaved per-instance record: centre, radius, colour, flags
    DTYPE = np.dtype([("center", "f4", 3), ("radius", "f4"),
                      ("color", "f4", 3), ("flags", "f4")])

    #: Per-batch opacity, 0-1. Below 1 the batch also declares itself
    #: `transparent`, so `Scene.render` moves it into the blended pass with
    #: depth writes off — a translucent batch drawn in the opaque pass writes
    #: depth and hides whatever it was meant to reveal.
    alpha: float = 1.0

    def __init__(self, ctx, library: ShaderLibrary, name: str = "spheres") -> None:
        super().__init__(name=name, ctx=ctx)
        self.program = library.get("sphere")
        self._capacity = 0
        self.alpha = 1.0

    @property
    def transparent(self) -> bool:
        return self.alpha < 1.0

    def upload(self, centers: np.ndarray, radii: np.ndarray,
               colors: np.ndarray, flags: np.ndarray | None = None) -> None:
        n = len(centers)
        if n == 0:
            self.count = 0
            return
        data = np.empty(n, dtype=self.DTYPE)
        data["center"] = centers
        data["radius"] = radii
        data["color"] = colors
        data["flags"] = 0.0 if flags is None else flags

        if self.vbo is None or n > self._capacity:
            self.release_buffers()
            self.vbo = self.ctx.buffer(data.tobytes(), dynamic=True)
            self._capacity = n
            self.vao = self.ctx.vertex_array(
                self.program,
                [(self.vbo, "3f 1f 3f 1f/i",
                  "in_center", "in_radius", "in_color", "in_flags")],
            )
        else:
            self.vbo.write(data.tobytes())
        self.count = n

    def update_centers(self, centers: np.ndarray) -> None:
        """Fast path for animation: rewrite only the position field."""
        if self.vbo is None or self.count != len(centers):
            raise RuntimeError("upload() must precede update_centers()")
        stride = self.DTYPE.itemsize
        buf = np.frombuffer(self.vbo.read(), dtype=self.DTYPE).copy()
        buf["center"] = centers
        self.vbo.write(buf.tobytes())
        del stride

    def release_buffers(self) -> None:
        super().release()
        self._capacity = 0

    def render(self) -> None:
        if self.visible and self.count and self.vao is not None:
            member = self.program.get("u_alpha", None)
            if member is not None:
                member.value = float(self.alpha)
            self.vao.render(moderngl.TRIANGLE_STRIP, vertices=4, instances=self.count)


# --------------------------------------------------------------------------
# Cylinders
# --------------------------------------------------------------------------

class CylinderBatch(Batch):
    """Instanced cylinder impostors with per-end colours.

    **Never culled.** The bounding quad is built around the cylinder's own axis,
    so which way it faces depends on the direction of the bond rather than on
    the camera — and with back-face culling on, the whole quad is thrown away
    before the fragment stage ever runs. That is why ball-and-stick drew balls
    only and the HaloTag seam drew nothing: the impostors were being culled,
    not mis-shaded. Culling is meaningless for an impostor in any case, because
    the fragment shader ray-casts the real surface and writes its own depth.
    """

    #: Read by :meth:`piezo1.render.scene.Scene.render`.
    cull = False

    DTYPE = np.dtype([("start", "f4", 3), ("end", "f4", 3), ("radius", "f4"),
                      ("color_a", "f4", 3), ("color_b", "f4", 3)])

    #: Per-batch opacity, as on the sphere impostor and with the same effect:
    #: below 1 the batch is drawn in the blended pass with depth writes off,
    #: so a ghosted backbone does not hide the site it surrounds.
    alpha: float = 1.0

    def __init__(self, ctx, library: ShaderLibrary, name: str = "cylinders") -> None:
        super().__init__(name=name, ctx=ctx)
        self.program = library.get("cylinder")
        self._capacity = 0
        self.alpha = 1.0

    @property
    def transparent(self) -> bool:
        return self.alpha < 1.0

    def upload(self, starts: np.ndarray, ends: np.ndarray, radii: np.ndarray,
               colors_a: np.ndarray, colors_b: np.ndarray | None = None) -> None:
        n = len(starts)
        if n == 0:
            self.count = 0
            return
        data = np.empty(n, dtype=self.DTYPE)
        data["start"] = starts
        data["end"] = ends
        data["radius"] = radii
        data["color_a"] = colors_a
        data["color_b"] = colors_a if colors_b is None else colors_b

        if self.vbo is None or n > self._capacity:
            self.release_buffers()
            self.vbo = self.ctx.buffer(data.tobytes(), dynamic=True)
            self._capacity = n
            self.vao = self.ctx.vertex_array(
                self.program,
                [(self.vbo, "3f 3f 1f 3f 3f/i",
                  "in_start", "in_end", "in_radius", "in_color_a", "in_color_b")],
            )
        else:
            self.vbo.write(data.tobytes())
        self.count = n

    def release_buffers(self) -> None:
        super().release()
        self._capacity = 0

    def render(self) -> None:
        if self.visible and self.count and self.vao is not None:
            member = self.program.get("u_alpha", None)
            if member is not None:
                member.value = float(self.alpha)
            self.vao.render(moderngl.TRIANGLE_STRIP, vertices=4, instances=self.count)


# --------------------------------------------------------------------------
# Meshes
# --------------------------------------------------------------------------

class MeshBatch(Batch):
    """Indexed triangle mesh with per-vertex colour and alpha."""

    DTYPE = np.dtype([("position", "f4", 3), ("normal", "f4", 3),
                      ("color", "f4", 3), ("alpha", "f4")])

    #: Per-batch opacity, 0-1, exactly as on the sphere and cylinder
    #: batches. Below 1 the mesh also reports itself `transparent`, so
    #: `Scene.render` moves it into the blended pass with depth writes off.
    alpha: float = 1.0

    def __init__(self, ctx, library: ShaderLibrary, name: str = "mesh",
                 two_sided: bool = True, transparent: bool = False) -> None:
        super().__init__(name=name, ctx=ctx)
        self.program = library.get("mesh")
        self.two_sided = two_sided
        #: Transparent by construction — a membrane sheet, say — as opposed
        #: to faded by `alpha`. Either one makes the batch blend.
        self._transparent = transparent
        self.alpha = 1.0
        self.ibo = None
        self._n_index = 0

    @property
    def transparent(self) -> bool:
        return self._transparent or self.alpha < 1.0

    @transparent.setter
    def transparent(self, value: bool) -> None:
        self._transparent = bool(value)

    def upload(self, positions: np.ndarray, normals: np.ndarray,
               colors: np.ndarray, indices: np.ndarray,
               alpha: np.ndarray | float = 1.0) -> None:
        n = len(positions)
        if n == 0 or len(indices) == 0:
            self.release()
            return
        data = np.empty(n, dtype=self.DTYPE)
        data["position"] = positions
        data["normal"] = normals
        data["color"] = colors
        data["alpha"] = alpha

        self.release()
        self.vbo = self.ctx.buffer(data.tobytes())
        idx = np.ascontiguousarray(indices, dtype="i4").ravel()
        self.ibo = self.ctx.buffer(idx.tobytes())
        self._n_index = len(idx)
        self.vao = self.ctx.vertex_array(
            self.program,
            [(self.vbo, "3f 3f 3f 1f", "in_position", "in_normal",
              "in_color", "in_alpha")],
            index_buffer=self.ibo,
            index_element_size=4,
        )
        self.count = n

    def release(self) -> None:
        if self.ibo is not None:
            try:
                self.ibo.release()
            except Exception:
                pass
            self.ibo = None
        self._n_index = 0
        super().release()

    def render(self) -> None:
        if self.visible and self._n_index and self.vao is not None:
            self.program["u_two_sided"].value = 1 if self.two_sided else 0
            member = self.program.get("u_alpha", None)
            if member is not None:
                member.value = float(self.alpha)
            self.vao.render(moderngl.TRIANGLES)


# --------------------------------------------------------------------------
# Lines and points
# --------------------------------------------------------------------------

class LineBatch(Batch):
    """Flat-shaded line segments: the lines style, and a surface wireframe.

    Two vertices per segment rather than instanced geometry, because that is
    what the hardware draws natively: 400,000 bonds as thin cylinders is
    400,000 ray-cast impostors, and as lines it is one draw call of plain
    vertices. Never culled and never lit — a line has no facing and no
    normal.
    """

    DTYPE = np.dtype([("position", "f4", 3), ("color", "f4", 3)])
    cull = False
    alpha: float = 1.0

    def __init__(self, ctx, library: ShaderLibrary, name: str = "lines") -> None:
        super().__init__(name=name, ctx=ctx)
        self.program = library.get("line")
        self.width = 1.5
        self.alpha = 1.0

    @property
    def transparent(self) -> bool:
        return self.alpha < 1.0

    def upload(self, starts: np.ndarray, ends: np.ndarray,
               colors_a: np.ndarray, colors_b: np.ndarray) -> None:
        n = len(starts)
        if n == 0:
            self.release()
            return
        data = np.empty(2 * n, dtype=self.DTYPE)
        data["position"][0::2] = starts
        data["position"][1::2] = ends
        data["color"][0::2] = colors_a
        data["color"][1::2] = colors_b
        self.release()
        self.vbo = self.ctx.buffer(data.tobytes())
        self.vao = self.ctx.vertex_array(
            self.program, [(self.vbo, "3f 3f", "in_position", "in_color")])
        self.count = 2 * n

    def render(self) -> None:
        if not (self.visible and self.count and self.vao is not None):
            return
        member = self.program.get("u_alpha", None)
        if member is not None:
            member.value = float(self.alpha)
        # Line width is a context state, not a uniform: set it for this draw
        # and put it back, or every later batch inherits it.
        previous = getattr(self.ctx, "line_width", 1.0)
        try:
            self.ctx.line_width = float(self.width)
        except Exception:
            pass
        self.vao.render(moderngl.LINES, vertices=self.count)
        try:
            self.ctx.line_width = previous
        except Exception:
            pass


class PointBatch(Batch):
    """Round dots at fixed pixel size: the dot finish of a surface.

    Points, not tiny spheres: a dot surface is a sampling of a surface, and
    drawing each sample as a lit sphere turns a 200,000-dot picture into
    200,000 ray casts and makes the dots look like atoms, which they are not.
    """

    DTYPE = np.dtype([("position", "f4", 3), ("color", "f4", 3)])
    cull = False
    alpha: float = 1.0

    def __init__(self, ctx, library: ShaderLibrary, name: str = "points") -> None:
        super().__init__(name=name, ctx=ctx)
        self.program = library.get("point")
        self.size = 2.0
        self.alpha = 1.0

    @property
    def transparent(self) -> bool:
        return self.alpha < 1.0

    def upload(self, positions: np.ndarray, colors: np.ndarray) -> None:
        n = len(positions)
        if n == 0:
            self.release()
            return
        data = np.empty(n, dtype=self.DTYPE)
        data["position"] = positions
        data["color"] = colors
        self.release()
        self.vbo = self.ctx.buffer(data.tobytes())
        self.vao = self.ctx.vertex_array(
            self.program, [(self.vbo, "3f 3f", "in_position", "in_color")])
        self.count = n

    def render(self) -> None:
        if not (self.visible and self.count and self.vao is not None):
            return
        for key, value in (("u_alpha", float(self.alpha)),
                           ("u_point_size", float(self.size))):
            member = self.program.get(key, None)
            if member is not None:
                member.value = value
        self.vao.render(moderngl.POINTS, vertices=self.count)
