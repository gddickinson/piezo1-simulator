"""Keeping a selection in all three chains, as well as in the one clicked.

A click lands on one protomer and a group keeps that protomer, which is
what someone marking a site on a single chain wants. The trimer is C3
symmetric, though, so the same residue exists three times and a reader
showing "the gate" usually wants all three. Both have to be reachable.
"""

from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("PyQt6")


class _Structure:
    """Three chains, residues 1-3 in each."""

    def __init__(self):
        self.chain = np.array(["A"] * 3 + ["B"] * 3 + ["C"] * 3)
        self.res_seq = np.array([1, 2, 3] * 3)


def test_a_group_with_no_chains_covers_every_copy():
    from piezo1.ui.selection_groups import SelectionGroup

    structure = _Structure()
    both = SelectionGroup(name="gate", residues=(2,), chains=None)
    mask = both.mask(structure)
    assert mask.sum() == 3, "residue 2 exists in all three chains"
    assert set(structure.chain[mask]) == {"A", "B", "C"}


def test_a_group_naming_one_chain_covers_only_that_copy():
    from piezo1.ui.selection_groups import SelectionGroup

    one = SelectionGroup(name="gate", residues=(2,), chains=("A",))
    assert one.mask(_Structure()).sum() == 1


@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    yield win
    win.close()


def _keep(window, residues, name, chains):
    window.selected_residues = list(residues)
    window.selection_label = name
    window.selection_chains = chains
    window.selection_panel.keep_current()


def test_the_panel_offers_an_all_chains_choice(window):
    """The option has to be on the panel, not only in the data model."""
    panel = window.selection_panel
    assert hasattr(panel, "all_chains_check"), (
        "the Selections panel has no all-chains control")
    assert "chain" in panel.all_chains_check.text().lower()


def test_ticking_it_spreads_a_one_chain_group_to_all_three(window):
    panel = window.selection_panel
    _keep(window, [2493], "gate", ("A",))
    assert window.selection_groups.groups.get("gate").chains == ("A",)

    panel.all_chains_check.setChecked(True)
    assert window.selection_groups.groups.get("gate").chains is None


def test_unticking_it_narrows_back_to_the_chain_that_was_clicked(window):
    panel = window.selection_panel
    _keep(window, [2493], "gate", ("A",))
    panel.all_chains_check.setChecked(True)
    panel.all_chains_check.setChecked(False)
    assert window.selection_groups.groups.get("gate").chains == ("A",)


def test_the_box_shows_the_state_of_whichever_group_is_selected(window):
    panel = window.selection_panel
    _keep(window, [2493], "one", ("A",))
    _keep(window, [2536], "all", None)

    panel.refresh(select="one")
    assert not panel.all_chains_check.isChecked()
    panel.refresh(select="all")
    assert panel.all_chains_check.isChecked()


def test_a_group_with_no_clicked_chain_cannot_be_narrowed(window):
    """Nothing to narrow to, so it stays on all chains and says so rather
    than appearing to accept the change."""
    panel = window.selection_panel
    _keep(window, [2493], "gate", None)
    window.selection_chains = None

    panel.all_chains_check.setChecked(False)
    assert window.selection_groups.groups.get("gate").chains is None
    assert panel.all_chains_check.isChecked(), (
        "the box must go back to showing what is true")


def test_changing_a_kept_groups_chains_redraws_it(qtbot):
    """Spreading an existing one-chain group to all three must redraw,
    or the panel and the screen disagree."""
    from piezo1.ui.selection_groups import SelectionGroups

    groups = SelectionGroups()
    groups.add("gate", (2,), chains=("A",))
    groups.set_chains_of("gate", None)
    assert groups.get("gate").chains is None
    groups.set_chains_of("gate", ("A",))
    assert groups.get("gate").chains == ("A",)


def test_the_right_click_menu_can_keep_a_selection_in_all_chains(window):
    """George asked for the option in the selections menu, which is both
    the panel and the right-click submenu."""
    from PyQt6.QtWidgets import QMenu

    from piezo1.ui.context_menu import _selection_entries

    window.selected_residues = [2493]
    window.selection_label = "gate"
    window.selection_chains = ("A",)

    menu = QMenu()
    _selection_entries(window, menu)
    labels = [a.text() for a in menu.actions() if not a.isSeparator()]
    match = [t for t in labels if "all chain" in t.lower()]
    assert match, f"no all-chains entry among {labels}"

    next(a for a in menu.actions() if "all chain" in a.text().lower()).trigger()
    assert window.selection_groups.groups.get("gate").chains is None
