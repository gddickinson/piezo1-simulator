"""Outlines for the illustrative style, found from a depth picture.

The opaque solids are drawn once more into an off-screen depth texture, and a
full-viewport pass darkens each pixel that stands in front of a step in that
depth. Working from depth rather than from surface normals is what lets a flat
ribbon face turn edge-on without going black; see ``shaders/outline.frag``.
"""

from __future__ import annotations

__all__ = ["OutlinePass", "STEP_LOW", "STEP_HIGH", "DARKNESS", "line_width"]

#: Depth step, in Angstrom, at which a line begins and at which it is solid.
#: A cartoon ribbon is about 1 A thick and bonded atoms step by about 1.5 A,
#: so both separate from what lies behind them.
STEP_LOW = 0.8
STEP_HIGH = 1.6

#: How much of the colour the line removes.
DARKNESS = 0.82


def line_width(height: int) -> int:
    """Line width in pixels, so that an export at any size looks the same."""
    return max(1, round(height / 800))


class OutlinePass:
    """Owns the depth texture and the program that reads it."""

    #: Texture unit for the depth picture. Nothing else here samples a texture.
    UNIT = 0

    def __init__(self, ctx, library) -> None:
        self.ctx = ctx
        self.program = library.get("outline")
        self.vao = ctx.vertex_array(self.program, [])
        self._texture = None
        self._fbo = None

    def _target(self, size: tuple[int, int]):
        if self._texture is None or self._texture.size != size:
            self._release_target()
            self._texture = self.ctx.depth_texture(size)
            self._texture.compare_func = ""
            self._fbo = self.ctx.framebuffer(depth_attachment=self._texture)
        return self._fbo

    def draw(self, draw_solids, uniforms: dict,
             viewport: tuple[int, int, int, int]) -> None:
        """Outline what ``draw_solids()`` draws, onto the bound framebuffer."""
        import moderngl
        x, y, width, height = viewport
        target = self.ctx.fbo
        depth = self._target((width, height))
        depth.use()
        self.ctx.viewport = (0, 0, width, height)
        depth.clear(depth=1.0)
        try:
            draw_solids()
        finally:
            target.use()
            self.ctx.viewport = viewport

        values = {key: uniforms[key] for key in
                  ("u_proj", "u_fog_near", "u_fog_far", "u_fog_strength")}
        values.update(u_depth=self.UNIT, u_origin=(float(x), float(y)),
                      u_width=line_width(height), u_step_low=STEP_LOW,
                      u_step_high=STEP_HIGH, u_darkness=DARKNESS)
        for key, value in values.items():
            self.program[key].value = value
        self._texture.use(self.UNIT)
        self.ctx.disable(moderngl.DEPTH_TEST)
        self.ctx.disable(moderngl.CULL_FACE)
        self.ctx.enable(moderngl.BLEND)
        self.vao.render(moderngl.TRIANGLES, vertices=3)
        self.ctx.disable(moderngl.BLEND)
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.ctx.enable(moderngl.CULL_FACE)

    def _release_target(self) -> None:
        for item in (self._fbo, self._texture):
            if item is not None:
                item.release()
        self._fbo = self._texture = None

    def release(self) -> None:
        self._release_target()
        self.vao.release()
