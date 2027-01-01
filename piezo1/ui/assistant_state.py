"""What the viewer tells Claude about itself — read off the live window.

Kept out of both the window shell and the panel: the panel must be testable
with a made-up state, and the window must not grow another responsibility.
Everything here is read, never changed, and every list comes from the live
registry rather than from a copy that could go stale — the tutorial keys from
``piezo1.tutorials``, the papers from ``piezo1.papers``.
"""

from __future__ import annotations

from ..assistant import ViewerState

__all__ = ["viewer_state", "FEATURES"]

#: The menu entries worth naming back to a user who asks "can it show me…".
#: Written out rather than scraped from the menu bar, because what a reader
#: needs is what the entry *does*, which the menu's label does not say.
FEATURES: tuple[str, ...] = (
    "[[Learn ▸ Read a paper in 3-D]] (Ctrl+Shift+P) — a catalogued paper's "
    "figures, each rebuilt from the coordinates or refused with its reason",
    "[[Annotate ▸ Topology diagram]] (Ctrl+Shift+T) — one protomer's membrane "
    "topology after Guo & MacKinnon 2017 Figure 3",
    "[[View ▸ Isolate the selection]] (Ctrl+I) — a site alone, its "
    "neighbours within 12 Å as a faint translucent backbone",
    "[[Learn ▸ Start the chosen tutorial]] (F2) — the tutorials listed above, "
    "chosen in the Learn panel",
    "[[Options ▸ Parameters…]] (Ctrl+P) — every registered number with its unit, "
    "bounds and citation",
    "[[File ▸ Export analysis report…]] (Ctrl+E)",
)


def viewer_state(win) -> ViewerState:
    """Read the window's current state into plain data."""
    state = ViewerState(features=FEATURES)
    structure = getattr(win, "structure", None)
    record = getattr(win, "record", None)
    if structure is not None:
        state.structure = getattr(structure, "name", "") or "a loaded file"
    if record is not None:
        state.structure_title = getattr(record, "title", "") or ""
        resolution = getattr(record, "resolution", None)
        if resolution:
            state.resolution = f"{resolution} Å"
        state.numbering = getattr(record, "numbering_species", "") or ""
    view = getattr(win, "view", None)
    if view is not None:
        state.style = _name(getattr(view, "style", None))
        state.color_by = _name(getattr(view, "color_by", None))
    panel = getattr(win, "structure_panel", None)
    if panel is not None:
        try:
            state.fill_mode = _name(panel.current_fill())
        except Exception:  # noqa: BLE001 - a panel mid-construction says nothing
            state.fill_mode = ""
    state.selection = getattr(win, "selection_label", "") or ""

    tour = getattr(win, "tour_panel", None)
    step = tour.current_step() if tour is not None else None
    if step is not None:
        state.tutorial_step = getattr(step, "title", "")
        # Only with a step running: the chooser always shows some tutorial's
        # name, and naming it told Claude one was open when none was.
        chooser = getattr(tour, "chooser", None)
        if chooser is not None:
            state.tutorial = chooser.currentText()

    from ..tutorials import TUTORIALS
    state.tutorials = tuple(f"{t.key} — {t.title}" for t in TUTORIALS)
    from ..papers import PAPERS
    state.papers = tuple(f"{p.key} — {p.citation}" for p in PAPERS)
    return state


def _name(value) -> str:
    """An enum's value, a string's self, nothing's empty string."""
    if value is None:
        return ""
    return str(getattr(value, "value", value))
