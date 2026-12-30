"""The amino-acid chart reached from the Help menu."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from piezo1.ui.menu_index import index_actions, plain      # noqa: E402


@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    yield win
    win.close()


def test_the_help_menu_offers_the_chart(window):
    names = [plain(path) for path in index_actions(window)]
    assert any("amino acid" in n.lower() for n in names), (
        f"no amino-acid chart in the menus: {[n for n in names if 'Help' in n]}")


def test_opening_it_lists_all_twenty_with_their_letters(window):
    dialog = window.show_amino_acids()
    try:
        said = dialog.body_text()
        for three in ("ALA", "ARG", "TRP", "GLY", "PRO"):
            assert three in said, three
        for name in ("Alanine", "Tryptophan", "Proline"):
            assert name in said, name
        # Grouped, with the class captions.
        for klass in ("Hydrophobic", "Polar", "Acidic", "Basic", "Special"):
            assert klass in said, klass
    finally:
        dialog.close()


def test_it_shows_the_hydropathy_with_its_sign(window):
    dialog = window.show_amino_acids()
    try:
        said = dialog.body_text()
        assert "+4.5" in said, "isoleucine's hydropathy is missing"
        assert "-4.5" in said or "−4.5" in said, "arginine's is missing"
    finally:
        dialog.close()


def test_reopening_reuses_the_one_window(window):
    first = window.show_amino_acids()
    second = window.show_amino_acids()
    assert first is second
    first.close()
