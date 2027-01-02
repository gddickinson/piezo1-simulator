"""Menu bar construction, kept out of the window shell.

Menus are mostly declarative and grow every round; leaving them inline was
pushing `main_window.py` past the project's 500-line limit for reasons that had
nothing to do with what the window *is*.
"""

from __future__ import annotations

import os

from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QAction, QKeySequence

from .markers import render_html, render_text
from .menus_groups import build_group_menus

__all__ = ["build_menus", "SETTINGS_ORG", "SETTINGS_APP"]

SETTINGS_ORG = "piezo1-simulator"
SETTINGS_APP = "PIEZO1 Dynamic Structural Simulator"


def _action(parent, label: str, callback, shortcut: str = "",
            tip: str = "", checkable: bool = False, checked: bool = False):
    action = QAction(label, parent)
    if shortcut:
        action.setShortcut(QKeySequence(shortcut))
    if tip:
        # Markers are for the guard to resolve; the reader sees the control's
        # name. The tooltip is rich text and the status tip is not, so each
        # gets the rendering its surface can show.
        action.setToolTip(render_html(tip))
        action.setStatusTip(render_text(tip))
    action.setCheckable(checkable)
    if checkable:
        action.setChecked(checked)
        action.toggled.connect(callback)
    else:
        action.triggered.connect(callback)
    parent.addAction(action)
    return action


def build_menus(win) -> None:
    """Build every menu on ``win``. Expects docks and controllers to exist."""
    bar = win.menuBar()
    # setToolTipsVisible is on QMenu, not QMenuBar — each menu enables it
    # individually. The tips carry what each analysis actually computes, so
    # leaving them at Qt's default of hidden would waste them.
    _file_menu(win, bar)
    _edit_menu(win, bar)
    _view_menu(win, bar)
    # The six task menus, in the rail's order. Everything the thirty-entry
    # Analysis menu and the drawing half of View used to carry now hangs from
    # the group it belongs to.
    menus = build_group_menus(win, bar, _action)
    # Added here rather than inside `menus_groups`, which stands at the
    # project's 500-line limit exactly. See `menus_compare` for the seam.
    from .menus_compare import add_compare_entries
    add_compare_entries(win, menus, _action)
    _options_menu(win, bar)
    _help_menu(win, bar)


def _file_menu(win, bar) -> None:
    menu = bar.addMenu("&File")
    menu.setToolTipsVisible(True)
    _action(menu, "&Open structure…", win._open_file, "Ctrl+O",
            "Load an mmCIF or PDB file from disk. Which numbering its residue\n"
            "numbers are in is measured from the file itself and shown in the\n"
            "status line, not inherited from whatever was loaded before it.")
    _action(menu, "&Fetch a structure from the PDB…", win.fetch_entry_from_pdb,
            "Ctrl+Shift+O",
            "Download any RCSB entry by its four-character code. What arrives\n"
            "is read as an opened file, not as a catalogued PIEZO entry: its\n"
            "numbering is measured, and a structure this project holds no\n"
            "annotation for is drawn with every annotation refused.")
    menu.addSeparator()
    _action(menu, "&Save session…", win.session.save, "Ctrl+S",
            "Save what you are looking at — structure, style, camera, "
            "selection. Never results.")
    _action(menu, "&Load session…", win.session.load, "Ctrl+L",
            "Restore a saved view")
    menu.addSeparator()
    _action(menu, "Save &project…", win.project.save, "",
            "One file holding the whole of this session, to hand to somebody\n"
            "else: the view, the storyboard, the measured records and your own\n"
            "notes. The file states which half is which — a measurement is a\n"
            "FROZEN RECORD of what was computed, on the structure and\n"
            "parameter set it names, and is never recomputed or applied to the\n"
            "model when the project is opened.")
    _action(menu, "Open p&roject…", win.project.open, "",
            "Read a project file: the view is replayed, the storyboard is\n"
            "loaded, and the measured records are shown as records. A file\n"
            "this build cannot read is refused with the reason and NOTHING is\n"
            "applied — a partly loaded project looks exactly like a correct\n"
            "one.")
    menu.addSeparator()
    _action(menu, "Export &coloured structure…", win.session.export_scalar, "",
            "Write the value currently colouring the model into a PDB\n"
            "B-factor column, so PyMOL or ChimeraX can colour by it.\n"
            "Residues the analysis did not score go out with occupancy\n"
            "0.00 rather than a zero, so they stay distinguishable.")
    _action(menu, "&Export analysis report…", win.session.export_report,
            "Ctrl+E",
            "Write a provenance-stamped report of the analyses that have run, "
            "as Markdown or JSON")
    menu.addSeparator()
    _action(menu, "&Quit", win.close, "Ctrl+Q", "Close the application")


def _edit_menu(win, bar) -> None:
    """Taking back what the reader made — and only that.

    Its own menu rather than two more entries in View, because View holds what
    is shown right now and this changes what *is*. What it covers is the
    reader's marks: the selection, the labels, the measurement set. It does
    not offer to undo a computation or a structure load, because neither is an
    edit — see `undo.py`.
    """
    menu = bar.addMenu("&Edit")
    menu.setToolTipsVisible(True)
    _action(menu, "&Undo", win.undo.undo, "Ctrl+Z",
                   "Take back the last thing you marked: a selection, a "
                   "label, a measurement. Not a computed result, and not a "
                   "structure load — neither is an edit.")
    _action(menu, "&Redo", win.undo.redo, "Ctrl+Shift+Z",
            "Put back what you just took back")


