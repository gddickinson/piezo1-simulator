"""**Hovering an unfamiliar word gives its sentence**, wherever the word is.

A glossary nobody opens teaches nothing, so the sentences come to the reader:
this installs itself as an event filter on the surfaces that carry prose — the
tutorial step, the feature guide — and answers a tooltip over any of the
glossary's words with that word's one plain sentence and an offer to show it.

**The word under the cursor is found in the text, not in a word list.** Qt's
word-under-cursor selection breaks at a hyphen and at a space, so it returns
"factor" for *B-factor* and "mode" for *normal mode*; asking
:func:`piezo1.glossary.term_at` which term's span contains the cursor's
character gets both right, and gets "residue numbering" right too.

The tip is also recorded in :attr:`last_tip`, because a tooltip cannot be read
back from Qt on the offscreen platform and a feature that only works where no
test can see it is a feature nobody can keep working.
"""

from __future__ import annotations

from PyQt6.QtCore import QEvent, QObject
from PyQt6.QtWidgets import QToolTip

from ..glossary import Term, term_at, term_by_word

__all__ = ["GlossaryTips"]


class GlossaryTips(QObject):
    """Answers tooltip events over glossary words with the term's sentence."""

    def __init__(self, window) -> None:
        super().__init__(window)
        self._window = window
        #: ``(word, sentence)`` of the last tip shown, for the tests and for
        #: the status line.
        self.last_tip: tuple[str, str] = ("", "")

    def watch(self, widget) -> None:
        """Answer tooltips over this widget's text from the glossary."""
        if widget is None:
            return
        widget.setMouseTracking(True)
        widget.installEventFilter(self)

    # --------------------------------------------------------- the lookup

    @staticmethod
    def term_under(widget, position) -> Term | None:
        """The term the cursor is over, in a text browser or a plain label."""
        cursor_for = getattr(widget, "cursorForPosition", None)
        if cursor_for is not None:
            cursor = cursor_for(position)
            text, at = cursor.block().text(), cursor.positionInBlock()
            # A cursor snaps to the nearest character *boundary*, so a hover
            # over the last letter of a word arrives one past its end. Both
            # sides of the boundary are tried, nearest first.
            return term_at(text, at) or term_at(text, max(at - 1, 0))
        text = getattr(widget, "text", None)
        if text is None:
            return None
        # A label has no cursor: the whole of its text is the hover target,
        # which is right for a section heading or a button naming one term.
        found = term_by_word(str(text()).strip())
        return found

    def tip_html(self, term: Term) -> str:
        """The sentence, its source, and how to see the thing."""
        return (f"<p style='max-width:420px'><b>{term.word}</b> — "
                f"{term.plain}<br><i>Double-click the word to show it on the "
                f"model. Source: {term.source}.</i></p>")

    # --------------------------------------------------------- the events

    def eventFilter(self, watched, event) -> bool:  # noqa: N802 (Qt naming)
        kind = event.type()
        if kind == QEvent.Type.ToolTip:
            term = self.term_under(watched, event.pos())
            if term is not None:
                self.last_tip = (term.word, self.tip_html(term))
                QToolTip.showText(event.globalPos(), self.tip_html(term),
                                  watched)
                return True
        elif kind == QEvent.Type.MouseButtonDblClick:
            # A mouse event in Qt 6 carries a float position, not a QPoint.
            term = self.term_under(watched, event.position().toPoint())
            if term is not None:
                self.show(term)
                return True
        return super().eventFilter(watched, event)

    def show(self, term: Term) -> str:
        """Show the term on the model and say so, as the window's own report."""
        from .glossary_show import show_term

        said = show_term(self._window, term)
        self.last_tip = (term.word, self.tip_html(term))
        if said:
            self._window._set_status(said)
        return said
