"""More defects found by driving the viewer: what it draws, says and waits for.

Companion to ``test_ui_review_fixes.py``; split from it at the project's
500-line limit.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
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


# ------------------------------------------------- a close-up stays close

def test_a_spread_selection_is_never_framed_further_out_than_the_model(qapp):
    """Ghosted close-ups zoomed *out*: the protein 40 px across.

    ``GHOSTED_MARGIN`` of 9 pulls the camera back to nine times the extent of
    what the step highlights, which is right for three side chains and wrong
    for twenty positions spread over all three blades.
    """
    import numpy as np

    from piezo1.render.camera import Camera
    from piezo1.ui.tour_controller import GHOSTED_MARGIN, WHOLE_MODEL_MARGIN

    rng = np.random.default_rng(0)
    model = rng.normal(scale=60.0, size=(4000, 3))
    spread = model[::40]                      # a site in every blade

    camera = Camera()
    camera.frame(spread, margin=GHOSTED_MARGIN)
    naive = float(camera.distance)
    camera.frame(model, margin=WHOLE_MODEL_MARGIN)
    whole = float(camera.distance)
    assert naive > whole                      # the defect, in numbers

    class Fake:
        pass

    from piezo1.ui.tour_controller import TourController

    controller = TourController.__new__(TourController)
    win = Fake()
    win.structure = Fake()
    win.structure.xyz = model
    win.viewport = Fake()
    win.viewport.scene = Fake()
    win.viewport.scene.camera = camera
    win.viewport.update = lambda: None
    controller.win = win
    controller._ghosting = lambda _step: True
    mask = np.zeros(len(model), bool)
    mask[::40] = True
    controller._frame(mask, Fake())
    assert float(camera.distance) <= whole + 1e-6


# ------------------------------------------------ toggles tell the truth

def test_every_drawing_toggle_has_something_to_say_when_it_is_turned_off():
    """Switching a display off left the sentence describing it on screen."""
    from piezo1.ui.feature_map import FEATURES
    from piezo1.ui.overlay_state import OFF_MESSAGES

    labels = {f.menu_label.replace("&", "").rstrip("…") for f in FEATURES}
    unknown = [label for label in OFF_MESSAGES
               if label not in labels
               and label not in {"Show modelled tags", "Show tag structure",
                                 "Show density as wire mesh"}]
    assert not unknown, unknown


def test_an_off_message_is_not_written_over_a_controller_that_spoke(qapp):
    from PyQt6.QtGui import QAction

    from piezo1.ui.overlay_state import install_off_messages

    class Win:
        def __init__(self):
            self.said = []
            self.actions_by_label = {}

        def _set_status(self, text):
            self.said.append(text)

    win = Win()
    action = QAction("Contacts")
    action.setCheckable(True)
    action.setChecked(True)
    win.actions_by_label["Contacts"] = action
    install_off_messages(win)
    action.setChecked(False)
    assert win.said == ["contacts off — none are drawn"]


def test_a_refusal_puts_the_tick_back(qapp):
    """A ticked menu entry asserting a display the viewport does not hold."""
    from PyQt6.QtGui import QAction

    from piezo1.ui.overlay_state import refuse

    class Win:
        def __init__(self):
            self.said = []
            self.actions_by_label = {}

        def _set_status(self, text):
            self.said.append(text)

    win = Win()
    action = QAction("Calcium nanodomain")
    action.setCheckable(True)
    action.setChecked(True)
    win.actions_by_label["Calcium nanodomain"] = action
    refuse(win, "Calcium nanodomain", "no current, so nothing is drawn")
    assert not action.isChecked()
    assert win.said == ["no current, so nothing is drawn"]


# -------------------------------------- the long analyses leave the GUI free

def test_a_registry_analysis_runs_off_the_gui_thread(qapp):
    """The family comparison blocked the window for 51 s."""
    import threading
    import time

    from piezo1.ui.registry_worker import RegistryRunner

    class Win:
        def __init__(self):
            self.said = []
            self.structure = object()

        def _set_status(self, text):
            self.said.append(text)

    win = Win()
    runner = RegistryRunner(win)
    where = {}
    done = []

    def slow():
        where["thread"] = threading.current_thread().name
        time.sleep(0.2)
        return {"value": 1}

    assert runner.start("slow", "Slow", slow,
                        lambda k, t, d: done.append((k, t, d)))
    # The GUI thread is free while it runs: this loop is the proof.
    deadline = time.time() + 10
    while not done and time.time() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    assert done == [("slow", "Slow", {"value": 1})]
    assert where["thread"] != threading.main_thread().name


def test_a_result_for_an_entry_that_has_changed_is_dropped(qapp):
    import time

    from piezo1.ui.registry_worker import RegistryRunner

    class Win:
        def __init__(self):
            self.said = []
            self.structure = object()

        def _set_status(self, text):
            self.said.append(text)

    win = Win()
    runner = RegistryRunner(win)
    shown = []
    runner.start("slow", "Slow", lambda: {"v": 1},
                 lambda *a: shown.append(a))
    win.structure = object()                       # the reader loads another
    deadline = time.time() + 10
    while runner.busy and time.time() < deadline:
        qapp.processEvents()
        time.sleep(0.01)
    assert shown == []
    assert "discarded" in win.said[-1]


def test_an_analysis_that_returned_an_error_is_not_reported_as_done():
    """piezo3 showed "not downloaded; run …" as a table, and said "done"."""
    from piezo1.ui.tabular_analyses import _problems

    assert _problems({"piezo3": {"error": "model not downloaded"}}) == [
        "could not be computed — model not downloaded"]
    assert _problems({"bottleneck_A": 0.93}) == []


# ------------------------------------------------------- what a step marks

def test_the_gain_of_function_figure_marks_the_positions_it_counts():
    """Saotome Figure 5a said "marked in gold" and marked nothing."""
    from piezo1.papers.saotome2018 import SAOTOME2018
    from piezo1.papers.saotome2018_measures import gain_of_function_positions

    figure = SAOTOME2018.figure("5a")
    assert figure.scene.highlight
    assert tuple(figure.scene.highlight) == gain_of_function_positions()


def test_the_review_figure_counts_measured_residues_not_predicted_ones():
    """It reported 2,385 "residues modelled" on an AlphaFold-filled model.

    8YEZ deposits 1,279 residues per copy; the step loads it filled, so the
    count it read off the model on screen was mostly prediction, and the same
    sentence then said the distal blade is not in the entry.
    """
    import numpy as np
    import pytest as _pytest

    from piezo1.io.registry import load_registry
    from piezo1.papers.wu2026_measures import architecture
    from piezo1.structure.full_length import build_full_length

    record = load_registry().get("8YEZ")
    if record is None or not record.available:
        _pytest.skip("8YEZ is not downloaded")
    from piezo1.core.structure import Structure

    deposited = Structure.from_file(record.path)
    chain = sorted(deposited.chains)[0]
    measured = int((deposited.mask_ca()
                    & (deposited.chain == chain)).sum())
    try:
        filled = build_full_length(deposited)
    except Exception as exc:                            # no prediction here
        _pytest.skip(f"no full-length model available: {exc}")
    text = architecture({"structure": filled.structure, "record": record})
    assert f"measures {measured:,}" in text
    assert np.isfinite(measured)


# ----------------------------------------------------------- small things

def test_a_label_is_not_added_twice_to_the_same_residue():
    from piezo1.ui.labels import Label, LabelStore, ResidueAnchor

    store = LabelStore()
    assert store.add("set", Label("E2537", ResidueAnchor(2537)))
    assert not store.add("set", Label("E2537", ResidueAnchor(2537)))
    assert len(store.get("set").labels) == 1


def test_asking_for_a_help_topic_brings_the_guide_forward(qapp):
    from piezo1.ui.help_dialog import HelpDialog

    dialog = HelpDialog()
    dialog.tabs.setCurrentIndex(1)
    dialog.show_topic_named("Getting started")
    assert dialog.tabs.currentIndex() == 0
    assert dialog.topics.currentRow() == 0


def test_the_topology_caption_is_not_markdown(qapp):
    """It drew a literal **human** in the window."""
    import inspect

    from piezo1.ui import topology_window

    assert "**{topology.numbering}**" not in inspect.getsource(topology_window)


def test_the_keyboard_table_shows_no_raw_markers(qapp):
    """The guide's pages render [[menu paths]]; the table drew the brackets."""
    from PyQt6.QtWidgets import QTableWidget

    from piezo1.ui.help_dialog import HelpDialog

    table = HelpDialog().findChildren(QTableWidget)[0]
    for row in range(table.rowCount()):
        assert "[[" not in table.item(row, 1).text()


def test_an_exhibit_note_shows_no_raw_markers(qapp):
    from piezo1.ui.exhibit_panes import note_label

    assert note_label("open [[Annotate ▸ Domains]]").text() == \
        "open Annotate ▸ Domains"


def test_the_record_chart_names_as_many_tests_as_it_draws():
    """It was titled five and drew the three that test this score."""
    from piezo1.analysis.prediction_record import VALIDATION_RECORD
    from piezo1.ui.exhibit_catalogue_family import IMPORTED

    chart = next(e for e in IMPORTED
                 if e.analysis == "prediction_record" and e.kind == "chart")
    assert len(VALIDATION_RECORD) == 3
    assert chart.title.startswith("Three tests")
