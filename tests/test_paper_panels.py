"""The panel catalogue: 24 panels of Saotome 2018, 17 of them buildable.

The catalogue is the public half of the comparison window — the crop
boxes, the recipes and the fidelity sentences. The published images are
not here and are never shipped: a reader cuts them out of their own copy
of the paper. These tests hold the catalogue to the rules that make the
comparison honest: a panel the viewer can build says in one sentence how
its rebuild differs from the print, and a panel it cannot build says why
instead of showing a wrong picture.
"""

from __future__ import annotations

import pytest

from piezo1.papers.panels import (
    CropBox,
    Panel,
    PanelRecipe,
    all_panels,
    panel_by_key,
    panels_of,
)


def test_the_catalogue_holds_33_panels_of_which_24_are_buildable():
    panels = all_panels()
    assert len(panels) == 33
    assert sum(1 for p in panels if p.buildable) == 24


def test_every_key_is_unique_and_names_its_paper_and_panel():
    keys = [p.key for p in all_panels()]
    assert len(keys) == len(set(keys))
    for panel in all_panels():
        assert panel.key.startswith(f"{panel.paper}.{panel.figure}")
        assert panel_by_key(panel.key) is panel


def test_panels_of_returns_one_paper_in_figure_order():
    saotome = panels_of("saotome2018")
    assert len(saotome) == 24
    figures = [p.figure for p in saotome]
    assert figures == sorted(figures)


def test_a_buildable_panel_says_how_its_rebuild_differs():
    for panel in all_panels():
        if panel.recipe is not None:
            assert panel.fidelity.strip().endswith("."), panel.key
            assert len(panel.fidelity) > 20, panel.key


def test_a_panel_the_viewer_cannot_build_says_why_rather_than_guessing():
    refused = [p for p in all_panels() if p.recipe is None]
    assert len(refused) == 9
    for panel in refused:
        assert panel.reason, panel.key
        assert not panel.buildable


def test_a_recipe_without_a_fidelity_sentence_is_refused():
    with pytest.raises(ValueError):
        Panel(key="x.1a", paper="x", figure="1", letter="a", label="a",
              shows="s", crop=CropBox(0, 0.0, 0.0, 0.5, 0.5),
              recipe=PanelRecipe())


def test_a_panel_with_neither_a_recipe_nor_a_reason_is_refused():
    with pytest.raises(ValueError):
        Panel(key="x.1a", paper="x", figure="1", letter="a", label="a",
              shows="s", crop=CropBox(0, 0.0, 0.0, 0.5, 0.5))


def test_every_crop_box_lies_inside_its_page():
    for panel in all_panels():
        box = panel.crop
        assert 0 <= box.page < 12, panel.key
        assert 0.0 <= box.x0 < box.x1 <= 1.0, panel.key
        assert 0.0 <= box.y0 < box.y1 <= 1.0, panel.key
        assert 0.2 < box.aspect < 6.0, panel.key


def test_a_crop_box_turns_into_pixels_of_the_rendered_page():
    box = CropBox(page=0, x0=0.25, y0=0.50, x1=0.75, y1=1.00)
    assert box.pixels(1000, 800) == (250, 400, 750, 800)
    # Half the page wide by half the page high, on a page 0.761 as wide
    # as it is high.
    assert box.aspect == pytest.approx(0.76087, abs=1e-4)


def test_the_panel_image_is_looked_for_outside_the_repository():
    from piezo1.papers.panels import panel_image_path
    path = panel_image_path(panel_by_key("saotome2018.1d"))
    assert path.name == "saotome2018.1d.png"
    assert "ref/papers/figures" in path.as_posix()


def test_every_printed_figure_of_the_review_names_a_catalogued_panel():
    """None did, so the Compare button never came on for this paper."""
    from piezo1.papers.wu2026 import WU2026

    for figure in WU2026.figures:
        if figure.label.startswith("Figure"):
            assert panel_by_key(figure.panel) is not None, figure.key
        else:
            assert not figure.panel, figure.key


def test_figure_4_draws_the_residues_the_review_names():
    """Recipes are in mouse numbering; the review says R2456 and R2488."""
    from piezo1.core.sequence import load_numbering_map

    table = load_numbering_map()
    sticks = panel_by_key("wu2026.4").recipe.sticks
    assert [table.convert(m, "mouse") for m in sticks] == [2456, 2488]
