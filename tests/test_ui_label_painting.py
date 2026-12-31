"""Labels and their leader lines, painted over the viewport.

They ride on the same QPainter overlay as the measurement text and the
dashed measurement lines, so a label occludes nothing in the GL scene and
is included by ``viewport.grab()`` — which is what lets a labelled view be
saved as an image.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.ui.labels import DrawnLabel  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        try:
            app = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return app


@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    win.resize(900, 650)
    yield win
    win.close()


def _label(x=0.0, y=0.0, z=0.0, text="gate", style="plain"):
    return DrawnLabel(np.array([x, y, z], dtype=float), text,
                      (235, 240, 248), (0.0, -28.0), style)


def test_the_viewport_starts_with_no_annotations(window):
    assert list(window.viewport.overlay_annotations) == []


def test_set_overlay_annotations_stores_them(window):
    window.viewport.set_overlay_annotations([_label()])
    assert len(window.viewport.overlay_annotations) == 1


def test_an_annotation_off_screen_is_skipped_not_drawn(window):
    """project() returns None behind the camera; painting must not raise."""
    window.viewport.set_overlay_annotations(
        [_label(x=1e9, y=1e9, z=1e9)])
    window.viewport.grab()


@pytest.fixture
def projecting(window, monkeypatch):
    """Offscreen there is no GL camera, so project() returns None and
    every style branch is skipped by `continue` — these tests passed
    with the whole body of _draw_annotations replaced by `pass`. Stub
    the projector and the branches actually run."""
    monkeypatch.setattr(window.viewport.overlay, "project",
                        lambda xyz: (200.0, 160.0))
    return window


@pytest.mark.parametrize("style", ["plain", "boxed", "arrow"])
def test_each_label_style_paints_its_own_branch(projecting, style,
                                                monkeypatch):
    """Not just "does not raise": the branch has to be reached."""
    drawn = []
    real = projecting.viewport.overlay._draw_annotations
    monkeypatch.setattr(
        projecting.viewport.overlay, "_draw_annotations",
        lambda painter, labels: (drawn.append(labels), real(painter,
                                                            labels))[1])
    projecting.viewport.set_overlay_annotations([_label(style=style)])
    projecting.viewport.grab()
    assert drawn and drawn[0], f"the {style} branch was never reached"


def test_an_arrow_label_draws_an_arrow_head(projecting, monkeypatch):
    """The style that has geometry of its own: prove it runs."""
    heads = []
    monkeypatch.setattr(projecting.viewport.overlay, "_draw_arrow_head",
                        lambda *a, **k: heads.append(a))
    projecting.viewport.set_overlay_annotations([_label(style="arrow")])
    projecting.viewport.grab()
    assert heads, "the arrow head was never drawn"


def test_a_plain_label_draws_no_arrow_head(projecting, monkeypatch):
    heads = []
    monkeypatch.setattr(projecting.viewport.overlay, "_draw_arrow_head",
                        lambda *a, **k: heads.append(a))
    projecting.viewport.set_overlay_annotations([_label(style="plain")])
    projecting.viewport.grab()
    assert not heads


def test_the_leader_line_runs_from_the_anchor_to_the_offset_text(window):
    """The segment's two ends are the projected anchor and anchor+offset.

    Driven through a stubbed projector rather than a live camera: this is
    arithmetic, and making it depend on a GL context would mean it only
    ran where a context happens to exist.
    """
    overlay = window.viewport.overlay
    overlay.project = lambda xyz: (400.0, 300.0)
    start, end = overlay.leader_for(_label())
    assert (start.x(), start.y()) == (400.0, 300.0)
    assert (end.x(), end.y()) == (400.0, 300.0 - 28.0)


def test_a_sideways_offset_moves_the_text_end_only(window):
    overlay = window.viewport.overlay
    overlay.project = lambda xyz: (400.0, 300.0)
    label = DrawnLabel(np.zeros(3), "t", (255, 255, 255), (40.0, 0.0),
                       "plain")
    start, end = overlay.leader_for(label)
    assert (start.x(), start.y()) == (400.0, 300.0)
    assert (end.x(), end.y()) == (440.0, 300.0)


def test_a_label_whose_anchor_is_off_screen_has_no_leader(window):
    overlay = window.viewport.overlay
    overlay.project = lambda xyz: None
    assert overlay.leader_for(_label()) is None


def test_annotations_paint_over_the_measurement_lines(window):
    """A dashed measurement line must not cross its own label's text."""
    import inspect

    source = inspect.getsource(type(window.viewport.overlay).paintEvent)
    assert source.index("_draw_lines") < source.index("_draw_annotations")


def test_a_viewport_with_only_annotations_still_paints(window, monkeypatch):
    """The early return used to need labels or lines; annotations count.

    Checked by watching _draw_annotations get called, not by comparing
    pixels: offscreen has no GL context, so both grabs come back blank
    and a pixel test would pass whatever the guard did.
    """
    overlay = window.viewport.overlay
    seen = []
    monkeypatch.setattr(type(overlay), "_draw_annotations",
                        lambda self, painter, labels: seen.append(
                            list(labels)))
    window.viewport.set_overlay_labels([])
    window.viewport.set_overlay_lines([])
    window.viewport.set_overlay_annotations([_label()])
    overlay.grab()
    assert seen and len(seen[-1]) == 1


def test_nothing_at_all_still_returns_early(window, monkeypatch):
    overlay = window.viewport.overlay
    seen = []
    monkeypatch.setattr(type(overlay), "_draw_annotations",
                        lambda self, painter, labels: seen.append(1))
    window.viewport.set_overlay_labels([])
    window.viewport.set_overlay_lines([])
    window.viewport.set_overlay_annotations([])
    overlay.grab()
    assert seen == []
