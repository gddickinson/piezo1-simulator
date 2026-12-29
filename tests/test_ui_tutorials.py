"""Tutorial steps driving a real window.

Three things went wrong when the tour was rehearsed for an audience, and each
has a test here: a highlight outlived its step and was carried, as bare residue
numbers, onto a structure numbered differently; the flattened step showed the
closed pore's number until the new one arrived; and a step's drawings stayed up
after it.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6.QtWidgets")

from test_ui_shell import qapp, window  # noqa: E402,F401

from piezo1.tour import TourStep  # noqa: E402
from piezo1.tutorials import TUTORIALS  # noqa: E402


def _ready(window, pdb="8YEZ"):
    record = window.registry.get(pdb)
    if window.viewport.scene is None or record is None or not record.available:
        pytest.skip(f"needs a GL context and {pdb}")


def test_the_chooser_offers_every_tutorial(window):  # noqa: F811
    panel = window.tour_panel
    assert [panel.chooser.itemText(i) for i in range(panel.chooser.count())] \
        == [t.title for t in TUTORIALS]
    for tutorial in TUTORIALS:
        panel.set_tutorial(tutorial.key)
        assert panel.steps.count() == len(tutorial.steps)
        assert panel.steps.currentRow() == -1, "choosing must not start it"


def test_help_menu_starts_each_tutorial(window):  # noqa: F811
    from piezo1.ui.model_actions import find_menu_action
    for tutorial in TUTORIALS:
        assert find_menu_action(window, tutorial.title) is not None


def test_try_this_is_shown_only_when_there_is_one(window):  # noqa: F811
    panel = window.tour_panel
    panel.show_step(TourStep(key="a", title="a", body="<p>a</p>",
                             try_this="Turn it over."))
    assert "Turn it over." in panel.try_this.text()
    assert not panel.try_this.isHidden()
    panel.show_step(TourStep(key="b", title="b", body="<p>b</p>"))
    assert panel.try_this.isHidden()


def test_larger_text_changes_the_reading_size(window):  # noqa: F811
    panel = window.tour_panel
    panel.set_tutorial("meet")
    panel.larger.setChecked(True)
    big = panel.text_px
    panel.larger.setChecked(False)
    assert big > panel.text_px


def test_a_highlight_does_not_outlive_its_step(window):  # noqa: F811
    _ready(window)
    window.structure_panel.select("8YEZ")
    window._highlight([2456], "from the step before")
    window.tour.apply(TourStep(key="x", title="x", body="<p>x</p>"))
    assert window.selected_residues == []


def test_results_belong_to_the_structure_they_were_measured_on(window):  # noqa: F811
    _ready(window)
    _ready(window, "7WLT")
    window.structure_panel.select("8YEZ")
    window.tour.apply(TourStep(key="d", title="d", body="<p>d</p>", run="dome"))
    first = window.tour.collect()["dome"]
    window.structure_panel.select("7WLT")
    assert "dome" not in window.tour.collect()
    window.tour.apply(TourStep(key="d", title="d", body="<p>d</p>", run="dome"))
    assert window.tour.collect()["dome"] is not first


def test_what_a_step_draws_is_taken_down_after_it(window):  # noqa: F811
    _ready(window)
    window.structure_panel.select("8YEZ")
    step = TourStep(key="t", title="t", body="<p>t</p>", show=("halotag",))
    window.tour.apply(step)
    if not window.fusion.visible:
        pytest.skip("HaloTag coordinates not downloaded")
    assert "fusion" in window.tour.collect()
    window.tour.apply(TourStep(key="x", title="x", body="<p>x</p>"))
    assert not window.fusion.visible


def test_tests_never_touch_the_users_own_settings(window):  # noqa: F811
    assert window.settings.fileName() == os.environ["PIEZO1_SETTINGS"]


def test_the_tutorials_are_offered_once(window):  # noqa: F811
    assert window.settings.value("tutorials/offered", False, type=bool)


def test_a_model_file_step_and_back_to_a_catalogued_entry(window):  # noqa: F811
    """Opening a file leaves the selector naming the old entry, so going back
    to that entry must load it rather than find it already selected."""
    from piezo1.tour import ChainMark
    _ready(window)
    window.structure_panel.select("8YEZ")
    path = str(window.registry.get("8YEZ").path)
    window.tour.apply(TourStep(
        key="m", title="m", body="<p>m</p>", model_file=path,
        marks=(ChainMark((window.structure.chains[0],), (1.0, 0.0, 0.0)),)))
    assert window.record is None
    assert "tutorial:mark0" in window.viewport.scene.batches
    window.tour.apply(TourStep(key="x", title="x", body="<p>x</p>",
                               structure="8YEZ"))
    assert window.record is not None and window.record.pdb == "8YEZ"
    assert "tutorial:mark0" not in window.viewport.scene.batches


def test_every_step_shows_the_structure_it_names(window):  # noqa: F811
    """Around an opened file, the selector and the view can disagree."""
    _ready(window)
    _ready(window, "7WLT")
    window.structure_panel.select("7WLT")
    path = str(window.registry.get("8YEZ").path)
    for wanted in ("file", "8YEZ", "7WLT", "file", "7WLT", "8YEZ"):
        given = ({"model_file": path} if wanted == "file"
                 else {"structure": wanted})
        window.tour.apply(TourStep(key="k", title="k", body="<p>k</p>", **given))
        shown = window.record.pdb if window.record else "file"
        assert shown == wanted
