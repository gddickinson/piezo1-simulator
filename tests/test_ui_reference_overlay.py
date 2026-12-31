"""The reader's own copy of a figure, over the viewport.

Deliberately dumb: no automatic registration. The reader's eye is better
at matching a projection than anything we would write, and a fit that is
subtly wrong is worse than none.

Nothing it opens is copied into the project. The path is remembered; the
pixels are not.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from PyQt6.QtGui import QColor, QImage  # noqa: E402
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
def host(qapp):
    """A plain widget to host the overlay: the viewport needs GL."""
    from PyQt6.QtWidgets import QWidget
    w = QWidget()
    w.resize(800, 600)
    yield w
    w.deleteLater()


@pytest.fixture
def overlay(host):
    from piezo1.ui.reference_overlay import ReferenceOverlay
    return ReferenceOverlay(host)


def _image(tmp_path, name, width, height):
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor(200, 30, 30))
    path = tmp_path / name
    assert image.save(str(path))
    return path


def test_loading_an_image_reports_success_and_remembers_the_path(
        overlay, tmp_path):
    path = _image(tmp_path, "fig.png", 400, 300)
    assert overlay.load(str(path)) is True
    assert overlay.loaded_path == str(path)


def test_loading_something_that_is_not_an_image_returns_false(
        overlay, tmp_path):
    bad = tmp_path / "notes.txt"
    bad.write_text("this is not a figure")
    assert overlay.load(str(bad)) is False
    assert overlay.loaded_path == ""


def test_loading_a_missing_file_returns_false(overlay, tmp_path):
    assert overlay.load(str(tmp_path / "nope.png")) is False


def test_a_tall_image_is_letterboxed_not_stretched(overlay, tmp_path):
    """A multi-panel page over a wide viewport must keep its shape."""
    overlay.load(str(_image(tmp_path, "tall.png", 400, 2000)))
    rect = overlay.fitted_rect()
    assert rect.height() <= overlay.height()
    assert rect.width() <= overlay.width()
    assert abs(rect.width() / rect.height() - 400 / 2000) < 0.01


def test_a_wide_image_is_letterboxed_too(overlay, tmp_path):
    overlay.load(str(_image(tmp_path, "wide.png", 2000, 300)))
    rect = overlay.fitted_rect()
    assert rect.width() <= overlay.width()
    assert rect.height() <= overlay.height()
    assert abs(rect.width() / rect.height() - 2000 / 300) < 0.05


def test_opacity_is_clamped_to_zero_and_one(overlay, tmp_path):
    overlay.load(str(_image(tmp_path, "f.png", 400, 300)))
    overlay.set_opacity(5.0)
    assert overlay.opacity == 1.0
    overlay.set_opacity(-2.0)
    assert overlay.opacity == 0.0


def test_scaling_grows_the_fitted_rect(overlay, tmp_path):
    overlay.load(str(_image(tmp_path, "f.png", 400, 300)))
    before = overlay.fitted_rect().width()
    overlay.set_scale(2.0)
    assert overlay.fitted_rect().width() > before


def test_nudging_moves_the_image(overlay, tmp_path):
    overlay.load(str(_image(tmp_path, "f.png", 400, 300)))
    before = overlay.fitted_rect().left()
    overlay.nudge(30, 0)
    assert overlay.fitted_rect().left() == before + 30


def test_clear_forgets_the_image_and_its_path(overlay, tmp_path):
    overlay.load(str(_image(tmp_path, "f.png", 400, 300)))
    overlay.clear()
    assert overlay.loaded_path == ""
    assert overlay.fitted_rect().isEmpty()


def test_flipping_is_remembered(overlay, tmp_path):
    overlay.load(str(_image(tmp_path, "f.png", 400, 300)))
    assert overlay.flipped is False
    overlay.flip()
    assert overlay.flipped is True


def test_an_empty_overlay_paints_without_raising(overlay):
    overlay.grab()


def test_nothing_is_copied_into_the_project(overlay, tmp_path):
    """The repository must not accumulate anyone's figures."""
    from piezo1.config import DATA_DIR

    before = set()
    if DATA_DIR.exists():
        before = {p for p in DATA_DIR.rglob("*") if p.is_file()}
    overlay.load(str(_image(tmp_path, "f.png", 400, 300)))
    after = set()
    if DATA_DIR.exists():
        after = {p for p in DATA_DIR.rglob("*") if p.is_file()}
    assert after == before


def test_a_flipped_image_actually_paints(overlay, tmp_path):
    """Remembering the flag is not the same as being able to draw it."""
    overlay.load(str(_image(tmp_path, "f.png", 400, 300)))
    overlay.flip()
    overlay.grab()


def test_flipping_mirrors_the_pixels(overlay, tmp_path):
    """A left-right mirror, not a no-op that only sets a flag."""
    image = QImage(4, 1, QImage.Format.Format_RGB32)
    image.setPixelColor(0, 0, QColor(255, 0, 0))
    for x in range(1, 4):
        image.setPixelColor(x, 0, QColor(0, 0, 255))
    path = tmp_path / "sided.png"
    image.save(str(path))
    overlay.load(str(path))
    plain = overlay.rendered().toImage()
    overlay.flip()
    mirrored = overlay.rendered().toImage()
    assert plain != mirrored


# -------------------------------------------------------- reaching it as a user

@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    yield win
    win.close()


def test_the_viewport_carries_a_reference_overlay(window):
    from piezo1.ui.reference_overlay import ReferenceOverlay
    assert isinstance(window.viewport.reference, ReferenceOverlay)


def test_the_overlay_resizes_with_the_viewport(window):
    window.viewport.resize(640, 480)
    assert window.viewport.reference.size() == window.viewport.size()


def test_the_feature_registry_lists_the_reference_overlay():
    from piezo1.ui.feature_map import feature_by_key
    assert feature_by_key("compare.reference_image") is not None
