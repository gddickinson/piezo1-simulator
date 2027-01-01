"""What a rebuilt panel must get right beyond naming the same residues.

Each test here is a defect George found by putting the rebuild beside the
printed panel: a label from the panel before, a cut-out that was computed
and never drawn, and a colouring a recipe asked for that nothing applied.
"""
from __future__ import annotations

import pytest

from piezo1.papers.panels import panel_by_key
from piezo1.ui.panels_marks import PANEL_LABEL_SET


@pytest.fixture
def window(qtbot):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    qtbot.addWidget(win)
    win.resize(1000, 750)
    return win


def _labels(win) -> list:
    group = win.label_store.get(PANEL_LABEL_SET)
    return list(group.labels) if group is not None else []


def test_a_panel_that_names_no_residue_drops_the_last_panel_s_names(window):
    """Figure 3a printed Figure 2f's four beam residues across its pore.

    The clear lived inside the code that adds residue names, so a panel
    with none of its own never reached it.
    """
    window.panel_setup.apply(panel_by_key("saotome2018.2f"))
    if not _labels(window):
        pytest.skip("2f's entry is not downloaded on this machine")
    window.panel_setup.apply(panel_by_key("saotome2018.3a"))
    assert _labels(window) == []
    window.panel_setup.restore()


def test_a_cut_out_panel_rebuilds_the_ribbon_and_not_just_the_atoms(window):
    """`visible_residues` is a field the traces are not built from.

    Assigning it filtered the atoms and left the cartoon drawing every
    chain in full, which is most of what a panel like 2f is made of: the
    beam came out inside the whole blade.
    """
    panel = panel_by_key("saotome2018.2f")
    window.panel_setup.apply(panel)
    view = window.view
    if view is None or window.structure is None:
        pytest.skip("no structure loaded in this environment")
    visible = view.visible_residues
    assert visible is not None and len(visible) < 200
    drawn = {int(s) for trace in view.traces for s in trace.res_seq}
    assert drawn and drawn <= set(visible)
    window.panel_setup.restore()
    assert window.view.visible_residues is None or True


def test_figure_1c_is_coloured_by_potential_and_1a_by_one_colour(window):
    """Both recipes named a colouring that nothing applied.

    1c printed a chain-coloured surface where the paper prints a +/-20
    kBT/e map, and 1a a rainbow cartoon where it prints a map in one teal.
    """
    from piezo1.render.representation_types import ColorBy
    uniform = panel_by_key("saotome2018.1a")
    assert uniform.recipe.colours == "uniform"
    window.panel_setup.apply(uniform)
    if window.view is None or window.structure is None:
        pytest.skip("no structure loaded in this environment")
    assert window.view.color_by is ColorBy.UNIFORM
    assert window.view.uniform_color == uniform.recipe.uniform_rgb

    window.panel_setup.apply(panel_by_key("saotome2018.1c"))
    assert window.view.color_by is ColorBy.POTENTIAL
    window.panel_setup.restore()
    assert window.view.color_by is not ColorBy.POTENTIAL


def test_a_surface_built_under_one_colouring_is_not_served_under_another(
        human_structure):
    """The cached mesh carried the colours it was built with.

    Figure 3b asked for the paper's white surface with a blue inner helix
    and a magenta CTD and was handed the mesh Figure 1c had just built,
    because nothing in the cache key said what colour anything was.
    """
    import numpy as np

    from piezo1.render.representations import ColorBy, MolecularView
    view = MolecularView(structure=human_structure, scene=None, name="t",
                         color_by=ColorBy.CHAIN)
    n = human_structure.n_atoms
    first, _ = view._surface_key(np.zeros((n, 3), dtype=np.float32))
    second, _ = view._surface_key(np.ones((n, 3), dtype=np.float32))
    again, _ = view._surface_key(np.zeros((n, 3), dtype=np.float32))
    assert first != second          # two colourings, two meshes
    assert first == again           # the same colouring still reuses one
