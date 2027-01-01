"""Reading a reader's own table, and what it is checked against.

The reader is a measuring instrument: it decides which column holds residue
numbers. So it is calibrated here on files whose answer is known — a table with
a named residue column, one with none, one that is a variant list, one whose
numbers are in the wrong numbering, and one that is not a residue table at all
and must be refused rather than read as one.
"""

from __future__ import annotations

import pytest

from piezo1.io.residue_table import (check_against, read_residue_table)


def _write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text)
    return path


# ------------------------------------------------------------ the reading


def test_a_named_residue_column_is_used(tmp_path):
    path = _write(tmp_path, "scores.csv",
                  "residue,score,note\n2456,0.91,gate\n2475,0.40,cap\n")
    table = read_residue_table(path)
    assert table.residue_column == "residue"
    assert table.columns["score"] == {2456: 0.91, 2475: 0.40}
    assert "note" not in table.value_columns       # not numeric
    assert table.n_rows == 2


def test_an_unnamed_residue_column_is_found_by_its_content(tmp_path):
    path = _write(tmp_path, "x.csv", "a,b\n2456,0.1\n2457,0.2\n2458,0.3\n")
    table = read_residue_table(path)
    assert table.residue_column == "a"
    assert set(table.columns["b"]) == {2456, 2457, 2458}


def test_a_tab_separated_file_is_read(tmp_path):
    path = _write(tmp_path, "x.tsv", "pos\tvalue\n2456\t1.5\n2475\t2.5\n")
    table = read_residue_table(path)
    assert table.columns["value"] == {2456: 1.5, 2475: 2.5}


def test_a_variant_list_gives_numbers_and_both_letters(tmp_path):
    path = _write(tmp_path, "variants.csv",
                  "variant,count\nR2456H,12\nE756del,3\nM2225R,4\n")
    table = read_residue_table(path)
    assert table.claimed_letters[2456] == "R"
    assert table.claimed_mutants[2456] == "H"
    assert table.columns["count"][2456] == 12
    # E756del is not a single-letter substitution: the row is unreadable
    # rather than read as residue 756 with a guessed letter.
    assert 756 not in table.columns["count"]
    assert len(table.unreadable_rows) == 1


def test_a_separate_wild_type_column_is_read(tmp_path):
    path = _write(tmp_path, "v.csv", "residue,wt,mut,score\n2456,R,H,3\n")
    table = read_residue_table(path)
    assert table.claimed_letters[2456] == "R"
    assert table.claimed_mutants[2456] == "H"


def test_repeated_residue_numbers_are_reported(tmp_path):
    path = _write(tmp_path, "r.csv", "residue,v\n2456,1\n2456,2\n2475,3\n")
    table = read_residue_table(path)
    assert table.repeated == (2456,)
    assert table.columns["v"][2456] == 2          # the last row wins


def test_a_file_that_is_not_a_residue_table_is_refused(tmp_path):
    """The calibration that can fail: nothing here reads as a residue."""
    path = _write(tmp_path, "shopping.csv",
                  "item,price\nbread,2.40\nmilk,1.10\ncheese,5.00\n")
    with pytest.raises(ValueError, match="no column holds residue numbers"):
        read_residue_table(path)


def test_an_empty_file_is_refused(tmp_path):
    with pytest.raises(ValueError):
        read_residue_table(_write(tmp_path, "empty.csv", ""))


def test_a_header_with_no_rows_is_refused(tmp_path):
    with pytest.raises(ValueError, match="no data rows|no rows"):
        read_residue_table(_write(tmp_path, "h.csv", "residue,score\n"))


# ----------------------------------------------------------- the checking


def test_the_check_reports_what_the_entry_models(human_structure, tmp_path):
    """8YEZ resolves 2456 and does not resolve 1."""
    path = _write(tmp_path, "s.csv", "residue,score\n2456,1\n1,2\n")
    check = check_against(read_residue_table(path), human_structure, "human")
    assert check.matched == (2456,)
    assert check.not_modelled == (1,)
    assert "1 of 2 residue numbers are modelled" in check.summary()


def test_letters_that_agree_give_full_agreement(human_structure, tmp_path):
    from piezo1.core.structure import AA3TO1

    letter = next(AA3TO1.get(str(n), "X")
                  for s, n in zip(human_structure.res_seq,
                                  human_structure.res_name) if int(s) == 2456)
    path = _write(tmp_path, "ok.csv", f"residue,wt,v\n2456,{letter},1\n")
    check = check_against(read_residue_table(path), human_structure, "human")
    assert check.letter_mismatches == ()
    assert check.agreement == 1.0
    assert not check.looks_like_another_numbering


def test_a_table_in_the_wrong_numbering_is_caught(human_structure, tmp_path):
    """The instrument must be able to say no: twelve deliberate disagreements."""
    from piezo1.core.structure import AA3TO1

    held = {}
    for number, name in zip(human_structure.res_seq, human_structure.res_name):
        held.setdefault(int(number), AA3TO1.get(str(name), "X"))
    rows = []
    for number in sorted(n for n in held if held[n] not in ("X",))[:12]:
        wrong = "W" if held[number] != "W" else "G"
        rows.append(f"{number},{wrong},1")
    path = _write(tmp_path, "wrong.csv", "residue,wt,v\n" + "\n".join(rows) + "\n")
    check = check_against(read_residue_table(path), human_structure, "human")
    assert check.n_letters_checked == 12
    assert len(check.letter_mismatches) == 12
    assert check.looks_like_another_numbering
    assert "probably NOT in human numbering" in check.summary()


def test_a_table_with_no_letters_says_nothing_pins_it(human_structure, tmp_path):
    path = _write(tmp_path, "bare.csv", "residue,v\n2456,1\n2475,2\n")
    check = check_against(read_residue_table(path), human_structure, "human")
    assert check.n_letters_checked == 0
    assert "names no residue letters" in check.summary()
    assert not check.looks_like_another_numbering
