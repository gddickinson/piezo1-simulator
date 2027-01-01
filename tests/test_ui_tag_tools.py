"""The two tag-planning windows, driven in the real window.

Both are reachable only from the Tags & ligands menu, so the menu entry is
tested beside the window: a control nothing opens is not a control. The
analyses themselves are tested in ``test_tag_sites.py`` and
``test_tag_distance.py``; what is tested here is the part only the window can
get wrong — which residue the box starts at, whether the file the reader picks
is actually read, whether the result reaches a window, and whether the caveat
travels with it.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from conftest import wait_until  # noqa: E402
from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402
from piezo1.ui.feature_map import feature_by_key  # noqa: E402
from piezo1.ui.menu_index import plain, walk_menu  # noqa: E402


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
        pytest.skip("no default structure could be loaded")
    yield win
    for controller in ("analysis", "physics", "overlay"):
        cleanup = getattr(getattr(win, controller, None), "cleanup", None)
        if cleanup is not None:
            cleanup()
    win.close()


def _tags_menu(window):
    for action in window.menuBar().actions():
        menu = action.menu()
        if menu is not None and plain(action.text()) == "Tags & ligands":
            return menu
    raise AssertionError("no Tags & ligands menu on the bar")


def _wait_for_result(app, window, was: int):
    wait_until(app, lambda: len(getattr(window, "_result_dialogs", [])) > was,
               "the result window never arrived", timeout=600.0)
    return window._result_dialogs[-1]


# ------------------------------------------------------------- the menu


def test_both_entries_are_in_the_tags_menu_and_registered(window):
    labels = {plain(a.text()) for a in walk_menu(_tags_menu(window))}
    for key in ("tags.site_planner", "tags.dye_distance"):
        feature = feature_by_key(key)
        assert feature.menu_label in labels, key
        assert feature.menu_label in window.actions_by_label


def test_the_menu_entries_say_what_is_modelled_rather_than_measured(window):
    planner = window.actions_by_label[
        feature_by_key("tags.site_planner").menu_label]
    distance = window.actions_by_label[
        feature_by_key("tags.dye_distance").menu_label]
    assert "MODEL" in planner.statusTip()
    assert "not" in distance.statusTip().lower()
    assert "tuned against" in distance.statusTip()


# ---------------------------------------------------------- the planner


def test_the_planner_window_opens_from_its_menu_entry(window, app):
    window.actions_by_label[
        feature_by_key("tags.site_planner").menu_label].trigger()
    app.processEvents()
    box = window._tag_planner_window
    assert box.isVisible()
    assert box.windowTitle() == "Plan a tag at a residue"
    # The defaults are the registry's, not numbers typed into the widget.
    from piezo1.parameters import PARAMETERS as _P
    # Exactly, not approximately: a box with one decimal would show 17.6 and
    # then measure 17.6, which is not the number the registry holds.
    assert box.radius.value() == pytest.approx(
        _P.value("tagplan.tag_radius_of_gyration"), abs=1e-9)
    assert box.linker.value() == int(_P.value("fusion.linker_residues"))


def test_the_residue_box_starts_at_the_one_residue_already_selected(window, app):
    """Carried across to human numbering, because that is what the box asks
    for and the selection is in the loaded entry's own numbering."""
    window.show_tag_site_planner()
    box = window._tag_planner_window
    numbering = getattr(window.record, "numbering_species", "human")
    if numbering != "human":
        pytest.skip(f"the default entry is in {numbering} numbering")
    window.select_residue_number(2456)
    app.processEvents()
    assert box._selected_residue() == 2456
    window.selected_residues = [2456, 2475]
    assert box._selected_residue() == 2456, (
        "two selected residues is not one site; the box falls back")


def test_measuring_a_site_puts_a_table_up_with_its_caveat(window, app):
    window.show_tag_site_planner()
    box = window._tag_planner_window
    box.residue.setValue(2456)
    was = len(getattr(window, "_result_dialogs", []))
    box.measure.click()
    dialog = _wait_for_result(app, window, was)
    assert "2456" in dialog.windowTitle()
    shown = dialog._data
    assert shown["residue (human numbering)"] == 2456
    assert len(shown["per state"]) >= 2
    assert "PLACEMENT IS A MODEL" in shown["verdict"]
    assert all("entry" in row for row in shown["per state"])


# ------------------------------------------------------- the distances


