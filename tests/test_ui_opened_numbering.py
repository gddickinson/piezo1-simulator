"""An opened file is read in its own numbering, not the previous entry's.

The fault this pins: 7WLT opened through ``File ▸ Open structure…`` while the
human entry 8YEZ was loaded was read in **human** numbering, because the window
took the previous record's species. Its pore gate was then marked at human
2447/2450/2454 rather than at its own mouse 2473/2476/2480, and the status line
said nothing.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402
from piezo1.core.structure import Structure  # noqa: E402
from piezo1.io.registry import load_registry  # noqa: E402
from piezo1.ui.opened_record import (OpenedRecord,  # noqa: E402
                                     measure_opened_file)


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


def _path(pdb: str):
    record = load_registry().get(pdb)
    if record is None or not record.available:
        pytest.skip(f"{pdb} not available locally")
    return record.path


# ----------------------------------------------------------- the measurement


@pytest.mark.parametrize("pdb, expected", [("7WLT", "mouse"),
                                           ("8YEZ", "human")])
def test_the_file_states_its_own_numbering(pdb, expected):
    """Each file measures as the reference the registry records for it."""
    numbering, identity = measure_opened_file(Structure.from_file(_path(pdb)))
    assert numbering == expected, identity.summary()
    assert identity.identity > identity.runner_up_identity


def test_a_paralogue_file_is_read_as_the_paralogue_not_as_piezo1():
    """6KG7 is mouse PIEZO2: measured as itself, so the annotation is refused."""
    numbering, identity = measure_opened_file(
        Structure.from_file(_path("6KG7")))
    assert numbering == "mouse_piezo2", identity.summary()
    assert not OpenedRecord(pdb="6KG7", numbering_species=numbering).annotated


def test_a_splice_numbered_file_is_not_placed_and_is_put_to_the_reader():
    """6LQI is PIEZO1 in the Piezo1.1 isoform's own coordinates."""
    numbering, identity = measure_opened_file(
        Structure.from_file(_path("6LQI")))
    assert numbering == "", identity.summary()
    assert identity.splice is not None


# ------------------------------------------------------------- in the window


def test_opening_a_mouse_file_over_a_human_entry_keeps_mouse_numbering(window):
    """The regression itself, through the window's own open path."""
    window.load_structure("8YEZ")
    assert window.record.numbering_species == "human"

    window.show_opened_structure(Structure.from_file(_path("7WLT")))

    assert window.record is not None, "the record must carry the measurement"
    assert window.record.numbering_species == "mouse"
    assert window.record.from_file
    assert window.annotation_panel.species() == "mouse"
    assert window.view._species == "mouse"


def test_the_status_line_says_which_numbering_and_where_it_came_from(window):
    window.show_opened_structure(Structure.from_file(_path("7WLT")))
    said = window.status_label.text()
    assert "mouse numbering" in said
    assert "residues" in said


def test_a_declared_numbering_is_still_honoured(window):
    """A tutorial shipping its own model says what it is; nothing re-measures."""
    window.show_opened_structure(Structure.from_file(_path("7WLT")),
                                 species="mouse")
    assert window.record.numbering_species == "mouse"
    assert window.record.identity is None


def test_an_unplaceable_file_is_not_annotated_when_nothing_can_be_asked(window):
    """With ``ask`` off, an unplaceable file draws with annotation refused."""
    window.show_opened_structure(Structure.from_file(_path("6LQI")),
                                 ask=False)
    assert window.record.numbering_species == "unidentified"
    assert window.record.chosen_by_reader
    assert not window.record.annotated
    assert window.annotations.domains == []
    assert "NO ANNOTATION FOR THIS PROTEIN" in window.status_label.text()
