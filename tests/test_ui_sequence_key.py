"""The sequence window's colour key: what each colour in the sequence means."""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from piezo1.ui.sequence_key import key_entries                   # noqa: E402
from piezo1.ui.sequence_window import COLOUR_MODES               # noqa: E402


def test_every_colour_mode_has_a_key(qapp):
    """A mode with no key is a sequence the reader cannot interpret."""
    for label, mode in COLOUR_MODES:
        entries = key_entries(mode, numbering="human")
        assert isinstance(entries, tuple), mode
        if mode != "plain":
            assert entries, f"no key for the {label} mode"


def test_the_chemistry_key_names_the_classes_and_their_colours(qapp):
    from piezo1.ui.sequence_view import CHEMISTRY

    entries = key_entries("chemistry", numbering="human")
    said = {entry.label.lower(): entry.colour for entry in entries}
    for word in ("hydrophobic", "polar", "acidic", "basic"):
        assert any(word in name for name in said), f"{word} is not in the key"
    # Every colour the view can paint is accounted for in the key.
    painted = set(CHEMISTRY.values())
    assert painted <= {entry.colour for entry in entries}, (
        "the sequence paints a colour the key does not explain")


def test_the_chemistry_key_lists_the_residues_in_each_class(qapp):
    entries = key_entries("chemistry", numbering="human")
    letters = "".join(entry.detail for entry in entries)
    for residue in "AVLIMFWPCSTNQGYDEKRH":
        assert residue in letters, f"{residue} is in no class"


def test_the_variant_key_matches_what_the_window_paints(qapp):
    """The classes the window colours by, with the same colours."""
    entries = key_entries("variants", numbering="human")
    said = {entry.label: entry.colour for entry in entries}
    assert said.get("Gain of function") == "#f26d6d"
    assert said.get("Loss of function") == "#6fb1ff"
    assert said.get("Engineered") == "#8a919e"


def test_the_domain_key_comes_from_the_palette_not_a_copy_of_it(qapp):
    """Domains are data, so a hand-written list would go stale."""
    from piezo1.render.colormaps import load_domain_palette

    palette = load_domain_palette("human")
    entries = key_entries("domain", numbering="human")
    named = {entry.label for entry in entries}
    for domain in palette.domains:
        if domain[palette.species]["start"] is not None:
            assert domain.get("name", "") in named, (
                f"{domain.get('name')} is drawn but not in the key")


def test_the_window_can_open_the_key(qapp):
    from piezo1.ui.sequence_window import SequenceWindow

    window = SequenceWindow(None)
    try:
        assert hasattr(window, "show_key")
        dialog = window.show_key()
        assert dialog is not None and dialog.isVisible()

        # It must follow the mode, not show whatever it was built with: a key
        # for the wrong scheme is worse than none.
        for index, (_label, mode) in enumerate(COLOUR_MODES):
            window.colour_combo.setCurrentIndex(index)
            said = dialog.body_text().lower()
            if mode == "chemistry":
                assert "hydrophobic" in said
            elif mode == "variants":
                assert "gain of function" in said
            elif mode == "sites":
                assert "curated" in said
            elif mode == "plain":
                assert "same" in said
    finally:
        window.close()


# ------------------------------------- the sequence and the 3-D view agree


def _hue(rgb) -> float:
    import colorsys
    return colorsys.rgb_to_hsv(*rgb)[0]


def test_the_sequence_and_the_viewport_agree_about_what_each_colour_means():
    """The same protein must not say opposite things in two windows.

    The sequence window used to paint hydrophobic residues blue and basic ones
    orange, which is the viewport's scheme exactly reversed: blue there is
    polar (`hydrophobicity_colors`) and orange apolar. A reader moving between
    the two would have read every hydrophobic patch as charged.
    """
    from piezo1.render.colormaps import RESIDUE_COLORS, hex_to_rgb
    from piezo1.ui.sequence_view import CHEMISTRY

    pairs = {"hydrophobic": ("A", "ALA"), "polar": ("S", "SER"),
             "acidic": ("D", "ASP"), "basic": ("K", "LYS")}
    for cls, (one, three) in pairs.items():
        in_sequence = _hue(hex_to_rgb(CHEMISTRY[one]))
        in_view = _hue(RESIDUE_COLORS[three])
        apart = min(abs(in_sequence - in_view), 1.0 - abs(in_sequence - in_view))
        assert apart < 0.08, (
            f"{cls} is hue {in_sequence:.2f} in the sequence and "
            f"{in_view:.2f} in the 3-D view")


def test_hydrophobic_is_the_warm_colour_in_both():
    """The direction that matters: the viewport's ramp is blue polar to
    orange apolar, so hydrophobic must not be blue anywhere."""
    from piezo1.render.colormaps import hex_to_rgb
    from piezo1.ui.sequence_view import CHEMISTRY

    r, g, b = hex_to_rgb(CHEMISTRY["A"])
    assert r > b, f"hydrophobic is drawn cool ({CHEMISTRY['A']})"
    r, g, b = hex_to_rgb(CHEMISTRY["K"])
    assert b > r, f"basic is drawn warm ({CHEMISTRY['K']})"
