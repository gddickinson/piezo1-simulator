"""The application shell.

Wires the viewport to the control panels and owns the loaded model, the
annotation set and the physics results. Long computations run on a worker
thread so the viewport never stalls. Startup and argument parsing live in
:mod:`piezo1.ui.app`.
"""

from __future__ import annotations

import time

import numpy as np
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QMessageBox,
    QStatusBar,
)

from ..config import SETTINGS
from ..core.annotations import annotation_gap, load_annotations
from ..core.structure import Structure
from ..io.registry import load_registry
from ..render.representations import MolecularView
from ..structure.frame import ALIGNMENT_MODES
from ..structure.protomers import modelled_residues, protomer_blocks
from . import status_bar
from .alignment import AlignmentMixin
from .appearance import AppearanceMixin
from .companions import CompanionMixin
from .completeness import CompletenessMixin
from .component_controller import ComponentController
from .constraint_controller import ConstraintColourController
from .context_menu import ContextMenuMixin
from .density_controller import DensityController
from .dome_controller import DomeController
from .focus_controller import FocusController
from .fusion_controller import FusionController
from .gl_widget import ViewportWidget
from .hybrid_controller import HybridController
from .interaction_controller import InteractionController
from .ion_flux_controller import IonFluxController
from .markers import render_text
from .clear_drawn import untick_cleared
from .menu_index import index_actions
from .menus import build_menus, make_settings
from .micelle_controller import MicelleController
from .nanodomain_controller import NanodomainController
from .panels_build import PanelsMixin
from .path_controller import AllostericPathController
from .planar_membrane_controller import PlanarMembraneController
from .pocket_controller import PocketController
from .pore_controller import PoreSurfaceController
from .own_data import OwnDataController
from .trajectory_controller import TrajectoryController
from .undo import UndoStack
from .potential_controller import ElectrostaticColourController
from .preferences import PreferencesMixin
from .readability import ReadabilityMixin
from .presentation import PresentationController
from .fetch_entry import FetchEntryMixin
from .residue_lookup import MenuLookupMixin, ResidueLookupMixin
from .selection import PICK_HINTS, SelectionMixin
from .selection_groups import SelectionGroupsController
from .session_controller import SessionController
from .site_controller import DrugSiteController
from .emphasis import EmphasisMixin
from .figure_controller import FigureMixin as FigurePanelMixin
from .figure_paper import PaperFigureMixin
from .render_style_controller import RenderStyleMixin
from .tabular_analyses import TabularAnalysisMixin
from .task_panels import TaskPanelsMixin
from .overlay_state import install_off_messages
from .view_key_overlay import ViewKeyOverlay
from .theme import tone

__all__ = ["MainWindow", "PICK_HINTS"]



