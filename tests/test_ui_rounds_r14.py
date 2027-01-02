"""Defects found by pressing the real window's controls, one function at a time.

Each test here failed before the change it guards. They share one shape: a
control that did what its own code said, and left something on screen
disagreeing with it — a ticked box with nothing drawn, a chooser showing a
surface that was not the one drawn, a panel whose right-hand edge could not be
reached.
"""

from __future__ import annotations

import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

moderngl = pytest.importorskip("moderngl")
pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtTest import QTest  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import STRUCTURE_DIR, RenderSettings  # noqa: E402
from piezo1.render.representation_types import ColorBy, Style  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture(scope="module")
def window(app):
    if not (STRUCTURE_DIR / "8YEZ.cif").exists():
        pytest.skip("no structures downloaded; run python -m piezo1.io.fetch")
    from piezo1.render.scene import Scene
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.resize(1436, 861)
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
    yield win
    _until(app, lambda: win.analysis._thread is None
           and getattr(win, "_surface_thread", None) is None)
    win.close()


def _until(app, test, seconds: float = 120.0) -> None:
    deadline = time.time() + seconds
    while not test():
        app.processEvents()
        time.sleep(0.01)
        if time.time() > deadline:                     # pragma: no cover
            pytest.fail("never finished")
    app.processEvents()


def _status(window) -> str:
    return window.status_label.text()


# ------------------------------------------------------ panels fit their dock

def test_every_section_fits_the_panel_it_opens_in(window, app):
    """Structure > Model needed 486 px in a 359 px dock, with no scroll bar."""
    for name, panel in window.group_panels.items():
        window.rail.select(name)
        for title in panel.section_titles():
            for other in panel.section_titles():
                panel.set_open(other, other == title)
            app.processEvents()
            need = panel.widget().minimumSizeHint().width()
            assert need <= panel.viewport().width(), (name, title, need)
    window.rail.select("Structure")


# ---------------------------------------------------------------- framing

def test_the_r_key_frames_the_model_and_not_the_lipids(window, app):
    window._reset_camera()
    camera = window.viewport.scene.camera
    whole = camera.distance
    camera.zoom(0.5)
    QTest.keyClick(window.viewport, Qt.Key.Key_R)
    assert camera.distance == pytest.approx(whole, rel=0.01)


def test_the_plus_key_moves_the_atom_size_slider(window, app):
    slider = window.structure_panel.radius_slider
    slider.setValue(100)
    QTest.keyClick(window.viewport, Qt.Key.Key_Plus)
    assert slider.value() == 115
    assert window.viewport.scene.radius_scale == pytest.approx(1.15)
    slider.setValue(100)


# ------------------------------------------------------------- the surface

def test_a_surface_setting_changed_during_a_build_is_the_one_drawn(window, app):
    """It was refused, and the chooser showed a surface that was not drawn."""
    from dataclasses import replace
    window.view.surface_spec = replace(window.view.surface_spec, grid=3.0)
    window._set_style(Style.SURFACE)
    assert window._surface_thread is not None          # not on the GUI thread
    window._set_surface_field("kind", "vdw")
    _until(app, lambda: window._surface_thread is None)
    assert window.view.surface_is_current()
    assert "vdw" in _status(window)
    # A colour is part of the surface, so it too goes to the worker.
    window._set_color(ColorBy.CHAIN)
    assert window._surface_thread is not None
    _until(app, lambda: window._surface_thread is None)
    window._set_color(ColorBy.DOMAIN)
    window._set_style(Style.CARTOON)
    _until(app, lambda: window._surface_thread is None)
    assert not any("surface" in name for name in window.viewport.scene.batches)


# ------------------------------------------------------- one run at a time

def test_an_analysis_asked_for_during_another_runs_after_it(window, app):
    """Pockets pressed during the pore run stayed ticked and never drew."""
    tick = window.actions_by_label
    tick["Pore surface"].setChecked(True)
    tick["Pockets"].setChecked(True)
    assert "starts when pore finishes" in _status(window)
    _until(app, lambda: window.analysis._thread is None)
    assert window.pore_surface.visible and window.pocket_view.visible
    tick["Pore surface"].setChecked(False)
    tick["Pockets"].setChecked(False)


