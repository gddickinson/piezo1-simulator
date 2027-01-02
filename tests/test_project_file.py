"""The project file: a superset of a session that keeps the halves apart.

Two things are being held to here, both from the module's own docstring.

**The file says which half is which.** A hand-over file's reader is not the
person who wrote it, so the statement has to travel inside the file rather than
in whoever's memory saved it. Every file carries ``what_is_what``, and a
measured record carries the structure and the parameter state it was computed
under.

**It never half-loads.** Every refusal is checked for a reason a reader can act
on — a session mistaken for a project, a storyboard mistaken for a project, a
newer build's file, an unreadable format, a broken record inside an otherwise
valid file — and in each case nothing is returned. A partly applied project
looks exactly like a correct one on screen, which is why these are errors and
not best-effort loads.
"""

from __future__ import annotations

import json

import pytest

from piezo1.io.project_file import (PROJECT_FORMAT, PROJECT_MARKER,
                                    WHAT_IS_WHAT, Measurement, ProjectFile,
                                    ProjectFileError, ReaderFile, ReaderNote,
                                    load_project, save_project)
from piezo1.io.session import Session, save_session
from piezo1.io.storyboard import Storyboard, StoryView, save_storyboard


def _project() -> ProjectFile:
    board = Storyboard(title="Opening the dome", views=[
        StoryView(caption="the closed dome",
                  session=Session(structure="7WLT"))])
    return ProjectFile(
        title="A worked example",
        session=Session(structure="7WLT", species="human", style="cartoon"),
        storyboard=board,
        measurements=[
            Measurement(key="pore", structure="7WLT", species="human",
                        values={"bottleneck_radius_A": 1.02},
                        measured_at="2027-01-01T00:00:00+00:00"),
            Measurement(key="dome", structure="7WLT", species="human",
                        values={"radius_of_curvature_nm": 9.7},
                        parameters_default=False,
                        parameter_overrides={"membrane.kappa": 30.0})],
        notes=[ReaderNote(text="ask Ignasi about the cap", about="residue 2456")],
        files=[ReaderFile(path="/data/my_traces.csv", description="my patches",
                          kind="csv")])


# ----------------------------------------------- the file says what is what

def test_the_file_states_which_half_is_measured_and_which_is_the_readers(tmp_path):
    path = save_project(_project(), tmp_path / "p.json")
    written = json.loads(path.read_text())
    assert written["what_is_what"] == WHAT_IS_WHAT
    assert "MEASURED BY THIS APPLICATION" in written["what_is_what"]["measurements"]
    assert "THE READER'S OWN" in written["what_is_what"]["notes"]
    assert "THE READER'S OWN" in written["what_is_what"]["storyboard"]
    assert written[PROJECT_MARKER] == PROJECT_FORMAT


def test_a_measured_record_carries_its_structure_and_parameter_state():
    project = _project()
    pore, dome = project.measurements
    assert "7WLT" in pore.summary() and "human numbering" in pore.summary()
    assert "NON-DEFAULT PARAMETERS" in dome.summary()
    assert "membrane.kappa" in dome.summary()
    warning = project.provenance_warning()
    assert "1 of 2 measured records" in warning and "dome" in warning


def test_a_project_with_nothing_overridden_warns_about_nothing():
    project = ProjectFile(measurements=[Measurement(key="pore")])
    assert project.provenance_warning() == ""


def test_the_description_counts_both_halves_separately():
    said = _project().describe()
    assert "2 measured record(s)" in said
    assert "1 saved view(s)" in said
    assert "1 note(s)" in said and "1 file reference(s)" in said


# ------------------------------------------------------------ round trip

def test_everything_survives_being_written_and_read(tmp_path):
    path = save_project(_project(), tmp_path / "p.json")
    back = load_project(path)
    assert back.title == "A worked example"
    assert back.session.structure == "7WLT"
    assert [m.key for m in back.measurements] == ["pore", "dome"]
    assert back.measurements[0].values["bottleneck_radius_A"] == 1.02
    assert back.measurements[1].parameters_default is False
    assert back.measurements[1].parameter_overrides == {"membrane.kappa": 30.0}
    assert [n.text for n in back.notes] == ["ask Ignasi about the cap"]
    assert back.files[0].path == "/data/my_traces.csv"
    assert [v.caption for v in back.storyboard.views] == ["the closed dome"]
    assert back.saved_at and back.project_format == PROJECT_FORMAT


def test_a_project_with_no_storyboard_opens_with_an_empty_one(tmp_path):
    path = tmp_path / "p.json"
    path.write_text(json.dumps({PROJECT_MARKER: 1, "project_format": 1,
                                "title": "bare", "session": {}}))
    back = load_project(path)
    assert back.storyboard.views == []
    assert back.measurements == [] and back.notes == []


# -------------------------------------------------------------- refusals

def test_a_session_file_is_named_as_one_rather_than_guessed_at(tmp_path):
    path = save_session(Session(structure="7WLT"), tmp_path / "s.json")
    with pytest.raises(ProjectFileError, match="saved session, not a project"):
        load_project(path)


