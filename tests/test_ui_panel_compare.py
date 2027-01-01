"""Setting the viewer up for a published panel, and putting it back.

The comparison window shows the reader's own copy of a panel beside the
viewer's picture of the same thing. These tests cover the half that is
code: the recipe reaches the entry, the camera, the colours and the
labels; the panel's aspect decides the crop; and every control is where
it was afterwards, because the comparison is a starting point for
looking and not a mode the viewer gets stuck in.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6")

from PyQt6.QtCore import Qt  # noqa: E402
from PyQt6.QtGui import QImage  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from piezo1.papers.panels import panel_by_key  # noqa: E402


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
    yield win
    win.close()


# ------------------------------------------------------------ the pictures

def test_a_crop_keeps_the_middle_at_the_panel_s_own_shape():
    from piezo1.ui.panel_compare import crop_to_aspect
    wide = QImage(400, 200, QImage.Format.Format_RGB32)
    cut = crop_to_aspect(wide, 1.0)
    assert cut.width() == cut.height() == 200
    tall = crop_to_aspect(wide, 4.0)
    assert tall.width() == 400 and tall.height() == 100


def test_a_transparent_crop_is_shown_on_white(qapp):
    """Figure 3c's black axes vanished into the window's dark ground."""
    from piezo1.ui.panel_compare import on_paper
    crop = QImage(4, 4, QImage.Format.Format_ARGB32)
    crop.fill(Qt.GlobalColor.transparent)
    crop.setPixelColor(1, 1, Qt.GlobalColor.black)
    shown = on_paper(crop)
    assert shown.pixelColor(0, 0).lightness() == 255
    assert shown.pixelColor(1, 1).lightness() == 0


def test_the_pair_is_one_image_as_tall_as_it_was_asked_for():
    from piezo1.ui.panel_compare import side_by_side
    left = QImage(300, 200, QImage.Format.Format_RGB32)
    right = QImage(100, 200, QImage.Format.Format_RGB32)
    pair = side_by_side(left, right, height=100)
    assert pair.height() == 100
    # 150 px for the 3:2 panel, 50 for the 1:2 one, plus the gap.
    assert 200 <= pair.width() <= 230


# ------------------------------------------------------- setting up a panel

def test_a_panel_loads_its_own_entry_rather_than_the_one_on_screen(window):
    panel = panel_by_key("saotome2018.1d")
    window.panel_setup.apply(panel)
    record = getattr(window, "record", None)
    if record is None:
        pytest.skip("the entry is not downloaded on this machine")
    assert record.pdb == panel.recipe.entry


def test_the_camera_is_framed_at_the_panel_s_aspect_not_the_window_s(window):
    from piezo1.ui.panel_geometry import _crop_frustum
    # A pane narrower than the 1.60 viewport is cut from its width and
    # keeps the whole 30 degrees of height.
    aspect, kept = _crop_frustum(1.60, 30.0, 0.80)
    assert aspect == pytest.approx(0.80)
    assert kept == pytest.approx(30.0)
    # A pane wider than the viewport can only be cut from its height, so
    # the model has to be framed in less of it: 30 degrees at 1.60 leaves
    # 12.2 at 4.00.
    _aspect, narrowed = _crop_frustum(1.60, 30.0, 4.00)
    assert narrowed == pytest.approx(12.24, abs=0.01)


def test_the_panel_s_residue_labels_are_placed_and_named(window):
    panel = panel_by_key("saotome2018.3d")
    window.panel_setup.apply(panel)
    from piezo1.ui.panels_marks import PANEL_LABEL_SET
    labels = window.label_store.get(PANEL_LABEL_SET).labels
    assert labels, "no residue labels placed"
    # The entry decides the numbering: the recipe lists mouse residues and
    # a human entry gets the converted ones, so the test asks for the pore
    # region rather than one number.
    numbers = [int("".join(c for c in label.text if c.isdigit()))
               for label in labels]
    assert all(2400 < n < 2600 for n in numbers), numbers
    assert all(label.size >= 14 for label in labels)


def test_a_figure_4_close_up_colours_its_side_chains_over_a_grey_ribbon(
        window):
    panel = panel_by_key("saotome2018.4b")
    window.panel_setup.apply(panel)
    view = window.view
    if view is None:
        pytest.skip("no view offscreen")
    assert view.sidechain_residues, "no side chains drawn"
    # The ribbon is ghosted everywhere except at those side chains.
    assert view.ghost_residues is not None
    assert set(view.ghost_residues) == set(view.sidechain_residues)


def test_restore_puts_the_entry_background_and_camera_back(window):
    before = getattr(window, "record", None)
    before_entry = None if before is None else before.pdb
    before_background = window.viewport.settings.background
    window.panel_setup.apply(panel_by_key("saotome2018.1d"))
    window.panel_setup.restore()
    after = getattr(window, "record", None)
    assert (None if after is None else after.pdb) == before_entry
    assert window.viewport.settings.background == before_background
    assert window.panel_setup.current is None


def test_restore_takes_down_what_the_panel_put_up(window):
    window.panel_setup.apply(panel_by_key("saotome2018.3a"))
    window.panel_setup.restore()
    assert window.pore_surface.figure_colour is None
    assert window.panel_setup._shown == []


# --------------------------------------------------------- reading the PDF

def test_extraction_reports_a_missing_pdf_rather_than_writing_nothing(
        qapp, tmp_path):
    from piezo1.ui.panel_extract import ExtractionError, extract_panels
    with pytest.raises(ExtractionError):
        extract_panels(tmp_path / "not_here.pdf", "saotome2018",
                       out_dir=tmp_path)


# -------------------------------------------- the picture beside the panel

def test_the_live_pane_holds_the_view_as_it_is_after_the_setup(window, qapp):
    """The pane must not show the picture from before the panel.

    Setting a panel up schedules a redraw; grabbing in the same turn of
    the event loop returns what was on screen before it. The pane is
    filled from `viewport_image()`, which repaints first.
    """
    from piezo1.ui.panel_compare import PanelCompareDialog
    dialog = PanelCompareDialog(window)
    panel = panel_by_key("saotome2018.3d")
    dialog.chooser.setCurrentIndex(dialog.panels.index(panel))
    dialog.apply_selected()
    qapp.processEvents()
    pixmap = dialog.live.view.pixmap()
    assert pixmap is not None and not pixmap.isNull()
    # Cropped to the panel's printed proportions, within a pixel.
    assert abs(pixmap.width() / pixmap.height()
               - panel.crop.aspect) < 0.02
    dialog.restore()
    dialog.close()


def test_a_tutorial_step_rebuilds_the_panel_its_figure_names(window):
    """The tutorial shows the same rebuild as the comparison window."""
    from piezo1.papers.base import walk_through
    from piezo1.papers.saotome2018 import SAOTOME2018
    step = next(s for s in walk_through(SAOTOME2018) if s.key == "3d")
    assert step.panel == "saotome2018.3d"
    window.tour.apply(step)
    assert window.panel_setup.current is not None
    assert window.panel_setup.current.key == step.panel
    # The viewer's marker spheres are not drawn over the panel's sticks.
    assert not window.selected_residues


def test_the_paper_window_opens_the_comparison_on_the_figure_shown(window):
    """Next to "Show this figure", for the figures that have a panel."""
    from piezo1.ui.paper_view import PaperViewDialog

    dialog = PaperViewDialog(window)
    with_panel = next(i for i, figure in enumerate(dialog.figures)
                      if figure.panel == "saotome2018.3d")
    without = next(i for i, figure in enumerate(dialog.figures)
                   if not figure.panel)

    dialog.list.setCurrentRow(without)
    assert not dialog.compare_button.isEnabled()

    dialog.list.setCurrentRow(with_panel)
    assert dialog.compare_button.isEnabled()
    dialog.compare_button.click()
    opened = window._panel_compare_window
    assert opened is not None and opened.isVisible()
    assert opened.selected().key == "saotome2018.3d"
    # And the viewer was set up for it, not left on the previous panel.
    assert window.panel_setup.current is not None
    assert window.panel_setup.current.key == "saotome2018.3d"

    window.panel_setup.restore()
    opened.close()
    dialog.close()


def test_the_paper_in_3d_window_opens_the_comparison_on_its_figure(window,
                                                                   qapp):
    """The Ctrl+Shift+P window, which is the one a reader opens.

    Two windows list a paper's figures — this one and the smaller figure
    dialog — and a button on one of them is a button the other's reader
    never sees.
    """
    window._show_papers()
    papers = window._paper_window
    assert papers.windowTitle() == "Read a paper in 3-D"
    papers.chooser.setCurrentIndex(
        next(i for i in range(papers.chooser.count())
             if papers.chooser.itemData(i) == "saotome2018"))

    def pick(key: str) -> None:
        for row in range(papers.tree.topLevelItemCount()):
            item = papers.tree.topLevelItem(row)
            if item.data(0, Qt.ItemDataRole.UserRole) == key:
                papers.tree.setCurrentItem(item)
                return
        raise AssertionError(f"{key} is not listed")

    pick("1f")                      # an analogue, no catalogued panel
    assert not papers.compare_button.isEnabled()

    pick("3d")
    assert papers.compare_button.isEnabled()
    papers.compare_button.click()
    qapp.processEvents()
    opened = window._panel_compare_window
    assert opened is not None and opened.isVisible()
    assert opened.selected().key == "saotome2018.3d"
    assert window.panel_setup.current.key == "saotome2018.3d"

    window.panel_setup.restore()
    opened.close()
    papers.close()


# ------------------------------------------- labels that stay attached

def test_a_label_keeps_its_side_of_the_model_as_the_model_turns():
    """A fixed pixel offset is a direction frozen when the label was made.

    Turn the model and the text that stood clear of it swings across it.
    The offset is worked out for each frame instead, from where the
    labelled things are on screen now.
    """
    from piezo1.ui.radial_labels import radial_offsets

    # Twelve residues down a line, as a pore's lining projects: every
    # label goes to the same side of it, which is where the panel sets
    # them, not outward from the middle into both ends.
    column = [(500.0, 100.0 + 30 * i) for i in range(12)]
    offsets = radial_offsets(column, [80.0] * 12)
    assert all(o is not None for o in offsets)
    assert len({round(o[0], 3) for o in offsets}) == 1
    assert abs(abs(offsets[0][0]) - 80.0) < 1e-6   # straight out sideways
    assert abs(offsets[0][1]) < 1e-6

    # The same residues seen after a 90 degree turn: the line now runs
    # across the screen, and the labels follow it round.
    turned = [(100.0 + 30 * i, 500.0) for i in range(12)]
    turned_offsets = radial_offsets(turned, [80.0] * 12)
    assert abs(turned_offsets[0][0]) < 1e-6
    assert abs(abs(turned_offsets[0][1]) - 80.0) < 1e-6


def test_a_compact_set_is_labelled_outward_from_its_middle():
    from piezo1.ui.radial_labels import radial_offsets
    square = [(0.0, 0.0), (100.0, 0.0), (0.0, 100.0), (100.0, 100.0)]
    offsets = radial_offsets(square, [50.0] * 4)
    # Each corner's label goes away from the middle, so the four differ.
    assert len({(round(o[0]), round(o[1])) for o in offsets}) == 4
    assert all(abs((o[0] ** 2 + o[1] ** 2) ** 0.5 - 50.0) < 1e-6
               for o in offsets)


def test_a_label_without_a_reach_keeps_its_own_offset():
    from piezo1.ui.radial_labels import radial_offsets
    assert radial_offsets([(1.0, 2.0), (3.0, 4.0)], [0.0, 40.0])[0] is None


# ------------------------------- the residues the entry does not model

def test_figure_3f_is_built_on_the_entry_that_models_its_tyrosine(window):
    """6B3R models nothing from 1400 to 1420; 6BPZ models Y1412."""
    panel = panel_by_key("saotome2018.3f")
    assert panel.recipe.entry == "6BPZ"
    window.panel_setup.apply(panel)
    record = getattr(window, "record", None)
    if record is None or record.pdb != "6BPZ":
        pytest.skip("6BPZ is not downloaded on this machine")
    assert window.panel_setup.unmodelled() == []
    window.panel_setup.restore()


def test_a_panel_says_which_of_its_residues_the_entry_lacks(window):
    """The one failure a side-by-side cannot show is a missing stick."""
    from dataclasses import replace
    panel = panel_by_key("saotome2018.3f")
    on_the_trimer = replace(panel, recipe=replace(panel.recipe,
                                                  entry="6B3R"))
    window.panel_setup.apply(on_the_trimer)
    record = getattr(window, "record", None)
    if record is None or record.pdb != "6B3R":
        pytest.skip("6B3R is not downloaded on this machine")
    assert window.panel_setup.unmodelled() == [1412]
    assert "not modelled" in window.panel_setup.description()
    window.panel_setup.restore()


def test_figure_4d_says_the_density_map_is_missing_rather_than_dropping_it(
        window):
    panel = panel_by_key("saotome2018.4d")
    assert panel.recipe.density_radius == 12.0
    message = window.panel_setup.apply(panel)
    if window.density.map is None:
        assert "density map" in message
    window.panel_setup.restore()


def test_a_high_density_grab_is_drawn_as_tall_as_the_printed_panel(qapp):
    """On a Retina screen the viewer's half came out at half the height."""
    from piezo1.ui.panel_compare import _Pane

    sizes = []
    for density in (1.0, 2.0):
        pane = _Pane("x")
        pane.resize(600, 460)
        pane.show()
        qapp.processEvents()
        image = QImage(800, 800, QImage.Format.Format_RGB32)
        image.setDevicePixelRatio(density)
        pane.set_image(image)
        shown = pane.view.pixmap()
        sizes.append(shown.height() / shown.devicePixelRatio())
        wide = QImage(4000, 800, QImage.Format.Format_RGB32)
        pane.set_image(wide)
        shown = pane.view.pixmap()
        assert shown.width() / shown.devicePixelRatio() <= pane.view.width()
    assert sizes[0] == sizes[1]


