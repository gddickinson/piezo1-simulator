"""Round 1 of the drug-site project: the curated site numbers are checked
against the sequences before anything is built on them.

A residue number that does not carry the amino acid its source states is
either in the wrong numbering or from a different source than the citation
says; both have happened in this project.
"""

from __future__ import annotations

import pytest

from piezo1.core.ligands import load_ligands
from piezo1.core.sequence import (human_sequence, human_to_mouse,
                                  mouse_sequence, mouse_to_human)


@pytest.fixture(scope="module")
def by_key():
    result = load_ligands()
    if not len(result):
        pytest.skip(result.note)
    return {l.key: l for l in result.ligands}


def test_every_curated_site_residue_has_the_expected_wild_type(by_key):
    human, mouse = human_sequence(), mouse_sequence()
    checked = 0
    for lig in by_key.values():
        if not lig.site_residues:
            assert not lig.site_wild_type
            continue
        assert len(lig.site_wild_type) == len(lig.site_residues), lig.key
        seq = human if lig.site_numbering == "human" else mouse
        for resi, expected in zip(lig.site_residues, lig.site_wild_type):
            checked += 1
            assert seq[resi - 1] == expected, (
                f"{lig.name} {lig.site_numbering} {resi}: "
                f"source says {expected}, sequence has {seq[resi - 1]}")
    assert checked >= 5, "the check ran over nothing"


def test_the_wild_type_check_can_fail(by_key):
    """Calibration: the same comparison against the *wrong* numbering must
    disagree, or the check above would pass on any label."""
    yoda1 = by_key["yoda1"]
    wrong = mouse_sequence()
    assert any(wrong[r - 1] != wt
               for r, wt in zip(yoda1.site_residues, yoda1.site_wild_type))


def test_the_yoda1_site_is_botello_smith_converted_not_assumed(by_key):
    """Botello-Smith 2019's tryptophan scan is A1718/A2091/A2094 in MOUSE.
    Through the alignment those are human 1718/2075/2078, which is exactly
    what is curated (and Massa 2026's human list) - so the human label is
    right and the offset is non-constant (2091 -> 2075 but 1718 -> 1718)."""
    yoda1 = by_key["yoda1"]
    assert yoda1.site_numbering == "human"
    assert yoda1.site_citation == "botellosmith2019"
    scan_mouse = (1718, 2091, 2094)
    assert all(mouse_sequence()[r - 1] == "A" for r in scan_mouse)
    assert tuple(mouse_to_human(r) for r in scan_mouse) == yoda1.site_residues
    assert human_to_mouse(2075) == 2091
    # the literal reading the spec worried about: these numbers in mouse
    mouse = mouse_sequence()
    assert [mouse[r - 1] for r in (2075, 2078)] != ["A", "A"]


def test_the_jedi_pivot_is_converted_and_not_assumed(by_key):
    assert mouse_sequence()[1342 - 1] == "L"
    assert mouse_sequence()[1345 - 1] == "L"
    human_pivot = [mouse_to_human(1342), mouse_to_human(1345)]
    assert all(p is not None for p in human_pivot)
    assert [human_sequence()[p - 1] for p in human_pivot] == ["L", "L"]
    assert human_pivot != [1342, 1345], "no constant offset here"
    # the assumed numbers are a different residue pair in human
    assert [human_sequence()[r - 1] for r in (1342, 1345)] == ["I", "K"]
    for key in ("jedi1", "jedi2"):
        jedi = by_key[key]
        assert sorted(jedi.site_residues) == sorted(human_pivot)
        assert jedi.site_numbering == "human"
        assert jedi.site_evidence == "mutagenesis"
        assert jedi.site_citation == "wang2018jedi"
    note = by_key["jedi1"].site_note.lower()
    assert "not" in note and "binding" in note and "shared" in note
