"""**The ways in**: the four doors, the glossary, and the hovers that feed it.

Kept out of ``preferences.py`` and ``main_window.py``, both of which are at the
project's size limit, and kept together because they are one thing: what the
viewer offers somebody who has not used it before. The doors are the first run,
the glossary is every run after it, and the hover is the glossary arriving
without being asked for.

Each door **opens the thing that answers the question**, not a page about it.
"I have a list of residues" opens the box where typing 2456 selects residue
2456, rather than a tutorial about selections; "I am reading a paper" opens the
rebuilt figures rather than the reading list.
"""

from __future__ import annotations

__all__ = ["LearnWindowsMixin"]


class LearnWindowsMixin:
    """The start screen, the glossary window, and the glossary hovers."""

    # --------------------------------------------------------- first run

    def _show_start_screen(self) -> None:
        """Offer the four doors, reusing the window if it is already up."""
        from .start_screen import StartScreen

        if getattr(self, "_start_screen", None) is None:
            self._start_screen = StartScreen(self)
        self._start_screen.show()
        self._start_screen.raise_()

    def _offer_start_screen(self) -> bool:
        """Show the doors once, the first time this viewer is ever opened.

        The setting is the one the tutorial dock used, so an existing user who
        has already been offered the tutorials is not sent back to a welcome
        screen by an upgrade. Returns whether the doors were shown.
        """
        if self.settings.value("tutorials/offered", False, type=bool):
            return False
        self.settings.setValue("tutorials/offered", True)
        self._show_start_screen()
        return True

    # ------------------------------------------------------- the doors

    def _door_new_to_piezo1(self) -> None:
        self._start_tour("meet")

    def _door_my_structure(self) -> None:
        """The chapter on opening a file, with the entry list in front."""
        self._start_tour("viewer")
        keys = [step.key for step in self.tour_panel.tutorial.steps]
        if "own" in keys:
            self.tour_panel.steps.setCurrentRow(keys.index("own"))

    def _door_my_residues(self) -> None:
        """The box where a residue number selects that residue.

        Left holding 2456, the one identifier a PIEZO1 reader is most likely
        to arrive with, so the reader sees what a number does here before
        typing their own.
        """
        self._show_find()
        box = getattr(self, "_find_window", None)
        if box is not None:
            box.query.setText("2456")
            box.query.selectAll()

    def _door_reading_a_paper(self) -> None:
        self._show_papers()

    # -------------------------------------------------------- glossary

    def _show_glossary(self, word: str = "") -> None:
        """Open the glossary, on one term when a hover asked for it."""
        from .glossary_window import GlossaryWindow

        if getattr(self, "_glossary_window", None) is None:
            self._glossary_window = GlossaryWindow(self)
        if word:
            self._glossary_window.select(word)
        self._glossary_window.show()
        self._glossary_window.raise_()

    def _install_glossary_tips(self) -> None:
        """Answer hovers over glossary words in the prose surfaces.

        The tutorial step and the feature guide are where the terms appear in
        sentences; the guide is built on demand, so it is watched when it is
        first opened rather than here.
        """
        from .glossary_tips import GlossaryTips

        self.glossary_tips = GlossaryTips(self)
        panel = getattr(self, "tour_panel", None)
        if panel is not None:
            self.glossary_tips.watch(panel.body)
            self.glossary_tips.watch(panel.try_this)
            self.glossary_tips.watch(panel.measurement)
