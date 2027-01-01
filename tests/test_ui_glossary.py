"""**Every glossary term can really be shown, on the running viewer.**

``test_glossary.py`` checks that each term's *show me* names something that
exists. What it cannot check is that pressing it does anything: a ``draw``
term's menu label has to be in the real menu bar, a ``match`` term's residues
have to land on the model as a selection, a ``colour`` term has to change the
renderer's colouring, and a ``feature`` term has to take the reader to the
control. All twenty-four are pressed here, and what changed is read back.

The hover is the other half. It is driven as Qt drives it — a tooltip event
over the tutorial panel's prose — because the interesting part is finding the
word under the cursor in text, and no word list would get "B-factor" right.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtCore import QEvent, QPoint  # noqa: E402
from PyQt6.QtGui import QHelpEvent  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.config import RenderSettings, STRUCTURE_DIR  # noqa: E402
from piezo1.glossary import TERMS, term_by_word  # noqa: E402
from piezo1.ui.glossary_show import show_term  # noqa: E402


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


# ------------------------------------------------------- show me, pressed

@pytest.mark.parametrize("term", TERMS, ids=[t.word for t in TERMS])
def test_every_term_shows_something_and_says_what_it_did(term, window, app):
    said = show_term(window, term)
    app.processEvents()
    assert said, f"{term.word}: show me reported nothing"
    for phrase in ("is not in this build", "names nothing", "not a way of"):
        assert phrase not in said, f"{term.word}: {said}"


def test_a_part_of_the_channel_is_marked_on_the_model(window, app):
    """The gate is three residues per protomer, so nine atoms' worth."""
    window._highlight([], "")
    said = show_term(window, term_by_word("gate"))
    app.processEvents()
    assert window.selected_residues == [2447, 2450, 2454], said
    assert "3 residues marked" in said
    assert window.view.highlight is not None
    assert int(window.view.highlight.sum()) > 0, "nothing was painted gold"


def test_a_colouring_term_recolours_the_model(window, app):
    window.structure_panel.set_state(color_by="domain")
    app.processEvents()
    said = show_term(window, term_by_word("pLDDT"))
    app.processEvents()
    assert window.view.color_by.value == "plddt", said
    window.structure_panel.set_state(color_by="domain")
    app.processEvents()


def test_a_drawing_term_ticks_the_toggle_that_draws_it(window, app):
    action = window.actions_by_label["Dome surface"]
    if action.isChecked():
        action.setChecked(False)
    said = show_term(window, term_by_word("dome"))
    app.processEvents()
    assert action.isChecked(), said
    action.setChecked(False)
    app.processEvents()


def test_a_measured_term_takes_the_reader_to_the_control(window, app):
    said = show_term(window, term_by_word("RMSD"))
    app.processEvents()
    assert window.rail.current() == "Compare", said
    assert window.group_panels["Compare"].is_open("Superpose a structure")


def test_a_term_whose_residues_are_not_annotated_here_says_so(window):
    """Honesty over a silent no-op: 6KG7 is PIEZO2 and carries no domains."""
    from piezo1.glossary import Term

    made_up = Term("nothing", "A part this project does not annotate.",
                   "match:the left-hand bit", "this test")
    said = show_term(window, made_up)
    assert "nothing called" in said and window.selected_residues != []


# ------------------------------------------------------------- the hover

@pytest.fixture
def step_body(window, app):
    """The tutorial prose, on screen: a hidden widget has no layout, so a
    cursor position in it would be the start of the document whatever the
    hover aimed at."""
    window._show_tour_dock()
    app.processEvents()
    body = window.tour_panel.body
    assert body.isVisible(), "the step's prose is not on screen to hover over"
    return body


def test_hovering_a_term_in_a_step_gives_its_sentence(window, app, step_body):
    """The tooltip is answered from the text, not from a word list."""
    tips = window.glossary_tips
    body = step_body
    body.setPlainText("The B-factor column is refused when it is grouped.")
    app.processEvents()
    cursor = body.document().find("factor")
    # Aim at the middle of the word: a cursor position is a boundary, and the
    # end of "factor" is also the start of the space after it.
    cursor.setPosition(cursor.selectionStart() + 3)
    point = body.cursorRect(cursor).center()
    handled = tips.eventFilter(
        body, QHelpEvent(QEvent.Type.ToolTip, point, body.mapToGlobal(point)))
    assert handled, "the hover was not answered at all"
    word, html = tips.last_tip
    assert word == "B-factor"
    assert "mobility with local resolution" in html
    assert "show it on the model" in html.lower()


def test_hovering_a_word_nobody_defined_is_left_alone(window, step_body):
    tips = window.glossary_tips
    body = step_body
    body.setPlainText("The propeller sweeps round.")
    cursor = body.document().find("propeller")
    cursor.setPosition(cursor.selectionStart() + 3)
    point = body.cursorRect(cursor).center()
    assert not tips.eventFilter(
        body, QHelpEvent(QEvent.Type.ToolTip, point, body.mapToGlobal(point)))


def test_the_prose_surfaces_are_watched(window):
    """A glossary nobody can hover is a glossary nobody reads."""
    panel = window.tour_panel
    for widget in (panel.body, panel.try_this, panel.measurement):
        assert widget.hasMouseTracking(), widget


def test_the_hover_can_show_the_term_it_just_explained(window, app):
    tips = window.glossary_tips
    window._highlight([], "")
    said = tips.show(term_by_word("beam"))
    app.processEvents()
    assert said and window.selected_residues, said
    assert min(window.selected_residues) >= 1305


# ------------------------------------------------------------ the window

def test_the_glossary_window_lists_every_term_with_its_source(window, app):
    window._show_glossary()
    glossary = window._glossary_window
    try:
        assert glossary.terms.count() == len(TERMS)
        assert not glossary.isModal(), "it is read while driving the viewer"
        assert glossary.select("wetting")
        assert "AUROC 0.59" in glossary.sentence.text()
        assert "Source:" in glossary.sentence.text()
    finally:
        glossary.close()


def test_the_glossary_window_filters_to_what_was_typed(window):
    window._show_glossary()
    glossary = window._glossary_window
    try:
        glossary.query.setText("pore")
        assert glossary.terms.count() >= 1
        assert glossary.terms.count() < len(TERMS)
        glossary.query.setText("xylophone")
        assert glossary.terms.count() == 0
        assert "No term here" in glossary.sentence.text()
        glossary.query.setText("")
    finally:
        glossary.close()


def test_show_me_in_the_window_acts_on_the_model(window, app):
    window._highlight([], "")
    window._show_glossary("Yoda1")
    glossary = window._glossary_window
    try:
        said = glossary.show_current()
        app.processEvents()
        assert glossary.current_term().word == "Yoda1"
        assert window.selected_residues == [1718, 2075, 2078], said
        assert said in window.status_label.text()
    finally:
        glossary.close()


def test_the_glossary_is_reachable_from_the_menu(window):
    action = window.actions_by_label.get("Glossary…")
    assert action is not None
    assert action.toolTip()
    action.trigger()
    assert window._glossary_window.isVisible()
    window._glossary_window.close()
