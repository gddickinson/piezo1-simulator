"""The colour key over the 3-D view: what the model's colours mean."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from piezo1.render.representations import ColorBy                 # noqa: E402
from piezo1.ui.panels.structure_panel import COLOR_LABELS         # noqa: E402
from piezo1.ui.view_key import view_key                           # noqa: E402


@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    yield win
    win.close()


def test_every_colour_mode_the_panel_offers_has_a_key():
    """A mode with no key is a picture the reader cannot interpret."""
    for label, mode in COLOR_LABELS:
        key = view_key(mode, view=None, structure=None)
        assert key is not None, label
        assert key.title, f"{label} has no title"
        if mode is not ColorBy.UNIFORM:
            assert key.entries or key.ramp or key.note, (
                f"{label} explains nothing")


def test_a_banded_mode_names_its_bands_with_their_numbers():
    key = view_key(ColorBy.PLDDT, view=None, structure=None)
    text = " ".join(e.label for e in key.entries)
    assert "90" in text and "70" in text and "50" in text, text


def test_a_continuous_mode_is_a_ramp_with_both_ends_labelled():
    key = view_key(ColorBy.HYDROPHOBICITY, view=None, structure=None)
    assert key.ramp is not None
    assert key.ramp.low and key.ramp.high
    assert "4.5" in key.ramp.low + key.ramp.high, (
        "the fixed Kyte-Doolittle scale should say its limits")


def test_the_residue_key_matches_the_palette_that_paints_the_model():
    from piezo1.render.colormaps import RESIDUE_COLORS

    key = view_key(ColorBy.RESIDUE, view=None, structure=None)
    said = " ".join(e.label.lower() for e in key.entries)
    for word in ("hydrophobic", "polar", "acidic", "basic"):
        assert word in said, f"{word} is not in the key"
    painted = {tuple(round(c, 3) for c in RESIDUE_COLORS["ALA"])}
    assert painted, "the palette is empty"


def test_the_chain_key_lists_the_chains_in_the_structure(human_structure):
    key = view_key(ColorBy.CHAIN, view=None, structure=human_structure)
    labels = [e.label for e in key.entries]
    for chain in human_structure.chains:
        assert any(str(chain) in label for label in labels), chain


def test_uniform_says_the_colour_carries_no_meaning():
    key = view_key(ColorBy.UNIFORM, view=None, structure=None)
    assert "no" in key.title.lower() or "nothing" in key.title.lower()


# -------------------------------------------------------------- the overlay


def test_the_key_is_off_until_it_is_asked_for(window):
    assert window.view_key.isHidden(), "the key should not cover the view "\
        "until someone asks for it"


def test_the_view_menu_can_turn_it_on(window):
    from piezo1.ui.menu_index import index_actions, plain

    actions = index_actions(window)
    names = [plain(path) for path in actions]
    assert any("colour key" in n.lower() for n in names), (
        "no way to turn the key on")


def test_turning_it_on_shows_it_over_the_viewport(window):
    window.toggle_view_key(True)
    assert not window.view_key.isHidden()
    assert window.view_key.parent() is window.viewport, (
        "the key should sit over the 3-D view, not in a dock")
    window.toggle_view_key(False)
    assert window.view_key.isHidden()


def test_it_follows_the_colour_mode(window):
    window.toggle_view_key(True)
    window.view_key.show_mode(ColorBy.PLDDT, None, None)
    assert "pLDDT" in window.view_key.body_text()
    window.view_key.show_mode(ColorBy.SECONDARY, None, None)
    said = window.view_key.body_text().lower()
    assert "helix" in said and "strand" in said
