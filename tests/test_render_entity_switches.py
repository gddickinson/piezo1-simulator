"""Switching a category of content off takes it off the screen.

A deposited PIEZO1 file holds more than the channel — lipids, detergent, a
glycan, and in six entries the MDFIC subunit — and the Structure panel gives
each category present its own switch.

The complaint this file pins: with 7WLT loaded the Lipid switch worked and the
Channel protomer switch did nothing. Lipids are drawn in the ligand pass, which
`rebuild()` recreates from the atom arrays and their filter; the protomer is
drawn as cartoon, built from the per-chain traces, which were built once when
the view was made. So the switch set the field, the rebuild ran, and the ribbon
carried on drawing the whole channel — at the default style, everything on
screen. Each style that draws from the traces is checked here, not only the
cartoon.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from piezo1.config import STRUCTURE_DIR  # noqa: E402
from piezo1.core.structure import Structure  # noqa: E402
from piezo1.render.representation_types import Style  # noqa: E402

TRACE_STYLES = (Style.CARTOON, Style.TUBE, Style.BACKBONE, Style.TRACE_LINES)


class _Batch:
    def upload(self, *args, **kwargs):
        self.args = args


class _Scene:
    """Enough of a scene to say which batches a rebuild produced."""

    def __init__(self):
        self.batches = {}

    def spheres(self, name, **kwargs):
        return self.batches.setdefault(name, _Batch())

    cylinders = spheres
    points = spheres
    lines = spheres

    def mesh(self, name, **kwargs):
        return self.batches.setdefault(name, _Batch())

    def remove(self, name):
        self.batches.pop(name, None)


@pytest.fixture(scope="module")
def view():
    from piezo1.render.representations import MolecularView

    path = STRUCTURE_DIR / "7WLT.cif"
    if not path.exists():
        pytest.skip("7WLT not downloaded; run python -m piezo1.io.fetch")
    st = Structure.from_file(path)
    view = MolecularView(_Scene(), st, name="m")
    if "protomer" not in view.entity_map().present():
        pytest.skip("no protomer category in this entry")
    return view


def _without(view, category: str) -> frozenset:
    return frozenset(k for k in view.entity_map().present()
                     if k != category)


def _drawn_calphas(view) -> int:
    return sum(len(tr.xyz) for tr in view.traces)


def test_everything_present_is_drawn_to_begin_with(view):
    view.visible_entities = frozenset()
    view.rebuild()
    assert _drawn_calphas(view) > 0
    assert f"{view.name}:ligands" in view.scene.batches


@pytest.mark.parametrize("style", TRACE_STYLES)
def test_switching_the_protomer_off_stops_drawing_it(view, style):
    """The defect: the ribbon ignored the switch because its traces did."""
    view.style = style
    try:
        view.visible_entities = _without(view, "protomer")
        view.rebuild()
        drawn = _drawn_calphas(view)
        assert drawn == 0, (
            f"{drawn} C-alphas still drawn at {style} with the protomer off")
    finally:
        view.visible_entities = frozenset()
        view.style = Style.CARTOON
        view.rebuild()


def test_switching_the_protomer_off_leaves_the_lipids(view):
    """What is switched off goes; what is left on stays."""
    try:
        view.visible_entities = _without(view, "protomer")
        view.rebuild()
        assert f"{view.name}:ligands" in view.scene.batches
        assert f"{view.name}:ribbon" not in view.scene.batches
    finally:
        view.visible_entities = frozenset()
        view.rebuild()


def test_switching_the_lipids_off_leaves_the_channel(view):
    """The half that already worked, so a fix cannot trade one for the other."""
    try:
        view.visible_entities = _without(view, "lipid")
        view.rebuild()
        assert f"{view.name}:ligands" not in view.scene.batches
        assert _drawn_calphas(view) > 0
    finally:
        view.visible_entities = frozenset()
        view.rebuild()


def test_the_channel_comes_back_when_its_switch_does(view):
    before = _drawn_calphas(view)
    view.visible_entities = _without(view, "protomer")
    view.rebuild()
    view.visible_entities = frozenset()
    view.rebuild()
    assert _drawn_calphas(view) == before


def test_a_component_selection_and_a_category_compose(view):
    """Both filters feed the traces, so neither may cancel the other."""
    st = view.structure
    residues = sorted({int(r) for r in st.res_seq[st.mask_ca()]})[:50]
    try:
        view.set_visible_residues(frozenset(residues))
        kept = _drawn_calphas(view)
        assert 0 < kept <= 3 * len(residues)
        view.visible_entities = _without(view, "protomer")
        view.rebuild()
        assert _drawn_calphas(view) == 0
    finally:
        view.visible_entities = frozenset()
        view.set_visible_residues(None)
