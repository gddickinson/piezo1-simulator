"""The candidate drug-site panel and what it draws.

The registry could be read and not looked at: `View -> Pockets` runs the
detector at the registry defaults and its pocket 3 is not row 3. These tests
cover the surface that closes that, and they are mostly about the ways a
picture of a cavity could mislead — the caveat going missing, an unavailable
quantity rendering as a number, a sort that hides the registry's own basis,
and one entry's cavity drawn inside another's lumen.

Offscreen Qt with the real widgets, in the idiom of `test_ui_explore`.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication                       # noqa: E402

from piezo1.ui.site_controller import DrugSiteController        # noqa: E402
from piezo1.ui.site_panel import COLUMNS, SORTS, SitePanel      # noqa: E402


def _row(rank=1, pocket=3, distinct=True, **kw):
    """One payload row, with everything the panel reads present."""
    row = {"rank": rank, "pocket_index": pocket, "distinct_cavity": distinct,
           "same_cavity_as": None if distinct else 1,
           "n_lining": 12, "numbering": "mouse",
           "residues": [2100 + rank, 2101 + rank],
           "volume_A3": 480.0, "shape_score_rank": 78,
           "gate_response_controlled_null_percentile": 65.0,
           "constraint": 0.71, "piezo2_conserved": 0.62,
           "state_volumes_A3": {"7WLT": 480.0, "8IXN": None,
                                "8IXO": 0.0, "7WLU": 210.0},
           "annotation_overlap": ["yoda1_pocket", "lipid:PLX"],
           "site_evidence": "geometric",
           "not_this": f"row {rank} caveat: mechanics inside its null"}
    row.update(kw)
    return row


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
def panel(qapp):
    return SitePanel()


@pytest.fixture(scope="module")
def main_window(qapp):
    from piezo1.ui.main_window import MainWindow

    return MainWindow()


# ------------------------------------------------------- unavailable values

def test_an_unavailable_quantity_is_never_rendered_as_a_number(panel):
    """`None` means not measured. A zero would read as the smallest cavity.

    `drug_sites` is careful that unavailable is None or nan and never zero;
    a table that printed 0 would throw that away at the last step.
    """
    panel.set_rows([_row(volume_A3=None, constraint=None,
                         piezo2_conserved=None, shape_score_rank=None)], "s")
    texts = [panel.table.item(0, j).text() for j in range(len(COLUMNS))]
    assert texts.count("—") == 4, texts
    assert "0" not in [t.strip() for t in texts if t == "0"]


def test_a_zero_volume_state_reads_as_absent_not_unavailable(panel):
    """The distinction `state_volumes_A3` exists to carry."""
    panel.set_rows([_row()], "s")
    panel.table.selectRow(0)
    labels = _labels(panel.states_layout)
    assert any("8IXO: absent" in t for t in labels), labels
    assert any("8IXN: unavailable" in t for t in labels), labels
    assert any("7WLT: 480" in t for t in labels), labels


# -------------------------------------------------------- sorting and basis

def test_the_detector_order_is_the_default_and_is_always_restorable(panel):
    """The registry's order is the detector's because the score lost to it."""
    assert SORTS[0][1] == "rank"
    assert panel.sort_box.currentIndex() == 0
    panel.set_rows([_row(rank=1), _row(rank=2), _row(rank=3)], "s")
    panel.sort_box.setCurrentIndex(1)                       # volume
    panel.sort_box.setCurrentIndex(0)                       # back
    assert [r["rank"] for r in panel._shown] == [1, 2, 3]


def test_an_unavailable_value_sorts_last_whichever_way_the_column_runs(panel):
    """Calibrated both directions: `None` must not become the best row.

    A descending sort on a missing value reads as the largest cavity in the
    table and a user would start there.
    """
    rows = [_row(rank=1, volume_A3=None), _row(rank=2, volume_A3=100.0),
            _row(rank=3, volume_A3=900.0)]
    panel.set_rows(rows, "s")
    panel.sort_box.setCurrentIndex(1)                       # volume, largest
    assert [r["rank"] for r in panel._shown] == [3, 2, 1]

    # The ascending column is where this actually bites. Treating a missing
    # value as 0 puts it last in a descending sort -- harmlessly -- and FIRST
    # in an ascending one, so a row with no shape rank would present itself as
    # the best-scoring cavity in the table. Written against volume alone this
    # test passed with the guard removed.
    index = [s[1] for s in SORTS].index("shape_score_rank")
    assert SORTS[index][2] is False, "shape rank must be the ascending column"
    panel.set_rows([_row(rank=1, shape_score_rank=None),
                    _row(rank=2, shape_score_rank=12),
                    _row(rank=3, shape_score_rank=300)], "s")
    panel.sort_box.setCurrentIndex(index)
    assert [r["rank"] for r in panel._shown] == [2, 3, 1], \
        "an unscored row must not sort above a scored one"


def test_the_distinct_filter_hides_split_rows_and_restores_them(panel):
    """Ten rows are not ten leads; the filter is how you see that."""
    panel.set_rows([_row(rank=1), _row(rank=2, distinct=False)], "s")
    assert panel.table.rowCount() == 2
    panel.distinct_only.setChecked(True)
    assert panel.table.rowCount() == 1
    panel.distinct_only.setChecked(False)
    assert panel.table.rowCount() == 2


def test_a_split_row_says_which_cavity_it_repeats(panel):
    panel.set_rows([_row(rank=2, distinct=False)], "s")
    column = [c[1] for c in COLUMNS].index("distinct_cavity")
    assert panel.table.item(0, column).text() == "= row 1"


# ------------------------------------------------------------- the caveat

def test_selecting_a_row_shows_that_rows_own_caveat(panel):
    """Each row's `not_this` names what is weak about *that* row."""
    panel.set_rows([_row(rank=1), _row(rank=2)], "s")
    panel.table.selectRow(1)
    assert "row 2 caveat" in panel.caveat_label.text()
    panel.table.selectRow(0)
    assert "row 1 caveat" in panel.caveat_label.text()


