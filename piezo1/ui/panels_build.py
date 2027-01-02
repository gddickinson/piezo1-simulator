"""Building the panels and the docks they live in.

Split from ``main_window.py`` at the 500-line limit, along the seam that file
already had: the window owns the model and the **lifecycle** -- what happens
when a structure is loaded, what must be cleared when it is replaced, what a
key does, what closing means -- and this owns the one-off construction of every
panel and the wiring of its signals.

The two are different kinds of thing, and they fail differently. A defect here
is a control that was never connected, which is visible the first time anybody
presses it. A defect in the lifecycle is an overlay describing a structure that
is no longer loaded, which looks exactly like a correct picture -- which is why
``_clear_structure_overlays`` stayed in the window beside the load path it has
to agree with, and why ``test_ui_load_hygiene`` holds the two together by
equivalence rather than by list.

Order matters in one place and is commented there: the Sites dock needs
``DrugSiteController`` to exist, so the window constructs it before calling
``_build_docks``.
"""

from __future__ import annotations

from .analysis_controller import AnalysisController
from .docks import DockManager
from .morph_controller import MorphController
from .overlay_controller import OverlayController
from .panels.analysis_panel import AnalysisPanel
from .panels.annotation_panel import AnnotationPanel
from .panels.label_panel import LabelPanel
from .panels.measure_panel import MeasurePanel
from .panels.overlay_panel import OverlayPanel
from .panels.physics_panel import PhysicsPanel
from .panels.figure_panel import FigurePanel
from .panels.render_style_panel import RenderStylePanel
from .panels.storyboard_panel import StoryboardPanel
from .panels.structure_panel import StructurePanel
from .physics_controller import PhysicsController
from .project_controller import ProjectController
from .side_by_side_controller import SideBySideController
from .site_panel import SitePanel
from .storyboard_controller import StoryboardController
from .tour_controller import TourController
from .tour_panel import TourPanel

__all__ = ["PanelsMixin"]


