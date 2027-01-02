"""**Handing a project over, on the real window.**

The file format's own guards are in ``test_project_file.py``. What is checked
here is the half that only the running window can answer: that the measured
records really come from the analyses that ran, that the reader's own labels
arrive as notes rather than as measurements, that opening a project puts the
*view* back without writing a stored number into the analysis panel, and that a
file this build cannot read changes nothing at all.

The last of those is the one worth driving rather than reasoning about: a
refusal that has already applied the session is indistinguishable on screen
from a successful load.
"""

from __future__ import annotations

import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox  # noqa: E402

from conftest import wait_until                              # noqa: E402
from piezo1.config import RenderSettings, STRUCTURE_DIR      # noqa: E402
from piezo1.io.project_file import (PROJECT_MARKER, load_project,  # noqa: E402
                                    save_project)

REFERENCE = "7WLT"
OTHER = "8YEZ"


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
    for pdb in (REFERENCE, OTHER):
        if not (STRUCTURE_DIR / f"{pdb}.cif").exists():
            pytest.skip(f"{pdb} not downloaded; run python -m piezo1.io.fetch")
    from piezo1.render.scene import Scene
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.resize(1000, 700)
    win.show()
    app.processEvents()
    try:
        ctx = moderngl.create_standalone_context(require=410)
    except Exception as exc:                           # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")
    scene = Scene(ctx, RenderSettings(samples=1))
    scene.resize(1000, 700)
    win.viewport.scene = scene
    win._on_scene_ready(scene)
    app.processEvents()
    if win.structure is None:
        pytest.skip("no default structure could be loaded")
    win.load_structure(REFERENCE)
    app.processEvents()
    yield win
    for controller in ("analysis", "physics", "overlay", "side_by_side"):
        cleanup = getattr(getattr(win, controller, None), "cleanup", None)
        if cleanup is not None:
            cleanup()
    app.processEvents()
    win.close()


@pytest.fixture
def measured(window, app):
    """A window with a pore profile actually computed on it.

    Function-scoped and re-measured on demand: loading a structure clears the
    analyses, which is exactly what the load-hygiene guard requires, so a
    module-scoped "has been measured" fixture would be true only for the first
    test that used it.
    """
    if window.structure is None or window.record.pdb != REFERENCE:
        window.load_structure(REFERENCE)
        app.processEvents()
    if window.analysis.pore is None:
        window.analysis.compute_pore()
        wait_until(app, lambda: window.analysis.pore is not None,
                   "the pore profile never finished", timeout=300.0)
    return window


# ----------------------------------------------- what the project gathers

def test_the_measured_half_comes_from_the_analyses_that_ran(measured, app):
    project = measured.project.gather()
    keys = {m.key for m in project.measurements}
    assert "pore" in keys, f"the pore profile is not in the record: {keys}"
    pore = next(m for m in project.measurements if m.key == "pore")
    assert pore.structure == REFERENCE
    assert pore.species == "mouse", "7WLT is read in mouse numbering"
    assert pore.values["bottleneck_radius_A"] == pytest.approx(
        float(measured.analysis.pore.bottleneck_radius))
    assert pore.parameters_default is True
    assert pore.measured_at


def test_the_readers_own_labels_arrive_as_notes_not_as_measurements(
        measured, app):
    from piezo1.ui.labels import Label, ResidueAnchor

    measured.label_store.add("mine", Label(
        text="ask Ignasi about this one",
        anchor=ResidueAnchor(res_seq=2456, chain="A")))
    project = measured.project.gather()
    texts = [n.text for n in project.notes]
    assert "ask Ignasi about this one" in texts
    assert all("ask Ignasi" not in str(m.values) for m in project.measurements)
    about = next(n.about for n in project.notes
                 if n.text == "ask Ignasi about this one")
    assert "2456" in about


def test_the_storyboard_travels_with_the_project(measured, app):
    measured.storyboard.board.views.clear()
    measured.storyboard_panel.set_caption("the view I want them to see")
    measured.storyboard_panel.add_button.click()
    project = measured.project.gather()
    assert [v.caption for v in project.storyboard.views] == [
        "the view I want them to see"]
    assert "1 saved view(s)" in project.describe()


# ---------------------------------------------------------- the round trip

def test_a_project_written_from_the_window_opens_back_into_it(
        measured, app, tmp_path):
    project = measured.project.gather()
    path = save_project(project, tmp_path / "handover.json")

    written = json.loads(path.read_text())
    assert PROJECT_MARKER in written
    assert "MEASURED BY THIS APPLICATION" in written["what_is_what"]["measurements"]
    assert "THE READER'S OWN" in written["what_is_what"]["notes"]

    measured.load_structure(OTHER)
    app.processEvents()
    assert measured.record.pdb == OTHER

    assert measured.project.open_path(path) is True
    app.processEvents()
    assert measured.record.pdb == REFERENCE, (
        "the project's view was not put back")
    assert "project opened" in measured.status_label.text()