def test_rebuilding_the_detail_leaves_no_live_widget_behind(panel):
    """A widget in a nested layout survives `takeAt` on the outer one.

    `test_ui_explore` caught exactly this in the Explore panel: the row looked
    rebuilt and the old buttons were still live underneath.
    """
    panel.set_rows([_row(rank=1), _row(rank=2)], "s")
    panel.table.selectRow(0)
    first = panel.states_layout.count()
    panel.table.selectRow(1)
    assert panel.states_layout.count() == first


# -------------------------------------------------- what reaches the screen

class _FakeWindow:
    """Enough window for the controller, with nothing drawn."""

    def __init__(self):
        self.structure = object()
        self.status: list[str] = []
        self.highlighted: tuple = ()
        self.viewport = type("V", (), {"scene": None,
                                       "update": lambda self: None})()
        self.site_panel = None

    def _set_status(self, text):
        self.status.append(text)

    def _highlight(self, residues, label, chains=None):
        self.highlighted = (list(residues), label)


def test_marking_a_row_uses_the_residues_already_in_the_result():
    """Free and exact: no second detector run, so no second ranking."""
    win = _FakeWindow()
    controller = DrugSiteController(win)
    row = _row(rank=4)
    controller.mark_row(row)
    assert win.highlighted[0] == row["residues"]
    assert "4" in win.highlighted[1]


def test_no_row_can_be_marked_without_the_evidence_ceiling_being_said():
    """The ceiling is not a preference and no path may omit it."""
    win = _FakeWindow()
    controller = DrugSiteController(win)
    controller.mark_row(_row())
    assert win.status, "marking said nothing at all"
    assert "not a binding site" in " ".join(win.status).lower() or \
           "geometric" in " ".join(win.status).lower()


def test_the_ceiling_names_the_failed_positive_control():
    """Not a generic hedge: the one proposed site was not recovered."""
    assert "above chance" in DrugSiteController.CEILING


def test_a_result_for_a_structure_no_longer_loaded_is_discarded():
    """`assess` takes minutes — long enough to load another entry.

    A worker cannot be interrupted, so the run is stamped with the structure
    it started on. Without this the user is shown one entry's cavity inside
    another's lumen, which looks exactly like a correct picture.
    """
    win = _FakeWindow()
    controller = DrugSiteController(win)
    controller._for_structure = object()                  # a different entry
    controller._on_finished("sites", {"candidates": [_row()], "summary": "s"})
    assert controller.result is None
    assert "discarded" in " ".join(win.status)


def test_a_result_for_the_loaded_structure_is_applied():
    """The calibration: a guard that dropped everything would pass above."""
    win = _FakeWindow()
    controller = DrugSiteController(win)
    controller._for_structure = win.structure
    controller._on_finished("sites", {"candidates": [_row()], "summary": "s",
                                      "n_rows": 1})
    assert controller.result is not None
    assert len(controller.rows) == 1


def test_loading_another_structure_drops_the_rows_and_the_drawing():
    win = _FakeWindow()
    controller = DrugSiteController(win)
    controller.result = {"candidates": [_row()]}
    controller.row = _row()
    controller.reset()
    assert controller.result is None and controller.row is None
    assert not controller.visible


def test_a_lipid_overlap_is_named_rather_than_highlighted():
    """A resolved lipid is not a curated group, and the overlap is generous."""
    win = _FakeWindow()
    controller = DrugSiteController(win)
    controller.show_annotation("lipid:PLX")
    assert win.highlighted == (), "a lipid was marked as a curated group"
    assert "says nothing about a site" in " ".join(win.status)


# ------------------------------------------------------------- the window

def test_the_panel_is_a_dock_and_the_menu_entry_exists(main_window):
    """Reachable, and the entry says it is not the Pockets overlay."""
    from piezo1.ui.model_actions import find_menu_action

    # Since Round 95 the panel is a section of the Tags & ligands group
    # rather than one of eight docks — the lab's own tag and ligand work kept
    # together instead of scattered through a flat Analysis menu.
    assert "Candidate drug sites" in (
        main_window.group_panels["Tags & ligands"].section_titles())
    action = find_menu_action(main_window, "Candidate drug sites")
    assert action is not None
    tip = action.toolTip()
    assert "not" in tip.lower() and "pockets" in tip.lower()
    assert "2.0" in tip, "the tip must name the default that failed"


def test_the_controller_and_panel_are_wired_to_each_other(main_window):
    main_window.site_panel.set_rows([_row(rank=7)], "s")
    main_window.site_panel.table.selectRow(0)
    assert main_window.drug_sites.row is not None
    assert main_window.drug_sites.row["rank"] == 7


def _labels(layout) -> list[str]:
    """Every label text in a layout, nested layouts included."""
    out: list[str] = []
    for i in range(layout.count()):
        item = layout.itemAt(i)
        widget = item.widget()
        if widget is not None and hasattr(widget, "text"):
            out.append(widget.text())
        child = item.layout()
        if child is not None:
            out.extend(_labels(child))
    return out
