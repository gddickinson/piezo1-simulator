"""The two Structure-menu entries for a reader's own table.

Its own module because ``menus_groups.py`` is exactly at the project's
500-line limit, and because these two entries are one feature in two halves:
reading the file, and painting a column of it. Kept beside the other
colourings in the Structure menu rather than under Annotate — a colouring is
what it is, whoever measured the numbers.
"""

from __future__ import annotations

__all__ = ["build_own_data_menu"]


def build_own_data_menu(win, menu, _action) -> None:
    """Add "open a table" and "colour by my own table" to the Structure menu."""
    _action(menu, "Open a table of &residues and values…",
            win.own_data.load_file, "",
            "Read a CSV, TSV or Excel table of your own: a residue-number\n"
            "column and any numeric columns beside it. The column is found by\n"
            "header name, or by being the one that reads as residue numbers.\n"
            "A variant list (R2456H) is read as numbers plus letters.\n"
            "Whatever the file claims a residue IS is CHECKED against the\n"
            "coordinates and reported — a table in human numbering painted\n"
            "onto a mouse entry puts every value 22-24 residues out, and that\n"
            "is the one mistake the reported agreement is there to catch.")
    _action(menu, "Colour by m&y own table", win.own_data.show, "",
            checkable=True, checked=False,
            tip="Paint the chosen column of your table onto the model.\n"
                "NOT MEASURED HERE: the values are whatever your file holds,\n"
                "and the status line says which column, over what range, and\n"
                "how many of its residue numbers this entry models.\n"
                "The scale is fitted to YOUR table's 2nd-98th percentile, so\n"
                "two tables are not comparable by colour.\n"
                "A residue your table does not mention is MID-GREY, not low:\n"
                "'not measured' must not be reachable through the colour that\n"
                "means 'measured low'. The colouring is REFUSED outright when\n"
                "no residue number matches, or when ten or more residue\n"
                "letters are checked and fewer than 67% agree.")