# -------------------------------------------------------- saying why not

def test_own_table_colouring_unticks_itself_with_no_table(window, app):
    action = window.actions_by_label["Colour by my own table"]
    action.setChecked(True)
    assert not action.isChecked()
    assert "open a table first" in _status(window)


@pytest.mark.parametrize("scheme, words", [
    (ColorBy.VALUE, "no computed value"),
    (ColorBy.PROVENANCE, "everything drawn here was measured"),
    (ColorBy.ELEMENT, "follows the C-alphas")])
def test_a_scheme_that_paints_one_colour_says_why(window, app, scheme, words):
    window._set_color(scheme)
    assert words in _status(window)
    window._set_color(ColorBy.DOMAIN)
    assert words not in _status(window)


def test_a_partly_modelled_group_says_how_much_of_it_is_there(window, app):
    window._highlight(range(1388, 1412), "spliced segment")
    assert "of its 24 residues are modelled here" in _status(window)
    window._highlight([2456], "R2456")
    assert "modelled here" not in _status(window)
    window._highlight([], "")


# ----------------------------------------------------- lists, undo and groups

def _click_row(view, row):
    item = view.item(row)
    view.scrollToItem(item)
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                     pos=view.visualItemRect(item).center())


def test_the_same_domain_can_be_chosen_again_after_clearing(window, app):
    window.rail.select("Annotate")
    panel = window.group_panels["Annotate"]
    panel.set_open("Domains", True)
    app.processEvents()
    rows = window.annotation_panel.domain_list
    _click_row(rows, 7)
    chosen = list(window.selected_residues)
    assert chosen
    window._highlight([], "")
    _click_row(rows, 7)
    assert window.selected_residues == chosen


def test_undo_reaches_the_labels_panel_as_well_as_the_view(window, app):
    window._highlight([2456], "R2456")
    panel = window.label_panel
    panel.clear_set()
    panel.add_from_selection()
    before = panel.label_list.count()
    panel.remove_selected()
    assert panel.label_list.count() == before - 1
    window.undo.undo()
    assert panel.label_list.count() == before
    panel.clear_set()


def test_keeping_a_group_uncovers_it(window, app):
    """The selection is drawn on top, so restyling the group showed nothing."""
    window._highlight([2456], "R2456")
    window.selection_panel.keep_current()
    assert window.selected_residues == []
    assert "kept 1 residue as" in _status(window)
    window.selection_groups.groups.clear()
    window.selection_groups.redraw()


# ------------------------------------------------------------------ figures

def test_a_colour_scheme_replaces_the_paper_colours(window, app):
    """Painted over every scheme, they left Colour by changing nothing."""
    window._paper_colours()
    painted = window.view.atom_colors().copy()
    window._set_color(ColorBy.CHAIN)
    assert abs(window.view.atom_colors() - painted).max() > 0.1
    window._set_color(ColorBy.DOMAIN)


def test_leaving_figure_mode_puts_back_the_readers_own_page(window, app):
    window._set_background("black")
    window._set_style(Style.TUBE)
    window._figure_mode(True)
    assert window._current_style() is Style.CARTOON     # the chooser follows
    window._figure_mode(False)
    assert window.background_key() == "black"
    assert window.view.style is Style.TUBE
    window._set_background("midnight")
    window._set_style(Style.CARTOON)


def test_figure_marks_are_named_in_words(window, app):
    from piezo1.ui.figure_annotations import CLASSES, KIND_NAMES
    assert {c.__name__ for c in CLASSES.values()} <= set(KIND_NAMES)


def test_the_fade_slider_follows_the_right_click_menu(window, app):
    window.selection_groups.set_rest_opacity(0.3)
    assert window.selection_panel.ghost_slider.value() == 30
    window.selection_groups.set_rest_opacity(1.0)


