"""Selecting several residues by clicking, and what the panel shows meanwhile.

Three things are pinned here. A plain click replaces the selection; a
Ctrl-click (or Cmd, or Shift) adds to it and clicking an already-selected
residue again takes it out. The chain a click landed on travels with the
selection, so keeping it does not silently spread it to the other protomers.
And the Selections panel shows the live selection without being asked.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

import numpy as np                                                # noqa: E402
from PyQt6.QtCore import Qt                                       # noqa: E402


class _Batch:
    alpha = 1.0

    def upload(self, *args, **kwargs):
        self.args = args


class _Scene:
    """Records what was drawn, in place of a GL context."""

    def __init__(self):
        self.batches = {}

    def spheres(self, name):
        return self.batches.setdefault(name, _Batch())

    cylinders = spheres

    def mesh(self, name, **kwargs):
        return self.batches.setdefault(name, _Batch())

    def remove(self, name):
        self.batches.pop(name, None)

    def get(self, name):
        return self.batches.get(name)

    def release(self):
        self.batches.clear()


@pytest.fixture
def window(qapp, human_structure):
    from piezo1.render.representations import ColorBy, MolecularView, Style
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.structure = human_structure
    win.viewport.scene = _Scene()
    win.view = MolecularView(win.viewport.scene, human_structure,
                             name="model", style=Style.CARTOON,
                             color_by=ColorBy.CHAIN)
    yield win
    win.close()


def _atom(structure, residue, chain):
    hits = np.flatnonzero((structure.res_seq == residue)
                          & (structure.chain == chain)
                          & structure.mask_ca())
    assert len(hits), f"no CA for {residue} chain {chain}"
    return int(hits[0])


# ------------------------------------------------------------- adding to it


def test_a_plain_click_replaces_the_selection(window, human_structure):
    first = _atom(human_structure, 2483, human_structure.chains[0])
    second = _atom(human_structure, 2485, human_structure.chains[0])
    window._on_pick(first)
    window._on_pick(second)
    assert window.selected_residues == [2485]


def test_ctrl_click_adds_to_the_selection(window, human_structure):
    chain = human_structure.chains[0]
    window._on_pick(_atom(human_structure, 2483, chain))
    window._on_pick(_atom(human_structure, 2485, chain),
                    Qt.KeyboardModifier.ControlModifier)
    assert sorted(window.selected_residues) == [2483, 2485]


@pytest.mark.parametrize("modifier", [
    Qt.KeyboardModifier.ControlModifier,
    Qt.KeyboardModifier.MetaModifier,     # the physical Ctrl key on a Mac
    Qt.KeyboardModifier.ShiftModifier,
])
def test_every_additive_modifier_adds(window, human_structure, modifier):
    """Qt maps Command to ControlModifier on macOS, so the key the user
    presses and the modifier Qt reports are not the same thing."""
    chain = human_structure.chains[0]
    window._on_pick(_atom(human_structure, 2483, chain))
    window._on_pick(_atom(human_structure, 2485, chain), modifier)
    assert sorted(window.selected_residues) == [2483, 2485]


def test_ctrl_clicking_a_selected_residue_takes_it_out_again(window,
                                                             human_structure):
    chain = human_structure.chains[0]
    ctrl = Qt.KeyboardModifier.ControlModifier
    window._on_pick(_atom(human_structure, 2483, chain))
    window._on_pick(_atom(human_structure, 2485, chain), ctrl)
    window._on_pick(_atom(human_structure, 2483, chain), ctrl)
    assert window.selected_residues == [2485]


def test_removing_the_last_one_clears_the_selection(window, human_structure):
    chain = human_structure.chains[0]
    atom = _atom(human_structure, 2483, chain)
    window._on_pick(atom)
    window._on_pick(atom, Qt.KeyboardModifier.ControlModifier)
    assert window.selected_residues == []


# ------------------------------------------------------------- which chain


def test_a_click_selects_only_the_chain_it_landed_on(window, human_structure):
    chain = human_structure.chains[0]
    window._on_pick(_atom(human_structure, 2483, chain))
    assert window.selection_chains == (chain,)
    drawn = set(human_structure.chain[window.view.highlight]) \
        if window.view is not None and window.view.highlight is not None \
        else set()
    assert drawn <= {chain}, "the click lit up other protomers too"


def test_keeping_a_one_chain_click_does_not_spread_it_to_the_others(
        window, human_structure):
    """The reported defect: a click on one protomer, kept, became all three."""
    chain = human_structure.chains[0]
    window._on_pick(_atom(human_structure, 2483, chain))
    window.selection_panel.keep_current()
    group = next(iter(window.selection_groups.groups))
    assert group.chains == (chain,), (
        f"kept group covers {group.chains}, not just the chain clicked")
    mask = group.mask(human_structure)
    assert set(human_structure.chain[mask]) == {chain}


def test_an_annotation_still_selects_every_protomer(window, human_structure):
    """Picking "the gate" means the gate in all three chains; only a click is
    about one copy."""
    window._highlight([2483], "gate")
    assert window.selection_chains is None
    window.selection_panel.keep_current()
    group = next(iter(window.selection_groups.groups))
    assert group.chains is None
    assert len(set(human_structure.chain[group.mask(human_structure)])) > 1


# ------------------------------------------------------- the panel follows


def test_the_panel_shows_the_live_selection_without_being_asked(
        window, human_structure):
    panel = window.selection_panel
    assert not panel.live_row_text(), "nothing is selected yet"
    window._on_pick(_atom(human_structure, 2483, human_structure.chains[0]))
    said = panel.live_row_text()
    assert "2483" in said, said
    assert str(human_structure.chains[0]) in said, said


def test_the_panel_follows_as_residues_are_added_and_removed(
        window, human_structure):
    chain = human_structure.chains[0]
    ctrl = Qt.KeyboardModifier.ControlModifier
    panel = window.selection_panel
    window._on_pick(_atom(human_structure, 2483, chain))
    window._on_pick(_atom(human_structure, 2485, chain), ctrl)
    assert "2 residues" in panel.live_row_text()
    window._on_pick(_atom(human_structure, 2485, chain), ctrl)
    assert "1 residue" in panel.live_row_text()
    window._highlight([], "")
    assert not panel.live_row_text()


# ------------------------------------------------- the wiring, end to end


def test_the_modifier_reaches_the_selection_from_a_real_click(
        window, human_structure):
    """The unit tests above call _on_pick directly, so they would still pass
    if the modifier never travelled from the mouse event to the selection."""
    chain = human_structure.chains[0]
    first = _atom(human_structure, 2483, chain)
    second = _atom(human_structure, 2485, chain)

    window.viewport.last_pick_modifiers = Qt.KeyboardModifier.NoModifier
    window.viewport.atom_picked.emit(first)
    window.viewport.last_pick_modifiers = Qt.KeyboardModifier.ControlModifier
    window.viewport.atom_picked.emit(second)

    assert sorted(window.selected_residues) == [2483, 2485], (
        "the Ctrl key did not reach the selection through the signal")


def test_the_keep_button_says_what_it_does(window, human_structure):
    """It was not clear what the button was for."""
    panel = window.selection_panel
    assert "group" in panel.keep_button.text().lower(), panel.keep_button.text()
    assert not panel.keep_button.isEnabled(), (
        "the button offers to keep nothing when nothing is selected")
    window._on_pick(_atom(human_structure, 2483, human_structure.chains[0]))
    assert panel.keep_button.isEnabled()
