"""A reader's variant list, placed on real coordinates — and what it refuses.

Two halves. The parser has to turn the forms a real list contains into
positions, and to hand back everything it cannot place **with the reason**: the
failure this guards against is not a crash but silence, a list of twelve
reporting nine rows and saying nothing about the other three.

The placement half is checked against positions whose answers are known
independently of this code: R2456 is the curated lipid-anchor arginine and sits
in the CTD, residue 2450 *is* a curated gate residue so its distance to the
gate is exactly zero, and 8YEZ resolves from 570 — so residue 1 is outside the
modelled range while 645 falls in a gap inside it, and the two must not report
the same thing.
"""

from __future__ import annotations

import pytest

from piezo1.config import STRUCTURE_DIR
from piezo1.core.structure import Structure
from piezo1.parameters import PARAMETERS
from piezo1.analysis.variant_list import (parse_variants, read_variant_file,
                                          reference_length)
from piezo1.analysis.variant_report import (as_result, place_variants,
                                            report_rows)

#: Resolved from 570 on, with internal gaps; the project's default entry.
ENTRY = "8YEZ"
#: A residue number inside 8YEZ's modelled span that it does not model.
GAP_RESIDUE = 645


@pytest.fixture(scope="module")
def structure():
    path = STRUCTURE_DIR / f"{ENTRY}.cif"
    if not path.exists():
        pytest.skip("no structures downloaded; run python -m piezo1.io.fetch")
    return Structure.from_file(path, name=ENTRY)


def _placement(report, residue):
    return next(p for p in report.placed if p.residue == residue)


# ------------------------------------------------------------- the parser


def test_the_one_letter_forms_are_all_placed():
    queries, refused = parse_variants("R2456H, R2456, 2456")
    assert [q.residue for q in queries] == [2456, 2456, 2456]
    assert [(q.wild_type, q.mutant) for q in queries] == [
        ("R", "H"), ("R", ""), ("", "")]
    assert not refused


def test_newlines_commas_and_semicolons_all_separate():
    queries, refused = parse_variants("R2456H\nM2225R; V598M,  E756K")
    assert [q.residue for q in queries] == [2456, 2225, 598, 756]
    assert not refused


def test_a_deletion_is_reported_as_unplaceable_rather_than_dropped():
    queries, refused = parse_variants("R2456H, E756del")
    assert [q.residue for q in queries] == [2456]
    assert len(refused) == 1
    assert refused[0].text == "E756del"
    assert "deletion" in refused[0].reason and "no single position" in refused[0].reason


def test_three_letter_hgvs_is_refused_with_the_one_letter_form_to_type():
    """The reason has to be actionable: it names the string that would work."""
    _queries, refused = parse_variants("p.Arg2456His")
    assert len(refused) == 1
    assert "three-letter HGVS" in refused[0].reason
    assert "R2456H" in refused[0].reason


def test_a_residue_past_the_chain_is_refused_with_the_chain_length():
    _queries, refused = parse_variants("99999")
    assert len(refused) == 1
    assert str(reference_length("human")) in refused[0].reason
    assert reference_length("human") == 2521
    assert reference_length("mouse") == 2547
    assert reference_length("dPIEZO") is None


def test_the_mouse_chain_is_longer_so_the_same_number_is_refused_in_one_only():
    """The control on the length check: it is the numbering's, not a constant."""
    _q, human = parse_variants("2530", "human")
    mouse, _r = parse_variants("2530", "mouse")
    assert len(human) == 1 and "2521" in human[0].reason
    assert [q.residue for q in mouse] == [2530]


def test_a_letter_that_is_not_an_amino_acid_code_is_named():
    _queries, refused = parse_variants("Z100Q")
    assert len(refused) == 1 and "not a one-letter amino-acid code" in refused[0].reason


def test_anything_unreadable_comes_back_with_a_reason():
    _queries, refused = parse_variants("banana, , 2456a7, R2456H")
    assert {r.text for r in refused} == {"banana", "2456a7"}
    for entry in refused:
        assert len(entry.reason) > 30


def test_a_loaded_file_is_read_by_the_same_reader_as_a_pasted_list(tmp_path):
    path = tmp_path / "cohort.csv"
    path.write_text("variant,wt,mut,count\nR2456H,R,H,4\n"
                    "M2225R,M,R,1\nnot a residue,,,2\n")
    queries, refused = read_variant_file(path)
    assert {(q.residue, q.wild_type, q.mutant) for q in queries} == {
        (2456, "R", "H"), (2225, "M", "R")}
    assert len(refused) == 1 and "residue column" in refused[0].reason


# ---------------------------------------------------------- the placement


def test_a_curated_gate_residue_is_zero_angstrom_from_the_gate(structure):
    """The known answer: 2450 is one of the three gate residues."""
    report = place_variants(structure, parse_variants("2450")[0])
    placed = _placement(report, 2450)
    assert report.gate_residues == (2447, 2450, 2454)
    assert placed.distance_to_gate_A == 0.0
    assert "Inner helix" in placed.domain


def test_a_blade_residue_is_a_hundred_angstrom_from_the_gate(structure):
    """The control that makes zero meaningful: the far end is far."""
    report = place_variants(structure, parse_variants("V598M")[0])
    placed = _placement(report, 598)
    assert placed.distance_to_gate_A > 100.0
    assert placed.domain.startswith("THU4")


