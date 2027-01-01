"""**Every glossary term resolves to something the viewer can show.**

A definition is cheap; the *show me* is what makes it a glossary of this
application rather than of the field. So each term's ``show`` is resolved here
against the thing that would have to exist for it to work — a curated domain or
group for ``match``, a ``ColorBy`` value for ``colour``, a registered control
for ``feature`` — and the drawing toggles, which need a window, are resolved in
``test_ui_glossary.py`` against the real menu bar.

The hover is checked on the text it has to work in: Qt hands the word under the
cursor back split at hyphens and spaces, so "B-factor", "normal mode" and
"residue numbering" are the cases that matter, and they are the cases a word
list alone gets wrong.
"""

from __future__ import annotations

import re

import pytest

from piezo1.core.annotations import load_annotations
from piezo1.glossary import (
    SHOW_KINDS,
    TERMS,
    term_at,
    term_by_word,
    terms_in,
    words,
)
from piezo1.named_residues import residues_matching
from piezo1.ui.feature_map import feature_by_path

#: The terms a reader of this project's own documents meets first. Fewer than
#: these and the glossary is not covering the viewer's own vocabulary.
REQUIRED = ("gate", "pore", "blade", "beam", "dome", "CTD", "cap", "protomer",
            "leaflet", "tension", "conductance", "wetting", "cryo-EM",
            "B-factor", "RMSD", "normal mode", "pLDDT", "SNAP-tag",
            "HaloTag", "residue numbering")


@pytest.fixture(scope="module")
def annotations():
    return load_annotations("human")


def test_every_required_term_is_defined():
    have = {t.word for t in TERMS}
    missing = [word for word in REQUIRED if word not in have]
    assert not missing, missing


def test_every_term_is_one_plain_sentence_with_its_source():
    for term in TERMS:
        assert term.plain.endswith("."), term.word
        # Full stops that end a sentence, not the ones inside 10.2 nm.
        stops = re.findall(r"\.(?:\s|$)", term.plain)
        assert len(stops) == 1, (
            f"{term.word} is more than a sentence: {term.plain}")
        assert 60 <= len(term.plain) <= 420, f"{term.word}: {len(term.plain)}"
        assert len(term.source) > 10, f"{term.word} says where it came from"


def test_no_two_terms_claim_the_same_word():
    spellings = [form for term in TERMS for form in term.spellings()]
    repeated = {s for s in spellings if spellings.count(s) > 1}
    assert not repeated, repeated


def test_every_show_is_one_of_the_four_kinds():
    for term in TERMS:
        assert term.kind in SHOW_KINDS, f"{term.word}: {term.show}"
        assert term.target, f"{term.word} says how but not what"


def test_every_match_term_names_residues_that_are_really_annotated(annotations):
    """A show me that marked nothing would be worse than no show me."""
    for term in TERMS:
        if term.kind != "match":
            continue
        residues = residues_matching(annotations, term.target)
        assert residues, f"{term.word}: nothing is called {term.target!r}"
        assert len(residues) < 1500, (
            f"{term.word} marks {len(residues)} residues, which is most of "
            f"the protein and shows nothing")


def test_every_feature_term_names_a_registered_control():
    for term in TERMS:
        if term.kind == "feature":
            assert feature_by_path(term.target) is not None, (
                f"{term.word} points at {term.target!r}, which no feature "
                f"answers to")


def test_every_colour_term_names_a_colouring_the_renderer_has():
    from piezo1.render.representations import ColorBy

    modes = {c.value for c in ColorBy}
    for term in TERMS:
        if term.kind == "colour":
            assert term.target in modes, f"{term.word}: {term.target}"


def test_a_term_with_a_number_in_it_says_which_structure_or_document():
    """Claim first, then its numbers — and the number's provenance."""
    for term in TERMS:
        if any(ch.isdigit() for ch in term.plain):
            assert term.source, term.word


# ------------------------------------------------------------ the lookup

@pytest.mark.parametrize("typed,expected", [
    ("gate", "gate"), ("gates", "gate"), ("Gate.", "gate"),
    ("blades", "blade"), ("THU", "blade"), ("protomers", "protomer"),
    ("C-terminal domain", "CTD"), ("dewetted", "wetting"),
    ("cryo-em", "cryo-EM"), ("numbering", "residue numbering"),
])
def test_a_word_a_reader_hovers_finds_its_term(typed, expected):
    found = term_by_word(typed)
    assert found is not None, typed
    assert found.word == expected


def test_a_word_nobody_defined_finds_nothing():
    assert term_by_word("propeller") is None
    assert term_by_word("") is None


@pytest.mark.parametrize("phrase,at,expected", [
    ("The B-factor column is refused.", "factor", "B-factor"),
    ("its lowest normal mode overlaps", "mode", "normal mode"),
    ("the residue numbering of the entry", "numbering", "residue numbering"),
    ("a SNAP-tag fusion", "tag", "SNAP-tag"),
])
def test_the_hover_finds_the_whole_term_from_half_a_word(phrase, at, expected):
    """Qt's word-under-cursor breaks at the hyphen and at the space."""
    found = term_at(phrase, phrase.index(at))
    assert found is not None and found.word == expected


def test_the_hover_finds_nothing_between_terms():
    assert term_at("the column is refused", 4) is None


def test_terms_in_prose_are_found_in_the_order_they_appear():
    found = terms_in("The gate lines the pore of each protomer.")
    assert [t.word for t, _s, _e in found] == ["gate", "pore", "protomer"]


def test_a_longer_term_is_not_found_as_its_shorter_half():
    found = terms_in("residue numbering differs between species")
    assert [t.word for t, _s, _e in found] == ["residue numbering"]


def test_the_word_list_covers_plurals_and_alternatives():
    assert {"gate", "gates", "b-factor", "snap tag"} <= set(words())
