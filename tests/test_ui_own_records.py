"""The two new controls, driven on a real window rather than called directly.

Calling a controller's method proves the controller works. What it does not
prove is that the menu entry exists, that it reaches that method, that the
result window it opens carries the provenance stamp and the CSV button, or that
a refusal reaches the status bar instead of a traceback — and each of those has
been the actual failure at least once in this project.

The window fixture is ``test_ui_find``'s, standalone GL context and all.
Neither control draws anything, so neither needs a renderer of its own —
``MainWindow.load_structure`` returns without loading when there is no scene,
which is exactly the kind of silent skip this file is here to avoid.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.analysis.variant_report import as_result  # noqa: E402
from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402

ENTRY = "8YEZ"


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
    if not (STRUCTURE_DIR / f"{ENTRY}.cif").exists():
        pytest.skip("no structures downloaded; run python -m piezo1.io.fetch")
    from piezo1.render.scene import Scene
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.resize(1200, 800)
    win.show()
    app.processEvents()
    try:
        ctx = moderngl.create_standalone_context(require=410)
    except Exception as exc:                           # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")
    scene = Scene(ctx, RenderSettings(samples=1))
    scene.resize(1200, 800)
    win.viewport.scene = scene
    win._on_scene_ready(scene)
    app.processEvents()
    if win.structure is None:
        win.load_structure(ENTRY)
        app.processEvents()
    if win.structure is None:
        pytest.skip("no default structure could be loaded")
    yield win
    runner = getattr(win, "_registry_runner", None)
    if runner is not None:
        runner.cleanup()
    for controller in ("analysis", "physics", "overlay"):
        cleanup = getattr(getattr(win, controller, None), "cleanup", None)
        if cleanup is not None:
            cleanup()
    app.processEvents()
    win.close()


def _dialogs(window):
    return [d for d in getattr(window, "_result_dialogs", []) if d.isVisible()]


def _close_dialogs(window):
    for dialog in list(getattr(window, "_result_dialogs", [])):
        dialog.close()
    window._result_dialogs = []


# -------------------------------------------------- the controls are there


def test_both_entries_are_in_their_own_group_menu(window):
    for label in ("My variant list…", "My patch-clamp summary…"):
        assert label in window.actions_by_label, label
        assert window.actions_by_label[label].isEnabled()


def test_each_entry_is_registered_in_the_feature_map():
    from piezo1.ui.feature_map import feature_by_path

    variants = feature_by_path("Annotate ▸ My variant list")
    patch = feature_by_path("Measure ▸ My patch-clamp summary")
    assert variants is not None and variants.group == "Annotate"
    assert patch is not None and patch.group == "Measure"


@pytest.mark.parametrize("phrase", [
    "my variants", "mutation list", "variant report", "hgvs",
    "my recording", "patch clamp", "conductance", "boltzmann", "p50",
])
def test_a_reader_searching_for_them_finds_them(window, phrase):
    from piezo1.ui.find_anything import FindAnything

    box = FindAnything(window)
    try:
        assert box.rows(phrase), f"“{phrase}” found nothing"
    finally:
        box.close()


# ------------------------------------------------------ the variant report


def test_a_pasted_list_opens_a_result_window_with_its_provenance(window):
    _close_dialogs(window)
    assert window.variant_report.run_text("R2456H, M2225R, 2450, E756del")
    dialogs = _dialogs(window)
    assert len(dialogs) == 1
    dialog = dialogs[0]
    assert ENTRY in dialog.provenance and "human numbering" in dialog.provenance
    assert dialog.csv_button.isEnabled()
    assert dialog.windowTitle() == "Your variant list, placed on this entry"
    _close_dialogs(window)


def test_the_window_shows_the_unplaceable_entries_and_their_reasons(window):
    from piezo1.ui.result_dialog import format_result
    from piezo1.analysis.variant_report import as_result

    _close_dialogs(window)
    window.variant_report.run_text("R2456H, E756del, p.Arg2456His")
    shown = "\n".join(format_result(as_result(window.variant_report.report)))
    assert "E756del" in shown and "deletion" in shown
    assert "three-letter HGVS" in shown
    _close_dialogs(window)


def test_the_csv_written_from_the_window_carries_the_numbering(window, tmp_path):
    _close_dialogs(window)
    window.variant_report.run_text("R2456H, 2450, V598M")
    dialog = _dialogs(window)[0]
    path = tmp_path / "variants.csv"
    assert dialog.save_csv(str(path)) == str(path)
    written = path.read_text()
    assert "# numbering: human" in written
    assert f"# structure: {ENTRY}" in written
    assert written.count("human") >= 4, "every row repeats its numbering"
    assert "distance to gate (A)" in written
    _close_dialogs(window)


def test_the_variant_window_draws_the_cohort_and_counts_what_it_cannot(
        window):
    """The Explore button must be live: `test_ui_explore` requires every
    result window to offer an exhibit, and a chart that silently drops the
    unresolved positions would undo the point of the report."""
    from piezo1.ui.exhibit_plots import build_chart

    _close_dialogs(window)
    window.variant_report.run_text("R2456H, 2450, V598M, 1")
    assert _dialogs(window)[0].explore_button.isEnabled()
    chart = build_chart("variant_report_chart",
                        as_result(window.variant_report.report))
    assert not chart.empty
    assert len(chart.series[0].x) == 3, "residue 1 has no distance to draw"
    assert "3 of 4 placed variants are drawn" in chart.note
    assert "1 could not be" in chart.note
    assert chart.references[0].value == 0.0
    assert "2450" in chart.references[0].label
    # The axes are the table's numbers, not re-derived ones.
    rows = as_result(window.variant_report.report)["variants"]
    assert sorted(chart.series[0].x) == sorted(
        r["distance to gate (A)"] for r in rows
        if isinstance(r["distance to gate (A)"], float))
    _close_dialogs(window)


def test_a_cohort_with_nothing_drawable_says_how_many_and_why(window):
    """The control: the chart must be able to come back empty, with a count."""
    from piezo1.ui.exhibit_plots import build_chart

    _close_dialogs(window)
    window.variant_report.run_text("1, 2, E756del")
    chart = build_chart("variant_report_chart",
                        as_result(window.variant_report.report))
    assert chart.empty
    assert "of 2 placed and 1 unplaceable entries" in chart.note
    _close_dialogs(window)


def test_a_loaded_file_reaches_the_same_window(window, tmp_path):
    _close_dialogs(window)
    path = tmp_path / "cohort.csv"
    path.write_text("variant,count\nR2456H,4\nM2225R,1\n")
    assert window.variant_report.run_file(path)
    assert len(_dialogs(window)) == 1
    assert [p.residue for p in window.variant_report.report.placed] == [2225,
                                                                        2456]
    _close_dialogs(window)


def test_an_empty_list_says_so_in_the_status_bar_and_opens_nothing(window):
    _close_dialogs(window)
    assert window.variant_report.run_text("   \n  ") is False
    assert "nothing to place" in window.status_label.text()
    assert not _dialogs(window)


def test_an_unreadable_file_is_reported_rather_than_raised(window, tmp_path,
                                                           monkeypatch):
    from PyQt6.QtWidgets import QMessageBox

    _close_dialogs(window)
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda *a, **k: None))
    path = tmp_path / "nothing.csv"
    path.write_text("name,note\nalpha,one\nbeta,two\n")
    assert window.variant_report.run_file(path) is False
    assert "was not read" in window.status_label.text()
    assert not _dialogs(window)


def test_the_dialog_offers_a_box_a_file_button_and_names_the_numbering(window):
    from PyQt6.QtWidgets import QLabel, QPlainTextEdit, QPushButton

    from piezo1.ui.variant_report_controller import VariantListDialog

    dialog = VariantListDialog(window, "human")
    try:
        assert dialog.findChildren(QPlainTextEdit), "nowhere to paste a list"
        labels = {b.text() for b in dialog.findChildren(QPushButton)}
        assert "Open a file…" in labels, labels
        said = " ".join(label.text() for label in dialog.findChildren(QLabel))
        assert "human" in said, "the dialog must name the numbering it reads in"
        assert "unplaceable" in said and "reason" in said
        assert dialog.path == ""
    finally:
        dialog.close()


# -------------------------------------------------------- the patch clamp


def _wait(app, runner, seconds=60.0):
    import time
    end = time.time() + seconds
    while runner.busy and time.time() < end:
        app.processEvents()
        time.sleep(0.02)
    app.processEvents()


def test_an_iv_file_is_fitted_and_shown_beside_the_published_value(
        window, app, tmp_path):
    _close_dialogs(window)
    path = tmp_path / "iv.csv"
    path.write_text("voltage_mV,current_pA\n-80,-2.4\n-40,-1.2\n40,1.2\n"
                    "80,2.4\n")
    assert window.patch_clamp.load(path)
    _wait(app, window._runner())
    dialogs = _dialogs(window)
    assert len(dialogs) == 1
    assert ENTRY in dialogs[0].provenance
    result = window.patch_clamp.result
    assert "+-" in result["summary"] and "n = 4" in result["summary"]
    assert any("combined standard error" in row for row in
               result["comparison"])
    _close_dialogs(window)


def test_the_explore_button_is_live_and_draws_the_fit(window, app, tmp_path):
    from piezo1.ui.exhibit_plots import build_chart
    from piezo1.ui.exhibits import exhibits_for

    _close_dialogs(window)
    path = tmp_path / "po.csv"
    path.write_text("pressure_mmHg,Po\n10,0.03\n20,0.10\n30,0.30\n40,0.62\n"
                    "50,0.86\n60,0.95\n")
    assert window.patch_clamp.load(path)
    _wait(app, window._runner())
    dialog = _dialogs(window)[0]
    assert dialog.explore_button.isEnabled(), (
        "a patch-clamp result must have a chart registered")
    chart = build_chart("patch_fit_chart", window.patch_clamp.result)
    assert not chart.empty
    assert [s.name for s in chart.series][0] == "your points"
    # The labelled marker must sit AT the published midpoint. Handing the
    # widget `value - error` with `high=value + error` drew the line 3 mmHg
    # low while labelling it 36.4 — a picture contradicting its own caption.
    labelled = [r for r in chart.references if r.label]
    assert len(labelled) == 1
    assert labelled[0].value == pytest.approx(36.4)
    assert "36.4 +- 3 mmHg" in labelled[0].label
    edges = sorted(r.value for r in chart.references if not r.label)
    assert edges == pytest.approx([33.4, 39.4])
    assert "TENSION in mN/m" in chart.note
    # One exhibit, so a pressure summary cannot open on an empty I-V chart.
    assert len(exhibits_for("patch_clamp")) == 1
    _close_dialogs(window)


def test_a_two_point_file_reaches_the_window_as_a_refusal(window, app,
                                                          tmp_path):
    _close_dialogs(window)
    path = tmp_path / "two.csv"
    path.write_text("voltage_mV,current_pA\n-40,-1.2\n40,1.2\n")
    assert window.patch_clamp.load(path)
    _wait(app, window._runner())
    result = window.patch_clamp.result
    assert "no slope conductance was fitted" in result["summary"]
    assert "standard error" in result["your fit"]["error"]
    _close_dialogs(window)


def test_an_unlabelled_summary_is_refused_in_the_status_bar(window, tmp_path,
                                                            monkeypatch):
    from PyQt6.QtWidgets import QMessageBox

    _close_dialogs(window)
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda *a, **k: None))
    path = tmp_path / "bare.csv"
    path.write_text("a,b\n-40,-1.2\n-20,-0.6\n20,0.6\n40,1.2\n")
    assert window.patch_clamp.load(path) is False
    assert "was not read" in window.status_label.text()
    assert not _dialogs(window)
