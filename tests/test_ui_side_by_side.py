"""**Two panes that really turn together, and a table that names its numbering.**

Driven on the real window with real GL contexts, because the two failures this
feature can have are both invisible to a mock. A camera link whose signal is
connected and does nothing leaves the interface claiming "turning both
together" over two panes pointing different ways; and a pane drawn from
deposited coordinates rather than the superposed copy looks like a
conformational change of up to 100 Å, which is exactly the conclusion somebody
would want to draw from it.

So the drag here is a real sequence of Qt mouse events through
``ViewportWidget``, and the comparison is the real ``OverlayWorker`` fit, run to
completion, with its numbers read back off the table the window shows.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtWidgets")
moderngl = pytest.importorskip("moderngl")

from PyQt6.QtCore import QPointF, Qt                         # noqa: E402
from PyQt6.QtGui import QMouseEvent                          # noqa: E402
from PyQt6.QtWidgets import QApplication                     # noqa: E402

from conftest import wait_until                              # noqa: E402
from piezo1.config import RenderSettings, STRUCTURE_DIR      # noqa: E402

REFERENCE = "7WLT"
PARTNER = "7WLU"


@pytest.fixture(scope="module")
def app():
    instance = QApplication.instance()
    if instance is None:
        try:
            instance = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return instance


def _scene(width: int = 640, height: int = 480):
    from piezo1.render.scene import Scene
    try:
        ctx = moderngl.create_standalone_context(require=410)
    except Exception as exc:                           # pragma: no cover
        pytest.skip(f"no OpenGL 4.1 context available: {exc}")
    scene = Scene(ctx, RenderSettings(samples=1))
    scene.resize(width, height)
    return scene


@pytest.fixture(scope="module")
def window(app):
    for pdb in (REFERENCE, PARTNER):
        if not (STRUCTURE_DIR / f"{pdb}.cif").exists():
            pytest.skip(f"{pdb} not downloaded; run python -m piezo1.io.fetch")
    from piezo1.ui.gl_widget import configure_surface_format
    from piezo1.ui.main_window import MainWindow

    configure_surface_format()
    win = MainWindow()
    win.resize(1200, 800)
    win.show()
    app.processEvents()
    win.viewport.scene = _scene(1200, 800)
    win._on_scene_ready(win.viewport.scene)
    app.processEvents()
    if win.structure is None:
        pytest.skip("no default structure could be loaded")
    win.load_structure(REFERENCE)
    app.processEvents()
    yield win
    for controller in ("analysis", "physics", "overlay", "side_by_side"):
        cleanup = getattr(getattr(win, controller, None), "cleanup", None)
        if cleanup is not None:
            cleanup()
    app.processEvents()
    win.close()


@pytest.fixture(scope="module")
def panes(window, app):
    """The side-by-side window, with a context attached to each pane.

    Offscreen Qt never calls ``initializeGL``, so the panes are handed the same
    kind of standalone context the other UI suites hand the main viewport.
    """
    window.side_by_side.open()
    view = window.side_by_side.view
    assert view is not None, "the window did not open"
    for viewport in view.panes():
        viewport.scene = _scene()
    window.side_by_side._draw_reference()
    app.processEvents()
    return view


def _press(view, x, y):
    view.mousePressEvent(QMouseEvent(
        QMouseEvent.Type.MouseButtonPress, QPointF(x, y),
        Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier))


def _drag(view, start, end, steps=12):
    _press(view, *start)
    for i in range(1, steps + 1):
        view.mouseMoveEvent(QMouseEvent(
            QMouseEvent.Type.MouseMove,
            QPointF(start[0] + (end[0] - start[0]) * i / steps,
                    start[1] + (end[1] - start[1]) * i / steps),
            Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier))
    view.mouseReleaseEvent(QMouseEvent(
        QMouseEvent.Type.MouseButtonRelease, QPointF(*end),
        Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier))


# ------------------------------------------------------- what is on screen

def test_each_pane_names_its_entry_and_the_numbering_it_is_read_in(panes, window):
    left = panes.headers["left"].text()
    assert left.startswith("LEFT — 7WLT")
    # 7WLT is a mouse entry and is read in mouse numbering; the pane says so
    # rather than inheriting the human default the panels start at.
    assert "mouse numbering" in left
    assert panes.headers["right"].text().startswith("RIGHT —")


def test_the_left_pane_draws_the_loaded_structure(panes, window):
    scene = panes.viewports["left"].scene
    assert scene is not None
    assert any(name.startswith("side:left") for name in scene.batches), (
        f"nothing drawn in the left pane; batches are {list(scene.batches)}")


def test_the_second_entry_is_offered_and_the_loaded_one_is_not(panes, window):
    offered = {panes.structure_combo.itemData(i)
               for i in range(panes.structure_combo.count())}
    assert PARTNER in offered
    assert REFERENCE not in offered, "the loaded entry is offered against itself"


# ------------------------------------------------------- the camera link

def test_dragging_one_pane_turns_the_other(panes, window, app):
    link = window.side_by_side._link
    link.set_enabled(True)
    before = np.array(panes.viewports["right"].scene.camera.rotation,
                      dtype=float)
    _drag(panes.viewports["left"], (200, 200), (320, 260))
    app.processEvents()
    after = np.array(panes.viewports["right"].scene.camera.rotation,
                     dtype=float)
    assert not np.allclose(before, after), (
        "the right pane did not move: the link is connected to nothing")
    assert link.agree(), "the two cameras ended up in different places"


def test_the_link_carries_zoom_and_pan_as_well_as_rotation(panes, window, app):
    link = window.side_by_side._link
    link.set_enabled(True)
    panes.viewports["left"].scene.camera.distance = 412.0
    panes.viewports["left"].scene.camera.pivot = np.array([3.0, -2.0, 1.0])
    panes.viewports["left"].camera_moved.emit()
    app.processEvents()
    right = panes.viewports["right"].scene.camera
    assert float(right.distance) == pytest.approx(412.0)
    assert np.allclose(np.asarray(right.pivot, dtype=float), [3.0, -2.0, 1.0])


def test_turning_the_link_off_leaves_the_other_pane_alone(panes, window, app):
    link = window.side_by_side._link
    link.set_enabled(False)
    before = np.array(panes.viewports["right"].scene.camera.rotation,
                      dtype=float)
    _drag(panes.viewports["left"], (200, 200), (300, 300))
    app.processEvents()
    assert np.allclose(before,
                       np.array(panes.viewports["right"].scene.camera.rotation,
                                dtype=float))
    link.set_enabled(True)                       # and re-syncs on the way in
    assert link.agree()


# -------------------------------------------------------- the comparison

def test_comparing_two_entries_draws_the_second_and_fills_the_table(
        panes, window, app):
    window.side_by_side.compare(PARTNER, "protomer")
    wait_until(app, lambda: window.side_by_side.table is not None,
               f"the comparison never finished: {panes.status.text()}",
               timeout=300.0)
    table = window.side_by_side.table

    scene = panes.viewports["right"].scene
    assert any(name.startswith("side:right") for name in scene.batches), (
        "the superposed copy was not drawn in the right pane")
    assert "superposed by the" in panes.headers["right"].text()
    assert "7WLU" in panes.headers["right"].text()

    # The numbers are the overlay controller's own, on this known pair.
    assert table.reference == REFERENCE and table.mobile == PARTNER
    assert 0.0 < table.rmsd < 40.0, table.rmsd
    assert table.n_common > 1000, table.n_common
    assert table.residues and table.domains
    assert table.max_displacement > table.rmsd

    rows = panes.table_view.domain_table.rowCount()
    assert rows == len(table.domains) > 0
    assert panes.table_view.residue_table.rowCount() > 0
    assert panes.table_view.pore_table.rowCount() == len(table.pore.rows)
    assert "RMSD" in panes.status.text() or "Å" in panes.status.text()


def test_the_right_pane_holds_the_fitted_copy_and_not_the_deposited_one(
        panes, window):
    """Drawing the deposited coordinates would look like a huge motion.

    7WLU's protomers are rematched (2, 1, 0) against 7WLT, so the fit turns it
    about the three-fold axis. Both entries reach the panes already in the
    canonical frame, and the fit moves the mobile copy a further 24.4 Å RMSD
    from where it arrived — twice the 12.28 Å the two structures differ by. A
    pane showing the coordinates it arrived with would read as a
    conformational change of that size.
    """
    drawn = window.side_by_side._views["right"].structure
    deposited = window.side_by_side._mobile
    moved = float(np.sqrt(((drawn.xyz - deposited.xyz) ** 2).sum(1).mean()))
    assert moved > 5.0, (
        f"the right pane moved only {moved:.2f} Å from the coordinates it "
        "arrived with (24.4 Å when the fit is applied); the fit was not "
        "applied")
    table = window.side_by_side.table
    alpha_drawn = drawn.xyz[[n.strip() == "CA" for n in drawn.atom_name]]
    alpha_ref = window.structure.xyz[
        [n.strip() == "CA" for n in window.structure.atom_name]]
    apart = float(np.linalg.norm(alpha_drawn.mean(0) - alpha_ref.mean(0)))
    assert apart < 3 * table.rmsd, (
        f"the two panes' C-alpha centroids are {apart:.1f} Å apart against an "
        f"RMSD of {table.rmsd:.2f} Å")


def test_the_table_states_which_numbering_each_side_is_read_in(panes, window):
    said = panes.table_view.numbering.text()
    assert "LEFT 7WLT" in said and "RIGHT 7WLU" in said
    assert "mouse numbering" in said
    assert "residue numbers correspond" in said


def test_the_headline_names_the_domain_that_moved_most(panes, window):
    table = window.side_by_side.table
    headline = table.headline()
    assert table.domains[0].name in headline
    assert "Å" in headline and "C-alphas" in headline


def test_both_pore_profiles_reach_the_window(panes, window):
    pore = window.side_by_side.table.pore
    assert pore.available, pore.note
    assert pore.reference_bottleneck > 0 and pore.mobile_bottleneck > 0
    assert "bottleneck" in panes.table_view.pore_summary.text()


def test_an_entry_that_is_not_downloaded_is_refused_in_the_window(panes, window):
    window.side_by_side.compare("0XXX", "protomer")
    assert "not available locally" in panes.status.text()


def test_a_cross_numbering_pair_is_refused_by_the_one_shared_rule(panes, window):
    """The refusal is the overlay controller's, not a second copy of it.

    7WLT is read in mouse numbering and 8YEZ in human; joining them on residue
    number is the error that once returned a confident 47.9 Å. Asking for a
    mode that *does* use residue numbers must be refused, and the previous
    pair must leave the screen with its table: a refusal printed under the
    last comparison's picture reads as a refusal about that picture.
    """
    window.side_by_side.compare("8YEZ", "protomer")
    said = panes.status.text()
    assert "refused" in said and "8YEZ" in said
    assert "mouse" in said and "human" in said
    assert panes.table_view.domain_table.rowCount() == 0
    assert panes.table_view.residue_table.rowCount() == 0
    assert panes.table_view.pore_table.rowCount() == 0
    assert panes.table_view.tabs.tabText(1) == "By residue", (
        "the tab still counts the previous pair's rows")
    assert "nothing loaded" in panes.headers["right"].text()
    assert "right" not in window.side_by_side._views
    assert window.side_by_side.table is None
