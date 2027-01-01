"""The Structure-menu entries for a reader's own simulation.

Its own module for the same reason ``menus_own_data.py`` is: ``menus_groups``
sits at the project's 500-line limit. Four entries, which are one feature —
read the frames, step through them, play them, measure them — kept beside the
morph so the two are read together and told apart: the morph interpolates
between two deposited structures, this plays frames somebody simulated.
"""

from __future__ import annotations

__all__ = ["build_simulation_menu"]


def build_simulation_menu(win, menu, _action) -> None:
    """Add the four simulation entries to ``menu``."""
    _action(menu, "Play a si&mulation of your own…",
            win.own_simulation.load_file, "",
            "Read frames of a simulation of the structure on screen: a\n"
            "multi-model PDB or mmCIF, or a .npy/.npz of coordinates shaped\n"
            "(frames, atoms, 3).\n"
            "REFUSED, with the numbers, when the file cannot be those atoms:\n"
            "a different atom count from the structure on screen, models of\n"
            "differing sizes, or a single model — which is a structure, and\n"
            "opens with File ▸ Open.\n"
            "Binary trajectory formats (XTC, DCD, TRR) are NOT read: export\n"
            "the frames as models first.\n"
            "Frames are shown as written. They are not superposed on each\n"
            "other — a drift of the whole assembly is part of your simulation,\n"
            "and the status line reports how far the centre moves — and they\n"
            "are not interpolated.")
    _action(menu, "Pl&ay the simulation", win.own_simulation.toggle_play, "",
            checkable=True, checked=False,
            tip="Step through the frames in order, looping, twelve a second.\n"
                "That rate is the VIEWER'S, not the simulation's: the file\n"
                "carries no time step, so the clock over the view counts\n"
                "frames and never seconds.")
    _action(menu, "Ne&xt frame", lambda: win.own_simulation.step(1),
            "Ctrl+Right",
            "Show the next frame of the loaded simulation, looping at the\n"
            "end. Ctrl+Left steps back.")
    _action(menu, "Pre&vious frame", lambda: win.own_simulation.step(-1),
            "Ctrl+Left", "Show the previous frame of the loaded simulation.")
    _action(menu, "Measure every &frame…", win.own_simulation.measure, "",
            "Measure each frame's pore and membrane dome, through the same\n"
            "functions the viewer uses on a deposited entry, so the curve is\n"
            "comparable with the recorded numbers.\n"
            "About a second a frame. It runs off the interface thread, says\n"
            "which frame it is on, and pressing it again STOPS it and keeps\n"
            "what it has.\n"
            "The axis is re-detected on every frame, because a pore radius\n"
            "about a stale axis is a number about the wrong line; a frame\n"
            "whose protomers have lost three-fold symmetry is REFUSED, and\n"
            "its refusal is in the table instead of a radius.")