def test_a_storyboard_file_is_named_as_one(tmp_path):
    path = save_storyboard(Storyboard(views=[]), tmp_path / "b.json")
    with pytest.raises(ProjectFileError, match="storyboard, not a project"):
        load_project(path)


def test_a_file_from_a_newer_build_is_refused_and_says_to_upgrade(tmp_path):
    path = tmp_path / "future.json"
    path.write_text(json.dumps({PROJECT_MARKER: 99, "project_format": 99}))
    with pytest.raises(ProjectFileError) as raised:
        load_project(path)
    assert "newer than this build" in str(raised.value)
    assert "Nothing was loaded" in str(raised.value)


def test_an_older_unreadable_format_is_refused_naming_what_is_readable(tmp_path):
    """Either it works or it refuses; it never applies half of itself."""
    path = tmp_path / "old.json"
    path.write_text(json.dumps({PROJECT_MARKER: 0, "project_format": 0,
                                "session": {"structure": "7WLT"}}))
    with pytest.raises(ProjectFileError) as raised:
        load_project(path)
    assert "cannot be read by this build" in str(raised.value)
    assert "reads 1" in str(raised.value)
    assert "partly applied project" in str(raised.value)


def test_a_broken_record_inside_a_valid_file_refuses_the_whole_file(tmp_path):
    """The half-load this module exists to prevent."""
    path = tmp_path / "p.json"
    path.write_text(json.dumps({
        PROJECT_MARKER: 1, "project_format": 1, "session": {},
        "measurements": [{"key": "pore", "values": {}},
                         {"values": {"no": "key"}}]}))
    with pytest.raises(ProjectFileError, match="must name what was measured"):
        load_project(path)


def test_a_broken_storyboard_inside_a_project_names_where_the_fault_is(tmp_path):
    path = tmp_path / "p.json"
    path.write_text(json.dumps({
        PROJECT_MARKER: 1, "project_format": 1, "session": {},
        "storyboard": {"format_version": 1,
                       "views": [{"caption": "no session"}]}}))
    with pytest.raises(ProjectFileError,
                       match="storyboard inside this project"):
        load_project(path)


def test_an_unreadable_or_missing_file_is_refused(tmp_path):
    broken = tmp_path / "broken.json"
    broken.write_text("{nope")
    with pytest.raises(ProjectFileError, match="not readable JSON"):
        load_project(broken)
    with pytest.raises(ProjectFileError, match="no project file at"):
        load_project(tmp_path / "absent.json")


def test_a_json_array_is_not_a_project(tmp_path):
    path = tmp_path / "list.json"
    path.write_text("[1, 2, 3]")
    with pytest.raises(ProjectFileError, match="JSON object"):
        load_project(path)


# ------------------------------------------ labels, and where they were put

def test_a_label_round_trips_with_the_position_the_reader_gave_it(tmp_path):
    """The whole reason the record exists: a label dragged into the clear
    and saved must come back where it was left."""
    from piezo1.io.project_file import StoredLabel

    path = tmp_path / "p.json"
    save_project(ProjectFile(title="t", labels=[
        StoredLabel(text="the gate", set_name="My labels", res_seq=2476,
                    chain="A", offset=(63.0, -94.0), style="boxed",
                    size=14, colour=(10, 20, 30))]), path)
    back = load_project(path)
    assert len(back.labels) == 1
    saved = back.labels[0]
    assert saved.offset == (63.0, -94.0)
    assert (saved.text, saved.res_seq, saved.chain) == ("the gate", 2476, "A")
    assert (saved.style, saved.size, saved.colour) == ("boxed", 14,
                                                       (10, 20, 30))


def test_a_label_anchored_to_nothing_is_refused(tmp_path):
    from piezo1.io.project_file import StoredLabel

    with pytest.raises(ProjectFileError) as exc:
        StoredLabel.from_dict({"text": "floating"})
    assert "anchored" in str(exc.value)


def test_a_label_offset_that_is_not_two_numbers_is_refused():
    from piezo1.io.project_file import StoredLabel

    with pytest.raises(ProjectFileError) as exc:
        StoredLabel.from_dict({"res_seq": 2476, "offset": [1.0]})
    assert "two numbers" in str(exc.value)


def test_a_format_1_project_loads_with_no_labels(tmp_path):
    """Which is what it meant: that build placed every label itself."""
    path = tmp_path / "old.json"
    path.write_text(json.dumps({PROJECT_MARKER: 1, "project_format": 1,
                                "session": {}, "title": "old"}))
    back = load_project(path)
    assert back.labels == []
    assert back.project_format == 1


def test_the_file_says_what_the_labels_half_is(tmp_path):
    path = tmp_path / "p.json"
    save_project(ProjectFile(title="t"), path)
    written = json.loads(path.read_text())
    assert "labels" in written["what_is_what"]
    assert "READER'S OWN" in written["what_is_what"]["labels"]
