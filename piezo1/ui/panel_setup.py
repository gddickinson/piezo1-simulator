"""Put the viewer in front of exactly what a published panel shows.

:class:`PanelSetup` reads a :class:`~piezo1.papers.panels.PanelRecipe` and
drives the window's own controls with it — the same background, preset, style
and shading a reader would choose by hand, the same ghosting and sticks the
figure panel offers, the same labels. Nothing here draws: everything goes
through the controls, so once a panel is applied every one of them still
works and the reader can turn, zoom and recolour from there.

Three choices are worth naming.

**Framing is a selection, never a distance.** A recipe says which residues
the panel is about; the camera is pointed down the panel's view direction and
then pulled back until those residues fill the frame. A stored distance would
be right for one entry and wrong for the next, and wrong silently.

**Residue numbers stay the paper's.** Saotome 2018 numbers mouse Piezo1, and
so do the recipes. They are converted for whatever entry is loaded, through
the alignment, because the mouse-human offset runs from 0 to +26 and is not
arithmetic.

**What cannot be matched is said, not approximated.** Each panel carries a
fidelity sentence, which the compare window shows beside the two pictures.
"""

from __future__ import annotations

import numpy as np

from ..papers.panels import Panel
from ..render.figure_style import SAOTOME_COLOURS
from ..render.representation_types import Style
from ..render.viewpoints import turned_view
from .panel_geometry import (
    _convert,
    _crop_frustum,
    _own_colour,
    extended_domains,
    residues_of,
)

__all__ = ["PanelSetup", "PANEL_SET", "residues_of"]

#: Figure marks a panel adds go in the window's own figure-note list; this
#: name is what the status line calls them.
PANEL_SET = "Panel labels"

#: The pale cyan every pore panel in Saotome 2018 draws the conduction
#: pathway in, read off the published figure rather than chosen.
PORE_SURFACE = (0.66, 0.85, 0.86)

#: Representation keys the recipes use, mapped to the viewer's own.
_STYLES = {"cartoon": Style.CARTOON, "surface": Style.SURFACE,
           "spheres": Style.SPHERES, "sticks": Style.STICKS,
           "ball_and_stick": Style.BALL_AND_STICK, "lines": Style.LINES,
           "tube": Style.TUBE, "trace": Style.TRACE_LINES,
           "putty": Style.PUTTY, "backbone": Style.BACKBONE}


