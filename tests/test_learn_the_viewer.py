"""**Learn the viewer: every chapter names a real control, and the marking can fail.**

Two things are worth checking without a display. The first is the tutorial
itself: ten chapters, each naming the control its question is about as a marker
the feature registry resolves, and between them covering the groups the shipped
tutorials never mentioned — the fifteen-of-seventy-five gap this tutorial was
written for.

The second is the marking, and it is checked the way ``CLAUDE.md`` requires a
checking instrument to be checked: **on answers whose verdict is known**. A
check that says "right" whatever the state is would be worse than none, since
a reader would be told they had done something they had not, so every kind is
given a state that must pass and a state that must fail.

The window's half — that the state these verdicts are read from is the
application's own — is ``test_ui_learn_viewer.py``.
"""

from __future__ import annotations

import re

import pytest

from piezo1.learn_checks import Check, KINDS
from piezo1.tutorials import tutorial_by_key
from piezo1.ui.feature_map import FEATURES, feature_by_path
from piezo1.ui.markers import markers_in, unresolved

VIEWER = tutorial_by_key("viewer")
STEPS = VIEWER.steps


def test_the_tutorial_is_registered_and_is_ten_chapters():
    assert VIEWER is not None, "Learn the viewer is not in the chooser"
    assert VIEWER.title == "Learn the viewer"
    assert len(STEPS) == 10
    assert [s.key for s in STEPS] == [
        "turn", "click", "colour", "measure", "pore", "compare", "draw",
        "figure", "own", "rest"]


def test_every_chapter_asks_something_the_reader_does():
    """A chapter that only narrates cannot tell a reader who followed it."""
    for step in STEPS:
        check = step.check
        assert check is not None, f"{step.key} asks nothing"
        assert check.kind in KINDS, f"{step.key}: {check.kind}"
        assert check.ask.endswith("."), f"{step.key}: the question is a phrase"
        assert len(check.because) > 60, (
            f"{step.key} says whether the answer was right but not why")


def test_no_question_is_answered_by_choosing_from_a_list():
    """Every one of them is answered by an action in the viewer."""
    kinds = {step.check.kind for step in STEPS}
    assert kinds <= {"do", "pick", "read"}
    assert "read" in kinds, "no chapter asks the reader to read a measurement"
    assert "pick" in kinds, "no chapter asks the reader to click a residue"


def test_every_control_a_chapter_names_is_a_registered_feature():
    """The whole point of markers: a direction that cannot go stale."""
    for step in STEPS:
        for field in (step.body, step.try_this, step.check.ask,
                      step.check.where, step.check.because):
            assert not unresolved(field or ""), f"{step.key}: {field[:60]}"


def test_every_question_but_the_camera_names_the_control_that_answers_it():
    named = {s.key: markers_in(s.check.where) for s in STEPS}
    for key, paths in named.items():
        if key == "turn":
            # The camera is the 3-D view itself, which is not a registered
            # control and has no panel section to open.
            assert not paths, "the camera chapter should name no control"
            continue
        assert len(paths) == 1, f"{key} names {paths}"
        assert feature_by_path(paths[0]) is not None, f"{key}: {paths[0]}"


def test_the_tutorial_covers_the_groups_the_others_leave_out():
    """The gap it was written for: 15 of 75 controls named, across 3 groups."""
    prose = " ".join(s.body + s.try_this + s.check.where for s in STEPS)
    groups = {path.split(" ▸ ")[0] for path in markers_in(prose)}
    assert {"Structure", "Annotate", "Measure", "Compare", "Learn"} <= groups
    named = {p for p in markers_in(prose) if feature_by_path(p)}
    assert len(named) >= 12, f"only {len(named)} of {len(FEATURES)} named"


def test_each_chapter_title_says_what_the_chapter_establishes():
    for step in STEPS:
        title = re.sub(r"^\d+ · ", "", step.title)
        assert len(title.split()) >= 6, f"{step.key}: {title!r} is a topic"


# ------------------------------------------------- the marking, calibrated

def test_a_do_question_passes_on_the_state_and_fails_without_it():
    check = next(s.check for s in STEPS if s.key == "colour")
    assert check.verdict({"color_by": "chain"}).ok
    wrong = check.verdict({"color_by": "domain"})
    assert not wrong.ok and "domain" in wrong.why
    assert not check.verdict({}).ok


def test_a_do_question_with_no_expected_value_reads_truth():
    check = next(s.check for s in STEPS if s.key == "draw")
    assert check.verdict({"n_labels": 2}).ok
    assert not check.verdict({"n_labels": 0}).ok


def test_a_pick_question_accepts_the_part_and_refuses_another_residue():
    """The beam is 1305–1370; 2456 is in the C-terminal domain."""
    check = next(s.check for s in STEPS if s.key == "click")
    right = check.verdict({"selected_residues": [1310]})
    assert right.ok and "1310" in right.why
    wrong = check.verdict({"selected_residues": [2456]})
    assert not wrong.ok and "2456" in wrong.why
    assert not check.verdict({"selected_residues": []}).ok


def test_a_read_question_compares_against_the_measurement_on_screen():
    check = next(s.check for s in STEPS if s.key == "pore")
    state = {"pore_bottleneck": 1.02}
    assert check.verdict(state, "1.02").ok
    assert check.verdict(state, "1.1 Å").ok, "typing the unit is allowed"
    missed = check.verdict(state, "2.5")
    assert not missed.ok and "1.02" in missed.why
    assert not check.verdict(state, "wide").ok
    assert not check.verdict({"pore_bottleneck": None}, "1.02").ok


def test_the_read_tolerance_is_narrower_than_the_verdict_it_supports():
    """0.1 Å is inside the water radius the wetting verdict turns on, so a
    reader cannot pass by rounding to the wrong side of it."""
    check = next(s.check for s in STEPS if s.key == "pore")
    assert 0 < check.tolerance <= 0.15


def test_an_unknown_kind_is_refused_rather_than_passed():
    """Calibration: the marker must be able to say no to itself."""
    check = Check(key="x", ask="Do something.", kind="guess", reads="nothing")
    assert not check.verdict({"nothing": True}).ok


def test_a_pick_question_naming_no_real_part_says_so():
    check = Check(key="x", ask="Click it.", kind="pick",
                  reads="selected_residues", expect="the left-hand bit")
    assert not check.verdict({"selected_residues": [1]}).ok


@pytest.mark.parametrize("step", STEPS, ids=[s.key for s in STEPS])
def test_each_chapter_loads_a_structure_and_is_readable_alone(step):
    assert step.structure, f"{step.key} would describe whatever was on screen"
    assert step.try_this, f"{step.key} gives the reader nothing to do"
