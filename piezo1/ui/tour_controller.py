"""Runs a tutorial step: sets the view, triggers the analysis, reports it.

The controller deliberately calls the *same* controllers the panels use rather
than computing anything itself. A tour that recomputed would be a second
implementation, and a teaching tool that quietly disagreed with the application
it is teaching would be worse than none.

**Nothing carries over between steps.** A highlight is bare residue numbers, so
one left up while a mouse entry replaced a human one marked the wrong residues;
a result left in hand put the closed pore's number under the flattened
structure. So each step first takes down what the last one put up, and results
are kept only for the structure they were measured on.
"""

from __future__ import annotations

import time

import numpy as np
from PyQt6.QtCore import QTimer

from ..render.representations import LIGAND_STYLES
from ..tour import DEFAULT_GHOST_REST
from ..tutorials import SHOWS

__all__ = ["TourController"]

POLL_MS = 150
GIVE_UP_S = 120.0
#: The morph the tutorials play: curved to flattened, both in a lipid bilayer.
MORPH = ("7WLT", "7WLU")


#: How much room to leave around a close-up, as a multiple of the selection's
#: own size. 1.06 — the camera's default — fills the viewport with the atoms
#: asked for and shows nothing of what they sit in, which reads as texture
#: rather than a site.
CLOSE_UP_MARGIN = 2.4
#: Framing for a close-up whose surroundings are ghosted rather than hidden.
#: At 2.4 the side chains fill the viewport and the faint protein behind them
#: is only their nearest neighbours, which does not say where the site is;
#: pulling back puts enough of the propeller in frame to place it.
GHOSTED_MARGIN = 9.0

#: How a whole model is framed, and the furthest back any close-up goes.
WHOLE_MODEL_MARGIN = 1.06


