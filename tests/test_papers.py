"""The paper interpreter: every figure accounted for, honestly.

The failure this file is built against is a catalogue that quietly covers the
tractable panels of a paper and omits the rest, leaving a reader to believe
the paper has been reproduced.
"""

import re

import pytest

from piezo1.io.registry import load_registry
from piezo1.papers import (
    PAPERS,
    STATUSES,
    paper_by_key,
    status_counts,
    tutorials,
    walk_through,
)
from piezo1.papers.base import PaperFigure, Scene
from piezo1.render.representations import ColorBy, Style
from piezo1.tutorials import SHOWS


def test_every_paper_is_identified_and_findable():
    assert PAPERS
    for paper in PAPERS:
        assert paper.key and paper.title and paper.authors
        assert paper.doi.startswith("10.")
        assert paper.pmid.isdigit(), paper.key
        assert paper.numbering in ("human", "mouse")
        assert paper_by_key(paper.key) is paper
    assert len({p.key for p in PAPERS}) == len(PAPERS)
    assert paper_by_key("nothing") is None


def test_every_figure_has_a_status_and_a_unique_key():
    for paper in PAPERS:
        keys = [f.key for f in paper.figures]
        assert len(set(keys)) == len(keys), paper.key
        for figure in paper.figures:
            assert figure.status in STATUSES
            assert figure.label and figure.title and figure.shows
            assert sum(status_counts(paper).values()) == len(paper.figures)


def test_a_refusal_says_what_it_would_need():
    """The reason is the deliverable: a refusal without one reads as a gap."""
    for paper in PAPERS:
        for figure in paper.figures:
            if figure.status != "not_recreatable":
                continue
            assert figure.reason, f"{paper.key}/{figure.key}"
            assert figure.needs, f"{paper.key}/{figure.key}"
            assert figure.scene is None


def test_a_refusal_cannot_be_declared_without_a_reason():
    with pytest.raises(ValueError):
        PaperFigure(key="x", label="Figure 1", title="t", shows="s",
                    status="not_recreatable")
    with pytest.raises(ValueError):
        PaperFigure(key="x", label="Figure 1", title="t", shows="s",
                    status="recreated")
    with pytest.raises(ValueError):
        PaperFigure(key="x", label="Figure 1", title="t", shows="s",
                    status="invented", scene=Scene())


def test_every_scene_is_one_the_viewer_can_set_up():
    registry = load_registry()
    styles = {s.value for s in Style}
    colours = {c.value for c in ColorBy}
    for paper in PAPERS:
        for figure in paper.figures:
            scene = figure.scene
            if scene is None:
                continue
            where = f"{paper.key}/{figure.key}"
            assert scene.structure, where
            assert registry.get(scene.structure) is not None, where
            assert not scene.style or scene.style in styles, where
            assert not scene.color_by or scene.color_by in colours, where
            assert set(scene.show) <= set(SHOWS), where
            assert scene.run in ("", "pore", "dome", "modes", "pockets"), where
            for pair in scene.pairs:
                for spec in pair:
                    assert re.fullmatch(r"(\w+/)?\d+:[\w']+", spec), spec


def test_a_paper_states_which_entries_it_deposited():
    registry = load_registry()
    for paper in PAPERS:
        assert paper.entries, paper.key
        for pdb in paper.entries:
            assert registry.get(pdb) is not None, f"{paper.key}: {pdb}"


def test_the_walk_through_skips_refusals_and_keeps_everything_else():
    for paper in PAPERS:
        steps = walk_through(paper)
        shown = [f for f in paper.figures if f.scene is not None]
        assert len(steps) == len(shown)
        assert [s.key for s in steps] == [f.key for f in shown]
        for step in steps:
            assert step.title and step.body
            assert step.structure


def test_each_paper_becomes_a_tutorial_that_names_its_counts():
    for tutorial in tutorials():
        assert tutorial.key.startswith("paper:")
        paper = paper_by_key(tutorial.key.split(":", 1)[1])
        assert paper is not None
        counts = status_counts(paper)
        assert str(counts["recreated"]) in tutorial.summary
        assert str(counts["not_recreatable"]) in tutorial.summary
        assert len(tutorial.steps) == len(walk_through(paper))


def test_an_explanatory_scene_says_it_is_not_a_panel():
    """Our own additions must never read as something the paper published."""
    for paper in PAPERS:
        for figure in paper.figures:
            if figure.status != "explanatory":
                continue
            assert "Not a panel" in figure.shows, f"{paper.key}/{figure.key}"
            assert figure.label == "Added here", figure.key
