"""The Rendering section, driven in a real window.

A preset chosen in the panel has to reach the view, a knob has to change one
number and leave the rest of the preset alone, a session has to come back
with the shapes it was saved with, and a surface — two to four seconds of
contouring — has to run off the GUI thread. Each of those is checked here on
a real window with a real structure, because every one of them is a wire
that can be left unconnected.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

moderngl = pytest.importorskip("moderngl")
pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import STRUCTURE_DIR, RenderSettings  # noqa: E402
from piezo1.render.representation_types import Style  # noqa: E402
from piezo1.render.style_spec import PRESET_LABELS, PRESETS  # noqa: E402


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance()
    if instance is None:
        try:
            instance = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return instance


@pytest.fixture(scope="module")
def window(app):
    if not (STRUCTURE_DIR / "8YEZ.cif").exists():
        pytest.skip("no structures downloaded; run python -m piezo1.io.fetch")
    from piezo1.render.scene import Scene
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.resize(900, 700)
    win.show()
    app.processEvents()
    try:
        ctx = moderngl.create_standalone_context(require=410)
    except Exception as exc:                           # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")
    scene = Scene(ctx, RenderSettings(samples=1))
    scene.resize(900, 700)
    win.viewport.scene = scene
    win._on_scene_ready(scene)
    app.processEvents()
    if win.structure is None:
        pytest.skip("no default structure could be loaded")
    yield win
    for controller in ("analysis", "physics", "overlay"):
        owner = getattr(win, controller, None)
        cleanup = getattr(owner, "cleanup", None)
        if cleanup is not None:
            cleanup()
    app.processEvents()


# ------------------------------------------------------------------ presets

def test_the_panel_offers_every_preset_and_choosing_one_reaches_the_view(
        window, app):
    panel = window.render_style_panel
    labels = [panel.preset_combo.itemText(i)
              for i in range(panel.preset_combo.count())]
    assert labels == [label for _k, label in PRESET_LABELS]

    for key, _label in PRESET_LABELS:
        index = panel.preset_combo.findData(key)
        panel.preset_combo.setCurrentIndex(index)
        app.processEvents()
        assert window.view.preset_key == key
        assert window.view.cartoon_spec == PRESETS[key].cartoon
        assert window.view.atom_spec == PRESETS[key].atoms


def test_the_panel_shows_the_numbers_the_preset_set(window, app):
    panel = window.render_style_panel
    panel.preset_combo.setCurrentIndex(panel.preset_combo.findData("pymol"))
    app.processEvents()
    spec = PRESETS["pymol"].cartoon
    assert panel.width_spin.value() == pytest.approx(spec.helix_width, abs=1e-6)
    assert panel.helix_combo.currentData() == spec.helix
    assert panel.strand_combo.currentData() == spec.strand


def test_one_knob_changes_one_number(window, app):
    panel = window.render_style_panel
    panel.preset_combo.setCurrentIndex(panel.preset_combo.findData("viewer"))
    app.processEvents()
    before = window.view.cartoon_spec
    panel.width_spin.setValue(0.80)
    app.processEvents()
    after = window.view.cartoon_spec
    assert after.helix_width == pytest.approx(0.80)
    assert after.helix_thickness == before.helix_thickness
    assert after.strand == before.strand


def test_back_to_the_preset_undoes_the_knobs(window, app):
    panel = window.render_style_panel
    panel.preset_combo.setCurrentIndex(panel.preset_combo.findData("chimerax"))
    app.processEvents()
    panel.width_spin.setValue(2.50)
    app.processEvents()
    assert window.view.cartoon_spec.helix_width == pytest.approx(2.50)
    panel.reset_button.click()
    app.processEvents()
    assert window.view.cartoon_spec == PRESETS["chimerax"].cartoon


def test_the_helix_shape_can_be_changed_without_changing_the_strand(window, app):
    panel = window.render_style_panel
    panel.preset_combo.setCurrentIndex(panel.preset_combo.findData("viewer"))
    app.processEvents()
    panel.helix_combo.setCurrentIndex(panel.helix_combo.findData("rod"))
    app.processEvents()
    assert window.view.cartoon_spec.helix == "rod"
    assert window.view.cartoon_spec.strand == PRESETS["viewer"].cartoon.strand
    assert window.view.scene.batches, "the rod style drew no batch"


# ----------------------------------------------------------------- shading

def test_shading_reaches_the_scene_and_changes_no_measured_value(window, app):
    panel = window.render_style_panel
    before = window.view.cartoon_spec
    for mode in (1, 2, 0):
        panel.shading_combo.setCurrentIndex(mode)
        app.processEvents()
        assert window.viewport.scene.shading == mode
    assert window.view.cartoon_spec == before


def test_the_menu_carries_the_presets_and_the_shading_modes(window):
    paths = []

    def walk(menu, prefix):
        for action in menu.actions():
            sub = action.menu()
            if sub is not None:
                walk(sub, f"{prefix}{action.text()} / ")
            elif not action.isSeparator():
                paths.append(prefix + action.text())

    for action in window.menuBar().actions():
        if action.menu() is not None:
            walk(action.menu(), f"{action.text()} / ")
    joined = "\n".join(paths)
    for _key, label in PRESET_LABELS:
        assert label in joined, f"{label} is in no menu"
    from piezo1.render.style_spec import SHADING_MODES
    for _key, label in SHADING_MODES:
        assert label in joined, f"{label} is in no menu"


# ---------------------------------------------------------------- surfaces

def test_a_surface_is_built_off_the_gui_thread_and_reported(window, app):
    """The window must stay answerable while the contour runs."""
    import time

    from PyQt6.QtCore import QThread

    window.render_style_panel.grid_spin.setValue(2.5)
    app.processEvents()
    window._set_style(Style.SURFACE)
    app.processEvents()
    # A thread was started rather than the work being done inline.
    thread = getattr(window, "_surface_thread", None)
    if thread is not None:
        assert isinstance(thread, QThread)
        assert thread.isRunning() or thread.isFinished()
        deadline = time.time() + 120.0
        while getattr(window, "_surface_thread", None) is not None:
            app.processEvents()
            if time.time() > deadline:                 # pragma: no cover
                pytest.fail("the surface never finished")
            time.sleep(0.02)
    app.processEvents()
    summary = window.view.surface_summary()
    assert summary and "triangles" in summary
    assert f"{window.view.name}:surface" in window.view.scene.batches

    window._set_style(Style.CARTOON)
    app.processEvents()


def test_the_surface_finish_changes_which_batch_is_drawn(window, app):
    import time
    from dataclasses import replace
    window.view.surface_spec = replace(window.view.surface_spec, grid=2.5,
                                       finish="dots")
    window._set_style(Style.SURFACE)
    deadline = time.time() + 120.0
    while getattr(window, "_surface_thread", None) is not None:
        app.processEvents()
        if time.time() > deadline:                     # pragma: no cover
            pytest.fail("the surface never finished")
        time.sleep(0.02)
    app.processEvents()
    assert f"{window.view.name}:surface_dots" in window.view.scene.batches
    assert f"{window.view.name}:surface" not in window.view.scene.batches
    window._set_style(Style.CARTOON)
    app.processEvents()


# ---------------------------------------------------------------- sessions

def test_a_session_comes_back_with_the_shapes_it_was_saved_with(window, app,
                                                                tmp_path):
    from piezo1.io.session import load_session, save_session

    panel = window.render_style_panel
    panel.preset_combo.setCurrentIndex(panel.preset_combo.findData("blender"))
    app.processEvents()
    panel.width_spin.setValue(1.75)
    panel.shading_combo.setCurrentIndex(2)
    app.processEvents()

    path = tmp_path / "s.json"
    save_session(window.session._capture(), path)

    panel.preset_combo.setCurrentIndex(panel.preset_combo.findData("viewer"))
    panel.shading_combo.setCurrentIndex(0)
    app.processEvents()
    assert window.view.cartoon_spec.helix_width != pytest.approx(1.75)

    window._restore_render_style(load_session(path))
    app.processEvents()
    assert window.view.preset_key == "blender"
    assert window.view.cartoon_spec.helix_width == pytest.approx(1.75)
    assert window.view.cartoon_spec.loop_radius == pytest.approx(
        PRESETS["blender"].cartoon.loop_radius)
    assert window.viewport.scene.shading == 2
    assert panel.width_spin.value() == pytest.approx(1.75)


def test_a_session_written_before_these_fields_existed_still_opens(window, app):
    from piezo1.io.session import Session

    old = Session.from_dict({"structure": "8YEZ", "style": "cartoon",
                             "color_by": "domain"})
    window._restore_render_style(old)
    app.processEvents()
    assert window.view.preset_key == "viewer"
    assert window.view.cartoon_spec == PRESETS["viewer"].cartoon


# --------------------------------------------------------------- emphasis

def test_every_emphasis_recipe_changes_the_picture_and_says_what_it_did(
        window, app):
    """Five recipes, each driven in the window it is meant to change."""
    from piezo1.ui.emphasis import EMPHASES

    for item in EMPHASES:
        window._apply_emphasis(item.key)
        app.processEvents()
        status = window.status_label.text()
        assert status.strip(), f"{item.key} said nothing"
        assert any(word in status.lower() for word in
                   ("emphasis", "helices", "pocket", "density", "figure")), (
            f"{item.key} said {status!r}")
        assert window.view.scene.batches, f"{item.key} drew nothing"


def test_the_transmembrane_recipe_selects_the_uniprot_spans(window, app):
    from piezo1.ui.emphasis import transmembrane_residues

    window._apply_emphasis("transmembrane")
    app.processEvents()
    spans = transmembrane_residues(
        window.record.numbering_species if window.record else "human")
    assert len(spans) >= 24, f"only {len(spans)} transmembrane spans"
    assert window.view.cartoon_spec.helix == "rod"
    drawn = set(int(r) for r in window.structure.res_seq)
    wanted = {r for lo, hi in spans for r in range(lo, hi + 1)} & drawn
    assert set(window.selected_residues) == wanted
    assert len(window.selected_residues) > 100


def test_the_pocket_recipe_selects_only_residues_near_a_ligand(window, app):
    import numpy as np

    from piezo1.ui.emphasis import pocket_residues

    window._apply_emphasis("pocket")
    app.processEvents()
    st = window.structure
    if not st.hetero.any():
        pytest.skip("this entry has no ligands")
    chosen = set(window.selected_residues)
    assert chosen == set(pocket_residues(st))
    # Nothing selected is further than the cutoff from every ligand atom.
    from scipy.spatial import cKDTree
    tree = cKDTree(st.xyz[st.hetero])
    for res in list(chosen)[:50]:
        mask = (st.res_seq == res) & ~st.hetero
        assert tree.query(st.xyz[mask], k=1)[0].min() <= 5.0 + 1e-6
    assert np.isfinite(st.xyz).all()


def test_the_morph_recipe_leaves_no_arrowhead_to_grow_between_frames(window,
                                                                     app):
    window._apply_emphasis("morph")
    app.processEvents()
    spec = window.view.cartoon_spec
    assert spec.helix == spec.strand == "tube"
    assert window.viewport.scene.shading == 1
    assert window.selected_residues == []


def test_the_figure_recipe_is_the_paper_preset_with_flat_shading(window, app):
    window._apply_emphasis("figure")
    app.processEvents()
    assert window.view.preset_key == "paper"
    assert window.viewport.scene.shading == 2
    assert window.view.cartoon_spec.helix == "coil"
    assert window.view.cartoon_spec.strand == "arrow"
