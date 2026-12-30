"""Markers: how prose names a control without being able to lie about it."""

from __future__ import annotations

from piezo1.ui.markers import (markers_in, render_html, render_text,
                               unresolved)


def test_a_marker_renders_as_the_control_name_in_bold():
    assert render_html("Open [[Annotate ▸ Sequences]] now") == (
        "Open <b>Annotate ▸ Sequences</b> now")


def test_a_marker_renders_as_plain_text_without_brackets():
    assert render_text("Open [[Annotate ▸ Sequences]] now") == (
        "Open Annotate ▸ Sequences now")


def test_prose_without_markers_is_returned_unchanged():
    assert render_html("Drag across the sequence.") == "Drag across the sequence."
    assert render_text("Drag across the sequence.") == "Drag across the sequence."


def test_markers_are_listed_by_path():
    assert markers_in(
        "[[Measure ▸ Pore profile]] and [[Annotate ▸ Sequences]]") == (
        "Measure ▸ Pore profile", "Annotate ▸ Sequences")


def test_prose_with_no_markers_lists_none():
    assert markers_in("Nothing here.") == ()


def test_an_unresolvable_marker_is_reported():
    assert unresolved("[[Measure ▸ Nothing of the kind]]") == (
        "Measure ▸ Nothing of the kind",)
    assert unresolved("[[Annotate ▸ Sequences]]") == ()


def test_an_unresolvable_marker_still_renders_and_does_not_raise():
    """Review Focus 2: a lab's own pack is user data no test can see.

    Rendering must never consult the registry, so a pack that names a control
    this build does not have still reads as prose instead of crashing the
    panel or being refused.
    """
    assert render_html("[[Measure ▸ Nothing of the kind]]") == (
        "<b>Measure ▸ Nothing of the kind</b>")
    assert render_text("[[Measure ▸ Nothing of the kind]]") == (
        "Measure ▸ Nothing of the kind")


def test_plain_text_rendering_never_leaks_brackets_or_markup():
    """Review Focus 3: the status bar takes no HTML."""
    rendered = render_text("Press [[Measure ▸ Pore profile]] first")
    assert "[[" not in rendered and "]]" not in rendered
    assert "<b>" not in rendered


def test_several_markers_in_one_sentence_all_render():
    assert render_html("[[Measure ▸ Pockets]] then [[Structure ▸ Pockets]]") == (
        "<b>Measure ▸ Pockets</b> then <b>Structure ▸ Pockets</b>")


def test_the_renderer_imports_no_qt():
    from pathlib import Path

    import piezo1.ui.markers as module
    assert "PyQt6" not in Path(module.__file__).read_text()