# ------------------------------------------------------- reports and windows

def test_a_second_report_runs_when_the_first_is_done(app):
    import time

    from piezo1.ui.registry_worker import RegistryRunner

    class Win:
        structure = object()
        said: list = []

        def _set_status(self, text):
            self.said.append(text)

    runner, done = RegistryRunner(Win()), []
    for key in ("first", "second", "second"):
        runner.start(key, key.title(), lambda: time.sleep(0.1) or {"v": 1},
                     lambda k, t, d: done.append(k))
    end = time.time() + 10
    while (runner.busy or runner._waiting) and time.time() < end:
        app.processEvents()
        time.sleep(0.01)
    assert done == ["first", "second"]


def test_a_refused_comparison_does_not_keep_the_last_ones_rows(window, app):
    window._show_sequences()
    seq = window._sequence_window
    seq._run_comparison()
    assert seq.diff_table.rowCount() > 0
    seq.method_combo.setCurrentIndex(seq.method_combo.findData("positional"))
    seq._run_comparison()
    assert "shared numbering" in seq.compare_summary.text()
    assert seq.diff_table.rowCount() == 0
    seq.close()


def test_the_full_length_report_quotes_no_other_entrys_numbers():
    from piezo1.ui import tabular_analyses as t
    import inspect
    assert "75 A" not in inspect.getsource(t)


def test_closing_waits_for_a_surface_being_built(window, app):
    window._set_style(Style.SURFACE)
    window._stop_surface()
    thread = window._surface_thread
    assert thread is None or not thread.isRunning()
    app.processEvents()
    window._set_style(Style.CARTOON)


def test_the_text_size_reaches_the_panels(window, app):
    """Only the readouts over the view grew; every panel stayed at 12 px."""
    label = window.structure_panel.detail
    small = label.fontMetrics().height(), window.menuBar().fontMetrics().height()
    window._set_text_scale("1.6")
    app.processEvents()
    try:
        assert label.fontMetrics().height() > 1.4 * small[0]
        assert window.menuBar().fontMetrics().height() > 1.4 * small[1]
    finally:
        window._set_text_scale("1.0")
    app.processEvents()
    assert label.fontMetrics().height() == small[0]


@pytest.mark.parametrize("label", ["Play the simulation", "Next frame",
                                   "Previous frame"])
def test_a_simulation_entry_says_when_none_is_open(window, app, label):
    action = window.actions_by_label[label]
    window._set_status("-")
    action.trigger()
    assert "no simulation is open" in window.status_label.text()
    assert not action.isChecked()


def test_a_flux_setting_chosen_early_says_when_it_applies(window, app):
    window._set_status("-")
    window.ion_flux.set_voltage(-0.5)
    assert "Ion flux animation" in window.status_label.text()
    window.ion_flux.set_voltage(None)


@pytest.mark.parametrize("mode", ["protomer", "aligned"])
def test_the_matched_fit_is_of_all_three_protomers(mode):
    """It searched the chain order, then fitted chain A alone: 12.28 A for a
    pair whose trimers differ by 19.70. Checked against a fit written here."""
    import itertools

    import numpy as np

    from piezo1.core.structure import Structure
    from piezo1.ui.overlay_controller import OverlayWorker

    a, b = (Structure.from_file(STRUCTURE_DIR / f"{p}.cif")
            for p in ("7WLT", "7WLU"))

    def copies(s):
        ca = s.mask_ca()
        tables = [dict(zip(s.res_seq[ca & (s.chain == c)].tolist(),
                           s.xyz[ca & (s.chain == c)].astype(float)))
                  for c in s.chains]
        return [t for t in tables if len(t) > 500]

    both = copies(a), copies(b)
    shared = sorted(set.intersection(*(set(t) for side in both for t in side)))
    left, right = ([np.array([t[r] for r in shared]) for t in side]
                   for side in both)

    def rmsd(order):
        x, y = np.vstack([right[i] for i in order]), np.vstack(left)
        x, y = x - x.mean(0), y - y.mean(0)
        u, _s, vt = np.linalg.svd(x.T @ y)
        turn = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
        return float(np.sqrt(((x @ turn - y) ** 2).sum(1).mean()))

    result = OverlayWorker(a, b, mode)._superpose()
    best = min(rmsd(o) for o in itertools.permutations(range(3)))
    assert result.rmsd == pytest.approx(best, abs=0.01)
    assert result.rmsd_by_label == pytest.approx(rmsd((0, 1, 2)), abs=0.01)
    assert result.reordered


