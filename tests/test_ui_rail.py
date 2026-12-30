"""The task rail, the accordion, and the six group panels.

The complaint these answer: four panels out of five were invisible, hidden
behind a tab strip along a panel's bottom edge, and several of those panels
carried inner tabs of their own.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtWidgets import QApplication, QLabel, QTabWidget  # noqa: E402

from piezo1.ui.feature_map import GROUPS  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


# ------------------------------------------------------------------ accordion


def test_a_collapsed_section_still_shows_its_name(qapp):
    """Scrolling the panel must tell you the feature exists."""
    from piezo1.ui.accordion import Accordion

    accordion = Accordion()
    accordion.add_section("Pockets", QLabel("x"), open=False)
    assert accordion.section_titles() == ("Pockets",)


def test_sections_keep_the_order_they_were_added(qapp):
    from piezo1.ui.accordion import Accordion

    accordion = Accordion()
    for title in ("Pore", "Pockets", "Dome"):
        accordion.add_section(title, QLabel(title))
    assert accordion.section_titles() == ("Pore", "Pockets", "Dome")


def test_a_section_opens_and_closes_without_losing_its_widget(qapp):
    from piezo1.ui.accordion import Accordion

    accordion = Accordion()
    body = QLabel("x")
    accordion.add_section("Pore", body, open=True)
    assert accordion.is_open("Pore")
    accordion.set_open("Pore", False)
    assert not accordion.is_open("Pore")
    assert body.parent() is not None


# -------------------------------------------------------------- group panels


@pytest.fixture(scope="module")
def window(qapp):
    from piezo1.ui.main_window import MainWindow

    win = MainWindow()
    yield win
    win.close()


def test_every_group_has_a_panel(window):
    assert set(window.group_panels) == set(GROUPS)


def test_no_group_panel_uses_inner_tabs(window):
    """Tabs inside tabs is the thing being removed; it must not come back."""
    for group, panel in window.group_panels.items():
        assert not panel.findChildren(QTabWidget), (
            f"{group} panel still has a QTabWidget")


def test_every_group_panel_names_its_sections(window):
    for group, panel in window.group_panels.items():
        assert panel.section_titles(), group


def test_the_wide_windows_are_reached_by_a_button_not_reflowed(window):
    """Sequences is 1100 px wide; a 350 px column cannot hold it."""
    titles = window.group_panels["Annotate"].section_titles()
    assert "Sequences" in titles
    assert window.group_panels["Learn"].launcher("Ask Claude") is not None


def test_every_section_header_is_reachable_at_the_minimum_window_height(window):
    """Review Focus 4: Measure has the most sections of any group."""
    panel = window.group_panels["Measure"]
    for title in panel.section_titles():
        assert panel.header_for(title) is not None
    assert panel.minimumSizeHint().height() <= 400, (
        "a panel that cannot shrink puts a floor under the whole window")


def test_the_drawing_toggles_are_the_menu_actions_themselves(window):
    """One action, two views — never two widgets kept in sync.

    Otherwise an overlay is on while its menu entry says it is off, and there
    are two answers to what is being drawn.
    """
    panel = window.group_panels["Structure"]
    control = panel.control_for("Pore surface")
    assert control is not None
    assert control.defaultAction() is window.actions_by_label["Pore surface"]


# --------------------------------------------------------------------- rail


def test_the_rail_has_one_button_per_group_in_order(window):
    labels = [a.text() for a in window.rail.actions() if not a.isSeparator()]
    assert labels[:len(GROUPS)] == list(GROUPS)


def test_the_rail_cannot_be_closed_or_dragged_away(window):
    """A closed rail would put the user back where they started."""
    assert not window.rail.isMovable()
    assert not window.rail.isFloatable()


def test_selecting_a_group_shows_that_panel_and_only_that_panel(window):
    window.rail.select("Measure")
    assert window.rail.current() == "Measure"
    assert window.group_panels["Measure"].isVisibleTo(window.panel_dock)
    assert not window.group_panels["Compare"].isVisibleTo(window.panel_dock)


def test_selecting_an_unknown_group_is_refused_not_guessed(window):
    with pytest.raises(KeyError):
        window.rail.select("Nothing of the kind")


def test_a_torn_off_panel_still_belongs_to_the_window(window, qapp):
    """Review Focus 5: reading an annotation while measuring is real use."""
    window.rail.select("Annotate")
    window.panel_dock.setFloating(True)
    qapp.processEvents()
    assert window.group_panels["Annotate"].isEnabled()
    assert window.rail.current() == "Annotate"
    window.panel_dock.setFloating(False)


def test_hiding_the_panel_gives_the_whole_width_to_the_structure(window, qapp):
    # isVisible() is False for every child of a window that was never shown,
    # so it would pass here whatever the code did. isHidden() is the dock's
    # own state and means what the user sees.
    window.docks.hide_all()
    qapp.processEvents()
    assert window.panel_dock.isHidden()
    window.docks.show_all()
    qapp.processEvents()
    assert not window.panel_dock.isHidden()


def test_a_layout_saved_by_the_old_eight_dock_version_is_ignored(qapp):
    """Review Focus 1: eight dock names that no longer exist.

    The old key must be left unread rather than half-applied. A garbage value
    would prove nothing — Qt rejects malformed state on its own — so this
    writes a *valid* layout under the old key and asserts it is not used.
    """
    from piezo1.ui.main_window import MainWindow
    from piezo1.ui.menus import make_settings

    win = MainWindow()
    try:
        valid_state = win.saveState()
    finally:
        win.close()

    settings = make_settings()
    settings.remove("layout/state_v2")
    # Window size and position still make sense after the redesign and are
    # deliberately kept; it is the dock arrangement that is stale. Cleared
    # here so the only thing on offer is the stale arrangement.
    settings.remove("layout/geometry")
    settings.setValue("layout/state", valid_state)
    settings.sync()

    win = MainWindow()
    try:
        assert not win.docks.restore(settings), (
            "a layout saved before the redesign was restored onto the new "
            "arrangement")
        assert win.rail.current() == GROUPS[0]
        assert not win.panel_dock.isHidden()
    finally:
        win.close()


# ------------------------------------------------------------- find anything


def test_find_anything_finds_a_feature_by_a_word_in_its_name(window):
    from piezo1.ui.find_anything import FindAnything

    dialog = FindAnything(window)
    assert any(f.label == "Pore profile" for f in dialog.filter("pore"))


def test_each_find_result_says_where_the_feature_lives(window):
    from piezo1.ui.find_anything import FindAnything

    dialog = FindAnything(window)
    first = next(f for f in dialog.filter("pore profile"))
    assert dialog.row_text(first).startswith("Measure ▸ ")


def test_find_anything_answers_where_did_the_sequence_viewer_go(window):
    """The question anyone who knew the old layout will ask first."""
    from piezo1.ui.find_anything import FindAnything

    dialog = FindAnything(window)
    assert any(f.label == "Sequences" for f in dialog.filter("sequence"))


def test_find_anything_matching_nothing_returns_nothing(window):
    from piezo1.ui.find_anything import FindAnything

    dialog = FindAnything(window)
    assert dialog.filter("zzzzz") == ()


# -------------------------------------------------- panels expose their pages


def test_the_tabbed_panels_expose_their_pages_by_name(qapp):
    """The accordion takes pages; the panels stay the signal hubs they were."""
    from piezo1.ui.panels.analysis_panel import AnalysisPanel
    from piezo1.ui.panels.annotation_panel import AnnotationPanel

    assert tuple(AnnotationPanel().pages) == ("Domains", "Sites", "Variants")
    assert tuple(AnalysisPanel().pages) == ("Pore", "Pockets", "Residue maps")


def test_every_menu_action_is_indexed_by_the_text_the_user_reads(window):
    """The index the toggles and the reverse registry check are built on."""
    index = window.actions_by_label
    assert "Pore surface" in index
    assert index["Pore surface"].isCheckable()
    # The accelerator marks come off, but a real ampersand in a name stays.
    assert "Pore &surface" not in index
    assert "Guo & MacKinnon 2017 figures…" in index


def test_bringing_the_tutorials_forward_selects_the_learn_group(window):
    """What the first-run prompt and the demo scripts both call.

    It used to raise the tutorials dock; with one dock and a rail, the way to
    bring a feature forward is to select its group. Done wrong this fails
    silently — the old code looked up a dock that no longer exists and
    returned — so the panel would simply never appear.
    """
    window.rail.select("Measure")
    window._show_tour_dock()
    assert window.rail.current() == "Learn"
    assert window.group_panels["Learn"].is_open("Tutorials")


def test_an_open_section_shows_its_body_even_after_it_was_a_tab_page(qapp):
    """The reported bug, in the new arrangement.

    `setVisible()` before `insertWidget()` reparents leaves
    WA_WState_ExplicitShowHide set on a widget that was a QTabWidget page, so
    showChildren skips it forever: the header reads "Domains" with an open
    arrow and nothing under it until the user clicks twice. Every page a group
    panel consumes came from a tab widget, so this is not a corner case.
    """
    from piezo1.ui.main_window import MainWindow

    window = MainWindow()
    try:
        blank = []
        for group, panel in window.group_panels.items():
            for title in panel.section_titles():
                if panel.is_open(title) and panel.section_for(title).isHidden():
                    blank.append(f"{group} ▸ {title}")
        assert not blank, f"sections open but showing nothing: {blank}"
    finally:
        window.close()


def test_the_annotation_explanation_reaches_the_annotate_panel(qapp):
    """Taking the tabs' pages left behind what sat beside them.

    Every domain, site and variant writes its description, source, confidence
    and PMID into AnnotationPanel.info, which lived under the tab widget and
    not in it. Consuming only `pages` orphaned it: the text was still written
    and no longer shown anywhere, so clicking a variant highlighted residues
    and explained nothing.
    """
    from piezo1.ui.main_window import MainWindow

    window = MainWindow()
    try:
        info = window.annotation_panel.info
        panel = window.group_panels["Annotate"]
        parents, node = [], info
        while node is not None:
            parents.append(node)
            node = node.parent()
        assert panel in parents, (
            "the explanation label is not inside the Annotate panel; "
            f"its ancestors are {[type(p).__name__ for p in parents]}")
    finally:
        window.close()
