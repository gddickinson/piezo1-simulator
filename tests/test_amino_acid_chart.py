"""The amino-acid reference chart: all twenty, their letters and properties."""

from __future__ import annotations

import pytest

from piezo1.ui.amino_acids import AMINO_ACIDS, rows


def test_all_twenty_standard_amino_acids_are_listed():
    assert len(AMINO_ACIDS) == 20
    letters = {a.one for a in AMINO_ACIDS}
    assert letters == set("ACDEFGHIKLMNPQRSTVWY")


def test_the_letters_and_codes_agree_with_the_structure_reader():
    """The chart must name residues the way the rest of the viewer does."""
    from piezo1.core.structure import AA3TO1

    for acid in AMINO_ACIDS:
        assert AA3TO1[acid.three] == acid.one, acid.three


def test_the_hydropathy_comes_from_the_scale_the_viewer_colours_by():
    from piezo1.analysis.hydropathy import KYTE_DOOLITTLE

    for acid in AMINO_ACIDS:
        assert acid.hydropathy == pytest.approx(KYTE_DOOLITTLE[acid.one]), (
            f"{acid.three} disagrees with the Kyte-Doolittle table")


def test_the_class_comes_from_the_palette_the_viewer_paints_by():
    from piezo1.render.colormaps import RESIDUE_CLASSES

    for acid in AMINO_ACIDS:
        assert acid.three in RESIDUE_CLASSES[acid.klass], (
            f"{acid.three} is {acid.klass} here but not in the palette")


def test_every_acid_carries_the_colour_the_model_draws_it_in():
    from piezo1.render.colormaps import RESIDUE_COLORS

    for acid in AMINO_ACIDS:
        assert acid.colour == tuple(RESIDUE_COLORS[acid.three])


def test_each_one_says_something_about_its_side_chain():
    for acid in AMINO_ACIDS:
        assert acid.name and acid.note, acid.three
        assert len(acid.note) > 15, f"{acid.three}: {acid.note!r}"


def test_the_rows_are_sorted_by_class_then_letter():
    """Grouped, because the chart is read to compare like with like."""
    order = [r.klass for r in rows()]
    assert order == sorted(order, key=lambda k: list(
        dict.fromkeys(order)).index(k)), "the classes are interleaved"
    assert len(rows()) == 20


def test_glycine_and_proline_are_called_out_as_the_special_cases():
    special = {a.three for a in AMINO_ACIDS if a.klass == "special"}
    assert special == {"GLY", "PRO"}
    gly = next(a for a in AMINO_ACIDS if a.three == "GLY")
    pro = next(a for a in AMINO_ACIDS if a.three == "PRO")
    assert "flexib" in gly.note.lower() or "hinge" in gly.note.lower()
    assert "kink" in pro.note.lower() or "rigid" in pro.note.lower()
