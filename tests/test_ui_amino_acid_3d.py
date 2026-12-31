"""The pop-up 3-D view of one amino acid, opened from the chart.

Drawn with QPainter rather than a second GL context: the app keeps one
moderngl context for the main viewport, and twenty-odd atoms need no more
than a depth-sorted painter.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PyQt6")


@pytest.fixture
def view(qt_app):
    """The repo configures the GL surface format on its own session
    QApplication; pytest-qt's qtbot would make a second one."""
    from piezo1.ui.amino_acid_3d import AminoAcidView
    w = AminoAcidView()
    w.resize(320, 320)
    yield w
    w.deleteLater()


def test_it_shows_the_residue_it_is_given(view):
    view.show_residue("TRP")
    assert view.model.code == "TRP"


def test_a_one_letter_code_works_too(view):
    view.show_residue("W")
    assert view.model.code == "TRP"


def test_hydrogens_can_be_hidden(view):
    view.show_residue("TRP")
    with_h = len(view.drawn_atoms())
    view.set_hydrogens(False)
    without = len(view.drawn_atoms())
    assert without == 15, "tryptophan has 15 heavy atoms"
    assert with_h > without


def test_dragging_turns_the_molecule(view):
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QMouseEvent

    def event(kind, x, y):
        return QMouseEvent(kind, QPointF(x, y), Qt.MouseButton.LeftButton,
                           Qt.MouseButton.LeftButton,
                           Qt.KeyboardModifier.NoModifier)

    view.show_residue("TYR")
    before = (view.yaw, view.pitch)
    view.mousePressEvent(event(QMouseEvent.Type.MouseButtonPress, 100, 100))
    view.mouseMoveEvent(event(QMouseEvent.Type.MouseMove, 160, 130))
    view.mouseReleaseEvent(
        event(QMouseEvent.Type.MouseButtonRelease, 160, 130))
    assert (view.yaw, view.pitch) != before


def test_releasing_the_mouse_stops_the_turn(view):
    """Without this a later move with no button down keeps spinning it."""
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QMouseEvent

    view.show_residue("TYR")
    view.mouseReleaseEvent(QMouseEvent(
        QMouseEvent.Type.MouseButtonRelease, QPointF(0, 0),
        Qt.MouseButton.LeftButton, Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier))
    after = (view.yaw, view.pitch)
    view.mouseMoveEvent(QMouseEvent(
        QMouseEvent.Type.MouseMove, QPointF(200, 200),
        Qt.MouseButton.NoButton, Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier))
    assert (view.yaw, view.pitch) == after


def test_atoms_are_painted_back_to_front(view):
    """Without depth sorting a near atom can be drawn under a far one."""
    view.show_residue("TRP")
    depths = [d for _, _, d, _ in view.painted_order()]
    assert depths == sorted(depths)


def test_it_draws_nothing_before_a_residue_is_chosen(view):
    assert view.model is None
    assert view.drawn_atoms() == []


# ------------------------------------------------------------------ the dialog

def test_the_dialog_opens_on_a_residue(qt_app):
    from piezo1.ui.amino_acid_3d import AminoAcid3DDialog

    dialog = AminoAcid3DDialog()
    dialog.show_residue("PHE")
    assert "Phenylalanine" in dialog.windowTitle()
    assert dialog.view.model.code == "PHE"


def test_the_dialog_names_where_the_coordinates_came_from(qt_app):
    """A teaching chart must not look like it measured these itself."""
    from piezo1.ui.amino_acid_3d import AminoAcid3DDialog

    dialog = AminoAcid3DDialog()
    dialog.show_residue("PHE")
    assert "Chemical Component Dictionary" in dialog.source_label.text()


def test_selecting_a_row_in_the_chart_opens_the_pop_up(qt_app):
    from piezo1.ui.amino_acid_dialog import AminoAcidDialog

    chart = AminoAcidDialog()
    row = next(r for r in range(chart.table.rowCount())
               if chart.table.item(r, 2)
               and chart.table.item(r, 2).text() == "TRP")
    chart.table.selectRow(row)
    chart.show_selected_in_3d()
    assert chart.viewer is not None
    assert chart.viewer.view.model.code == "TRP"
    chart.viewer.close()
    chart.deleteLater()


def test_a_class_heading_row_opens_nothing(qt_app):
    """The headings span the table and carry no three-letter code."""
    from piezo1.ui.amino_acid_dialog import AminoAcidDialog

    chart = AminoAcidDialog()
    heading = next(r for r in range(chart.table.rowCount())
                   if chart.table.item(r, 2) is None
                   or not chart.table.item(r, 2).text().strip())
    chart.table.selectRow(heading)
    chart.show_selected_in_3d()
    assert chart.viewer is None
    chart.deleteLater()


def test_the_residue_is_turned_face_on_before_it_is_drawn(view):
    """Raw CCD coordinates put tryptophan's indole edge-on, which is the
    one view that hides the ring it is famous for. Aligning the heavy
    atoms' principal axes to the screen shows the widest face."""
    import numpy as np

    view.show_residue("TRP")
    pts = np.array([view._rotate(a.xyz) for a in view.drawn_atoms()])
    spread = pts.std(axis=0)
    assert spread[0] >= spread[1] >= spread[2], (
        f"x,y,z spreads {spread.round(2)}: the widest axes should lie in "
        f"the screen plane, the narrowest along the view direction")


def test_the_view_fills_the_widget(view):
    """A molecule drawn at a third of the widget wastes the pop-up."""
    import numpy as np

    view.show_residue("TRP")
    pts = np.array([[p.x(), p.y()] for _a, p, _z, _r in view.painted_order()])
    width = pts[:, 0].max() - pts[:, 0].min()
    assert width > view.width() * 0.6, (
        f"the molecule spans {width:.0f} px of {view.width()}")


def test_the_source_is_named_once(qt_app):
    from piezo1.ui.amino_acid_3d import AminoAcid3DDialog

    dialog = AminoAcid3DDialog()
    dialog.show_residue("PHE")
    text = dialog.source_label.text()
    assert text.count("Chemical Component Dictionary") == 1
    dialog.close()


def test_atom_names_do_not_run_off_the_edge(view):
    """Names are drawn to the right of their atom, so a molecule framed
    to its atoms alone clips the labels on the right-hand side."""
    view.show_residue("TRP")
    view.set_labels(True)
    right = max(p.x() + r for _a, p, _z, r in view.painted_order())
    assert right < view.width() - 24, (
        f"the rightmost atom reaches {right:.0f} px of {view.width()}, "
        f"leaving no room for its name")
