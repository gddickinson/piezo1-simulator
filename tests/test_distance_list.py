"""Reading a reader's own list of measured distances.

The reader next door (``io.residue_table``) is about residues and checks what a
file claims against the structure. A distance list has nothing to check against,
so what this file tests is the other failure: reading the wrong column, reading
a unit that is not there, and dropping a row because the file has no header.

No coordinates and no Qt, so it runs in the quick tier.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.io.distance_list import (DISTANCE_HEADERS, NANOMETRE_MARKERS,
                                     read_distance_list)


def _write(tmp_path, name: str, text: str):
    path = tmp_path / name
    path.write_text(text)
    return path


def test_a_named_distance_column_is_read_in_angstrom(tmp_path):
    path = _write(tmp_path, "r.csv",
                  "burst,distance\n1,48.2\n2,51.0\n3,44.7\n")
    table = read_distance_list(path)
    assert table.column == "distance"
    assert np.allclose(table.values, [48.2, 51.0, 44.7])
    assert len(table) == 3
    assert "3 distances" in table.summary()


def test_a_tab_separated_file_is_read_without_being_told(tmp_path):
    path = _write(tmp_path, "r.tsv", "id\tR_DA\nA\t55.5\nB\t60.5\n")
    table = read_distance_list(path)
    assert table.column == "R_DA"
    assert np.allclose(table.values, [55.5, 60.5])


def test_a_nanometre_column_is_converted_and_the_conversion_is_recorded(tmp_path):
    """A nanometre distribution read as Angstrom sits ten times too close and
    still looks like a measurement. The header is the only thing that says."""
    path = _write(tmp_path, "nm.csv", "distance_nm\n4.82\n5.10\n")
    table = read_distance_list(path)
    assert np.allclose(table.values, [48.2, 51.0])
    assert table.unit == "A" and table.unit_was_stated


def test_a_column_that_names_no_unit_is_read_as_angstrom_and_says_so(tmp_path):
    path = _write(tmp_path, "bare.csv", "distance\n48.2\n51.0\n")
    table = read_distance_list(path)
    assert not table.unit_was_stated
    assert "DID NOT NAME ITS UNIT" in table.summary()


def test_a_headerless_column_of_numbers_keeps_its_first_value(tmp_path):
    """An exported histogram is usually a bare column. Reading its first number
    as a column name would silently drop one measurement."""
    path = _write(tmp_path, "plain.csv", "48.2\n51.0\n44.7\n")
    table = read_distance_list(path)
    assert table.headerless
    assert len(table) == 3
    assert np.allclose(table.values, [48.2, 51.0, 44.7])


def test_the_only_numeric_column_is_found_without_a_header_name(tmp_path):
    path = _write(tmp_path, "one.csv", "molecule,value\nm1,48.2\nm2,51.0\n")
    table = read_distance_list(path)
    assert table.column == "value"


def test_two_numeric_columns_are_refused_rather_than_guessed(tmp_path):
    path = _write(tmp_path, "two.csv",
                  "efficiency,brightness\n0.42,1000\n0.51,1200\n")
    with pytest.raises(ValueError) as exc:
        read_distance_list(path)
    assert "2 columns hold numbers" in str(exc.value)
    assert "efficiency" in str(exc.value)


def test_a_named_column_wins_over_the_guess(tmp_path):
    path = _write(tmp_path, "two.csv",
                  "efficiency,brightness\n0.42,1000\n0.51,1200\n")
    table = read_distance_list(path, column="brightness")
    assert np.allclose(table.values, [1000.0, 1200.0])


def test_a_column_the_file_does_not_have_is_refused_by_name(tmp_path):
    path = _write(tmp_path, "r.csv", "burst,distance\n1,48.2\n")
    with pytest.raises(ValueError) as exc:
        read_distance_list(path, column="separation")
    assert "no column" in str(exc.value)


def test_unreadable_rows_are_counted_rather_than_dropped_silently(tmp_path):
    path = _write(tmp_path, "r.csv",
                  "distance\n48.2\nn/a\n51.0\n\n44.7\n")
    table = read_distance_list(path)
    assert len(table) == 3
    assert len(table.unreadable_rows) == 1
    assert "1 rows unreadable" in table.summary()


def test_a_file_with_no_numbers_anywhere_is_refused(tmp_path):
    path = _write(tmp_path, "words.csv", "state,verdict\ncurved,shut\n")
    with pytest.raises(ValueError) as exc:
        read_distance_list(path)
    assert "no column holds numbers" in str(exc.value)


def test_the_header_and_unit_tables_are_the_ones_the_message_quotes():
    """The refusal tells the reader what to call the column, so the list it
    names has to be the list that is matched."""
    assert "distance" in DISTANCE_HEADERS and "rda" in DISTANCE_HEADERS
    assert "nm" in NANOMETRE_MARKERS


def test_the_reader_shares_the_csv_sniffing_next_door_rather_than_repeating_it():
    """One set of rules about what a delimiter is, not two."""
    import piezo1.io.distance_list as module

    source = module.__file__
    text = open(source).read()
    assert "from .residue_table import _number, _rows" in text
    assert "csv.Sniffer" not in text
