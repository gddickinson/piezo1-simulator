"""Going to a residue by number, and saying what is there.

Its own module rather than more lines in :mod:`piezo1.ui.selection`, which is
481 lines and would pass the project's 500-line limit; and the two are
different questions. `selection` answers *what is highlighted and how it is
drawn*. This answers *which residue did the reader mean*, which is a question
about the file: whether that number is modelled at all, what residue sits
there, and whether it matches the letter the reader typed.

The answer is reported rather than assumed. A reader typing ``R2456H`` while a
mouse entry is loaded is naming a human position, and mouse 2456 is a different
residue; saying "2456 is R" when the file holds something else would hide
exactly the mistake the reader needs to see.
"""

from __future__ import annotations

import numpy as np

from ..core.structure import AA3TO1

__all__ = ["ResidueLookupMixin", "MenuLookupMixin"]


class ResidueLookupMixin:
    """Select a residue by number, in the numbering the entry is read in."""

    def residue_letter(self, number: int) -> str:
        """The one-letter code the loaded file holds at ``number``, or ``""``."""
        if self.structure is None:
            return ""
        hit = self.structure.res_name[self.structure.res_seq == int(number)]
        if not len(hit):
            return ""
        return AA3TO1.get(str(hit[0]), "X")

    def select_residue_number(self, number: int, expected: str = "",
                              mutant: str = "") -> bool:
        """Highlight one residue number in every protomer. True if it is there.

        ``expected`` is the wild-type letter the reader typed, checked against
        the file rather than believed. ``mutant`` is the substitution they
        named, which this does not apply — it is reported so the reader knows
        the viewer read their shorthand.
        """
        if self.structure is None:
            self._set_status("no structure is loaded")
            return False
        number = int(number)
        numbering = getattr(self.record, "numbering_species", "human") \
            if self.record is not None else "human"
        mask = self.structure.res_seq == number
        if not mask.any():
            first, last = (int(self.structure.res_seq.min()),
                           int(self.structure.res_seq.max()))
            self._set_status(
                f"residue {number} is not modelled in "
                f"{getattr(self.structure, 'name', 'this structure')}, which "
                f"resolves {first}-{last} in {numbering} numbering — the gaps "
                f"inside that range are unresolved too")
            return False

        letter = self.residue_letter(number)
        chains = sorted({str(c) for c in self.structure.chain[mask]})
        named = f"{letter}{number}" if letter else str(number)
        self._highlight([number], named)
        self._focus_residues([number])

        note = ""
        if expected and letter and expected != letter:
            note = (f" — you typed {expected}{number}, but this file holds "
                    f"{letter} there, so the position is not the one that "
                    f"letter names in its own numbering")
        elif mutant:
            note = (f" — {expected or letter}{number}{mutant} read as a "
                    f"substitution; the model is the deposited residue, not "
                    f"the mutant")
        self._set_status(
            f"{named} selected in {len(chains)} protomer"
            f"{'s' if len(chains) != 1 else ''} "
            f"({', '.join(chains)}), {numbering} numbering{note}")
        return True


class MenuLookupMixin:
    """Finding a menu or a submenu by name, and showing it.

    Find anything can take a reader to a single control by pressing it, but
    some choices are a **submenu** — the four text sizes — where there is
    nothing to press. This opens the menu the choices live in, so the reader
    sees them where they are rather than being told a path to retrace.
    """

    def menu_by_title(self, title: str):
        """The menu or submenu whose title is ``title``, or ``None``.

        Qt drops a single ``&`` from what it draws, so titles are compared
        with the marker removed — the same rule ``index_actions`` follows for
        action labels.
        """
        wanted = str(title).replace("&", "")

        def walk(menu):
            for action in menu.actions():
                child = action.menu()
                if child is None:
                    continue
                if child.title().replace("&", "") == wanted:
                    return child
                found = walk(child)
                if found is not None:
                    return found
            return None

        for action in self.menuBar().actions():
            menu = action.menu()
            if menu is None:
                continue
            if menu.title().replace("&", "") == wanted:
                return menu
            found = walk(menu)
            if found is not None:
                return found
        return None

    def show_menu(self, menu_title: str, submenu_title: str = "") -> bool:
        """Open ``menu_title`` under the menu bar, and say what is in it."""
        menu = self.menu_by_title(menu_title)
        if menu is None:
            self._set_status(f"there is no {menu_title} menu in this build")
            return False
        wanted = submenu_title or menu_title
        inner = self.menu_by_title(wanted)
        choices = ""
        if inner is not None:
            names = [a.text().replace("&", "") for a in inner.actions()
                     if not a.isSeparator() and a.text()]
            choices = f": {', '.join(names)}" if names else ""
        corner = self.menuBar().mapToGlobal(
            self.menuBar().rect().bottomLeft())
        menu.popup(corner)
        self._set_status(f"{menu_title} ▸ {wanted}{choices}")
        return True