def test_r2456_lands_in_the_ctd_with_its_own_curated_variants(structure):
    report = place_variants(structure, parse_variants("R2456H")[0])
    placed = _placement(report, 2456)
    assert placed.letter_here == "R" and placed.letter_agrees is True
    assert "CTD" in placed.domain
    assert "R2456H" in placed.curated_here
    assert placed.groups, "2456 belongs to a curated functional group"


def test_a_wrong_wild_type_letter_is_reported_not_believed(structure):
    """The same check `check_against` makes for a table, made per variant."""
    report = place_variants(structure, parse_variants("W2456H")[0])
    placed = _placement(report, 2456)
    assert placed.letter_agrees is False
    assert "hold R2456" in placed.note


def test_a_gap_and_an_unmodelled_residue_do_not_report_the_same_thing(structure):
    report = place_variants(structure,
                            parse_variants(f"1, {GAP_RESIDUE}")[0])
    outside = _placement(report, 1)
    gap = _placement(report, GAP_RESIDUE)
    assert not outside.resolved and not gap.resolved
    assert "outside the modelled range" in outside.coverage
    assert "in a gap" in gap.coverage
    assert report.modelled_range == (570, 2521)
    # Neither can be measured, and both say so rather than reporting 0.
    assert outside.distance_to_gate_A is None
    assert gap.distance_to_gate_A is None
    assert "not resolved here" in gap.note


def test_an_unresolved_residue_still_carries_its_conservation(structure):
    """Constraint is a property of the sequence, not of the coordinates."""
    report = place_variants(structure, parse_variants("1")[0])
    placed = _placement(report, 1)
    assert placed.constraint is not None
    assert 0.0 <= placed.constraint <= 1.0
    assert "174 PIEZO1 orthologues" in report.constraint_note


def test_conservation_ranks_the_gate_above_the_distal_blade(structure):
    """A known ordering from the census, re-read here as a sanity check."""
    report = place_variants(structure, parse_variants("2450, 100")[0])
    gate = _placement(report, 2450).constraint_percentile
    tip = _placement(report, 100).constraint_percentile
    assert gate > tip, f"gate {gate} should out-rank blade tip {tip}"


def test_nearby_curated_variants_are_inside_the_registered_radius(structure):
    radius = PARAMETERS.value("variant_report.neighbour_radius_A")
    report = place_variants(structure, parse_variants("2450")[0])
    placed = _placement(report, 2450)
    assert placed.nearby, "the pore is dense with curated variants"
    assert all(gap <= radius for _label, gap in placed.nearby)
    assert placed.nearby == tuple(sorted(placed.nearby, key=lambda i: i[1]))


def test_a_curated_variant_held_twice_is_listed_once(structure):
    """E2117K is in the curated set under two sources, 2.8 A from R2456."""
    report = place_variants(structure, parse_variants("R2456H")[0])
    labels = [label for label, _gap in _placement(report, 2456).nearby]
    assert "E2117K" in labels
    assert len(labels) == len(set(labels)), labels


def test_a_lone_blade_residue_has_no_curated_neighbour(structure):
    """The control: 'nearby' must be able to come back empty."""
    report = place_variants(structure, parse_variants("V598M")[0])
    assert _placement(report, 598).nearby == ()


# ------------------------------------------------------------- the report


def test_every_row_states_the_numbering_it_was_read_in(structure):
    queries, refused = parse_variants("R2456H, E756del, 2450")
    report = place_variants(structure, queries, refused)
    rows = report_rows(report)
    assert rows and all(row["numbering"] == "human" for row in rows)
    assert all("numbering" in row for row in as_result(report)
               ["could not be placed"])


def test_nothing_the_list_named_is_missing_from_the_result(structure):
    text = "R2456H, E756del, p.Arg2456His, 99999, 2450, banana"
    queries, refused = parse_variants(text)
    report = place_variants(structure, queries, refused)
    result = as_result(report)
    accounted = ({row["as written"] for row in result["variants"]}
                 | {row["as written"] for row in result["could not be placed"]})
    named = {t.strip() for t in text.split(",")}
    assert named <= accounted, named - accounted
    assert "2 of 6" in result["summary"]


def test_the_result_is_a_table_the_shared_csv_writer_can_write(structure):
    from piezo1.ui.result_csv import rows_for

    queries, refused = parse_variants("R2456H, 2450, V598M")
    result = as_result(place_variants(structure, queries, refused))
    header, rows = rows_for(result)
    assert "numbering" in header and "distance to gate (A)" in header
    assert len(rows) == 3


def test_an_entry_this_project_cannot_read_by_number_is_refused(structure):
    """Not placed at whatever sits at those numbers in another protein."""
    path = STRUCTURE_DIR / "6KG7.cif"
    if not path.exists():
        pytest.skip("6KG7 (PIEZO2) is not downloaded")
    piezo2 = Structure.from_file(path, name="6KG7")
    report = place_variants(piezo2, parse_variants("R2456H")[0])
    assert report.refusal and not report.placed
    assert "error" in as_result(report)