def test_a_trimer_labelled_the_same_way_is_not_called_rematched():
    """8ZU3 fits 8YEZ equally well turned by a third, and was called rematched
    with "387.7 A by chain label"; its labels were right."""
    from piezo1.core.structure import Structure
    from piezo1.ui.overlay_controller import OverlayWorker

    fixed, moving = (Structure.from_file(STRUCTURE_DIR / f"{p}.cif")
                     for p in ("8YEZ", "8ZU3"))
    result = OverlayWorker(fixed, moving, "protomer")._superpose()
    assert not result.reordered
    assert "rematched" not in result.summary()


def test_a_long_measurement_holds_the_process_out_of_app_nap():
    """Minimised, the site ranking received 19.0 s of CPU in 49.5 s against
    24.8 s in 48.2 s with an activity held, and its thread priority fell from
    20 to 4: a two-minute wait is when the reader covers the window."""
    from piezo1.ui import stay_awake

    assert not stay_awake.holding()
    outer, inner = stay_awake.while_working(), stay_awake.while_working()
    assert stay_awake.holding()
    inner()
    assert stay_awake.holding(), "the last worker still runs"
    inner()                                    # released twice, still held
    assert stay_awake.holding()
    outer()
    assert not stay_awake.holding()


@pytest.mark.parametrize("controller,start,stop", [
    ("analyses", "_start", "cleanup"),
    ("drug_sites", "_start", "cleanup"),
    ("overlay", "_start", "cleanup"),
    ("side_by_side", "_start", "cleanup"),
])
def test_every_worker_controller_holds_and_releases_it(controller, start, stop):
    """Each is the one that runs for seconds to minutes off the GUI thread."""
    import inspect

    from piezo1.ui import (analysis_controller, overlay_controller,
                           side_by_side_controller, site_controller)

    module = {"analyses": analysis_controller, "drug_sites": site_controller,
              "overlay": overlay_controller,
              "side_by_side": side_by_side_controller}[controller]
    source = inspect.getsource(module)
    assert "_stay_awake(self)" in source, module.__name__
    assert "_let_sleep(self)" in source, module.__name__


def test_the_multiple_structures_setting_says_which_way_it_went(window):
    """It wrote a setting and nothing else: no status either way, and nothing
    on screen until a second entry is added."""
    window.set_multi_structure(True)
    said = window.status_label.text()
    assert "multiple structures on" in said, said
    window.set_multi_structure(False)
    said = window.status_label.text()
    assert "multiple structures off" in said, said


def test_the_worksheet_shows_all_five_column_headings(window, app):
    """Its last heading, "The viewer measured", was 22 px narrower than its
    text: the column the reader compares their own answer against."""
    from PyQt6.QtGui import QFontMetrics

    from piezo1.investigations import INVESTIGATIONS
    from piezo1.ui.investigation_window import COLUMNS

    window.investigation.open(INVESTIGATIONS[0].key)
    sheet = window.investigation.window
    app.processEvents()
    header = sheet.table.horizontalHeader()
    metrics = QFontMetrics(header.font())
    narrow = [(name, header.sectionSize(i), metrics.horizontalAdvance(name))
              for i, name in enumerate(COLUMNS)
              if header.sectionSize(i) < metrics.horizontalAdvance(name) + 8]
    sheet.close()
    assert not narrow, narrow
