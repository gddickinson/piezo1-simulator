"""The figure conventions: ghosting, labels, stick colours, annotations.

No Qt and no OpenGL here — these are the parts a published panel is built
from that can be checked as values.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.core.structure import Structure
from piezo1.io.registry import load_registry
from piezo1.render.figure_style import (
    GHOST,
    SAOTOME_COLOURS,
    SAOTOME_EXTRA_RANGES,
    STICK_ELEMENTS,
    domain_label_colour,
    ghosted,
    residue_label,
    sidechain_mask,
    stick_colors,
)
from piezo1.ui.figure_annotations import (
    ArrowNote,
    BoxNote,
    ColourBar,
    CurveNote,
    Dimension,
    EllipseNote,
    FigureAnnotations,
    RotationNote,
    ScreenText,
    TextNote,
    bounds_of,
)


@pytest.fixture(scope="module")
def structure():
    record = [r for r in load_registry() if r.pdb == "6B3R"][0]
    return Structure.from_file(record.path)


def test_a_residue_is_named_the_way_the_paper_names_it():
    assert residue_label("PHE", 2494) == "F2494"
    assert residue_label("glu", 2537) == "E2537"
    # An unknown residue keeps its three-letter name: X2494 says less than
    # MSE2494 and claims more.
    assert residue_label("ABC", 2494) == "Abc2494"


def test_ghosting_pales_everything_outside_the_emphasis():
    colors = np.tile(np.array([0.2, 0.4, 0.8], np.float32), (10, 1))
    keep = np.zeros(10, bool)
    keep[2:5] = True
    out = ghosted(colors, keep)
    assert np.allclose(out[2:5], [0.2, 0.4, 0.8])
    assert np.allclose(out[0], GHOST)
    assert np.allclose(out[9], GHOST)
    # The input is not touched: a ghost is a view of the colours, and a
    # caller that ghosts twice must not pale what it kept the first time.
    assert np.allclose(colors[0], [0.2, 0.4, 0.8])


def test_sticks_take_the_group_colour_on_carbon_and_element_elsewhere(
        structure):
    carbon = (0.95, 0.95, 0.15)
    colors = stick_colors(structure, carbon)
    element = np.asarray(structure.element)
    assert np.allclose(colors[element == "C"][0], carbon)
    assert np.allclose(colors[element == "O"][0], STICK_ELEMENTS["O"])
    assert np.allclose(colors[element == "N"][0], STICK_ELEMENTS["N"])


def test_a_stick_panel_draws_the_side_chain_and_not_the_backbone(structure):
    mask = sidechain_mask(structure, [2494])
    names = set(np.asarray(structure.atom_name)[mask])
    assert "CA" in names, "the stick has to meet the ribbon somewhere"
    assert not ({"N", "C", "O"} & names), (
        "a stick through the backbone reads as a second copy of the chain")
    assert mask.sum() > 0
    # One residue number in a homotrimer is three copies of that residue.
    assert len(set(np.asarray(structure.chain)[mask])) == 3


def test_an_empty_selection_draws_no_sticks(structure):
    assert sidechain_mask(structure, []).sum() == 0
    assert sidechain_mask(structure, None).sum() == 0


def test_the_white_cap_is_labelled_in_dark_ink_not_in_white():
    assert domain_label_colour("ctd") == SAOTOME_COLOURS["ctd"]
    cap = domain_label_colour("cap")
    assert sum(cap) < 1.5, "white text on a white page is not a label"


def test_the_paper_ranges_this_project_lacks_are_carried_with_their_source():
    assert SAOTOME_EXTRA_RANGES["latch"] == (1403, 1417)
    for key in ("repeat_a", "repeat_b", "repeat_c"):
        lo, hi = SAOTOME_EXTRA_RANGES[key]
        assert hi > lo


def test_a_size_bar_reports_the_distance_it_spans():
    note = Dimension(a=(0.0, 0.0, 0.0), b=(0.0, 0.0, 140.0))
    assert note.measured() == pytest.approx(140.0)
    assert note.default_text() == "140 \u00c5"
    # The caller's own text wins, because "~140 Å" is what a paper writes.
    assert Dimension(a=(0, 0, 0), b=(0, 0, 140.0), text="~140 \u00c5").text


def test_every_annotation_gets_its_own_key_and_can_be_removed():
    notes = FigureAnnotations()
    first = notes.add(TextNote(text="Beam"))
    second = notes.add(EllipseNote(points=((0, 0, 0), (1, 1, 1))))
    assert first.key != second.key
    assert len(notes.items()) == 2
    assert notes.remove(first.key)
    assert not notes.remove("not-a-key")
    assert [n.kind for n in notes.items()] == ["EllipseNote"]
    notes.clear()
    assert notes.describe() == "no annotations"


def test_hiding_the_annotations_leaves_them_in_the_list_to_come_back():
    notes = FigureAnnotations()
    notes.add(ScreenText(text="a"))
    notes.visible = False
    assert notes.items() == []
    assert len(notes.all()) == 1


def test_every_annotation_kind_carries_what_it_needs_to_be_drawn():
    made = [Dimension(a=(0, 0, 0), b=(1, 0, 0)),
            CurveNote(points=((0, 0, 0), (1, 1, 1))),
            ArrowNote(a=(0, 0, 0), b=(1, 0, 0)),
            BoxNote(points=((0, 0, 0), (1, 1, 1))),
            EllipseNote(points=((0, 0, 0), (1, 1, 1))),
            TextNote(text="Beam"), ScreenText(text="a"), RotationNote(),
            ColourBar()]
    assert len({n.kind for n in made}) == 9
    assert ColourBar().lo == -20.0 and ColourBar().hi == 20.0
    assert "$" not in ColourBar().units, "the legend is drawn, not typeset"


def test_a_box_is_anchored_to_the_corners_of_what_it_encloses():
    lo, hi = bounds_of([(0.0, 1.0, 2.0), (4.0, -1.0, 6.0)])
    assert lo == (0.0, -1.0, 2.0)
    assert hi == (4.0, 1.0, 6.0)