class TourController:
    """Applies a tour step to the window and collects its measurement."""

    def __init__(self, window) -> None:
        self.win = window
        self.step = None
        self._shown: list[str] = []
        self._own: dict = {}            # results only this controller holds
        self._own_for = None            # the structure they were measured on
        self._opened = ""               # the model file on screen, if any
        self._marks: list[str] = []     # scene batches drawn for chain marks
        self._panelled = False          # a published panel is set up

    # ------------------------------------------------------------- one step

    def run_step(self, step) -> None:
        self.apply(step)

    def apply(self, step) -> None:
        win = self.win
        self.step = step
        # The previous step's sentence described the previous step's picture.
        win._set_status(f"tutorial step: {step.title}")
        self._take_down()
        self._restore_panel()
        win._highlight([], "")
        self._load(step)
        self._dress(step)
        if step.highlight:
            win._highlight(list(step.highlight), step.title)
        elif step.highlight_group:
            self._highlight_group(step.highlight_group)

        if step.ligand_style:
            self.win.structure_panel.ligand_style_combo.setCurrentIndex(
                next(i for i, (key, _) in enumerate(LIGAND_STYLES)
                     if key == step.ligand_style))
        self._label_pairs(step)
        if self._panel(step):
            # The panel's recipe has framed, coloured and labelled the
            # picture already, and its close-up is the published one: the
            # step's own isolate and zoom would undo it. The highlight
            # goes too — the published panel draws those residues as side
            # chains, and the viewer's marker spheres drawn over them hid
            # the pore they line.
            win._highlight([], "")
        else:
            self._isolate(step)
            self._close_up(step)
        if step.run:
            self._trigger(step.run)
        if self._waiting(step):
            self._poll(step, time.monotonic())
        else:
            self._finish(step)

    def _panel(self, step) -> bool:
        """Rebuild the published panel this step names. True if one was.

        The same recipe the comparison window uses, so the picture in a
        tutorial is the picture a reader can hold against the print.
        """
        key = str(getattr(step, "panel", "") or "")
        setup = getattr(self.win, "panel_setup", None)
        if not key or setup is None:
            return False
        from ..papers.panels import panel_by_key
        panel = panel_by_key(key)
        if panel is None or not panel.buildable:
            return False
        setup.apply(panel)
        self._panelled = True
        return True

    def _load(self, step) -> None:
        """Put the step's structure up, or reframe it if it is already there."""
        win = self.win
        wanted = step.model_file or step.structure
        shown = self._opened if win.record is None else (
            win.record.pdb if win.structure is not None else "")
        # Completeness is part of what the step asks for, and it is set for
        # every step, not only the ones that want prediction: a step after an
        # AlphaFold step must get deposited coordinates back, or it would
        # measure a part-predicted model and say nothing about it.
        refill = False
        if wanted and not step.model_file:
            fill = step.fill or "none"
            refill = win.structure_panel.current_fill() != fill
            win.structure_panel.set_fill(fill)
        if not wanted or (wanted == shown and not refill):
            win._reset_camera()
            return
        # Before loading, so the new structure is drawn once, not redrawn.
        win.structure_panel.set_state(style=self.context_style(step) or None,
                                      color_by=step.color_by or None,
                                      announce=False)
        if step.model_file:
            from ..core.structure import Structure
            win.show_opened_structure(Structure.from_file(step.model_file),
                                      step.numbering)
            self._opened = step.model_file
            return
        win.structure_panel.select(step.structure)
        if refill or win.record is None or win.record.pdb != step.structure:
            # Opening a file leaves the selector naming the entry before it,
            # and selecting what is already selected does nothing.
            win.load_structure(step.structure)

    def _dress(self, step) -> None:
        """Apply the step's style and colour if the view does not have them."""
        view = self.win.view
        style = self.context_style(step)
        if view is None or ((not style or view.style.value == style)
                            and (not step.color_by
                                 or view.color_by.value == step.color_by)):
            return
        self.win.structure_panel.set_state(style=style or None,
                                           color_by=step.color_by or None)

    def _finish(self, step) -> None:
        """Draw what the step shows, then report — some reports read it."""
        for key in step.show:
            self._put_up(key)
        self._draw_marks(step.marks)
        self.win.tour_panel.set_measurement(step.report(self.collect()))

    def _highlight_group(self, needle: str) -> None:
        residues: list[int] = []
        for group in self.win.annotations.residue_groups:
            if needle.lower() in group.label.lower():
                residues.extend(group.residues)
        for domain in self.win.annotations.domains:
            if needle.lower() in domain.name.lower():
                residues.extend(range(domain.start, domain.end + 1))
        if residues:
            self.win._highlight(sorted(set(residues)), f"tour: {needle}")

    # ------------------------------------------------------------- displays

    def _put_up(self, key: str) -> None:
        if key == "morph":
            self._play_morph()
            self._shown.append(key)
            return
        action = self._menu_entry(key)
        # Only what this step turned on is turned off again: a display the
        # user already had up is theirs.
        if action is not None and not action.isChecked():
            action.setChecked(True)
            self._shown.append(key)

    def _atom_index(self, spec: str):
        """``residue:ATOM`` or ``CHAIN/residue:ATOM`` to an atom index."""
        import numpy as np

        st = self.win.structure
        if st is None:
            return None
        chain, _, rest = spec.rpartition("/")
        number, _, name = rest.partition(":")
        where = (st.res_seq == int(number)) & (st.atom_name == name)
        if chain:
            where = where & (st.chain == chain)
        hits = np.flatnonzero(where)
        return int(hits[0]) if len(hits) else None

    def _label_pairs(self, step) -> None:
        """Label each asked-for distance where it is, in Angstrom."""
        import numpy as np

        if not step.pairs:
            return
        st = self.win.structure
        labels = []
        for first, second in step.pairs:
            a, b = self._atom_index(first), self._atom_index(second)
            if a is None or b is None:
                continue
            xa, xb = st.xyz[a].astype(float), st.xyz[b].astype(float)
            labels.append(((xa + xb) / 2.0,
                           f"{np.linalg.norm(xa - xb):.1f} Å",
                           (255, 214, 61)))
        self._labelled = bool(labels)
        if labels:
            self.win.viewport.set_overlay_labels(labels)

    def reapply_close_up(self, _on: bool = False) -> None:
        """Redraw the step that is up after the reader changes ghosting."""
        step = self.step
        if step is None or not getattr(step, "isolate", 0.0):
            return
        self._isolate(step)
        self.win.viewport.update()

    def _isolate(self, step) -> None:
        """Hide what the step is not about, or ghost it.

        Two close-ups, chosen per step. ``isolate`` alone draws the site and
        its neighbours and nothing else, which is the clearest view of three
        side chains but says nothing about where in the protein they are.
        With ``ghost_rest`` the whole model stays on screen at that opacity,
        so the site keeps its place in the propeller.
        """
        win = self.win
        win.focus_view.clear()
        # Always put the opacity back: a step that does not ask for ghosting
        # must not inherit the previous step's.
        groups = getattr(win, "selection_groups", None)
        if groups is not None and groups.rest_opacity != 1.0:
            groups.set_rest_opacity(1.0)
        if not step.isolate:
            return
        residues = list(win.selected_residues) + self._pair_residues(step)
        if not residues:
            return
        # The step proposes an opacity; the panel's box decides whether a
        # close-up ghosts at all, so a reader can have either view of any
        # step without the tutorial being rewritten.
        ghost = ((step.ghost_rest or DEFAULT_GHOST_REST)
                 if self._ghosting(step) else 0.0)
        if ghost:
            # The selection is already painted as its own batch and the
            # ghosting leaves selections solid, so the site stays sharp
            # against a faint protein with no extra drawing here.
            if groups is not None:
                groups.set_rest_opacity(float(ghost))
            return
        if win.focus_view.focus(sorted(set(residues)), step.isolate):
            # In an isolated view the site is the only solid thing drawn, so
            # the marker spheres would only hide the side chains they mark.
            win.viewport.scene.remove(f"{win.view.name}:selection")

    @staticmethod
    def _pair_residues(step) -> list:
        return [int(spec.rpartition("/")[2].partition(":")[0])
                for pair in step.pairs for spec in pair]

    #: Styles that draw every atom. Ghosted at 25 % across a whole
    #: protein these read as a grey thicket rather than a shape.
    DENSE_STYLES = frozenset({"sticks", "spheres", "ball_and_stick"})

    def _ghosting(self, step) -> bool:
        """Whether this close-up ghosts the rest rather than hiding it."""
        if not getattr(step, "isolate", 0.0):
            return False
        panel = getattr(self.win, "tour_panel", None)
        box = getattr(panel, "ghost_check", None)
        if box is not None:
            return bool(box.isChecked())
        return bool(step.ghost_rest)

    def context_style(self, step) -> str:
        """The style to draw the model in for this step.

        A close-up asks for sticks so its side chains show, but the site
        is painted as its own solid batch regardless, so when the rest is
        ghosted the model itself is better off as a cartoon: a faint
        ribbon says where the site sits, a faint thicket does not.
        """
        style = step.style or ""
        if self._ghosting(step) and style in self.DENSE_STYLES:
            return "cartoon"
        return style

    def _margin(self, step) -> float:
        """How far back to frame a close-up.

        Wider when the rest is ghosted: the point of ghosting is to show
        where the site sits, and that needs the protein in frame.
        """
        return GHOSTED_MARGIN if self._ghosting(step) else CLOSE_UP_MARGIN

    def _frame(self, mask, step) -> None:
        """Frame the camera on ``mask``, but never further out than the model.

        A ghosted close-up is framed wide on purpose, so the site keeps its
        place in the propeller. On a selection that is spread across all
        three blades — the gain-of-function positions, the pore-lining
        residues — nine times its own extent is further back than the whole
        protein needs, and the step that promised a close-up showed a 200 Å
        propeller 40 px across. The whole model is the limit.
        """
        win = self.win
        camera = win.viewport.scene.camera
        camera.frame(win.structure.xyz[mask], margin=self._margin(step))
        close = float(camera.distance)
        camera.frame(win.structure.xyz, margin=WHOLE_MODEL_MARGIN)
        whole = float(camera.distance)
        if close < whole:
            camera.frame(win.structure.xyz[mask], margin=self._margin(step))
        win.viewport.update()

    def _close_up(self, step) -> None:
        """Frame the camera on the selection, whatever the user's preference.

        A step asking for a close-up has already said what it wants looked at,
        so this does not consult ``focus_mode``: that preference governs what
        happens when *the user* clicks something.
        """
        import numpy as np

        win = self.win
        if not step.zoom or win.structure is None or win.viewport.scene is None:
            return
        if step.pairs:
            # The residues the labelled atoms belong to, in their own chains:
            # one copy of the site rather than the three a residue number
            # matches across a homotrimer, and wide enough that a 2.6 Å bond
            # is not framed as two spheres filling the screen.
            mask = np.zeros(win.structure.n_atoms, bool)
            for pair in step.pairs:
                for spec in pair:
                    index = self._atom_index(spec)
                    if index is None:
                        continue
                    mask |= ((win.structure.res_seq
                              == win.structure.res_seq[index])
                             & (win.structure.chain
                                == win.structure.chain[index]))
            if mask.any():
                self._frame(mask, step)
                return
        residues = list(win.selected_residues)
        if not residues:
            return
        mask = np.isin(win.structure.res_seq, np.asarray(residues, np.int32))
        if mask.any():
            # Generous margin: a close-up with no surroundings is a texture.
            self._frame(mask, step)

    def _restore_panel(self) -> None:
        """Put back what a panelled step changed, before the next one."""
        setup = getattr(self.win, "panel_setup", None)
        if getattr(self, "_panelled", False) and setup is not None:
            setup.restore()
        self._panelled = False

    def _take_down(self) -> None:
        self.win.focus_view.clear()
        if getattr(self, "_labelled", False):
            self.win.viewport.set_overlay_labels(
                self.win.measure_panel.overlay_labels())
            self._labelled = False
        for key in self._shown:
            if key == "morph":
                self.win.morph_controller.show_frame(0.0)
                self.win.morph_controller.reset()
                continue
            action = self._menu_entry(key)
            if action is not None:
                action.setChecked(False)
        self._shown.clear()
        scene = self.win.viewport.scene
        for name in self._marks:
            if scene is not None:
                scene.remove(name)
        self._marks.clear()

    def _draw_marks(self, marks) -> None:
        """Whole chains as solid spheres: how a tag stands out from a blade."""
        st, scene = self.win.structure, self.win.viewport.scene
        if st is None or scene is None:
            return
        for i, mark in enumerate(marks):
            mask = np.isin(st.chain, mark.chains)
            n = int(mask.sum())
            if not n:
                continue
            name = f"tutorial:mark{i}"
            scene.spheres(name).upload(
                st.xyz[mask], st.vdw_radii()[mask],
                np.tile(np.float32(mark.color), (n, 1)),
                np.zeros(n, np.float32))
            self._marks.append(name)
        self.win.viewport.update()

    def _menu_entry(self, key: str):
        from .model_actions import find_menu_action
        return find_menu_action(self.win, SHOWS[key])

    def _play_morph(self) -> None:
        panel = self.win.physics_panel
        index = next((i for i in range(panel.morph_combo.count())
                      if tuple(panel.morph_combo.itemData(i)) == MORPH), -1)
        if index < 0:
            self.win._set_status("the curved/flattened pair is not downloaded")
            return
        panel.morph_combo.setCurrentIndex(index)
        panel.morph_button.click()
        if panel.morph_play.isEnabled():
            panel.morph_play.setChecked(True)

    # ---------------------------------------------------------- the analyses

    def _trigger(self, what: str) -> None:
        win = self.win
        if what in ("dome", "footprint"):
            self._measure_dome()
            if what == "footprint" and "dome" in self._own:
                self._own["footprint"] = self._footprint(self._own["dome"])
        elif what == "pore" and win.analysis.pore is None:
            win.analysis.compute_pore()
        elif what == "pockets" and not win.analysis.pockets:
            win.analysis.compute_pockets(10)
        elif what == "modes" and win.modes is None:
            win.physics.compute_modes(
                {"cutoff": 15.0, "spring": "inverse_square", "n_modes": 20})

    def _measure_dome(self) -> None:
        self._forget_other_structures()
        self.win.physics.measure_dome()
        dome = getattr(self.win.physics_panel, "dome_result", None)
        if dome is not None:
            self._own["dome"] = dome

    def _footprint(self, dome):
        """The linear-versus-nonlinear comparison at the measured geometry."""
        from ..physics.dome import DomeGeometrySummary, DomeModel
        from ..physics.elastica import compare_with_linear
        model = DomeModel(geometry=DomeGeometrySummary.from_measurement(dome))
        radius = float(np.sqrt(max(model.geometry.projected_area, 0.0) / np.pi))
        return compare_with_linear(radius, model.contact_slope(), model.membrane)

    def _waiting(self, step) -> bool:
        return ((step.run == "pore" and self.win.analysis.pore is None)
                or (step.run == "pockets" and not self.win.analysis.pockets)
                or (step.run == "modes" and self.win.modes is None))

    def _poll(self, step, started: float) -> None:
        """Report when the threaded analysis lands, however long it takes.

        Triggered again each time, because an analysis still running for the
        previous structure refuses a new one, and its own result is dropped
        when it arrives: moving on quickly left the step with no answer.
        """
        if self.step is not step:
            return
        if not self._waiting(step):
            self._finish(step)
        elif time.monotonic() - started > GIVE_UP_S:
            self.win.tour_panel.set_measurement(
                "This measurement did not finish. The status bar says why.")
        else:
            if not self._busy(step.run):
                self._trigger(step.run)
            QTimer.singleShot(POLL_MS, lambda: self._poll(step, started))

    def _busy(self, what: str) -> bool:
        owner = (self.win.analysis if what in ("pore", "pockets")
                 else self.win.physics)
        return owner._thread is not None

    # ------------------------------------------------------------- reporting

    def _forget_other_structures(self) -> None:
        if self._own_for is not self.win.structure:
            self._own = {}
            self._own_for = self.win.structure

    def collect(self) -> dict:
        """What is known about the structure on screen, and nothing else."""
        self._forget_other_structures()
        win = self.win
        live = {"modes": win.modes, "pore": win.analysis.pore,
                "hydration": win.analysis.hydration, "fusion": win.fusion.model,
                # What is on screen, which a step reporting on the model
                # itself — how much of it is predicted — has to read.
                "structure": win.structure, "full_length": win.full_length,
                "record": win.record, "pockets": win.analysis.pockets}
        return {**self._own, **{k: v for k, v in live.items() if v is not None}}
