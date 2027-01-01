"""The commands outside the six task groups, so Find can reach them too.

:mod:`piezo1.ui.feature_map` registers what the six task groups do, and the
rail, the group menus and the group panels are all built from it. The File,
View, Options and Help menus are **not** task groups — they hold what belongs
to no task: opening a file, saving a session, the shortcut table, the feature
guide, quitting. Those entries had no row anywhere, so Find anything answered
"Nothing here is called 'open my structure'" while ``File ▸ Open structure…``
sat two centimetres above the search box.

A command is therefore a second kind of findable thing: a menu label outside
the group menus, with the words a reader might type for it. It is resolved
through ``window.actions_by_label`` — the same index the group menus are pinned
to by test — so a command naming an entry that does not exist fails
``tests/test_ui_find.py`` rather than going quietly missing.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Command", "COMMANDS", "commands_matching"]


@dataclass(frozen=True)
class Command:
    """One menu entry outside the six task groups."""

    menu_label: str          # exactly as the action is labelled
    menu: str                # which menu it hangs from, for the result row
    summary: str
    keywords: str = ""
    #: True when pressing it puts a modal window on screen (a file chooser) or
    #: ends the session. Find still takes the reader there; an automated drive
    #: reads the flag rather than hanging on a dialog it cannot answer.
    runs_modal: bool = False
    #: True when the row names a SUBMENU of choices rather than one action —
    #: the text sizes, for instance. There is nothing to press, so Find opens
    #: the menu it lives in instead of triggering anything.
    submenu: bool = False

    @property
    def path(self) -> str:
        return f"{self.menu} ▸ {self.menu_label}"

    def matches(self, needle: str) -> bool:
        return (needle in self.menu_label.lower()
                or needle in self.summary.lower()
                or needle in self.keywords
                or needle in self.menu.lower())


#: Every entry in File, View, Options and Help that a reader may look for by
#: name. The Feature guide and the limits page are *not* here: both are
#: registered features of the Learn group, and a reader typing "help" reaches
#: them through :data:`piezo1.ui.feature_keywords.KEYWORDS`. Two rows for one
#: control is how a search result stops being an answer. The words are the ones people type rather than the ones the menu
#: uses: "open my structure", "my own file", "my pdb".
COMMANDS: tuple[Command, ...] = (
    Command("Open structure…", "File",
            "Read an mmCIF or PDB file from disk. Its numbering is measured "
            "from the file's own residue names and shown in the status line.",
            "open my structure my own file my pdb load a structure from disk "
            "import cif mmcif coordinates local file browse",
            runs_modal=True),
    Command("Fetch a structure from the PDB…", "File",
            "Download any entry from the RCSB by its four-character code and "
            "display it.",
            "fetch download rcsb pdb code entry 8yez accession online "
            "get a structure by code any structure", runs_modal=True),
    Command("Save session…", "File",
            "Save what you are looking at — structure, style, camera, "
            "selection.", "save my work session state keep restore",
            runs_modal=True),
    Command("Load session…", "File",
            "Restore a saved view.", "open session restore reload my work",
            runs_modal=True),
    Command("Save project…", "File",
            "One file holding the view, the storyboard, the measured records "
            "and your own notes, to hand to somebody else. The file says "
            "which half is measured and which is yours.",
            "project hand over handover give to a colleague send my work "
            "everything notes results together share bundle",
            runs_modal=True),
    Command("Open project…", "File",
            "Read a project file: the view is replayed, the storyboard "
            "loaded, the measured records shown as records.",
            "project open load handover received colleague someone else's "
            "work bundle", runs_modal=True),
    Command("Export coloured structure…", "File",
            "Write the value currently colouring the model into a PDB "
            "B-factor column for PyMOL or ChimeraX.",
            "export pymol chimerax b-factor colour by value save colouring",
            runs_modal=True),
    Command("Export analysis report…", "File",
            "Write a provenance-stamped report of the analyses that have run.",
            "export report markdown json provenance write up results",
            runs_modal=True),
    Command("Quit", "File", "Close the application.", "exit close leave",
            runs_modal=True),
    Command("Undo", "Edit",
            "Take back the last thing you marked: a selection, a label, a "
            "measurement.",
            "undo take back revert mistake ctrl z step back oops"),
    Command("Redo", "Edit", "Put back what you just took back.",
            "redo again forward repeat"),
    Command("Find anything…", "View",
            "Every feature by name, with where it lives.",
            "search where is how do i find look for"),
    Command("Reset layout", "View",
            "Restore the panel arrangement the application ships with.",
            "reset panels default layout lost my panels put it back"),
    Command("Reset window size", "View",
            "Resize the window to fit the current screen.",
            "window too big off screen resize fit"),
    Command("Reset camera", "View",
            "Reframe the model to fill the viewport.",
            "reset view recentre recenter lost the model zoom to fit "
            "where did it go framing"),
    Command("Isolate the selection", "View",
            "Draw the highlighted residues alone, their neighbours faint.",
            "close up zoom in hide the rest only the selection focus"),
    Command("Clear highlight", "View",
            "Remove the current residue selection and any isolation.",
            "deselect unselect clear selection remove highlight"),
    Command("Presentation mode (full screen)", "View",
            "Hide the panels and menu so the 3-D view fills the screen.",
            "full screen fullscreen projector teaching talk present"),
    Command("Colour key over the view", "View",
            "A reference in the corner of the 3-D view for what the current "
            "colouring means.",
            "legend key what do the colours mean colour bar scale"),
    Command("Keyboard and mouse…", "Help",
            "Every shortcut in one table.",
            "keyboard shortcuts keys mouse controls hotkeys how do i rotate"),
    Command("The twenty amino acids…", "Help",
            "Their codes, side-chain class, hydropathy and colour.",
            "amino acids residue codes one letter three letter hydrophobic "
            "hydropathy charge polar side chain"),
    Command("About", "Help", "Version and provenance.",
            "version credits who made this provenance"),
    Command("Colour-blind-safe palette", "Options",
            "Draw the categorical colours in Okabe & Ito's qualitative eight "
            "instead of defaults that separate categories by red against "
            "green.",
            "colour blind color blind colorblind accessible accessibility "
            "deuteranopia protanopia red green palette contrast safe colours"),
    Command("Text size", "Options",
            "Panels, menus and the readouts over the 3-D view together, as a "
            "percentage of the size the layout was designed at.",
            "text size font bigger larger small too small zoom interface "
            "readable projector 4k retina scaling", submenu=True),
    Command("Parameters…", "Options",
            "Every number the calculations use, with its unit, bounds and "
            "source.",
            "parameters settings constants values source citation change a "
            "number defaults"),
)


def commands_matching(text: str) -> tuple[Command, ...]:
    """Commands matching ``text``, label matches before the rest."""
    needle = text.strip().lower()
    if not needle:
        return COMMANDS
    by_label = [c for c in COMMANDS if needle in c.menu_label.lower()]
    return tuple(by_label + [c for c in COMMANDS
                             if c not in by_label and c.matches(needle)])
