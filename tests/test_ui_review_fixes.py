"""Defects found by driving the running viewer, each held by its own test.

Every test here failed before the change it guards. They are grouped by what
went wrong rather than by module, because that is how they were found: a
window was opened, every control was pressed, and these are what it did.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtGui import QColor  # noqa: E402
from PyQt6.QtWidgets import QApplication, QLabel  # noqa: E402

from piezo1.ui.feature_map import FEATURES, KEYWORDS  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        try:
            app = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return app


# ------------------------------------------------- the themes are readable

def test_every_tone_is_readable_on_its_own_background(qapp):
    """A panel's text must not be near-white on white.

    The tutorial prose, the "Try this" box and twenty other labels wrote the
    dark theme's greys into their own stylesheets, so Options ▸ Interface
    theme ▸ Light drew them at 1.1:1 against the panel.
    """
    from piezo1.ui.theme import DARK, LIGHT, TONES

    def contrast(fg: str, bg: str) -> float:
        def channel(c: float) -> float:
            c /= 255.0
            return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

        def lum(colour: str) -> float:
            c = QColor(colour)
            return (0.2126 * channel(c.red()) + 0.7152 * channel(c.green())
                    + 0.0722 * channel(c.blue()))

        a, b = sorted((lum(fg), lum(bg)))
        return (b + 0.05) / (a + 0.05)

    worst = []
    for name, (dark, light) in TONES.items():
        for colour, theme in ((dark, DARK), (light, LIGHT)):
            for background in (theme["bg"], theme["panel"], theme["base"]):
                ratio = contrast(colour, background)
                if ratio < 4.5:
                    worst.append((name, colour, background, round(ratio, 2)))
    assert not worst, worst


def test_a_toned_label_changes_colour_with_the_theme(qapp):
    from piezo1.ui.theme import apply_theme, tone

    label = QLabel("x")
    tone(label, "muted", "font-size:11px;")
    assert label.property("tone") == "muted"
    # The size, which the theme does not own, survives being toned.
    assert "font-size:11px" in label.styleSheet()
    apply_theme(qapp, "light")
    assert "muted" in qapp.styleSheet()
    apply_theme(qapp, "dark")


def test_the_light_theme_darkens_a_domain_colour_for_a_list(qapp):
    """Domain colours are picked for a black viewport, not a white list."""
    from piezo1.ui.theme import apply_theme, readable

    apply_theme(qapp, "light")
    light = QColor(readable("#ffd93d")).lightnessF()
    apply_theme(qapp, "dark")
    assert QColor(readable("#ffd93d")).name() == "#ffd93d"
    assert light <= 0.36


# ---------------------------------------------------- find anything by name

def test_the_search_box_finds_features_by_the_words_people_use():
    """"yoda", "snap" and "screenshot" each found nothing."""
    from piezo1.ui.find_anything import FindAnything

    for needle, expected in (("yoda", "annotate.sites"),
                             ("screenshot", "learn.save_image"),
                             ("snap", "tags.fusion"),
                             ("rmsd", "compare.overlay")):
        hits = [f.key for f in FindAnything.filter(None, needle)]
        assert expected in hits, (needle, hits[:5])


def test_every_keyword_entry_names_a_feature_that_exists():
    assert not set(KEYWORDS) - {f.key for f in FEATURES}


# --------------------------------------------------- sequences of other proteins

def test_a_non_piezo1_sequence_is_not_renumbered_onto_the_model(qapp):
    """Fly Piezo residue 2000 is not PIEZO1 1984.

    The window converted every non-human sequence with the mouse-to-human
    map and sent the result to the 3-D view, labelled "converted from mouse
    numbering" — so a click on the plant protein highlighted, and annotated,
    a human PIEZO1 residue.
    """
    from piezo1.ui.sequence_window import SequenceWindow

    window = SequenceWindow()
    window.set_structure(None, "human")
    sent = []
    window.residues_selected.connect(lambda r, label: sent.append((r, label)))
    for key in ("uniprot_fly_piezo", "uniprot_plant_piezo"):
        index = window.sequence_combo.findData(key)
        if index < 0:                                   # sequence not fetched
            pytest.skip(f"{key} is not downloaded")
        window.sequence_combo.setCurrentIndex(index)
        assert not window._maps_to_model()
        window.view.select(2000, 2000)
        window._emit_selection()
        assert not sent, sent
        described = window._describe_residue(window._current(), 2000)
        assert "domain" not in described
        assert "no PIEZO1 annotation" in described


def test_domain_colouring_does_not_raise_on_an_unannotated_sequence(qapp):
    """Choosing rat, PIEZO2, worm, fly, plant or amoeba raised KeyError."""
    from piezo1.ui.sequence_window import SequenceWindow

    window = SequenceWindow()
    window.set_structure(None, "human")
    for index in range(window.sequence_combo.count()):
        window.sequence_combo.setCurrentIndex(index)      # must not raise
        window._refresh()


def test_a_variant_name_is_searched_as_a_position(qapp):
    """"R2456" and "R2456H" were searched as motifs and "not found"."""
    from piezo1.ui.sequence_window import SequenceWindow

    window = SequenceWindow()
    window.set_structure(None, "human")
    window.sequence_combo.setCurrentIndex(
        max(window.sequence_combo.findData("uniprot_human"), 0))
    for text in ("R2456", "R2456H", "2456"):
        window.find_edit.setText(text)
        window._find()
        assert window.view.selected_residues() == [2456], text
    window.find_edit.setText("Q2456")
    window._find()
    assert "is R, not Q" in window.statusBar().currentMessage()


# ------------------------------------------------------------- the panels

def test_hiding_every_panel_with_a_second_one_open_does_not_raise(qapp):
    """RuntimeError: dictionary changed size during iteration."""
    from piezo1.ui.docks import DockManager

    class FakeDock:
        def __init__(self, manager, key):
            self._m, self._k = manager, key

        def hide(self):
            # What the real second panel does: closing it takes it out.
            self._m.docks.pop(self._k, None)

        def show(self):
            pass

        def setFloating(self, _on):
            pass

    manager = DockManager(window=None)
    manager.docks["panels"] = FakeDock(manager, "panels_second")
    manager.docks["panels_second"] = FakeDock(manager, "panels_second")
    manager.hide_all()
    manager.show_all()


def test_a_filter_keeps_the_entry_that_is_already_loaded(qapp):
    """Narrowing the list loaded a different structure.

    Every filter change ended in ``_on_structure(0)``, so choosing "human"
    while a human entry was on screen threw away the view, the measurements
    and the modes to load the first human entry instead.
    """
    from piezo1.ui.panels.structure_panel import StructurePanel

    panel = StructurePanel()
    asked = []
    panel.structure_requested.connect(asked.append)
    records = panel.registry.available()
    if len(records) < 3:
        pytest.skip("needs a downloaded catalogue")
    target = next((r for r in records
                   if r is not records[0] and r.species == records[0].species),
                  None)
    if target is None:
        pytest.skip("no two entries share a species")
    panel.select(target.pdb)
    panel.show_loaded(target.pdb)
    asked.clear()
    panel.filter_combos["species"].setCurrentText(target.species)
    assert asked == []
    assert panel.current_record().pdb == target.pdb
