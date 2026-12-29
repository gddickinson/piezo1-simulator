"""The short tutorials: content rules, and the tour measurements they rely on.

Qt-free. What the window does with a step is in ``test_ui_tutorials.py``.
"""

import re
from types import SimpleNamespace

import numpy as np

from piezo1.parameters import PARAMETERS
from piezo1.tour import TOUR, step_by_key
from piezo1.tutorials import SHOWS, TUTORIALS, tutorial_by_key


def test_the_introduction_comes_first_and_the_full_tour_is_kept():
    keys = [t.key for t in TUTORIALS]
    assert keys == ["meet", "halotag", "variant", "mechanism"]
    assert tutorial_by_key("mechanism").steps is TOUR
    assert tutorial_by_key("nothing") is None


def test_short_tutorials_are_short_and_say_what_to_try():
    for tutorial in TUTORIALS[:-1]:
        assert tutorial.title and tutorial.summary
        assert 3 <= len(tutorial.steps) <= 8, tutorial.key
        keys = [s.key for s in tutorial.steps]
        assert len(set(keys)) == len(keys)
        for step in tutorial.steps:
            words = len(re.sub(r"<[^>]+>", " ", step.body).split())
            assert words <= 90, f"{tutorial.key}/{step.key}: {words} words"
            assert step.try_this, f"{step.key} gives the reader nothing to do"
            assert set(step.show) <= set(SHOWS), step.key


def test_every_short_step_names_its_structure():
    """A step opened out of order must not describe whatever was on screen."""
    for tutorial in TUTORIALS[:-1]:
        for step in tutorial.steps:
            assert step.structure, f"{tutorial.key}/{step.key}"


def test_short_tutorial_measurements_degrade_and_cites_exist():
    for tutorial in TUTORIALS[:-1]:
        for step in tutorial.steps:
            assert "could not measure" not in step.report({}), step.key
            for key in step.cites:
                assert key in PARAMETERS


def test_the_introduction_ends_on_what_the_viewer_cannot_do():
    last = tutorial_by_key("meet").steps[-1]
    assert last.key == "limits"
    assert "pre-registered tests" in last.report({})


def test_modes_step_reads_symmetry_as_the_array_the_solver_returns():
    """The solver returns a numpy array, whose truth value is ambiguous: the
    step reported a ValueError to the reader instead of a count."""
    modes = SimpleNamespace(n_modes=3, n_sites=9,
                            symmetry=np.array(["E", "E", "A"]))
    text = step_by_key("modes").report({"modes": modes})
    assert "1 symmetric (A)" in text and "2 degenerate (E)" in text