class PanelsMixin:
    """Constructs every panel and dock, and wires their signals."""

    def _build_docks(self) -> None:
        self.structure_panel = StructurePanel()
        self.structure_panel.structure_requested.connect(self.load_structure)
        self.structure_panel.fill_changed.connect(self._reload_for_fill)
        self.structure_panel.style_changed.connect(self._set_style)
        self.structure_panel.color_changed.connect(self._set_color)
        self.structure_panel.ligands_toggled.connect(self._set_ligands)
        self.structure_panel.ligand_style_changed.connect(self._set_ligand_style)
        self.structure_panel.heteroatoms_changed.connect(
            self._set_heteroatoms_by_element)
        self.structure_panel.radius_changed.connect(self._set_radius)
        self.structure_panel.entities_changed.connect(self._set_entities)
        self.render_style_panel = RenderStylePanel()
        self.render_style_panel.preset_chosen.connect(self._apply_preset)
        self.render_style_panel.cartoon_changed.connect(self._set_cartoon_field)
        self.render_style_panel.surface_changed.connect(self._set_surface_field)
        self.render_style_panel.shading_changed.connect(self._set_shading)

        self.figure_panel = FigurePanel()
        self.figure_panel.ghost_requested.connect(self._ghost_selection)
        self.figure_panel.ghost_cleared.connect(self._clear_ghost)
        self.figure_panel.sticks_requested.connect(self._show_sidechains)
        self.figure_panel.sticks_cleared.connect(self._clear_sidechains)
        self.figure_panel.labels_requested.connect(self._label_selection_paper)
        self.figure_panel.note_requested.connect(self.add_figure_note)
        self.figure_panel.notes_cleared.connect(self._clear_figure_notes)
        self.figure_panel.paper_colours_requested.connect(
            lambda on: self._paper_colours() if on
            else self._clear_paper_colours())
        self.figure_panel.figure_mode_requested.connect(self._figure_mode)
        self.figure_panel.membrane_labels_requested.connect(
            self._membrane_labels)
        self.figure_panel.domain_label_requested.connect(self._label_domain)

        self.structure_panel.spin_toggled.connect(
            lambda on: self.viewport.set_spin(self._spin_speed() if on else 0.0))

        self.annotation_panel = AnnotationPanel("human")
        self.annotation_panel.residues_selected.connect(self._highlight)
        self.annotation_panel.focus_requested.connect(self._focus_residues)

        # The label store is the window's, not the panel's: the paper
        # figures write into the same one.
        from .labels import LabelStore
        self.label_store = LabelStore()
        self.label_panel = LabelPanel(self)
        self.label_panel.labels_changed.connect(self.refresh_labels)
        self.label_panel.labels_changed.connect(
            lambda: self.undo.record("a change to the labels"))
        # Dragging a label on screen is the same edit as typing its offset
        # into the panel, so it goes through the panel and both ways end in
        # one place.
        # The + and - keys move the slider, which then sizes the atoms, so the
        # two cannot show different sizes.
        slider = self.structure_panel.radius_slider
        self.viewport.radius_step.connect(
            lambda factor: slider.setValue(round(slider.value() * factor)))
        self.viewport.label_dragged.connect(self.label_panel.dragged)
        self.viewport.label_drag_done.connect(
            self.label_panel.drag_finished)

        from .panels.reference_panel import ReferencePanel
        self.reference_panel = ReferencePanel(self)

        from .paper_view import PaperViewController
        self.paper_view = PaperViewController(self)

        from .panel_setup import PanelSetup
        self.panel_setup = PanelSetup(self)

        self.measure_panel = MeasurePanel()
        self.measure_panel.measurements_changed.connect(self._refresh_measurements)
        self.measure_panel.measurements_changed.connect(
            lambda: self.undo.record("a change to the measurements"))
        self.measure_panel.status.connect(self._set_status)
        self.measure_panel.mode_changed.connect(self._set_measure_mode)

        self.physics_panel = PhysicsPanel()
        self.physics = PhysicsController(self)
        self.physics_panel.measure_dome_requested.connect(self.physics.measure_dome)
        self.physics_panel.compute_modes_requested.connect(self.physics.compute_modes)
        self.physics_panel.mode_selected.connect(self.physics.select_mode)
        self.physics_panel.animate_toggled.connect(self.physics.animate_mode)
        self.physics_panel.amplitude_changed.connect(self.physics.set_amplitude)
        self.physics_panel.color_by_mode_requested.connect(self.physics.color_by_mode)
        self.physics_panel.color_by_fluctuation_requested.connect(
            self.physics.color_by_fluctuation)
        self.morph_controller = MorphController(self)
        self.physics_panel.morph_requested.connect(self.morph_controller.build)
        self.physics_panel.morph_position_changed.connect(
            self.morph_controller.show_frame)
        self.physics_panel.morph_play_toggled.connect(self.morph_controller.play)

        self.analysis_panel = AnalysisPanel()
        self.analysis = AnalysisController(self)
        self.analysis_panel.pore_requested.connect(self.analysis.compute_pore)
        self.analysis_panel.pockets_requested.connect(
            self.analysis.compute_pockets)
        self.analysis_panel.conservation_requested.connect(
            self.analysis.compute_conservation)
        self.analysis_panel.allostery_requested.connect(
            self.analysis.compute_allostery)
        self.analysis_panel.residues_selected.connect(self._highlight)
        self.analysis_panel.focus_requested.connect(self._focus_residues)
        self.analysis_panel.color_requested.connect(self.analysis.apply_color)
        self.analysis_panel.pore_position_picked.connect(
            self.analysis.focus_pore_position)

        self.site_panel = SitePanel()
        self.site_panel.compute_requested.connect(self.drug_sites.compute)
        self.site_panel.row_selected.connect(self.drug_sites.mark_row)
        self.site_panel.cavity_requested.connect(self.drug_sites.show_cavity)
        self.site_panel.state_requested.connect(self.drug_sites.show_state)
        self.site_panel.annotation_requested.connect(
            self.drug_sites.show_annotation)

        self.overlay_panel = OverlayPanel()
        self.overlay = OverlayController(self)
        self.overlay_panel.overlay_requested.connect(self.overlay.load)
        self.overlay_panel.clear_requested.connect(self.overlay.clear)
        self.overlay_panel.style_changed.connect(self.overlay.set_style)
        self.overlay_panel.visibility_changed.connect(self.overlay.set_visible)
        self.overlay_panel.deviation_colour_requested.connect(
            self.overlay.color_reference_by_deviation)

        # Two structures in two panes, with the difference table under them.
        # It borrows the overlay controller's superposition, so it is built
        # after it.
        self.side_by_side = SideBySideController(self)
        # The project file: a session plus the measured records, the
        # storyboard and the reader's own notes. Built before the storyboard
        # so that `gather` can read it; it reads the board by attribute at
        # call time, so the order only has to hold by the first save.
        self.project = ProjectController(self)

        self.storyboard_panel = StoryboardPanel()
        self.storyboard = StoryboardController(self)
        self.storyboard_panel.add_requested.connect(self.storyboard.add_view)
        self.storyboard_panel.move_requested.connect(self.storyboard.move_view)
        self.storyboard_panel.remove_requested.connect(
            self.storyboard.remove_view)
        self.storyboard_panel.restore_requested.connect(
            self.storyboard.restore_view)
        self.storyboard_panel.export_requested.connect(
            self.storyboard.export_movie)
        self.storyboard_panel.save_requested.connect(self.storyboard.save)
        self.storyboard_panel.load_requested.connect(self.storyboard.load)

        self.tour_panel = TourPanel()
        # A step's question is marked against this window's own state, so the
        # strip that asks it is given the window rather than a copy of it.
        self.tour_panel.check.window = self
        self.tour = TourController(self)
        self.tour_panel.step_requested.connect(self.tour.run_step)
        # Connected after the controller, and called after it: "you turned the
        # model" must mean the reader turned it, not the step that just
        # reframed the camera on a freshly loaded structure.
        self.tour_panel.step_requested.connect(self.tour_panel.check.baseline)
        self.tour_panel.ghosting_changed.connect(
            self.tour.reapply_close_up)

        # The panels themselves are built above and stay exactly what they
        # were — the hubs this window wires its signals to. What changed in the
        # redesign is where they are shown: one dock, one group panel at a
        # time, chosen from the rail. The rail and the group panels need the
        # menu's own actions for the drawing toggles, so they are built after
        # the menu bar, in ``_build_task_rail``.
        self.docks = DockManager(self)