class PanelSetup:
    """Applies one panel's recipe to the window, reversibly."""

    def __init__(self, win) -> None:
        self.win = win
        self.current: Panel | None = None
        self._before: dict | None = None
        #: The last panel asked for density the reader has no map for.
        self._missing_map = False
        self._density_on = False
        #: Displays this controller switched on, so the next panel starts
        #: from the picture it asked for and not from the last one's.
        self._shown: list[str] = []

    # --------------------------------------------------------------- apply

    def apply(self, panel: Panel) -> str:
        """Set the viewer up for `panel`; returns what to tell the reader."""
        win = self.win
        if panel.recipe is None:
            return f"{panel.label}: {panel.reason}"
        if win.structure is None:
            return "load a structure first"
        if self._before is None:
            self._before = self._snapshot()
        self.current = panel
        recipe = panel.recipe

        self._entry(recipe)
        if win.structure is None:
            return f"{panel.label}: {recipe.entry} could not be loaded"
        self._clear_marks()
        self._take_down()
        self._missing_map = False
        self._page(recipe)
        self._colour(recipe)
        self._isolate(recipe)
        self._extras(recipe)
        self._sticks(recipe)
        self._camera(recipe, aspect=panel.crop.aspect)
        self._marks(panel, recipe)
        win.viewport.update()
        return f"{panel.label}: {panel.fidelity}"

    def restore(self) -> None:
        """Put back the view the reader had before the first panel."""
        state = self._before
        self.current = None
        self._before = None
        self._clear_marks()
        self._take_down()
        focus = getattr(self.win, "focus_view", None)
        if focus is not None:
            focus.clear()
        pore = getattr(self.win, "pore_surface", None)
        if pore is not None and pore.figure_colour is not None:
            pore.figure_colour = None
            if pore.visible:
                pore.refresh()
        if state is None:
            return
        win = self.win
        if state.get("entry") and getattr(win, "record", None) is not None \
                and win.record.pdb != state["entry"]:
            win.structure_panel.select(state["entry"])
            win.load_structure(state["entry"])
        view = getattr(win, "view", None)
        if view is not None:
            if state.get("atom_spec") is not None:
                view.atom_spec = state["atom_spec"]
            view.ghost_residues = state["ghost"]
            view.sidechain_residues = state["sticks"]
            view.color_override = state["override"]
            view.visible_residues = state["visible"]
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

    def _entry(self, recipe) -> None:
        """Load the entry the panel was built from, if it is not up.

        Not a nicety. Every recipe here is written against the coordinates
        the authors deposited, and the viewer opens on a different entry by
        default: the first rebuild of Figure 1d was drawn on human PIEZO1
        8YEZ, which has its own conformation and its own numbering, and it
        answered a mouse figure with a different protein.
        """
        win = self.win
        wanted = str(recipe.entry or "").strip()
        if not wanted:
            return
        record = getattr(win, "record", None)
        if record is not None and record.pdb == wanted:
            return
        panel_widget = getattr(win, "structure_panel", None)
        if panel_widget is not None:
            panel_widget.select(wanted)
        win.load_structure(wanted)

    # ---------------------------------------------------------- the picture

    def _page(self, recipe) -> None:
        """Background, shapes and shading: the figure state, from the recipe."""
        win = self.win
        win._set_background(recipe.background)
        win._apply_preset(recipe.preset)
        style = _STYLES.get("surface" if recipe.surface == "molecular"
                            else recipe.style)
        if style is not None:
            win._set_style(style)
        win._set_shading(int(recipe.shading))
        view = getattr(win, "view", None)
        if view is None:
            return
        hidden: set[int] = set()
        for name in recipe.hide:
            hidden.update(win.domain_residues(name))
        if hidden:
            drawn = {int(r) for r in win.structure.res_seq}
            view.visible_residues = drawn - hidden
        else:
            view.visible_residues = None
        # Every one of these panels is of the protein alone. Lipids, ions and
        # the glycans 6B3R models are drawn by default and are not in the
        # published pictures, where they would read as part of the fold.
        from ..core.entities import EntityClass
        view.visible_entities = (frozenset() if recipe.ligands
                                 else frozenset({EntityClass.PROTOMER}))

    def _isolate(self, recipe) -> None:
        """Draw the close-up's neighbourhood and nothing else.

        Every expanded panel in this paper is cut out of the model this
        way: the residues it is about, their neighbours as a pale
        backbone, and the far side of the protein not drawn at all.
        Without it a close-up of two side chains is seen through 1,500
        residues of ghosted ribbon, which is what the first rebuild of
        Figure 3d looked like.
        """
        win = self.win
        view = getattr(win, "view", None)
        if view is None:
            return
        if not recipe.isolate:
            return
        residues = residues_of(win, recipe.frame)
        if not residues:
            return
        structure = win.structure
        site = np.isin(structure.res_seq, np.asarray(sorted(residues)))
        if not site.any():
            return
        # Everything with an atom within reach of the subject, drawn in the
        # representation the panel asks for. The window's own focus view
        # draws the neighbours as a faint backbone instead, which is right
        # for finding a site and wrong here: the published close-ups show
        # solid grey ribbons around their side chains.
        from scipy.spatial import cKDTree
        tree = cKDTree(structure.xyz)
        near = tree.query_ball_point(structure.xyz[site],
                                     r=float(recipe.isolate))
        hit = {index for group in near for index in group}
        keep = {int(r) for r in structure.res_seq[sorted(hit)]}
        view.visible_residues = keep | {int(r) for r in residues}

    def _take_down(self) -> None:
        """Switch off whatever the last panel put up, density included.

        Displays are sticky by design — a reader who ticks the micelle
        expects it to stay — so moving from Figure 1a to Figure 4b showed
        the contacts through a detergent shell and a pore surface left over
        from two panels ago. Only what this controller switched on is
        switched off; a display the reader turned on is theirs.
        """
        win = self.win
        density = getattr(win, "density", None)
        if self._density_on and density is not None:
            density.focus_point = None
            density.show(False)
        self._density_on = False
        tour = getattr(win, "tour", None)
        for key in reversed(self._shown):
            action = None
            if tour is not None:
                try:
                    action = tour._menu_entry(key)
                except Exception:
                    action = None
            if action is not None and action.isChecked():
                action.setChecked(False)
        self._shown = []

    def _extras(self, recipe) -> None:
        """The pore surface, the density, the micelle — whatever the panel
        draws besides the protein.

        Routed through the same menu entries a reader would tick, via the
        tour controller that already knows how to put each one up, so a
        panel cannot show something the interface has no switch for.
        """
        win = self.win
        wants = set(recipe.show)
        pore = getattr(win, "pore_surface", None)
        if pore is not None:
            pore.figure_colour = (PORE_SURFACE if recipe.surface == "pore"
                                  else None)
        if recipe.surface == "pore":
            wants.add("pore_surface")
            if getattr(win.analysis, "pore", None) is None:
                win.analysis.compute_pore()
        self._density(recipe)
        tour = getattr(win, "tour", None)
        if tour is None:
            return
        for key in sorted(wants):
            try:
                action = tour._menu_entry(key)
                if action is not None and not action.isChecked():
                    action.setChecked(True)
                    self._shown.append(key)
            except Exception:
                # A display this entry cannot offer (no map loaded, no
                # modelled tag) is noted in the panel's fidelity line; it
                # must not stop the rest of the panel being set up.
                continue

    def _density(self, recipe) -> None:
        """The panel's wire mesh of cryo-EM density, if a map is open.

        The viewer draws density as a magenta mesh in a box around what
        the reader is looking at, which is how Figure 4a and 4d draw
        theirs. What it cannot supply is the map: EMD-7042 is the
        authors' own deposit, hundreds of megabytes, and the reader opens
        it with Structure ▸ Open a density map…. Without it the panel is
        set up and the mesh is missing, and the status line says so
        rather than leaving the reader to wonder.
        """
        win = self.win
        density = getattr(win, "density", None)
        if density is None or not recipe.density_radius:
            return
        if density.map is None:
            self._missing_map = True
            return
        residues = residues_of(win, recipe.frame)
        structure = win.structure
        if residues and structure is not None:
            mask = np.isin(structure.res_seq, np.asarray(sorted(residues)))
            if mask.any():
                density.focus_point = np.asarray(
                    structure.xyz[mask].mean(axis=0), dtype=float)
        density.set_radius(float(recipe.density_radius))
        density.show(True)
        self._density_on = True

    def _colour(self, recipe) -> None:
        """The paper's domain palette, and the ghost outside the subject."""
        win = self.win
        view = getattr(win, "view", None)
        if view is None:
            return
        if recipe.colours == "paper_domains":
            win._paper_colours(whole_helices=bool(recipe.whole_helices))
        elif recipe.colours == "white":
            win._clear_paper_colours()
        view.ghost_chains = tuple(recipe.keep_chains)
        keep = self._kept_residues(recipe)
        view.ghost_residues = frozenset(keep) if keep is not None else None
        view.rebuild()

    def _kept_residues(self, recipe):
        """Residues that keep their colour, or None when nothing is ghosted.

        With the paper's palette on and no domain named, the colour goes to
        every domain the paper colours and nothing else — which is what its
        panels show. Leaving the unnamed stretches in the scheme's colour
        was the loudest difference between the first rebuild of Figure 1d
        and the printed one: a whole distal blade in blue that the paper
        draws white.
        """
        win = self.win
        names = recipe.keep_domains
        if not names and recipe.colours == "paper_domains" \
                and not recipe.sticks:
            # Whole-model panels colour every named domain; a close-up that
            # lists side chains colours those and leaves the ribbon grey,
            # which is how Figure 4 draws all four of its expansions.
            names = tuple(SAOTOME_COLOURS)
        sticks = self._stick_residues(recipe) if _own_colour(recipe) else set()
        if names:
            keep: set[int] = set()
            grown = (extended_domains(win, names) if recipe.whole_helices
                     else {n: set(win.domain_residues(n)) for n in names})
            for residues in grown.values():
                keep.update(residues)
            return keep | sticks
        if recipe.keep_chains:
            return {int(r) for r in win.structure.res_seq}
        if sticks:
            # Figure 4's panels draw a grey cartoon and colour only the side
            # chains, by the domain each belongs to. The sticks take their
            # colour from the atom colours, so those residues have to be
            # outside the ghost or the sticks come out grey too.
            return sticks
        return None

    def _stick_residues(self, recipe) -> set[int]:
        return {r for r in (_convert(self.win, m) for m in recipe.sticks)
                if r is not None}

    def _sticks(self, recipe) -> None:
        view = getattr(self.win, "view", None)
        if view is None:
            return
        residues = [r for r in (_convert(self.win, m) for m in recipe.sticks)
                    if r is not None]
        if not residues:
            view.sidechain_residues = None
            view.rebuild()
            return
        spec = getattr(view, "atom_spec", None)
        if spec is not None and recipe.stick_radius:
            # AtomSpec is frozen — one preset's numbers are a unit and a
            # half-changed one is nobody's preset — so the panel's heavier
            # sticks go on a copy of it.
            from dataclasses import replace as _replace
            view.atom_spec = _replace(
                spec, sidechain_radius=float(recipe.stick_radius))
        view.sidechain_residues = frozenset(residues)
        view.sidechain_chains = (() if recipe.labels_all_chains
                                 else tuple(recipe.keep_chains))
        view.sidechain_color = self._stick_colour(recipe)
        view.rebuild()

    @staticmethod
    def _stick_colour(recipe):
        """The carbon colour, or None for "their own" — which, with the
        paper palette on, is the colour of the domain the residue is in,
        exactly as Figure 4's panels colour their sticks."""
        from .panels_colours import STICK_COLOURS
        return STICK_COLOURS.get(str(recipe.stick_carbon).lower())

    # ------------------------------------------------------------- camera

    def _camera(self, recipe, aspect: float = 0.0) -> None:
        """Point down the panel's direction, then frame what it is about.

        The framing is computed at the **published panel's** width-to-height
        ratio, not the viewport's, and the comparison window crops the grab
        to the same ratio. Otherwise a panel printed twice as wide as it is
        tall is answered by a picture framed for a 4:3 window, and the two
        disagree about how much of the protein is in shot before the camera
        has done anything wrong. The viewport's own aspect is put back
        afterwards, since that is what the next frame is drawn with.
        """
        win = self.win
        scene = win.viewport.scene
        if scene is None:
            return
        camera = scene.camera
        camera.rotation = turned_view(recipe.view, *recipe.turns())
        camera.orthographic = bool(recipe.orthographic)
        residues = residues_of(win, recipe.frame)
        coords = self._coords(residues, recipe)
        if not len(coords):
            return
        own_aspect, own_fov = float(camera.aspect), float(camera.fov)
        if aspect > 0:
            camera.aspect, camera.fov = _crop_frustum(own_aspect, own_fov,
                                                      float(aspect))
        camera.frame(coords, margin=float(recipe.margin))
        camera.aspect, camera.fov = own_aspect, own_fov
        win.viewport.update()

    def _coords(self, residues, recipe) -> np.ndarray:
        """Coordinates the framing is computed from.

        Restricted to the chain the panel colours when it colours one: a
        close-up of one protomer's interface framed on all three lands
        between them, looking at nothing.
        """
        st = self.win.structure
        if st is None or not residues:
            return np.zeros((0, 3))
        mask = np.isin(st.res_seq, np.asarray(sorted(residues)))
        # A close-up of one protomer's interface is framed on that protomer;
        # a view of the whole assembly is framed on all of it, or the trimer
        # sits off to one side of the picture with its centre nowhere.
        if (recipe.keep_chains and not recipe.labels_all_chains
                and recipe.frame != "all"):
            mask &= np.isin(st.chain, list(recipe.keep_chains))
        return st.xyz[mask]

    # -------------------------------------------------------------- marks

    def _clear_marks(self) -> None:
        notes = self.win.figure_notes()
        notes.clear()
        self.win.refresh_figure()

    def _marks(self, panel: Panel, recipe) -> None:
        """The labels and marks the panel carries that we can place."""
        from .panels_marks import place_marks
        place_marks(self.win, panel, recipe)

    # ------------------------------------------------------------ snapshot

    def _snapshot(self) -> dict:
        win = self.win
        view = getattr(win, "view", None)
        scene = win.viewport.scene
        record = getattr(win, "record", None)
        return {
            "entry": getattr(record, "pdb", "") if record is not None else "",
            "atom_spec": getattr(view, "atom_spec", None),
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

    def description(self) -> str:
        """What is on screen now, in numbers, for the status line."""
        panel = self.current
        if panel is None or panel.recipe is None:
            return ""
        win = self.win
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
        absent = self.unmodelled()
        if absent:
            # A residue the entry does not model is drawn nowhere and
            # named nowhere, and a panel quietly short of the side chains
            # it is about is the one failure a comparison cannot show.
            line += (f" — {len(absent)} of the panel's residues are not "
                     f"modelled in this entry: "
                     + ", ".join(str(r) for r in absent))
        if self._missing_map:
            line += (" — no density map is open, so the panel's mesh is "
                     "missing; Structure ▸ Open a density map… reads one")
        return line

    def unmodelled(self) -> list[int]:
        """The panel's own residues that the loaded entry does not model.

        In the paper's numbering, as the recipe lists them: Figure 3f's
        Y1412 is in the latch, and the trimer 6B3R models nothing between
        1400 and 1420 in any chain.
        """
        panel = self.current
        win = self.win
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
