"""Do the new representations put pixels on the screen?

Lines, points and the three shading modes are new drawing paths, and this
project has already shipped a batch that existed, held the right instance
count, and drew nothing for months. So each one renders to a framebuffer and
the pixels are counted.
"""

from __future__ import annotations

import numpy as np
import pytest

moderngl = pytest.importorskip("moderngl")

from piezo1.config import RenderSettings  # noqa: E402
from piezo1.render.representation_types import Style  # noqa: E402
from piezo1.render.style_spec import PRESETS, SurfaceSpec  # noqa: E402


@pytest.fixture(scope="module")
def context():
    try:
        return moderngl.create_standalone_context(require=410)
    except Exception as exc:                              # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")


SIZE = (320, 240)


def _scene(context):
    from piezo1.render.scene import Scene
    scene = Scene(context, RenderSettings(samples=1))
    scene.resize(*SIZE)
    return scene


def _lit(context, scene) -> int:
    fbo = context.simple_framebuffer(SIZE)
    fbo.use()
    fbo.clear(0.05, 0.05, 0.07, 1.0)
    scene.render()
    pixels = np.frombuffer(fbo.read(components=3), np.uint8)
    return int((pixels.reshape(-1, 3).astype(int).sum(axis=1) > 60).sum())


def _frame(scene, xyz):
    lo, hi = xyz.min(axis=0) - 4.0, xyz.max(axis=0) + 4.0
    scene.camera.frame(np.stack([lo, hi]).astype(np.float32))


def test_a_line_batch_draws_pixels(context):
    scene = _scene(context)
    starts = np.array([[-10.0, 0.0, 0.0], [0.0, -10.0, 0.0]], np.float32)
    ends = np.array([[10.0, 0.0, 0.0], [0.0, 10.0, 0.0]], np.float32)
    colors = np.array([[1.0, 0.3, 0.3], [0.3, 1.0, 0.3]], np.float32)
    scene.lines("wire").upload(starts, ends, colors, colors)
    _frame(scene, np.vstack([starts, ends]))
    assert _lit(context, scene) > 100


def test_a_point_batch_draws_round_dots(context):
    scene = _scene(context)
    rng = np.random.default_rng(0)
    pts = rng.normal(0.0, 5.0, (400, 3)).astype(np.float32)
    cols = np.tile([0.9, 0.9, 0.3], (400, 1)).astype(np.float32)
    batch = scene.points("dots")
    batch.upload(pts, cols)
    batch.size = 6.0
    _frame(scene, pts)
    assert _lit(context, scene) > 200


def test_an_empty_batch_draws_nothing_rather_than_failing(context):
    scene = _scene(context)
    empty = np.zeros((0, 3), np.float32)
    scene.lines("wire").upload(empty, empty, empty, empty)
    scene.points("dots").upload(empty, empty)
    assert _lit(context, scene) == 0


@pytest.mark.parametrize("mode", [0, 1, 2])
def test_every_shading_mode_still_draws_the_molecule(context, mode):
    """Matte and illustrative change the light, not whether there is any."""
    scene = _scene(context)
    xyz = np.array([[-6.0, 0.0, 0.0], [6.0, 0.0, 0.0]], np.float32)
    scene.spheres("atoms").upload(
        xyz, np.array([4.0, 4.0], np.float32),
        np.array([[0.9, 0.4, 0.2], [0.2, 0.5, 0.9]], np.float32),
        np.zeros(2, np.float32))
    _frame(scene, xyz)
    scene.shading = mode
    assert _lit(context, scene) > 500


def test_illustrative_shading_flattens_the_lighting(context):
    """Two tones rather than a gradient: the count of distinct greys drops."""
    scene = _scene(context)
    xyz = np.array([[0.0, 0.0, 0.0]], np.float32)
    scene.spheres("atoms").upload(xyz, np.array([8.0], np.float32),
                                  np.array([[0.8, 0.5, 0.3]], np.float32),
                                  np.zeros(1, np.float32))
    _frame(scene, xyz)

    def tones() -> int:
        fbo = context.simple_framebuffer(SIZE)
        fbo.use()
        fbo.clear(0.0, 0.0, 0.0, 1.0)
        scene.render()
        px = np.frombuffer(fbo.read(components=3), np.uint8).reshape(-1, 3)
        px = px[px.sum(axis=1) > 30]
        return len(np.unique(px[:, 0]))

    scene.shading = 0
    lit = tones()
    scene.shading = 2
    flat = tones()
    assert flat < lit / 2, f"{flat} tones illustrative against {lit} lit"


def test_every_style_of_a_real_structure_draws_something(context):
    """All twelve representations, on the entry the registry always has."""
    from piezo1.core.structure import Structure
    from piezo1.io.registry import load_registry
    from piezo1.render.representations import MolecularView

    records = [r for r in load_registry() if r.pdb == "8YEZ" and r.path.exists()]
    if not records:
        pytest.skip("8YEZ is not downloaded")
    st = Structure.from_file(records[0].path)
    st = st.subset(st.mask_resrange(2000, 2060, chains=["A"]))

    for style in Style:
        scene = _scene(context)
        view = MolecularView(scene, st, style=style,
                             surface_spec=SurfaceSpec(grid=2.0))
        view.rebuild()
        _frame(scene, st.xyz)
        assert _lit(context, scene) > 50, f"{style.value} drew nothing"


def test_every_preset_draws_a_cartoon_of_a_real_structure(context):
    from piezo1.core.structure import Structure
    from piezo1.io.registry import load_registry
    from piezo1.render.representations import MolecularView

    records = [r for r in load_registry() if r.pdb == "8YEZ" and r.path.exists()]
    if not records:
        pytest.skip("8YEZ is not downloaded")
    st = Structure.from_file(records[0].path)
    st = st.subset(st.mask_resrange(2000, 2080, chains=["A"]))

    for key, chosen in PRESETS.items():
        scene = _scene(context)
        view = MolecularView(scene, st, style=Style.CARTOON)
        view.preset_key = key
        view.cartoon_spec = chosen.cartoon
        view.atom_spec = chosen.atoms
        view.rebuild()
        _frame(scene, st.xyz)
        assert _lit(context, scene) > 200, f"{key} drew nothing"
