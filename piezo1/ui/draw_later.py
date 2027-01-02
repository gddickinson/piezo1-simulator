"""A drawing whose numbers take seconds, asked for from the menu.

The ion flux animation measures the pore and its wetting before it can draw,
and the micelle builds a surface round the whole belt: 3.7 and 3.5 s on 8YEZ on
a 2021 laptop, during which the window answered nothing. Asked for through
:func:`draw_later` the measuring runs where the reports run, and only the
drawing is done on the interface thread.

The controllers' own ``show`` still does both at once, for a tutorial step or
a script that needs the drawing to be there when the call returns.
"""

from __future__ import annotations

from .overlay_state import refuse

__all__ = ["draw_later"]


def draw_later(window, label: str, measure, draw) -> None:
    """Run ``measure()`` in the background, then ``draw(result)``.

    ``label`` is the menu entry. Unticked before the answer arrives, nothing
    is drawn; a measurement that fails says why and takes the tick off.
    """
    action = getattr(window, "actions_by_label", {}).get(label)

    def guarded():
        try:
            return measure(), None
        except Exception as exc:                 # said in the status bar
            return None, f"{type(exc).__name__}: {exc}"

    def done(_key, _title, answer) -> None:
        result, problem = answer
        if action is not None and not action.isChecked():
            return
        if problem:
            refuse(window, label, f"{label}: {problem}")
            return
        draw(result)

    window._runner().start(label, label, guarded, done)
