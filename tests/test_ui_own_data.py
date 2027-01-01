"""A reader's own table, painted on the model — and refused when it cannot be.

The join is by residue number, so the failure this guards is a table painted at
the wrong positions: a table whose residue letters disagree with the
coordinates is a table in another numbering, and painting it would put every
value 22-24 residues from where it belongs with nothing on screen saying so.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402
from piezo1.core.structure import AA3TO1  # noqa: E402
from piezo1.render.representation_types import ColorBy  # noqa: E402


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
    win.load_structure("8YEZ")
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


def _held(structure) -> dict[int, str]:
    out: dict[int, str] = {}
    for number, name in zip(structure.res_seq, structure.res_name):
        out.setdefault(int(number), AA3TO1.get(str(name), "X"))
    return out


@pytest.fixture
def right_table(window, tmp_path):
    """Twenty residues this entry models, with the letters it actually holds."""
    held = _held(window.structure)
    numbers = sorted(n for n in held if held[n] != "X")[:20]
    path = tmp_path / "mine.csv"
    path.write_text("residue,wt,my_score\n" + "".join(
        f"{n},{held[n]},{i / 10:.2f}\n" for i, n in enumerate(numbers)))
    return path, numbers


def test_a_table_is_read_and_held_against_the_entry(window, right_table):
    path, numbers = right_table
    assert window.own_data.load(path)
    said = window.status_label.text()
    assert f"{len(numbers)} of {len(numbers)} residue numbers are modelled" in said
    assert window.own_data.check.letter_mismatches == ()


def test_colouring_paints_the_table_and_greys_what_it_omits(window, right_table):
    path, numbers = right_table
    window.own_data.load(path)
    assert window.own_data.show(True, "my_score")
    assert window.view.color_by is ColorBy.VALUE

    values = np.asarray(window.view.values, dtype=float)
    assert len(values) == window.structure.n_atoms
    listed = np.isin(window.structure.res_seq, np.array(numbers))
    assert not np.isnan(values[listed]).any(), "a listed residue has no value"
    assert np.isnan(values[~listed]).all(), (
        "a residue the table does not mention must be nan, so it draws "
        "mid-grey rather than at the bottom of the scale")
    said = window.status_label.text()
    assert "NOT MEASURED HERE" in said and "my_score" in said
    assert "MID-GREY" in said


def test_an_unmeasured_residue_is_grey_rather_than_the_lowest_colour():
    """The colour map itself, independent of the window."""
    from piezo1.render.colormaps import value_colors

    colours = value_colors(np.array([0.0, 0.5, 1.0, np.nan]))
    assert np.allclose(colours[3], [0.55, 0.55, 0.55])
    assert not np.allclose(colours[3], colours[0])


def test_a_table_in_another_numbering_is_refused(window, tmp_path):
    held = _held(window.structure)
    numbers = sorted(n for n in held if held[n] != "X")[:12]
    path = tmp_path / "wrong.csv"
    path.write_text("residue,wt,v\n" + "".join(
        f"{n},{'W' if held[n] != 'W' else 'G'},1\n" for n in numbers))

    window.own_data.load(path)
    assert not window.own_data.show(True, "v")
    assert "REFUSED" in window.status_label.text()
    assert not window.own_data.visible


def test_a_table_whose_residues_this_entry_does_not_model_is_refused(window,
                                                                     tmp_path):
    path = tmp_path / "elsewhere.csv"
    path.write_text("residue,v\n1,0.1\n2,0.2\n3,0.3\n")
    window.own_data.load(path)
    assert not window.own_data.show(True, "v")
    assert "REFUSED" in window.status_label.text()


def test_removing_everything_drawn_takes_the_colouring_off(window, right_table):
    from piezo1.ui.clear_drawn import clear_drawn

    path, _ = right_table
    window.own_data.load(path)
    window.own_data.show(True, "my_score")
    clear_drawn(window)
    assert not window.own_data.visible
    assert window.view.values is None


def test_loading_another_structure_drops_the_check_but_keeps_the_table(
        window, right_table):
    path, _ = right_table
    window.own_data.load(path)
    window.load_structure("7WLT")
    assert window.own_data.check is None, (
        "the check describes the entry that was replaced")
    assert window.own_data.table is not None, (
        "the table is the reader's file, not a measurement of the old entry")
    window.load_structure("8YEZ")


def test_a_result_window_writes_its_numbers_with_their_provenance(window,
                                                                  tmp_path):
    from piezo1.ui.result_dialog import ResultDialog

    dialog = ResultDialog("Ion permeation", {"conductance_ps": 25.4},
                          parent=window, structure_name="8YEZ",
                          species="human")
    path = tmp_path / "out.csv"
    assert dialog.save_csv(str(path)) == str(path)
    text = path.read_text()
    assert "# structure: 8YEZ" in text
    assert "# numbering: human" in text
    assert "conductance_ps,25.4" in text
    dialog.close()
