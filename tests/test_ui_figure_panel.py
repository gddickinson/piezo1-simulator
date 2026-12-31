"""The Figure section, driven through its own widgets in a window.

Every assertion here is about what a reader of the figure would see: which
residues keep their colour, which are drawn as sticks, what the labels say,
and whether a saved session brings the panel back.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

moderngl = pytest.importorskip("moderngl")
pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import STRUCTURE_DIR, RenderSettings  # noqa: E402
from piezo1.render.figure_style import GHOST  # noqa: E402
from piezo1.ui.panels.figure_panel import FigurePanel  # noqa: E402

#: 6B3R is the entry Saotome 2018 drew, so the residue numbers below are the
#: ones its own figures carry.
PDB = "6B3R"


@pytest.fixture(scope="module")
def qapp():
    instance = QApplication.instance()
    if instance is None:
        try:
            instance = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return instance


@pytest.fixture(scope="module")
def window(qapp):
    if not (STRUCTURE_DIR / f"{PDB}.cif").exists():
        pytest.skip("no structures downloaded; run python -m piezo1.io.fetch")
    from piezo1.render.scene import Scene
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.resize(900, 700)
    win.show()
    qapp.processEvents()
    try:
        ctx = moderngl.create_standalone_context(require=410)
    except Exception as exc:                           # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")
    scene = Scene(ctx, RenderSettings(samples=1))
    scene.resize(900, 700)
    win.viewport.scene = scene
    win._on_scene_ready(scene)
    win.load_structure(PDB)
    qapp.processEvents()
    if win.structure is None:
        pytest.skip("no default structure could be loaded")
    yield win
    for controller in ("analysis", "physics", "overlay"):
        owner = getattr(win, controller, None)
        cleanup = getattr(owner, "cleanup", None)
        if cleanup is not None:
            cleanup()
    qapp.processEvents()

PORE = [2469, 2473, 2476, 2480, 2494]


def _combo_index(combo, value, by_data: bool = True) -> int:
    for i in range(combo.count()):
        if (combo.itemData(i) if by_data else combo.itemText(i)) == value:
            return i
    raise AssertionError(f"{value!r} is not offered")


def test_figure_mode_turns_the_page_white_and_back(window, qapp):
    panel = window.figure_panel
    panel.mode_button.click()
    qapp.processEvents()
    assert window.viewport.settings.background[:3] == (1.0, 1.0, 1.0)
    assert window.render_preset_key() == "paper"
    assert window.shading_mode() == 1, (
        "a hard outline on a white page puts black patches on every ribbon")
    panel.screen_button.click()
    qapp.processEvents()
    assert window.viewport.settings.background[:3] != (1.0, 1.0, 1.0)
    assert window.render_preset_key() == "viewer"


def test_the_ghost_colours_the_selection_and_pales_the_rest(window, qapp):
    window._highlight(PORE, "pore")
    window.figure_panel.ghost_button.click()
    qapp.processEvents()
    colours = window.view.atom_colors()
    st = window.structure
    inside = np.isin(st.res_seq, PORE)
    assert np.allclose(colours[~inside][0], GHOST)
    assert not np.allclose(colours[inside][0], GHOST)
    assert "ghosted" in window.status_label.text()
    window.figure_panel.unghost_button.click()
    qapp.processEvents()
    assert not np.allclose(window.view.atom_colors()[~inside][0], GHOST)


def test_the_ghost_wins_over_an_exact_colour_override(window, qapp):
    st = window.structure
    window.view.color_override = np.ones((st.n_atoms, 3), np.float32)
    window._highlight(PORE, "pore")
    window.figure_panel.ghost_button.click()
    qapp.processEvents()
    colours = window.view.atom_colors()
    assert np.allclose(colours[~np.isin(st.res_seq, PORE)][0], GHOST), (
        "a figure that ghosts everything else must ghost the override too")
    window.view.color_override = None


def test_sticks_are_drawn_for_the_selection_and_cleared_again(window, qapp):
    panel = window.figure_panel
    window._highlight(PORE, "pore")
    panel.stick_combo.setCurrentIndex(
        _combo_index(panel.stick_combo, "yellow carbons", by_data=False))
    panel.sticks_button.click()
    qapp.processEvents()
    batches = window.viewport.scene.batches
    assert batches[f"{window.view.name}:sidechains"].count > 0
    assert batches[f"{window.view.name}:sidechainbonds"].count > 0
    assert f"{window.view.name}:selection:atoms" not in batches, (
        "the selection spheres would print a spotlight over every stick")
    assert "side chains as sticks" in window.status_label.text()
    panel.unstick_button.click()
    qapp.processEvents()
    assert (f"{window.view.name}:sidechains"
            not in window.viewport.scene.batches)


def test_a_selection_is_labelled_in_the_papers_own_format(window, qapp):
    window._highlight([2494, 2537], "two residues")
    window.figure_panel.label_button.click()
    qapp.processEvents()
    texts = {label.text for group in window.label_store.sets()
             for label in group.labels}
    assert "F2494" in texts and "E2537" in texts
    assert "Phe 2494" not in texts


def test_nothing_selected_asks_for_a_selection_instead_of_acting(window,
                                                                 qapp):
    window._clear_ghost()
    window._highlight([], "")
    window.figure_panel.ghost_button.click()
    qapp.processEvents()
    assert "select residues first" in window.status_label.text()
    assert window.view.ghost_residues is None


def test_each_mark_is_added_anchored_to_the_selection(window, qapp):
    panel = window.figure_panel
    window.figure_notes().clear()
    window._highlight(PORE, "pore")
    for kind, text in (("dimension", ""), ("ellipse", ""), ("box", "pore"),
                       ("curve", ""), ("arrow", ""), ("text", "gate"),
                       ("caption", "a"), ("rotation", "180\u00b0"),
                       ("colourbar", "")):
        panel.kind_combo.setCurrentIndex(_combo_index(panel.kind_combo, kind))
        panel.text_edit.setText(text)
        panel.add_button.click()
        qapp.processEvents()
    notes = window.figure_notes().all()
    assert len(notes) == 9, [n.kind for n in notes]
    assert panel.note_list.count() == 9
    assert len(window.viewport.figure_annotations) == 9
    bar = [n for n in notes if n.kind == "Dimension"][0]
    assert bar.measured() > 1.0
    panel.clear_button.click()
    qapp.processEvents()
    assert window.figure_notes().all() == []
    assert window.viewport.figure_annotations == []


def test_the_paper_colours_name_their_source_and_come_off_again(window,
                                                                qapp):
    panel = window.figure_panel
    panel.paper_button.click()
    qapp.processEvents()
    assert window.view.color_override is not None
    status = window.status_label.text()
    assert "Saotome" in status and "domains.json" in status
    window._clear_paper_colours()
    qapp.processEvents()
    assert window.view.color_override is None


def test_out_and_in_are_placed_on_the_fitted_bilayer(window, qapp):
    window.figure_notes().clear()
    window.figure_panel.membrane_button.click()
    qapp.processEvents()
    texts = {n.text for n in window.figure_notes().all()}
    assert texts == {"Out", "In"}
    assert "A apart" in window.status_label.text()


def test_a_domain_is_named_as_the_annotation_names_it(window, qapp):
    panel = window.figure_panel
    window.figure_notes().clear()
    panel.domain_combo.setCurrentIndex(_combo_index(panel.domain_combo, "ctd"))
    panel.domain_button.click()
    qapp.processEvents()
    notes = window.figure_notes().all()
    assert len(notes) == 1
    assert "CTD" in notes[0].text and "Ctd" not in notes[0].text


def test_a_session_brings_the_whole_panel_back(window, qapp):
    window.figure_notes().clear()
    window._highlight(PORE, "pore")
    window.figure_panel.ghost_button.click()
    window.figure_panel.sticks_button.click()
    window.figure_panel.kind_combo.setCurrentIndex(
        _combo_index(window.figure_panel.kind_combo, "ellipse"))
    window.figure_panel.add_button.click()
    qapp.processEvents()
    session = window.session._capture()
    assert session.ghost_residues and session.sidechain_residues
    window._clear_ghost()
    window._clear_sidechains()
    window._clear_figure_notes()
    qapp.processEvents()
    window._restore_figure(session)
    qapp.processEvents()
    assert sorted(window.view.ghost_residues) == sorted(PORE)
    assert sorted(window.view.sidechain_residues) == sorted(PORE)
    assert [n.kind for n in window.figure_notes().all()] == ["EllipseNote"]


def test_the_panel_is_reachable_from_the_feature_map():
    from piezo1.ui.feature_map import FEATURES

    row = [f for f in FEATURES if f.key == "annotate.figure"]
    assert len(row) == 1
    assert "F2494" in row[0].summary


def test_the_panel_builds_on_its_own(qapp):
    panel = FigurePanel()
    assert panel.kind_combo.count() == 9
    assert panel.colour_combo.itemText(0) == "Black"