class MainWindow(AlignmentMixin, CompanionMixin, CompletenessMixin,
                 PanelsMixin,
                 TabularAnalysisMixin, RenderStyleMixin, EmphasisMixin,
                 FigurePanelMixin, PaperFigureMixin,
                 AppearanceMixin, PreferencesMixin, ReadabilityMixin,
                 SelectionMixin,
                 ResidueLookupMixin, MenuLookupMixin, FetchEntryMixin,
                 ContextMenuMixin, TaskPanelsMixin, QMainWindow):
    """Top-level window."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PIEZO1 Dynamic Structural Simulator")
        self._size_to_screen()

        self.settings = make_settings()
        self._apply_ui_theme()
        # Before anything categorical is drawn, so the first contacts and the
        # first extra structure come up in the palette the reader chose.
        self._apply_accessible_palette()
        self._help = None
        #: The download in flight, or None. One at a time, so two entries
        #: cannot arrive out of order.
        self._fetch_thread = None
        self._fetch_worker = None
        self._fetch_code = ""
        self._sequence_window = None
        self._topology_window = None
        self._paper_window = None
        self._assistant_window = None
        self.registry = load_registry()
        self.annotations = load_annotations("human")
        self.structure: Structure | None = None
        self.view: MolecularView | None = None
        self.record = None
        self.modes = None
        #: The spliced model on screen, or None when the deposited
        #: coordinates are being shown unaltered. Read by the status
        #: line and by every result window, so the two can never
        #: disagree about which is loaded.
        self.full_length = None
        #: The modelled trimer on screen, or None. Read by the provenance
        #: banner and the status prefix, so neither can disagree with what is
        #: drawn — the same rule `full_length` follows.
        self.assembly = None
        self._fill_refusal = ""
        # How freshly loaded structures are framed, and what they are framed
        # against. The reference is the first structure aligned this session, so
        # everything after it lands in the same place.
        self.alignment_mode = self.settings.value(
            "options/alignment_mode", "canonical", type=str)
        if self.alignment_mode not in ALIGNMENT_MODES:
            self.alignment_mode = "canonical"
        self._alignment_reference: Structure | None = None
        self._alignment_species: str | None = None
        self._mode_blocks: list[np.ndarray] = []
        self._mode_residues: np.ndarray = np.array([], dtype=np.int64)
        self.selected_residues: list[int] = []
        self.selection_label: str = ""
        self._pick_hints = 0

        self.viewport = ViewportWidget(SETTINGS.render)
        # The stored background lands in the render settings the scene will
        # read every frame; applied before the scene exists because they
        # share the settings object.
        self._apply_background()
        self.setCentralWidget(self.viewport)
        self.viewport.scene_ready.connect(self._on_scene_ready)
        self.viewport.status.connect(self._set_status)
        self.viewport.atom_picked.connect(
            lambda index: self._on_pick(
                index, self.viewport.last_pick_modifiers))
        self.viewport.feature_picked.connect(self._on_feature_pick)
        self.viewport.context_requested.connect(self._show_context_menu)

        # Built before the docks: the Candidate sites panel connects to it.
        self.drug_sites = DrugSiteController(self)
        # Built before the docks too: the label and measurement panels feed it
        # as soon as their signals are connected.
        self.undo = UndoStack(self)

        self._build_docks()
        self.fusion = FusionController(self)
        self.hybrid = HybridController(self)
        self.dome_surface = DomeController(self)
        self.contacts = InteractionController(self)
        self.density = DensityController(self)
        self.ion_flux = IonFluxController(self)
        self.components = ComponentController(self)
        # Named selection groups, each drawn as the user chose, plus the
        # ghosting of everything outside them.
        self.selection_groups = SelectionGroupsController(self)
        #: Off until asked for: the model is what the window is for.
        self.view_key = ViewKeyOverlay(self.viewport)
        self.viewport.installEventFilter(self.view_key)
        # Each of these draws something an analysis already measured, and each
        # reads that analysis's own result object rather than recomputing —
        # so a picture and the panel beside it can never be of different runs.
        self.pore_surface = PoreSurfaceController(self)
        self.focus_view = FocusController(self)
        self.pocket_view = PocketController(self)
        self.path = AllostericPathController(self)
        self.nanodomain = NanodomainController(self)
        self.micelle = MicelleController(self)
        self.planar_membrane = PlanarMembraneController(self)
        self.electrostatics = ElectrostaticColourController(self)
        self.constraint_colour = ConstraintColourController(self)
        # The reader's own table, joined to the entry by residue number.
        self.own_data = OwnDataController(self)
        self.own_simulation = TrajectoryController(self)
        self.session = SessionController(self)
        self.presentation = PresentationController(self)
        self._build_menu()

        # Captured before any saved layout is applied, so Reset always has the
        # arrangement the application ships with rather than whatever the user
        # last left.
        self._restore_hud_settings()
        self.docks.capture_default()
        if self.settings.value("options/remember_layout", True, type=bool):
            self.docks.restore(self.settings)
        # Once only: somebody opening this for the first time sees where to
        # start, and everybody else keeps the panels they arranged.
        if not self.settings.value("tutorials/offered", False, type=bool):
            self._show_tour_dock()
            self.settings.setValue("tutorials/offered", True)

        # After the docks and the HUD exist: it resizes both.
        self._apply_text_scale()

        bar = QStatusBar()
        self.setStatusBar(bar)
        # A plain QLabel here reports its full text width as a size hint,
        # which QStatusBar passes up as a minimum and QMainWindow honours — so
        # a long caveat widened the window, in the worst cases past the edge of
        # the screen. `StatusMessage` keeps the whole text and displays an
        # elided one; the "..." button opens the scrollable history.
        self.status_label = status_bar.install(self, bar)
        self.hint_label = QLabel("drag rotate · shift+drag pan · wheel zoom · "
                                 "R reset · space spin · click to identify")
        tone(self.hint_label, "muted")
        self.hint_label.setVisible(
            self.settings.value("options/show_hints", True, type=bool))
        bar.addPermanentWidget(self.hint_label)

    # ----------------------------------------------------------------- setup

    #: The layout was designed at this size; it is a preference, not a demand.
    PREFERRED_SIZE = (1680, 1000)

    def render_preset_key(self) -> str:
        """Which rendering preset the view is on, for the menu's radio set."""
        return getattr(self.view, "preset_key", "viewer") if self.view else "viewer"

    def shading_mode(self) -> int:
        scene = getattr(getattr(self, "viewport", None), "scene", None)
        return int(getattr(scene, "shading", 0))

    def _size_to_screen(self) -> None:
        """Open at the preferred size, or the screen's, whichever is smaller.

        A hard ``resize(1680, 1000)`` puts the title bar off the top of a
        1080p or a scaled laptop display, and on some window managers the
        window then cannot be moved or resized back. Clamping to the available
        geometry — which already excludes the menu bar and dock — keeps every
        edge reachable.
        """
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:                      # headless; nothing to clamp to
            self.resize(*self.PREFERRED_SIZE)
            return
        available = screen.availableGeometry()
        width = min(self.PREFERRED_SIZE[0], int(available.width() * 0.95))
        height = min(self.PREFERRED_SIZE[1], int(available.height() * 0.95))
        self.resize(width, height)
        self.move(available.left() + (available.width() - width) // 2,
                  available.top() + (available.height() - height) // 2)

    def _build_menu(self) -> None:
        build_menus(self)
        # Indexed once the whole bar exists: the group panels put drawing
        # toggles on screen by reusing these very actions, so that what the
        # menu says is drawn and what the panel says is drawn cannot disagree.
        self.actions_by_label = index_actions(self)
        self._build_task_rail()
        install_off_messages(self)

    # ------------------------------------------------------------- lifecycle

    def _on_scene_ready(self, scene) -> None:
        pairs = [(a.pdb, b.pdb) for a, b in self.registry.morph_pairs()]
        self.physics_panel.set_morph_pairs(pairs)
        rec = self.registry.default()
        if rec is not None:
            self.structure_panel.select(rec.pdb)
        else:
            self._set_status("No structures found — run scripts/fetch_data.py")

    def _clear_structure_overlays(self) -> None:
        """Everything drawn from, or computed for, the structure being
        replaced — one list, shared by both ways a structure arrives.

        The history of this list is a history of omissions: the morph was
        missing until Round 87, the full-length overlay until Round 90c, and
        the micelle, the planar membrane, the ion stream and the potential
        colouring until Round 91 — each one a picture of the previous entry
        left drawn (or, for the ion stream, *animating*) over the new one.
        Worse, `_open_file` had a list of its own with almost everything
        missing. A controller cleared in one path and not the other is how
        every one of those survived, so there is now exactly one list, and
        `test_ui_load_hygiene` holds both paths to it.
        """
        # A label's drawn position is a world coordinate resolved against
        # the structure it was made on, so it belongs here for the same
        # reason the measurements do: one entry's label left hanging in
        # another entry's space is a picture nothing contradicts, and a
        # label on a residue the new entry lacks would never go away.
        self.refresh_labels()
        self.physics.reset()
        self.analysis.reset()
        self.fusion.clear()
        self.hybrid.clear()
        self.dome_surface.clear()
        self.contacts.clear()
        # Everything drawn from a measurement belongs to the structure being
        # replaced: one entry's bottleneck drawn inside another's lumen is a
        # picture nothing on screen would contradict.
        self.pore_surface.clear()
        self.pocket_view.clear()
        self.drug_sites.reset()
        self.path.reset()
        self.nanodomain.clear()
        self.micelle.clear()
        self.planar_membrane.clear()
        # The ion stream is an *animation*: left running it keeps streaming
        # the old entry's ions along the old entry's path over the new one,
        # with the old current on the HUD — over 8YEZ, the very structure the
        # wetting model refuses to animate.
        self.ion_flux.clear()
        self.electrostatics.reset()
        # Same reason as the potential colouring: `result` describes the
        # entry being replaced, and its coverage figures would end up on
        # the status line over a different structure.
        self.constraint_colour.reset()
        # The reader's table is kept — it is their file, not a measurement of
        # the old entry — but the check against the coordinates is not.
        self.own_data.reset()
        # A trajectory is frames of the atoms it was loaded against, so it
        # cannot survive a different structure: its coordinates would be
        # applied to other atoms and the model would move into nonsense while
        # looking as though it had worked.
        self.own_simulation.reset()
        # The marks belong to the entry they were made on: a label's anchor is
        # a world coordinate in its frame and a measurement's indices are its
        # atoms, so the stack starts again rather than offering to restore
        # marks onto different coordinates.
        self.undo.clear()
        # The morph holds a displacement field plus a base coordinate array,
        # both of the old entry.
        self.morph_controller.reset()
        untick_cleared(self)

    def _reload_for_fill(self, _mode: str) -> None:
        """Rebuild the current entry at the newly chosen completeness.

        Only a catalogued entry can be rebuilt: a file opened from disk has no
        registry row to read again, and `load_structure` would answer "not
        available locally" for a structure that is on screen.
        """
        if self.record is None:
            return
        if getattr(self.record, "from_file", False):
            self._set_status(
                "completeness applies to catalogued entries; this structure "
                "was opened from a file and is shown as deposited")
            return
        self.load_structure(self.record.pdb)

    def _set_status(self, text: str) -> None:
        """Say it in the status bar, with any control named as the user sees it.

        The status bar is a plain-text label, so a marker is rendered to the
        control's name without markup. Every controller's status message
        reaches the window through here, which is why this is the only place
        that needs to know.
        """
        self.status_label.setText(render_text(text))

    # ---------------------------------------------------------------- loading

    def load_structure(self, pdb: str) -> None:
        if self.viewport.scene is None:
            return
        rec = self.registry.get(pdb)
        if rec is None or not rec.available:
            self._set_status(f"{pdb} not available locally")
            return
        t0 = time.time()
        try:
            st = Structure.from_file(rec.path)
        except Exception as exc:
            QMessageBox.warning(self, "Load failed", f"{rec.path}\n\n{exc}")
            return

        st, self.full_length = self._apply_fill(st)

        st, frame = self._standardise(st, rec)

        # Order matters. `overlay.clear()` finishes by rebuilding the primary
        # view to undo any deviation colouring, so it has to run while that view
        # is still the old one — and *before* the old batches are removed.
        # Clearing first meant the rebuild put them straight back, leaving the
        # previous structure on screen for good. That was survivable only while
        # deposited frames sat 100 Å apart; once everything is framed
        # canonically the two superimpose and the ghost is unmistakable.
        self.overlay.clear()
        if self.multi_structure:
            # Keep what was there, in its own colour, instead of discarding it.
            self.demote_to_companion(incoming=rec.pdb)
        else:
            if self.view is not None:
                self.view.clear()
                self.view = None
            self.clear_companions()

        self.record = rec
        self.structure = st
        self.structure_panel.show_loaded(rec.pdb)
        self.modes = None
        self.physics_panel.set_modes(None)
        self._clear_structure_overlays()

        self.view = MolecularView(self.viewport.scene, st, name=st.name)
        self.view.set_species(rec.numbering_species)
        self.view.style = self._current_style()
        self.view.color_by = self._current_color()
        self.view.ligand_style = self.structure_panel.current_ligand_style()
        self.view.heteroatoms_by_element = (
            self.structure_panel.heteroatom_check.isChecked())
        self.view.rebuild()

        self.viewport.set_pick_source(st.xyz)
        self._refresh_pick_mask()
        self.structure_panel.set_entities(self.view.entity_map())
        self._show_provenance()
        # A component chosen on the previous entry is re-applied to this one,
        # because the view is a *new* MolecularView and would otherwise show
        # everything while the menu still said one part — the selector and the
        # picture disagreeing is worse than losing the selection.
        self.components.refresh()
        self.presentation.refresh()
        self.overlay_panel.set_choices(self.registry.entries, exclude=rec.pdb)
        if self._sequence_window is not None:
            self._sequence_window.set_structure(st, rec.numbering_species)
        if self._topology_window is not None:
            self._topology_window.set_structure(st, rec.numbering_species)
        # Atom indices are per-structure, so measurements taken on the previous
        # one would silently point at different atoms.
        self.measure_panel.set.clear()
        self._refresh_measurements()
        self._reset_camera()

        # Annotation in the entry's OWN numbering, here and in the panel; both
        # were pinned to human at construction (AnnotationPanel.set_species).
        self.annotations = load_annotations(rec.numbering_species)
        self.annotation_panel.set_species(rec.numbering_species)
        modelled = modelled_residues(st)
        self.annotation_panel.set_structure_context(rec.pdb, modelled)
        self._mode_blocks, self._mode_residues = protomer_blocks(st)

        # Provenance FIRST and in capitals — a status line is read left to
        # right and truncated on the right. The annotation gap rides with it:
        # grey reads as "no domains here", not "none for this protein".
        gap = annotation_gap(rec.numbering_species)
        self._set_status(
            f"{self._provenance_prefix()}"
            + (f"NO ANNOTATION FOR THIS PROTEIN — {gap}. " if gap else "")
            + f"{st.name}: {st.n_atoms:,} atoms, "
            f"{st.n_residues:,} residues, {len(self._mode_blocks)} protomers "
            f"· loaded in {time.time() - t0:.2f} s · {rec.numbering_species} "
            f"numbering"
            + (f" · {frame.summary()}" if not frame.is_identity else ""))
        self._refresh_displayed()
        self.viewport.update()

    def _about(self) -> None:
        QMessageBox.about(
            self, "PIEZO1 Dynamic Structural Simulator",
            "<h3>PIEZO1 Dynamic Structural Simulator</h3>"
            "<p>An interactive, physics-driven model of the PIEZO1 "
            "mechanosensitive ion channel.</p>"
            "<p>Structures from the RCSB PDB; sequence and features from "
            "UniProt; predicted structure from AlphaFold DB. Every annotation "
            "carries its provenance — see the panels for sources.</p>")

    def keyPressEvent(self, event) -> None:      # noqa: N802 (Qt naming)
        """Escape leaves presentation mode.

        Without it a user who enters full screen with the menu bar hidden has
        no visible way out, which on some window managers means force-quitting.
        """
        if (event.key() == Qt.Key.Key_Escape and self.presentation.active):
            self._toggle_fullscreen()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        if self.settings.value("options/remember_layout", True, type=bool):
            self.docks.save(self.settings)
        # A child window is not told when this one closes. Only worth holding
        # the exit for when the question may be changing files.
        asking = getattr(self, "_assistant_window", None)
        if asking is not None and asking.may_be_editing:
            asking.close()
        self.physics.cleanup()
        self.analysis.cleanup()
        self.overlay.cleanup()
        if self.viewport.scene is not None:
            self.viewport.makeCurrent()
            self.viewport.scene.release()
        super().closeEvent(event)
