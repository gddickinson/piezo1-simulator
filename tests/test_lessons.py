"""**A lesson file holds references, and opens whole or not at all.**

The failure this guards against is a lesson that opens next year with three of
its five parts silently missing, and a class taught the gap. So every
reference is resolved before a lesson is handed back, and a file naming
something this build does not have is refused with the names in the message.

The second guard is on content: a lesson may not carry a measurement. If a
saved file could hold "bottleneck 1.02 Å", the number would go stale the first
time the pore code changed, and nothing would say so.
"""

from __future__ import annotations

import json

import pytest

from piezo1.lessons import (Item, Lesson, LessonError, available_items,
                            handout, label_for, load_lesson, resolve,
                            save_lesson)


def test_everything_a_lesson_can_hold_resolves_today():
    """The builder's left-hand list is read from the registries, so it must."""
    offered = available_items()
    assert len(offered) > 40
    kinds = {kind for kind, _ref, _label in offered}
    assert kinds == {"tutorial", "chapter", "investigation", "glossary"}
    for kind, ref, label in offered:
        assert label.strip()
        assert resolve(Item(kind=kind, ref=ref)) is not None


def test_a_note_resolves_to_the_teachers_own_words():
    assert resolve(Item("note", note="Ask them why.")) == "Ask them why."


@pytest.mark.parametrize("item,says", [
    (Item("tutorial", "nope"), "no tutorial called"),
    (Item("chapter", "nope/x"), "no tutorial called"),
    (Item("chapter", "meet/nope"), "has no chapter"),
    (Item("investigation", "nope"), "no investigation called"),
    (Item("glossary", "nope"), "not a glossary term"),
    (Item("sandwich", "x"), "is not something a lesson can hold"),
])
def test_a_reference_this_build_lacks_is_named_in_the_refusal(item, says):
    with pytest.raises(LessonError) as raised:
        resolve(item)
    assert says in str(raised.value)


def test_a_saved_lesson_carries_no_measurement(tmp_path):
    """Only kind, ref, note and minutes — the rest comes from the build."""
    lesson = Lesson(title="An hour", items=[
        Item("tutorial", "meet", note="Start here.", minutes=10),
        Item("investigation", "is_it_open", minutes=25)])
    path = save_lesson(tmp_path / "l.json", lesson)
    raw = json.loads(path.read_text())
    assert raw["format"] == "piezo1-lesson" and raw["version"] == 1
    for entry in raw["items"]:
        assert set(entry) == {"kind", "ref", "note", "minutes"}
    # No number from the application anywhere in the file.
    assert "1.02" not in path.read_text()


def test_a_lesson_round_trips(tmp_path):
    lesson = Lesson(title="An hour", author="a teacher",
                    audience="second years",
                    items=[Item("tutorial", "meet", "Start here.", 10),
                           Item("note", note="Homework.", minutes=1)])
    back = load_lesson(save_lesson(tmp_path / "l.json", lesson))
    assert back.title == "An hour" and back.author == "a teacher"
    assert [i.as_dict() for i in back.items] == [i.as_dict()
                                                 for i in lesson.items]
    assert back.minutes == 11


def test_a_lesson_with_one_missing_part_loads_nothing(tmp_path):
    """The whole file is refused: a half-loaded lesson teaches a gap."""
    path = tmp_path / "l.json"
    path.write_text(json.dumps({
        "format": "piezo1-lesson", "version": 1, "title": "Stale",
        "items": [{"kind": "tutorial", "ref": "meet"},
                  {"kind": "investigation", "ref": "gone_in_this_build"}]}))
    with pytest.raises(LessonError) as raised:
        load_lesson(path)
    said = str(raised.value)
    assert "nothing has been loaded" in said
    assert "gone_in_this_build" in said


@pytest.mark.parametrize("raw,says", [
    ({"title": "x"}, "not a PIEZO1 lesson file"),
    ({"format": "piezo1-lesson", "version": 9}, "this build reads 1"),
])
def test_a_file_from_another_format_is_refused_by_name(tmp_path, raw, says):
    path = tmp_path / "l.json"
    path.write_text(json.dumps(raw))
    with pytest.raises(LessonError) as raised:
        load_lesson(path)
    assert says in str(raised.value)


def test_a_file_that_is_not_json_is_refused_without_a_traceback(tmp_path):
    path = tmp_path / "l.json"
    path.write_text("not json at all")
    with pytest.raises(LessonError) as raised:
        load_lesson(path)
    assert "not a readable JSON file" in str(raised.value)


def test_the_handout_gives_the_order_the_notes_and_each_parts_steps():
    lesson = Lesson(title="An hour", audience="second years", items=[
        Item("tutorial", "meet", "Start here.", 10),
        Item("investigation", "is_it_open", "In pairs.", 25),
        Item("glossary", "gate", minutes=2),
        Item("note", note="Homework: read the paper.", minutes=1)])
    text = handout(lesson)
    assert "# An hour" in text and "second years" in text
    assert "38 minutes across 4 parts" in text
    assert "## 1. Meet PIEZO1" in text
    assert "> Start here." in text and "> In pairs." in text
    assert "Homework: read the paper." in text
    # The investigation's own steps are printed, so the sheet can be run
    # from the handout alone.
    from piezo1.investigations import investigation_by_key
    for task in investigation_by_key("is_it_open").tasks:
        assert task.prompt in text
    assert "holds no results of its own" in text


def test_a_missing_part_says_so_in_the_handout_rather_than_vanishing():
    lesson = Lesson(items=[Item("tutorial", "gone")])
    text = handout(lesson)
    assert "MISSING" in text and "gone" in text
    assert "MISSING" in label_for(Item("tutorial", "gone"))
