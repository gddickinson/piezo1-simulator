"""Fetching an entry by code: what is accepted, and what arrives.

No test here goes to the network. The download itself is
:func:`piezo1.io.fetch.fetch_pdb`, which has its own content checks; what is
tested is the path around it — which strings are PDB codes, that an entry
already on the disk is opened rather than fetched again, and that what arrives
is read as an opened file (its numbering measured) rather than as a catalogued
PIEZO entry.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402
from piezo1.ui.fetch_entry import valid_code  # noqa: E402


@pytest.mark.parametrize("text, expected", [
    ("8yez", "8YEZ"), ("8YEZ", "8YEZ"), (" 6b3r ", "6B3R"),
    ("pdb_00008yez", "8YEZ"),
    ("8YEZZ", ""), ("YEZ8", ""), ("", ""), ("piezo1", ""),
    ("8YE", ""), ("../../etc/passwd", ""), ("8YEZ.cif", ""),
])
def test_only_a_pdb_code_is_accepted(text, expected):
    """Four characters, first a digit — and nothing that is a path."""
    assert valid_code(text) == expected


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance()
    if instance is None:
        try:
            instance = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return instance


@pytest.fixture(scope="module")
def window(app):
    if not (STRUCTURE_DIR / "8YEZ.cif").exists():
        pytest.skip("no structures downloaded; run python -m piezo1.io.fetch")
    from piezo1.render.scene import Scene
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.resize(1200, 800)
    win.show()
    app.processEvents()
    try:
        ctx = moderngl.create_standalone_context(require=410)
    except Exception as exc:                           # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")
    scene = Scene(ctx, RenderSettings(samples=1))
    scene.resize(1200, 800)
    win.viewport.scene = scene
    win._on_scene_ready(scene)
    app.processEvents()
    if win.structure is None:
        pytest.skip("no default structure could be loaded")
    yield win
    for controller in ("analysis", "physics", "overlay"):
        cleanup = getattr(getattr(win, controller, None), "cleanup", None)
        if cleanup is not None:
            cleanup()
    app.processEvents()
    win.close()


def test_an_entry_already_here_is_opened_without_the_network(window, monkeypatch):
    """7WLT is in the catalogue and on the disk: nothing is downloaded."""
    if not (STRUCTURE_DIR / "7WLT.cif").exists():
        pytest.skip("7WLT not downloaded")

    def refuse(*args, **kwargs):                  # pragma: no cover
        raise AssertionError("the network was used for a file already here")

    monkeypatch.setattr("piezo1.ui.fetch_entry.fetch_pdb", refuse)
    assert window.fetch_entry("7WLT")
    assert window.structure.name.upper().startswith("7WLT")
    # Read as an opened file, with its own numbering measured off the file.
    assert window.record.from_file
    assert window.record.numbering_species == "mouse"
    assert "mouse numbering" in window.status_label.text()
