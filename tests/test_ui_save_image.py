"""Saving the view as an image, labels included.

The labels are painted by a child widget of the viewport, so
``viewport.grab()`` carries them while a GL framebuffer read would not.
That is the whole reason this is a method and not a one-liner.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from PyQt6.QtGui import QImage  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402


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
def window(qapp, human_structure):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    win.structure = human_structure
    win.viewport.resize(400, 300)
    yield win
    win.close()


def test_it_writes_a_png_the_size_of_the_viewport(window, tmp_path):
    out = tmp_path / "view.png"
    assert window.save_view_image(str(out)) is True
    image = QImage(str(out))
    assert (image.width(), image.height()) == (window.viewport.width(),
                                               window.viewport.height())


def test_a_scale_of_two_writes_twice_the_pixels(window, tmp_path):
    """A talk slide needs more than screen resolution."""
    out = tmp_path / "big.png"
    assert window.save_view_image(str(out), scale=2) is True
    image = QImage(str(out))
    assert image.width() == window.viewport.width() * 2


def test_the_labels_are_in_the_saved_image(window, tmp_path):
    """A framebuffer read would make these two files identical.

    The projector is stubbed to a point well inside the widget: offscreen
    has no GL camera, so a real projection would return None and the
    test would pass without a label ever being painted.
    """
    from piezo1.ui.labels import Label, ResidueAnchor

    window.viewport.overlay.project = lambda xyz: (200.0, 160.0)
    bare = tmp_path / "bare.png"
    window.save_view_image(str(bare))
    window.label_store.add("t", Label("gate", ResidueAnchor(2496)))
    window.refresh_labels()
    labelled = tmp_path / "labelled.png"
    window.save_view_image(str(labelled))
    assert window.viewport.overlay_annotations, "no label was drawn"
    assert bare.read_bytes() != labelled.read_bytes()


def test_an_unwritable_path_returns_false_rather_than_raising(window,
                                                              tmp_path):
    missing = tmp_path / "no-such-dir" / "view.png"
    assert window.save_view_image(str(missing)) is False


def test_a_scale_below_one_is_treated_as_one(window, tmp_path):
    out = tmp_path / "small.png"
    assert window.save_view_image(str(out), scale=0) is True
    assert QImage(str(out)).width() == window.viewport.width()


def test_the_feature_registry_lists_saving_the_view():
    from piezo1.ui.feature_map import feature_by_key
    assert feature_by_key("learn.save_image") is not None
