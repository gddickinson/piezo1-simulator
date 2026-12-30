"""The paper interpreter driving a real window.

What these pin down is the honesty of the thing: that a refusal is listed
beside the reproductions rather than dropped, that every figure the window
offers to show can actually be set up, and that choosing one reports a number
measured on the structure now on screen rather than a number from the paper.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PyQt6.QtWidgets")

from test_ui_shell import qapp, window  # noqa: E402,F401
from test_ui_tutorials import _settled  # noqa: E402

from piezo1.papers import PAPERS, status_counts, walk_through  # noqa: E402


def _window(window):  # noqa: F811
    window._show_papers()
    return window._paper_window


def test_the_window_lists_every_catalogued_figure(window):  # noqa: F811
    panel = _window(window)
    for index, paper in enumerate(PAPERS):
        panel.chooser.setCurrentIndex(index)
        assert panel.tree.topLevelItemCount() == len(paper.figures)
        labels = [panel.tree.topLevelItem(i).text(0)
                  for i in range(panel.tree.topLevelItemCount())]
        assert labels == [f.label for f in paper.figures]
        assert paper.citation.split("(")[0].strip() in panel.counts.text()


def test_the_refusals_are_shown_not_hidden(window):  # noqa: F811
    """A paper whose untouchable panels are missing reads as reproduced."""
    panel = _window(window)
    for index, paper in enumerate(PAPERS):
        panel.chooser.setCurrentIndex(index)
        counts = status_counts(paper)
        if not counts["not_recreatable"]:
            continue
        rows = [panel.tree.topLevelItem(i)
                for i in range(panel.tree.topLevelItemCount())]
        shown = sum(1 for r in rows if r.text(2) == "needs data we lack")
        assert shown == counts["not_recreatable"]
        assert str(counts["not_recreatable"]) in panel.counts.text()


def test_selecting_a_refusal_says_why_and_offers_nothing_to_show(window):  # noqa: F811,E501
    panel = _window(window)
    for index in range(len(PAPERS)):
        panel.chooser.setCurrentIndex(index)
        for row in range(panel.tree.topLevelItemCount()):
            panel.tree.setCurrentItem(panel.tree.topLevelItem(row))
            figure = panel.figure
            text = panel.detail.toHtml()
            assert figure.title in text
            if figure.status == "not_recreatable":
                assert "Why not" in text and figure.reason[:30] in text
                assert not panel.show_button.isEnabled(), figure.key
            else:
                assert panel.show_button.isEnabled(), figure.key


def test_showing_a_figure_measures_it_on_the_structure(window):  # noqa: F811
    """One recreated figure per paper, end to end: scene up, number out."""
    if window.viewport.scene is None:
        pytest.skip("needs a GL context")
    panel = _window(window)
    for index, paper in enumerate(PAPERS):
        panel.chooser.setCurrentIndex(index)
        figure = next((f for f in paper.figures
                       if f.status == "recreated" and f.measure), None)
        if figure is None:
            continue
        record = window.registry.get(figure.scene.structure)
        if record is None or not record.available:
            pytest.skip(f"needs {figure.scene.structure}")
        window._show_paper_figure(paper.key, figure.key)
        assert window.tour_panel.tutorial.key == f"paper:{paper.key}"
        step = window.tour_panel.current_step()
        assert step.key == figure.key
        _settled(window, step)
        text = window.tour_panel.measurement.text()
        assert text and "could not measure" not in text, f"{figure.key}: {text}"
        assert "to see this number" not in text, figure.key


def test_the_walk_through_button_names_a_registered_tutorial(window):  # noqa: F811,E501
    from piezo1.tutorials import tutorial_by_key
    panel = _window(window)
    seen = []
    panel.walk_chosen.connect(seen.append)
    for index, paper in enumerate(PAPERS):
        panel.chooser.setCurrentIndex(index)
        panel._emit_walk()
        assert seen[-1] == f"paper:{paper.key}"
        tutorial = tutorial_by_key(seen[-1])
        assert tutorial is not None
        assert len(tutorial.steps) == len(walk_through(paper))


def test_every_walk_through_step_reports_a_live_number(window):  # noqa: F811
    """Not one step may fall back to 'load 6B3R to see this number'."""
    if window.viewport.scene is None:
        pytest.skip("needs a GL context")
    for paper in PAPERS:
        for step in walk_through(paper):
            record = window.registry.get(step.structure)
            if record is None or not record.available:
                pytest.skip(f"needs {step.structure}")
            _settled(window, step)
            text = window.tour_panel.measurement.text()
            assert text, f"{paper.key}/{step.key} reports nothing"
            for bad in ("could not measure", "to see this number",
                        "to see these numbers", "load a structure"):
                assert bad not in text, f"{paper.key}/{step.key}: {text}"
