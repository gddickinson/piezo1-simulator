"""Take everything drawn on the structure off again, in one press.

Each display has its own toggle, but a display can also be put up by a
tutorial, a paper figure or the Claude panel, and the candidate-site cavity
has no toggle at all. This is the one control that removes them whichever way
they arrived: the toggles are switched off through their own actions, and then
every controller is cleared, so a drawing whose toggle was never ticked goes
too.

What the reader made is kept: labels, measurements, the selection, and the
computed results the panels show. So are the structure's style and camera.
"""

from __future__ import annotations

from .overlay_state import OFF_MESSAGES, untick

__all__ = ["DENSITY_TOGGLES", "clear_drawn", "drawn_now", "untick_cleared"]

#: The density displays, whose toggles say nothing of their own when off.
DENSITY_TOGGLES = ("Show the whole map as a solid surface",
                   "Show the detergent micelle shell")

#: Toggles a newly loaded structure does not switch off: a density map and the
#: modelled-tag settings outlive the entry they were first shown on.
_OUTLIVE_A_LOAD = ("Show density as wire mesh", "Show modelled tags",
                   "Show tag structure")

#: Controllers with a ``clear()`` that removes what they drew.
_CONTROLLERS = ("ion_flux", "contacts", "micelle", "planar_membrane",
                "dome_surface", "pore_surface", "pocket_view", "drug_sites",
                "path", "nanodomain", "hybrid", "fusion", "density")

#: Colourings, which are put back by being switched off.
_COLOURINGS = ("constraint_colour", "electrostatics", "own_data")


def _batches(win) -> set[str]:
    scene = win.viewport.scene
    return set(scene.batches) if scene is not None else set()


def drawn_now(win) -> list[str]:
    """The labels of the drawing toggles that are on."""
    actions = win.actions_by_label
    return [label for label in (*OFF_MESSAGES, *DENSITY_TOGGLES)
            if label in actions and actions[label].isChecked()]


def clear_drawn(win) -> None:
    """Remove every drawing from the structure, however it was put there."""
    if win.viewport.scene is None:
        return
    before = _batches(win)
    on = drawn_now(win)
    for label in on:
        win.actions_by_label[label].setChecked(False)
    for name in _COLOURINGS:
        controller = getattr(win, name)
        # `result` for the project's own scalars, `table` for the reader's:
        # both mean "something is painted that this press must remove".
        if (getattr(controller, "result", None) is not None
                or getattr(controller, "visible", False)):
            controller.show(False)
    for name in _CONTROLLERS:
        getattr(win, name).clear()
    win.density.clear_surfaces()
    win.tour.clear_marks()
    win.viewport.update()
    if on or _batches(win) != before:
        win._set_status("everything drawn on the structure is removed — "
                        "labels, measurements and results are kept")
    else:
        win._set_status("nothing was drawn on the structure")


def untick_cleared(win) -> None:
    """Loading a structure clears the drawings; make their toggles say so.

    Left ticked, a toggle claims a drawing that is gone, and the next press
    switches "off" nothing instead of drawing it on the new entry.
    """
    for label in OFF_MESSAGES:
        if label not in _OUTLIVE_A_LOAD:
            untick(win, label)
