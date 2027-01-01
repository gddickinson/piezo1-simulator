"""Every result window writes its numbers out, with what produced them.

Two things are tested: that a nested result survives the round trip without
losing a value, and that the file says which structure, which numbering and
whether the parameters were the documented defaults — a number in a
spreadsheet with no provenance is how a non-default parameter reaches a paper.
"""

from __future__ import annotations

import csv

from piezo1.ui.result_csv import flatten, provenance_lines, rows_for, write_csv

NESTED = {
    "conductance_ps": 25.4,
    "selectivity": {"curated": {"p_cl_p_na": 0.12}, "uncharged": 0.9},
    "lining": ["F2458", "V2461"],
}

SURVEY = {"n_rows": 2,
          "rows": [{"pdb": "8YEZ", "radius": 1.02, "verdict": "shut"},
                   {"pdb": "11ZC", "radius": 3.41, "verdict": "open"}]}


def test_a_nested_result_keeps_every_value():
    flat = dict(flatten(NESTED))
    assert flat["conductance_ps"] == 25.4
    assert flat["selectivity.curated.p_cl_p_na"] == 0.12
    assert flat["selectivity.uncharged"] == 0.9
    assert flat["lining"] == "F2458, V2461"


def test_a_survey_is_written_as_its_own_table():
    header, rows = rows_for(SURVEY)
    assert header == ["pdb", "radius", "verdict"]
    assert rows[1] == ["11ZC", 3.41, "open"]


def test_anything_else_is_a_two_column_quantity_table():
    header, rows = rows_for(NESTED)
    assert header == ["quantity", "value"]
    assert ["conductance_ps", 25.4] in rows


def test_the_header_states_the_structure_the_numbering_and_the_parameters():
    lines = provenance_lines("Ion permeation", "8YEZ", "human")
    joined = " ".join(lines)
    assert "structure: 8YEZ" in joined
    assert "numbering: human" in joined
    assert "DOCUMENTED DEFAULTS" in joined or "NON-DEFAULT" in joined
    assert len(lines) == 6


def test_a_missing_structure_or_numbering_is_said_rather_than_left_blank():
    joined = " ".join(provenance_lines("Something"))
    assert "unknown structure" in joined and "unstated" in joined


def test_the_written_file_is_readable_as_csv_with_the_header_skipped(tmp_path):
    path = tmp_path / "permeation.csv"
    written = write_csv(path, "Ion permeation", SURVEY, "8YEZ", "human")
    assert written == 2

    text = path.read_text()
    assert text.startswith("# analysis: Ion permeation")
    data = [row for row in csv.reader(
        line for line in text.splitlines() if not line.startswith("#"))]
    assert data[0] == ["pdb", "radius", "verdict"]
    assert data[2] == ["11ZC", "3.41", "open"]