def test_opening_a_project_shows_the_records_without_applying_them(
        measured, app, tmp_path):
    """A stored number must never appear as this run's result."""
    project = measured.project.gather()
    stored = next(m for m in project.measurements if m.key == "pore")
    stored.values["bottleneck_radius_A"] = 99.0      # a value no pore has
    path = save_project(project, tmp_path / "tampered.json")

    measured.project.open_path(path)
    app.processEvents()
    assert measured.analysis.pore.bottleneck_radius != pytest.approx(99.0), (
        "a stored measurement was written into the live analysis")

    from PyQt6.QtWidgets import QLabel, QTextEdit

    shown = measured.project._dialog
    assert shown is not None, "the records were not shown at all"
    body = shown.findChild(QTextEdit).toPlainText()
    assert "99" in body, "the record window does not show the stored value"
    assert "what is what" in body
    assert "MEASURED BY THIS APPLICATION" in body
    assert "written by the reader" in body
    said = " ".join(label.text() for label in shown.findChildren(QLabel))
    assert "RECORD of what was computed" in said
    assert "nothing here has been applied to the model" in said
    shown.close()


# ------------------------------------------------------------- refusals

def test_a_session_file_offered_as_a_project_is_refused_and_nothing_changes(
        measured, app, tmp_path, monkeypatch):
    from piezo1.io.session import save_session

    path = save_session(measured.session._capture(), tmp_path / "s.json")
    before = measured.record.pdb
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda *a, **k: None))
    assert measured.project.open_path(path) is False
    assert measured.record.pdb == before
    assert "saved session, not a project" in measured.status_label.text()


def test_a_newer_builds_project_is_refused_and_nothing_changes(
        measured, app, tmp_path, monkeypatch):
    path = tmp_path / "future.json"
    path.write_text(json.dumps({PROJECT_MARKER: 99, "project_format": 99}))
    before = measured.record.pdb
    monkeypatch.setattr(QMessageBox, "warning",
                        staticmethod(lambda *a, **k: None))
    assert measured.project.open_path(path) is False
    assert measured.record.pdb == before
    said = measured.status_label.text()
    assert "newer than this build" in said and "Nothing was loaded" in said


def test_the_save_dialog_lists_both_halves_and_is_cancelable(
        measured, app, monkeypatch):
    """Cancelling the summary writes nothing; the two lists are filled."""
    from piezo1.ui.project_dialog import ProjectSummaryDialog

    project = measured.project.gather()
    dialog = ProjectSummaryDialog(project, measured)
    measured_rows = [dialog.measurements_list.item(i).text()
                     for i in range(dialog.measurements_list.count())]
    reader_rows = [dialog.reader_list.item(i).text()
                   for i in range(dialog.reader_list.count())]
    assert any("pore on 7WLT" in row for row in measured_rows)
    assert any(row.startswith("view 1:") for row in reader_rows)
    assert any(row.startswith("note:") for row in reader_rows)
    dialog.title_edit.setText("For Medha")
    dialog.notes_edit.setPlainText("read the pore row first")
    dialog.apply()
    assert project.title == "For Medha"
    assert [n.text for n in project.notes] == ["read the pore row first"]
    dialog.close()

    # Cancelled: the controller writes no file and says so.
    monkeypatch.setattr(ProjectSummaryDialog, "exec",
                        lambda self: QDialog.DialogCode.Rejected)
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        staticmethod(lambda *a, **k: ("/nowhere/x.json", "")))
    measured.project.save()
    assert "project not saved" in measured.status_label.text()


def test_the_menu_carries_both_project_entries(window):
    for label in ("Save project…", "Open project…"):
        action = window.actions_by_label.get(label)
        assert action is not None, f"{label} is not in the menu bar"
        assert action.toolTip()
        assert action.isEnabled()


# ------------------------------- a label comes back where the reader put it

def test_a_hand_placed_label_survives_a_save_and_an_open(measured, app,
                                                         tmp_path):
    """The point of storing the offset: the reader dragged the text clear of
    the model, and opening the project must not put it back on top."""
    win = measured
    panel = win.label_panel
    win.label_store.clear()
    win.selected_residues = [2496]
    win.selection_chains = ("A",)
    panel.add_from_selection()
    label = win.label_store.get(panel.current_set()).labels[0]
    panel.label_list.setCurrentRow(0)
    panel.dragged(label.key, 85.0, -130.0)
    panel.drag_finished(label.key)
    placed = label.offset
    assert placed == (85.0, -158.0)

    path = tmp_path / "placed.json"
    save_project(win.project.gather(), path)

    win.label_store.clear()
    panel.refresh()
    app.processEvents()
    assert win.label_store.get(panel.current_set()).labels == []

    win.project.open_path(path)
    app.processEvents()
    back = win.label_store.get(panel.current_set()).labels
    assert len(back) == 1, "the label did not come back"
    assert back[0].offset == placed
    assert back[0].text == label.text
    assert back[0].anchor.res_seq == 2496
    assert back[0].anchor.chain == "A"


def test_opening_a_project_does_not_keep_the_old_labels_as_well(
        measured, app, tmp_path):
    """A project is the reader's work, not an addition to whatever was on
    screen: two copies of every label is the other way to get this wrong."""
    win = measured
    panel = win.label_panel
    win.label_store.clear()
    win.selected_residues = [2496]
    win.selection_chains = ("A",)
    panel.add_from_selection()
    path = tmp_path / "one.json"
    save_project(win.project.gather(), path)

    win.selected_residues = [2475]
    panel.add_from_selection()
    assert len(win.label_store.get(panel.current_set()).labels) == 2

    win.project.open_path(path)
    app.processEvents()
    assert len(win.label_store.get(panel.current_set()).labels) == 1
