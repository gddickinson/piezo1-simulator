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


# ---------------------------------------------------------- figure panels

def _structure():
    from piezo1.core.structure import Structure
    from piezo1.io.registry import load_registry
    found = [r for r in load_registry() if r.pdb == "6B3R"]
    if not found or not found[0].path.exists():
        pytest.skip("6B3R not downloaded; run python -m piezo1.io.fetch")
    return Structure.from_file(found[0].path)


def test_a_ghosted_cartoon_keeps_the_emphasis_in_colour(context):
    """The ghost has to pale the page without emptying it."""
    from piezo1.render.figure_style import GHOST
    from piezo1.render.representations import MolecularView

    structure = _structure()
    scene = _scene(context)
    view = MolecularView(scene, structure, style=Style.CARTOON)
    view.ghost_residues = frozenset(range(2458, 2479))
    view.rebuild()
    _frame(scene, structure.xyz[structure.mask_ca()])
    assert _lit(context, scene) > 1000

    colours = view.atom_colors()
    kept = np.isin(structure.res_seq, np.arange(2458, 2479))
    assert np.allclose(colours[~kept][0], GHOST)
    # Something is still in colour, or the panel says nothing.
    assert not np.allclose(colours[kept], GHOST)


def test_side_chain_sticks_are_thinner_than_licorice(context):
    """Eight sticks at the licorice radius print as one blob."""
    from piezo1.render.representations import MolecularView

    structure = _structure()
    scene = _scene(context)
    view = MolecularView(scene, structure, style=Style.CARTOON)
    view.sidechain_residues = frozenset([2494])
    view.sidechain_color = (0.95, 0.95, 0.15)
    view.rebuild()
    spheres = scene.batches["model:sidechains"]
    assert spheres.count > 0
    assert view.atom_spec.sidechain_radius < view.atom_spec.stick_radius
    mask = np.isin(structure.res_seq, [2494]) & ~structure.hetero
    _frame(scene, structure.xyz[mask])
    assert _lit(context, scene) > 200


def test_a_map_surface_and_its_micelle_shell_both_draw(context):
    """Figure 1's two surfaces: one solid, one see-through."""
    from piezo1.ui.density_figure import _vertex_normals

    # A sphere's worth of triangles, so the mesh path is exercised without
    # needing a downloaded map in the render tier.
    phi = np.linspace(0, np.pi, 24)
    theta = np.linspace(0, 2 * np.pi, 48)
    p, t = np.meshgrid(phi, theta, indexing="ij")
    xyz = np.stack([np.sin(p) * np.cos(t), np.sin(p) * np.sin(t),
                    np.cos(p)], axis=-1).reshape(-1, 3) * 8.0
    faces = []
    for i in range(len(phi) - 1):
        for j in range(len(theta) - 1):
            a = i * len(theta) + j
            faces.append([a, a + 1, a + len(theta)])
            faces.append([a + 1, a + len(theta) + 1, a + len(theta)])
    faces = np.asarray(faces, np.int32)
    verts = xyz.astype(np.float32)
    normals = _vertex_normals(verts, faces)
    # Unit everywhere except where the test sphere's own faces cancel at
    # the pole: a vertex with no direction gets a zero normal, not a wrong
    # one. One such vertex in 1,152 on this mesh.
    lengths = np.linalg.norm(normals[np.unique(faces)], axis=1)
    assert (np.abs(lengths - 1.0) < 1e-4).sum() >= len(lengths) - 2

    scene = _scene(context)
    colors = np.tile([0.30, 0.72, 0.72], (len(verts), 1)).astype(np.float32)
    batch = scene.mesh("density_solid", two_sided=True)
    batch.upload(verts, normals, colors, faces.reshape(-1))
    _frame(scene, verts)
    solid = _lit(context, scene)
    assert solid > 500
    def _mean(scene) -> float:
        fbo = context.simple_framebuffer(SIZE)
        fbo.use()
        fbo.clear(0.05, 0.05, 0.07, 1.0)
        scene.render()
        return float(np.frombuffer(fbo.read(components=3), np.uint8).mean())

    opaque_brightness = _mean(scene)
    batch.alpha = 0.28
    shell_brightness = _mean(scene)
    assert _lit(context, scene) > 0, "the shell still has to be visible"
    assert shell_brightness < opaque_brightness, (
        "a see-through shell lets the dark background through: "
        f"{shell_brightness:.1f} against {opaque_brightness:.1f}")


def _grey(context, scene) -> np.ndarray:
    fbo = context.simple_framebuffer(SIZE)
    fbo.use()
    scene.render()
    return np.frombuffer(fbo.read(components=3), np.uint8).reshape(
        SIZE[1], SIZE[0], 3).astype(int).sum(axis=2)


def _tilted_face(context, degrees: float, shading: int = 2):
    """A 30 A square turned almost edge-on, filling a band of the picture."""
    scene = _scene(context)
    scene.settings.background = (1.0, 1.0, 1.0, 1.0)
    scene.settings.depth_cue = False
    view = scene.camera.matrices()[0][:3, :3]
    right, up, out = view[0], view[1], view[2]
    t = np.radians(degrees)
    tilted = np.cos(t) * up + np.sin(t) * out
    normal = np.cross(right, tilted)
    corners = np.array([a * 15 * right + b * 15 * tilted
                        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                       np.float32)
    scene.mesh("face").upload(
        corners, np.repeat(normal[None].astype(np.float32), 4, axis=0),
        np.full((4, 3), 0.8, np.float32),
        np.array([[0, 1, 2], [0, 2, 3]], np.uint32))
    scene.camera.frame(corners * 0.5)
    scene.shading = shading
    return scene


@pytest.mark.parametrize("degrees", [0.0, 60.0, 80.0])
def test_a_flat_face_is_outlined_not_painted_black(context, degrees):
    """It was black all over once within 13 degrees of edge-on.

    The outline came from the angle of the surface, and on a flat ribbon face
    every pixel has the same one.
    """
    grey = _grey(context, _tilted_face(context, degrees))
    face = grey < 760
    dark = grey < 250
    assert face.sum() > 500
    assert dark.sum() < 0.25 * face.sum(), (
        f"{dark.sum()} of {face.sum()} pixels are outline at {degrees} degrees")


def test_overlapping_atoms_are_separated_by_a_line(context):
    """The line is drawn inside the molecule too, not only round the outside."""
    scene = _scene(context)
    scene.settings.depth_cue = False
    view = scene.camera.matrices()[0][:3, :3]
    xyz = np.array([-8.0 * view[2], 8.0 * view[2]], np.float32)
    scene.spheres("atoms").upload(xyz, np.array([9.0, 4.0], np.float32),
                                  np.full((2, 3), 0.8, np.float32),
                                  np.zeros(2, np.float32))
    _frame(scene, xyz)
    scene.shading = 2
    grey = _grey(context, scene)
    middle = grey[SIZE[1] // 2]
    lit = np.flatnonzero(middle > 250)
    inside = middle[lit[0]:lit[-1] + 1]
    assert (inside < 250).any(), "the front atom has no line against the back one"


def test_outlines_leave_the_frame_as_they_found_it(context):
    """The extra pass must not leak state into the modes that lack it."""
    scene = _tilted_face(context, 30.0, shading=0)
    before = _grey(context, scene)
    scene.shading = 2
    _grey(context, scene)
    scene.shading = 0
    assert np.array_equal(before, _grey(context, scene))
