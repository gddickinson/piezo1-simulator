"""The Labels section of the Annotate panel.

Labels are made from what the reader has already selected, so the path is
click a residue, press Add, type the name — not type coordinates.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from PyQt6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        try:
            app = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return app


@pytest.fixture
def window(qapp, human_structure):
    """A real structure on the window: without one every anchor resolves
    to None, and a test asserting "nothing is drawn" would pass for the
    wrong reason."""
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    win.structure = human_structure
    yield win
    win.close()


@pytest.fixture
def panel(window):
    return window.label_panel


def test_the_window_has_a_label_store(window):
    from piezo1.ui.labels import LabelStore
    assert isinstance(window.label_store, LabelStore)


def test_the_panel_adds_a_label_on_the_selected_residue(window, panel):
    window.selected_residues = [2496]
    panel.add_from_selection()
    labels = window.label_store.get(panel.current_set()).labels
    assert len(labels) == 1
    assert labels[0].anchor.res_seq == 2496


def test_adding_with_nothing_selected_adds_nothing(window, panel):
    window.selected_residues = []
    panel.add_from_selection()
    assert window.label_store.get(panel.current_set()).labels == []


def test_adding_with_nothing_selected_says_why(window, panel):
    window.selected_residues = []
    panel.add_from_selection()
    assert "select" in panel.status.text().lower()


def test_the_text_box_renames_the_selected_label(window, panel):
    window.selected_residues = [2496]
    panel.add_from_selection()
    panel.label_list.setCurrentRow(0)
    panel.text_edit.setText("pore gate")
    panel.apply_text()
    assert window.label_store.get(panel.current_set()).labels[0].text == \
        "pore gate"


def test_hiding_a_set_stops_it_reaching_the_viewport(window, panel):
    window.selected_residues = [2496]
    panel.add_from_selection()
    window.refresh_labels()
    assert window.viewport.overlay_annotations, "nothing was drawn to hide"
    panel.visible_check.setChecked(False)
    window.refresh_labels()
    assert list(window.viewport.overlay_annotations) == []


def test_showing_it_again_puts_it_back(window, panel):
    window.selected_residues = [2496]
    panel.add_from_selection()
    panel.visible_check.setChecked(False)
    panel.visible_check.setChecked(True)
    window.refresh_labels()
    assert len(window.viewport.overlay_annotations) == 1


def test_clearing_a_set_empties_it(window, panel):
    window.selected_residues = [2496]
    panel.add_from_selection()
    panel.clear_set()
    assert window.label_store.get(panel.current_set()).labels == []


def test_the_style_combo_offers_exactly_the_three_styles(panel):
    from piezo1.ui.labels import LABEL_STYLES
    offered = [panel.style_combo.itemText(i).lower()
               for i in range(panel.style_combo.count())]
    assert offered == list(LABEL_STYLES)


def test_the_style_combo_sets_the_style_of_a_new_label(window, panel):
    panel.style_combo.setCurrentIndex(
        [panel.style_combo.itemText(i) for i in
         range(panel.style_combo.count())].index("boxed"))
    window.selected_residues = [2496]
    panel.add_from_selection()
    assert window.label_store.get(panel.current_set()).labels[0].style == \
        "boxed"


def test_a_label_defaults_to_naming_its_residue(window, panel):
    window.selected_residues = [2496]
    panel.add_from_selection()
    text = window.label_store.get(panel.current_set()).labels[0].text
    assert "2496" in text


def test_removing_a_label_takes_it_out_of_the_list(window, panel):
    window.selected_residues = [2496]
    panel.add_from_selection()
    panel.label_list.setCurrentRow(0)
    panel.remove_selected()
    assert window.label_store.get(panel.current_set()).labels == []


def test_the_feature_registry_lists_labels_under_annotate():
    from piezo1.ui.feature_map import feature_by_path
    feature = feature_by_path("Annotate \u25b8 Labels")
    assert feature is not None
    assert feature.group == "Annotate"
