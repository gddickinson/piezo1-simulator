"""What a panel put away and how it says what it did.

Split out of :mod:`piezo1.ui.panel_setup`, which owns applying a recipe:
these four are the other direction — the reader's own view, snapshotted
before the first panel and handed back after the last, and the two
sentences that report what is on screen and what the entry could not
draw.
"""

from __future__ import annotations

from .panel_geometry import _convert, residues_of

__all__ = ["snapshot", "restore", "description", "unmodelled"]


def restore(setup) -> None:
    """Put back the view the reader had before the first panel."""
    state = setup._before
    setup.current = None
    setup._before = None
    setup._clear_marks()
    setup._take_down()
    focus = getattr(setup.win, "focus_view", None)
    if focus is not None:
        focus.clear()
    pore = getattr(setup.win, "pore_surface", None)
    if pore is not None and pore.figure_colour is not None:
        pore.figure_colour = None
        if pore.visible:
            pore.refresh()
    if state is None:
        return
    win = setup.win
    if state.get("entry") and getattr(win, "record", None) is not None \
            and win.record.pdb != state["entry"]:
        win.structure_panel.select(state["entry"])
        win.load_structure(state["entry"])
    view = getattr(win, "view", None)
    if view is not None:
        if state.get("atom_spec") is not None:
            view.atom_spec = state["atom_spec"]
        if state.get("surface_spec") is not None:
            view.surface_spec = state["surface_spec"]
        view.ghost_residues = state["ghost"]
        view.sidechain_residues = state["sticks"]
        view.color_override = state["override"]
        view.set_visible_residues(state["visible"])
        view.rebuild()
    win._set_background(state["background"])
    win._apply_preset(state["preset"])
    win._set_shading(state["shading"])
    if state["camera"] is not None and win.viewport.scene is not None:
        from ..render.camera import Camera
        camera = Camera.from_dict(state["camera"])
        camera.aspect = win.viewport.scene.camera.aspect
        camera.scene_radius = win.viewport.scene.camera.scene_radius
        win.viewport.scene.camera = camera
    win.viewport.update()

def snapshot(setup) -> dict:
    win = setup.win
    view = getattr(win, "view", None)
    scene = win.viewport.scene
    record = getattr(win, "record", None)
    return {
        "entry": getattr(record, "pdb", "") if record is not None else "",
        "atom_spec": getattr(view, "atom_spec", None),
        "surface_spec": getattr(view, "surface_spec", None),
        "ghost": getattr(view, "ghost_residues", None),
        "sticks": getattr(view, "sidechain_residues", None),
        "override": getattr(view, "color_override", None),
        "visible": getattr(view, "visible_residues", None),
        "background": win.background_key(),
        "preset": win.render_preset_key(),
        "shading": int(getattr(win.viewport.settings, "shading", 0)),
        "camera": scene.camera.to_dict() if scene is not None else None,
    }

# ------------------------------------------------------------ reporting

def description(setup) -> str:
    """What is on screen now, in numbers, for the status line."""
    panel = setup.current
    if panel is None or panel.recipe is None:
        return ""
    win = setup.win
    recipe = panel.recipe
    framed = len(residues_of(win, recipe.frame))
    sticks = len([r for r in (_convert(win, m) for m in recipe.sticks)
                  if r is not None])
    bits = [f"framed on {framed} residues"]
    if sticks:
        bits.append(f"{sticks} side chains")
    if recipe.keep_domains:
        bits.append(f"{len(recipe.keep_domains)} domains in colour")
    elif recipe.keep_chains:
        bits.append(f"chain {', '.join(recipe.keep_chains)} in colour")
    line = f"{panel.label}: " + ", ".join(bits)
    absent = setup.unmodelled()
    if absent:
        # A residue the entry does not model is drawn nowhere and
        # named nowhere, and a panel quietly short of the side chains
        # it is about is the one failure a comparison cannot show.
        line += (f" — {len(absent)} of the panel's residues are not "
                 f"modelled in this entry: "
                 + ", ".join(str(r) for r in absent))
    if setup._missing_map:
        line += (" — no density map is open, so the panel's mesh is "
                 "missing; Structure ▸ Open a density map… reads one")
    return line

def unmodelled(setup) -> list[int]:
    """The panel's own residues that the loaded entry does not model.

    In the paper's numbering, as the recipe lists them: Figure 3f's
    Y1412 is in the latch, and the trimer 6B3R models nothing between
    1400 and 1420 in any chain.
    """
    panel = setup.current
    win = setup.win
    structure = getattr(win, "structure", None)
    if panel is None or panel.recipe is None or structure is None:
        return []
    wanted = sorted(set(panel.recipe.sticks) | set(panel.recipe.labels))
    drawn = {int(r) for r in structure.res_seq}
    out = []
    for mouse in wanted:
        here = _convert(win, int(mouse))
        if here is None or int(here) not in drawn:
            out.append(int(mouse))
    return out