def test_the_distance_window_reads_a_measured_file_through_the_project_reader(
        window, app, tmp_path):
    window.actions_by_label[
        feature_by_key("tags.dye_distance").menu_label].trigger()
    app.processEvents()
    box = window._dye_distance_window
    assert box.isVisible()
    assert box.measured is None
    assert box.compare.text() == "Expect in every state"

    path = tmp_path / "measured.csv"
    path.write_text("burst,distance_nm\n1,6.0\n2,7.2\n3,6.6\n4,7.0\n")
    assert box.read_measured(path) is True
    # nm in the header, Angstrom on the way out.
    assert list(box.measured) == [60.0, 72.0, 66.0, 70.0]
    assert box.compare.text() == "Compare with the measurement"
    assert "measured.csv" in window.status_label.text()


def test_a_file_that_is_not_a_distance_list_is_refused_in_the_status_bar(
        window, tmp_path):
    window.show_dye_distances()
    box = window._dye_distance_window
    path = tmp_path / "words.csv"
    path.write_text("state,verdict\ncurved,shut\n")
    assert box.read_measured(path) is False
    assert "was not read" in window.status_label.text()


def test_comparing_against_the_measurement_reports_both_sides(window, app,
                                                              tmp_path):
    window.show_dye_distances()
    box = window._dye_distance_window
    path = tmp_path / "measured.csv"
    path.write_text("distance\n" + "\n".join(
        f"{70.0 + 0.5 * i}" for i in range(40)) + "\n")
    assert box.read_measured(path) is True
    box.residue_a.setValue(2456)
    box.residue_b.setValue(2456)
    was = len(getattr(window, "_result_dialogs", []))
    box.compare.click()
    dialog = _wait_for_result(app, window, was)
    shown = dialog._data
    assert shown["pairing"] == "the same residue on two protomers"
    assert shown["expected per state"]
    assert shown["measured against expected"], "no state could be compared"
    for row in shown["measured against expected"]:
        assert 0.0 <= row["overlap_of_histogram_area"] <= 1.0
        assert "median_shift_A" in row and "spread_difference_A" in row
    assert any("not a prediction of a measurement" in line
               for line in shown["what agrees and what does not"])

    # The chart beside the table is drawn from this result and recomputes
    # nothing, so the picture and the overlap above describe one binning.
    from piezo1.ui.exhibit_plots import build_chart

    block = shown["histogram, fraction per bin"]
    entry = shown["expected per state"][0]["entry"]
    assert sum(block[f"{entry} measured"]) == pytest.approx(1.0, abs=1e-3)
    assert sum(block[f"{entry} expected"]) == pytest.approx(1.0, abs=1e-3)

    chart = build_chart("dye_distance_histograms", shown)
    assert not chart.empty
    assert "measured" in [s.name for s in chart.series]
    assert f"{entry} expected" in [s.name for s in chart.series]
    assert "not a prediction" in chart.note

    intervals = build_chart("dye_distance_intervals", shown)
    assert [s.name for s in intervals.series][:2] == [
        "expected 5%", "expected median"]
    assert intervals.references, "the measured median is not drawn"


def test_both_windows_offer_charts_drawn_from_the_result_they_show(
        window, app):
    """The Explore button is wired to real charts, and a planner result with
    no measurable state says so instead of drawing an empty axis."""
    from piezo1.parameters import PARAMETERS as _P
    from piezo1.ui.exhibit_plots import build_chart
    from piezo1.ui.exhibits import exhibits_for

    assert len(exhibits_for("tag_site")) == 2
    assert len(exhibits_for("dye_distance")) == 2

    window.show_tag_site_planner()
    box = window._tag_planner_window
    box.residue.setValue(2456)
    was = len(getattr(window, "_result_dialogs", []))
    box.measure.click()
    shown = _wait_for_result(app, window, was)._data

    volume = build_chart("tag_site_volume", shown)
    assert not volume.empty
    assert len(volume.series[0].y) == shown["states measured"]
    exposure = build_chart("tag_site_exposure", shown)
    assert not exposure.empty
    # The line is the registry's convention, not a literal typed in the plot.
    assert exposure.references[0].value == pytest.approx(
        _P.value("tagplan.exposed_relative_sasa"))

    # A residue no entry models: every bar would be absent, so the panel
    # carries the reason instead of an axis with nothing on it.
    assert build_chart("tag_site_volume", {"per state": []}).empty
