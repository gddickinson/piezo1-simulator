"""**A worksheet may not answer itself, and may not name a control that is gone.**

Two failures are worth guarding here. A worksheet that filled its own column
from something other than the application's measurement would teach a reader
that numbers arrive from nowhere — so every answer function reads a result the
viewer computed and returns ``None`` when it has not. And a step that sends a
reader to a control that does not exist is the defect the marker registry was
built for, so every task's control resolves there too.
"""

from __future__ import annotations

import pytest

from piezo1.investigations import (INVESTIGATIONS, investigation_by_key,
                                   worksheet_markdown, worksheet_rows)
from piezo1.ui.markers import unresolved


def test_every_task_sends_the_reader_to_a_control_that_exists():
    for investigation in INVESTIGATIONS:
        for task in investigation.tasks:
            assert not unresolved(task.control), (
                f"{investigation.key}/{task.key} names {task.control}")


def test_every_task_says_what_to_do_what_to_record_and_why():
    for investigation in INVESTIGATIONS:
        assert investigation.question.endswith("?")
        assert investigation.aim and investigation.closing
        assert investigation.entries
        keys = [t.key for t in investigation.tasks]
        assert len(set(keys)) == len(keys)
        assert 3 <= len(keys) <= 8, investigation.key
        for task in investigation.tasks:
            assert task.prompt and task.record and task.why, task.key
            assert task.record[0].isupper() or task.record[0].isdigit()


def test_an_empty_sheet_answers_nothing():
    """Nothing is filled before the reader has run anything."""
    for investigation in INVESTIGATIONS:
        rows = worksheet_rows(investigation)
        assert all(row["the viewer's answer"] == "" for row in rows)
        assert all(row["your answer"] == "" for row in rows)


def test_every_answer_refuses_when_the_measurement_has_not_been_run():
    """The viewer's column stays empty rather than guessing."""
    for investigation in INVESTIGATIONS:
        for task in investigation.tasks:
            if task.answer is not None:
                assert task.answer({}) is None, task.key


def test_at_least_one_line_of_each_sheet_is_the_readers_alone():
    """A sheet the application can fill entirely is not an exercise."""
    for investigation in INVESTIGATIONS:
        unanswerable = [t for t in investigation.tasks if t.answer is None]
        assert unanswerable, investigation.key


def test_the_sheet_carries_the_readers_answer_beside_the_viewers():
    investigation = investigation_by_key("is_it_open")
    rows = worksheet_rows(investigation,
                          answers={"radius_closed": (1.02, "A")},
                          mine={"radius_closed": "1.5"})
    first = rows[0]
    assert first["your answer"] == "1.5"
    assert first["the viewer's answer"] == "1.02 A"


def test_the_markdown_sheet_prints_every_step_and_its_blank():
    investigation = investigation_by_key("what_flattening_costs")
    text = worksheet_markdown(investigation)
    for task in investigation.tasks:
        assert task.prompt in text
        assert task.record in text
    assert text.count("_______") == len(investigation.tasks)
    assert investigation.closing in text


def test_a_filled_sheet_shows_the_measurement_instead_of_the_blank():
    investigation = investigation_by_key("what_flattening_costs")
    text = worksheet_markdown(investigation,
                              answers={"depth_curved": (4.9, "nm")},
                              mine={"depth_curved": "5"},
                              structure_name="7WLT")
    assert "The viewer measured: 4.9 nm" in text
    assert "Your answer: 5" in text
    assert "measured on 7WLT" in text


@pytest.mark.parametrize("key,field", [
    ("is_it_open", "pore"), ("what_flattening_costs", "dome"),
    ("what_is_missing", "structure")])
def test_each_investigation_reads_the_result_its_tasks_are_about(key, field):
    """A planted result is read back, so the wiring is not a guess."""
    class _Pore:
        bottleneck_radius = 1.02
        bottleneck_z = -54.7

    class _Dome:
        dome_depth = 49.0
        excess_area = 25600.0
        radius_of_curvature = 94.5

    planted = {"pore": _Pore(), "dome": _Dome(), "structure": None}
    investigation = investigation_by_key(key)
    answered = [t.answer(planted) for t in investigation.tasks
                if t.answer is not None]
    if field == "structure":
        # Both of this one's answers need real coordinates, so with none
        # planted they must refuse rather than return a number.
        assert all(a is None for a in answered)
    else:
        assert any(a is not None for a in answered), key


def test_the_planted_results_come_back_in_the_sheets_own_units():
    class _Dome:
        dome_depth = 49.0          # Angstrom in, nanometres out
        excess_area = 25600.0      # Angstrom^2 in, nm^2 out
        radius_of_curvature = 94.5

    investigation = investigation_by_key("what_flattening_costs")
    answers = {t.key: t.answer({"dome": _Dome()})
               for t in investigation.tasks if t.answer is not None}
    assert answers["depth_curved"] == (4.9, "nm")
    assert answers["excess_curved"] == (256.0, "nm^2")
    assert answers["radius_curved"] == (9.45, "nm")
