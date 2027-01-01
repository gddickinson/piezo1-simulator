"""**The physiology tutorial's numbers are computed and its papers are real.**

This is the one tutorial whose subject — what a variant does to a person —
the application cannot measure. That makes two things worth guarding. Every
paper it names has to be a paper the project holds, under the year the
project holds it under, because an invented citation in teaching prose is
read as fact. And every number in it has to come out of the curated set or
the loaded coordinates when the step runs, never out of the prose.
"""

from __future__ import annotations

import json
import re

import pytest

from piezo1.config import RESOURCE_DIR, STRUCTURE_DIR
from piezo1.tutorials import tutorial_by_key
from piezo1.tutorials_physiology import PHYSIOLOGY, SOURCES

CITATION = re.compile(r"\[([^\]]+)\]")


def _references() -> dict:
    path = RESOURCE_DIR / "references.json"
    return {r["key"]: r for r in json.loads(path.read_text())["references"]}


def test_every_paper_the_prose_names_is_one_the_project_holds():
    """An invented citation in a tutorial is read as fact."""
    references = _references()
    for shown, key in SOURCES.items():
        assert key in references, f"{shown} cites {key}, which is not held"


def test_each_citation_shows_the_first_author_and_year_the_reference_gives():
    """"Coste et al. 2010" has to be what references.json says, not a guess."""
    references = _references()
    for shown, key in SOURCES.items():
        entry = references[key]
        first = entry["authors"].split(",")[0].split(" ")[0]
        assert shown == f"{first} et al. {entry['year']}", (
            f"{shown} does not match {key}: "
            f"{entry['authors'][:40]}… {entry['year']}")


def test_no_step_names_a_paper_that_is_not_in_the_map():
    """The map is the list; the prose may not cite around it."""
    for step in PHYSIOLOGY:
        for found in CITATION.findall(step.body):
            for shown in found.split(";"):
                # The prose wraps, so a citation can carry a newline inside it.
                shown = " ".join(shown.split())
                assert shown in SOURCES, (
                    f"{step.key} cites {shown!r}, which is not in SOURCES")


def test_the_tutorial_is_registered_and_every_step_says_what_to_try():
    tutorial = tutorial_by_key("physiology")
    assert tutorial is not None
    assert tutorial.steps is PHYSIOLOGY
    assert len(PHYSIOLOGY) == 7
    for step in PHYSIOLOGY:
        assert step.structure, step.key
        assert step.try_this, step.key
        assert step.measure is not None, f"{step.key} computes nothing"


def test_the_counts_come_from_the_curated_set_and_add_up():
    """27 gain of function and 19 loss of function, 46 in all."""
    from piezo1.analysis.variant_sets import build_analysis_set
    from piezo1.tutorials_physiology import LEVELS, _counts

    entries = build_analysis_set(levels=LEVELS).missense().entries
    gof = sum(1 for v in entries if v.classification == "GoF")
    lof = sum(1 for v in entries if v.classification == "LoF")
    said = _counts({})
    assert f"<b>{len(entries)}</b>" in said
    assert f"<b>{gof}</b>" in said and f"<b>{lof}</b>" in said
    assert gof + lof == len(entries)


def test_no_step_types_a_number_into_its_prose():
    """A measured quantity belongs in the measure function, not the text.

    Years and a round "30 nm" for the blade's length are prose; a decimal,
    a residue number or a count in the body would be a number the reader
    could not re-derive from what is on screen.
    """
    allowed = {s.split()[-1] for s in SOURCES}           # the years
    allowed |= {"1", "2", "30"}                          # "in one sentence", "30 nm"
    for step in PHYSIOLOGY:
        text = re.sub(r"<[^>]+>", " ", step.body)
        text = CITATION.sub(" ", text)
        for number in re.findall(r"\d+(?:\.\d+)?", text):
            assert number in allowed, f"{step.key} types {number} into prose"


@pytest.mark.skipif(not (STRUCTURE_DIR / "7WLT.cif").exists(),
                    reason="7WLT not downloaded; run python -m piezo1.io.fetch")
def test_the_distance_step_measures_against_the_gate_of_the_loaded_entry():
    """The distances are this entry's, and the unresolved ones are counted."""
    from piezo1.core import Structure
    from piezo1.tutorials_physiology import _gate_distance

    structure = Structure.from_file(STRUCTURE_DIR / "7WLT.cif")
    said = _gate_distance({"structure": structure})
    assert "nm</b> from the gate's centre" in said
    assert "resolved in this entry" in said
    assert "not severity" in said


def test_the_measures_say_what_is_missing_rather_than_guessing():
    """Every step called with nothing loaded answers, and answers honestly."""
    from piezo1.tutorials_physiology import _flow, _gate_distance

    assert "load a structure" in _gate_distance({})
    assert "measure the dome" in _flow({})
