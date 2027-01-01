"""Undo covers what the reader made, and nothing the application computed.

The boundary is the point: a selection, a label and a measurement go back; a
pore profile, a structure load and a parameter change do not, because none of
those is an edit and "undoing" one would change a number rather than a choice.
This file pins both halves, and the stack's own rule that marks do not survive
a structure change — a label's anchor is a world coordinate in the frame of the
entry it was made on.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402
from piezo1.ui.undo import DEPTH  # noqa: E402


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


@pytest.fixture
def fresh(window):
    """A window whose stack starts at the structure as it loaded."""
    window._highlight([], "")
    window.undo.clear()
    return window


def test_a_selection_goes_back_and_forward(fresh):
    fresh._highlight([2456], "first")
    fresh._highlight([2475, 2476], "second")
    assert fresh.selected_residues == [2475, 2476]

    assert fresh.undo.undo()
    assert fresh.selected_residues == [2456]
    assert fresh.undo.undo()
    assert fresh.selected_residues == []

    assert fresh.undo.redo()
    assert fresh.selected_residues == [2456]
    assert fresh.undo.redo()
    assert fresh.selected_residues == [2475, 2476]


def test_undoing_with_nothing_to_undo_says_so(fresh):
    assert not fresh.undo.undo()
    assert "nothing to undo" in fresh.status_label.text()
    assert not fresh.undo.redo()
    assert "nothing to redo" in fresh.status_label.text()


def test_the_step_is_named_by_what_it_would_take_back(fresh):
    fresh._highlight([2456], "the gate")
    assert "the gate" in fresh.undo.undo_description()
    fresh.undo.undo()
    assert "the gate" in fresh.status_label.text()


def test_reselecting_the_same_residues_adds_no_step(fresh):
    fresh._highlight([2456], "the gate")
    back, _forward = fresh.undo.depth()
    fresh._highlight([2456], "the gate")
    assert fresh.undo.depth()[0] == back, (
        "a path that re-applies the marks it already has must not fill the "
        "stack with steps that undo nothing")


def test_a_new_change_drops_what_was_undone(fresh):
    fresh._highlight([2456], "first")
    fresh._highlight([2475], "second")
    fresh.undo.undo()
    fresh._highlight([2480], "third")
    assert not fresh.undo.can_redo
    assert fresh.selected_residues == [2480]


def test_a_label_goes_back(fresh):
    from piezo1.ui.labels import Label, ResidueAnchor

    fresh.label_store.add("notes", Label(
        text="here", anchor=ResidueAnchor(res_seq=2456, chain="A"), key="a"))
    fresh.undo.record("a label")
    assert fresh.label_store.get("notes").labels

    fresh.undo.undo()
    assert not fresh.label_store.get("notes").labels
    fresh.undo.redo()
    assert [x.text for x in fresh.label_store.get("notes").labels] == ["here"]


def test_loading_a_structure_empties_the_stack(fresh):
    fresh._highlight([2456], "the gate")
    assert fresh.undo.can_undo
    fresh.load_structure("7WLT")
    assert not fresh.undo.can_undo, (
        "marks belong to the entry they were made on")
    assert not fresh.undo.can_redo
    fresh.load_structure("8YEZ")


def test_the_stack_does_not_grow_without_bound(fresh):
    for n in range(DEPTH + 20):
        fresh._highlight([2400 + n], f"residue {2400 + n}")
    assert fresh.undo.depth()[0] <= DEPTH


def test_undoing_does_not_record_itself(fresh):
    fresh._highlight([2456], "first")
    fresh._highlight([2475], "second")
    back, _ = fresh.undo.depth()
    fresh.undo.undo()
    assert fresh.undo.depth() == (back - 1, 1)


def test_a_computed_result_is_not_offered_for_undo(fresh):
    """Nothing in the stack describes an analysis, a camera or a style."""
    fresh._highlight([2456], "the gate")
    snapshot = fresh.undo.snapshot("now")
    assert set(vars(snapshot)) == {"residues", "label", "chains",
                                   "label_sets", "measurements", "description"}
