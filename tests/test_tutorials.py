"""The short tutorials: content rules, and the tour measurements they rely on.

Qt-free. What the window does with a step is in ``test_ui_tutorials.py``.
"""

import re
from types import SimpleNamespace

import numpy as np

from piezo1.parameters import PARAMETERS
from piezo1.tour import TOUR, step_by_key
from piezo1.tutorials import SHOWS, TUTORIALS, tutorial_by_key


#: The hand-written tutorials: short, every step naming its structure. The
#: paper walk-throughs are generated from piezo1.papers and are a different
#: shape — as long as the paper has figures — so they have their own tests.
SHORT = [t for t in TUTORIALS
         if t.key != "mechanism" and not t.key.startswith("paper:")]
WALKS = [t for t in TUTORIALS if t.key.startswith("paper:")]


def test_the_introduction_comes_first_and_the_full_tour_is_kept():
    keys = [t.key for t in TUTORIALS]
    assert keys[:11] == ["meet", "viewer", "basics", "sites", "alphafold",
                         "paper", "halotag", "variant", "physiology", "uses",
                         "mechanism"]
    assert all(k.startswith("paper:") for k in keys[11:])
    assert keys[11:], "the paper walk-throughs are not registered"
    assert tutorial_by_key("mechanism").steps is TOUR
    assert tutorial_by_key("nothing") is None


def test_short_tutorials_are_short_and_say_what_to_try():
    for tutorial in SHORT:
        assert tutorial.title and tutorial.summary
        # Ten rather than nine since "Learn the viewer", which is one
        # chapter per control rather than one step per idea about PIEZO1.
        assert 3 <= len(tutorial.steps) <= 10, tutorial.key
        keys = [s.key for s in tutorial.steps]
        assert len(set(keys)) == len(keys)
        for step in tutorial.steps:
            words = len(re.sub(r"<[^>]+>", " ", step.body).split())
            assert words <= 90, f"{tutorial.key}/{step.key}: {words} words"
            assert step.try_this, f"{step.key} gives the reader nothing to do"
            assert set(step.show) <= set(SHOWS), step.key


def test_every_short_step_names_its_structure():
    """A step opened out of order must not describe whatever was on screen."""
    for tutorial in SHORT + WALKS:
        for step in tutorial.steps:
            assert step.structure, f"{tutorial.key}/{step.key}"


def test_short_tutorial_measurements_degrade_and_cites_exist():
    for tutorial in SHORT + WALKS:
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


def test_a_step_that_reports_a_number_measures_it_on_the_deposited_entry():
    """Filling changes the answer, so a measured step must not be filled.

    On 11ZC the pore bottleneck reads 3.30 Å as deposited and 1.95 Å once the
    prediction is spliced in — a step quoting the second under prose written
    for the first would be wrong on screen, in front of a room.
    """
    for tutorial in TUTORIALS[:-1]:
        for step in tutorial.steps:
            if step.fill and step.fill != "none":
                assert step.run == "" or tutorial.key == "alphafold", (
                    f"{tutorial.key}/{step.key} measures on a filled model")


def test_the_alphafold_steps_name_the_completeness_they_need():
    from piezo1.structure.full_length import FILL_MODES

    modes = {key for key, _label, _tip in FILL_MODES}
    for tutorial in TUTORIALS[:-1]:
        for step in tutorial.steps:
            assert step.fill in modes or step.fill == "", step.key


def test_a_step_that_reports_a_number_measures_it_on_the_deposited_entry():
    """Filling changes the answer, so a measured step must not be filled.

    On 11ZC the pore bottleneck reads 3.30 Å as deposited and 1.95 Å once the
    prediction is spliced in — a step quoting the second under prose written
    for the first would be wrong on screen, in front of a room.
    """
    for tutorial in TUTORIALS[:-1]:
        for step in tutorial.steps:
            if step.fill and step.fill != "none" and tutorial.key != "alphafold":
                assert not step.run, (
                    f"{tutorial.key}/{step.key} measures on a filled model")


def test_every_step_names_a_completeness_the_builder_knows():
    from piezo1.structure.full_length import FILL_MODES

    modes = {key for key, _label, _tip in FILL_MODES}
    for tutorial in TUTORIALS[:-1]:
        for step in tutorial.steps:
            assert step.fill in modes or step.fill == "", step.key