def _view_menu(win, bar) -> None:
    menu = bar.addMenu("&View")
    menu.setToolTipsVisible(True)

    panels = menu.addMenu("&Panels")
    panels.setToolTipsVisible(True)
    # The groups are inserted by MainWindow._fill_panels_menu, which runs after
    # the rail and the dock exist. Asking docks.view_actions() here listed
    # nothing, because no dock had been registered yet.
    win.panels_menu = panels

    act = menu.addAction("Colour &key over the view")
    act.setCheckable(True)
    act.setToolTip("A quick reference, in the corner of the 3-D view, for "
                   "what the current colouring scheme means")
    act.toggled.connect(win.toggle_view_key)
    win.view_key_action = act
    _action(panels, "Show the panel", win.docks.show_all, "",
            "Bring the panel back into view, with the group it was showing")
    _action(panels, "Hide the panel", win.docks.hide_all, "",
            "Leave only the 3-D viewport")
    _action(panels, "Float the panel", lambda: win.docks.float_all(True), "",
            "Detach the panel into its own window, showing it if it was hidden")
    _action(panels, "Dock the panel", lambda: win.docks.float_all(False), "",
            "Return a floating panel to the main window")

    menu.addSeparator()
    _action(menu, "&Find anything…", win._show_find, "Ctrl+F",
            "Every feature by name, with where it lives — the short way to "
            "something you know the name of but not the group.")
    menu.addSeparator()
    _action(menu, "&Reset layout", win._reset_layout, "Ctrl+R",
            "Restore the panel arrangement the application ships with")
    _action(menu, "Reset &window size", win._size_to_screen, "",
            "Resize the window to fit the current screen")
    menu.addSeparator()
    _action(menu, "&Presentation mode (full screen)", win._toggle_fullscreen,
            "F11",
            "Hide the panels and menu so the 3-D view fills the screen")
    menu.addSeparator()
    menu.addSeparator()
    _action(menu, "Reset &camera", win._reset_camera, "",
            "Reframe the model to fill the viewport")
    _action(menu, "&Isolate the selection", lambda: _isolate(win), "Ctrl+I",
            "Draw the highlighted residues alone, their neighbours within "
            "12 Å as faint grey, and nothing else. Press again to restore.")
    _action(menu, "&Clear highlight", lambda: _clear_highlight(win), "",
            "Remove the current residue selection and any isolation")


def _isolate(win) -> None:
    """Toggle the close-up: the selection alone, in its surroundings."""
    if win.focus_view.active:
        win.focus_view.clear()
        win._set_status("the whole model is back")
        return
    if not win.selected_residues:
        win._set_status("highlight some residues first — click one, or pick "
                        "a group in [[Annotate ▸ Domains]]")
        return
    win.focus_view.focus(win.selected_residues)


def _clear_highlight(win) -> None:
    win.focus_view.clear()
    win._highlight([], "")


def _options_menu(win, bar) -> None:
    """Every preference the application remembers, in one menu.

    Built in `menus_options.py`: the rule (Options holds what is remembered
    across sessions, View holds what is shown right now) and the two
    deliberate exceptions are documented there.
    """
    from .menus_options import build_options_menu

    build_options_menu(win, bar, _action)


def _help_menu(win, bar) -> None:
    menu = bar.addMenu("&Help")
    menu.setToolTipsVisible(True)
    # The tutorials moved to Learn in Round 95. Building them here as well left
    # two menu entries claiming F2 — which is what test_ui_controls caught.
    _action(menu, "&Feature guide…", win._show_help, "F1",
            "What each group of the viewer does, and what the numbers mean")
    _action(menu, "&Keyboard and mouse…",
            lambda: win._show_help("shortcuts"), "",
            "Every shortcut in one table")
    _action(menu, "The twenty &amino acids…", win.show_amino_acids, "",
            "Their one- and three-letter codes, side-chain class, "
            "hydropathy and the colour the model draws each one in")
    menu.addSeparator()

    docs = menu.addMenu("&Documents")
    docs.setToolTipsVisible(True)
    from .help_content import DOC_LINKS
    for title, path, description in DOC_LINKS:
        _action(docs, title, lambda _=None, p=path: win._open_document(p),
                tip=description)

    menu.addSeparator()
    _action(menu, "What this application will &not do…",
            lambda: win._show_help("Limits"), "",
            "The blind test that failed, what it rules out, and the numbers "
            "that have since been corrected")
    _action(menu, "&About", win._about, "", "Version and provenance")


def make_settings() -> QSettings:
    """The user's stored preferences, or the file ``PIEZO1_SETTINGS`` names.

    The variable is for tests and scripted runs. The UI suites clear the
    settings they are given, and without it those were the user's own.
    """
    path = os.environ.get("PIEZO1_SETTINGS")
    if path:
        return QSettings(path, QSettings.Format.IniFormat)
    return QSettings(SETTINGS_ORG, SETTINGS_APP)