def test_the_review_s_figures_can_be_compared(window):
    from piezo1.ui.paper_window import PaperWindow

    papers = PaperWindow()
    papers.chooser.setCurrentIndex(papers.chooser.findData("wu2026"))
    enabled = {}
    for row in range(papers.tree.topLevelItemCount()):
        item = papers.tree.topLevelItem(row)
        papers.tree.setCurrentItem(item)
        enabled[item.data(0, Qt.ItemDataRole.UserRole)] = \
            papers.compare_button.isEnabled()
    assert enabled == {"1a": True, "1b": True, "2": True, "3": True,
                       "4": True, "pharm": False, "bilayer": False,
                       "dock": False}
    assert "no printed panel" in papers.compare_button.toolTip()
    papers.close()


def test_the_other_paper_s_pdf_is_refused():
    from types import SimpleNamespace

    from piezo1.papers.saotome2018 import SAOTOME2018
    from piezo1.ui.panel_extract import ExtractionError, _check_paper

    def doc(text):
        return SimpleNamespace(
            getAllText=lambda _page: SimpleNamespace(text=lambda: text))

    with pytest.raises(ExtractionError, match="Saotome"):
        _check_paper(doc(f"doi:{SAOTOME2018.doi}"), "wu2026", "a.pdf")
    _check_paper(doc(f"doi:{SAOTOME2018.doi}"), "saotome2018", "a.pdf")
    _check_paper(doc("no doi here"), "wu2026", "a.pdf")
