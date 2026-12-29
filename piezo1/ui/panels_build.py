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

from PyQt6.QtCore import Qt

from .analysis_controller import AnalysisController
from .docks import DockManager, DockSpec
from .morph_controller import MorphController
from .overlay_controller import OverlayController
from .panels.analysis_panel import AnalysisPanel
from .panels.annotation_panel import AnnotationPanel
from .panels.measure_panel import MeasurePanel
from .panels.overlay_panel import OverlayPanel
from .panels.physics_panel import PhysicsPanel
from .panels.structure_panel import StructurePanel
from .physics_controller import PhysicsController
from .site_panel import SitePanel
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
        self.structure_panel.radius_changed.connect(self._set_radius)
        self.structure_panel.entities_changed.connect(self._set_entities)
        self.structure_panel.spin_toggled.connect(
            lambda on: self.viewport.set_spin(self._spin_speed() if on else 0.0))

        self.annotation_panel = AnnotationPanel("human")
        self.annotation_panel.residues_selected.connect(self._highlight)
        self.annotation_panel.focus_requested.connect(self._focus_residues)

        self.measure_panel = MeasurePanel()
        self.measure_panel.measurements_changed.connect(self._refresh_measurements)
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

        self.tour_panel = TourPanel()
        self.tour = TourController(self)
        self.tour_panel.step_requested.connect(self.tour.run_step)

        self.docks = DockManager(self)
        for spec in (
            DockSpec("model", "Model", self.structure_panel,
                     Qt.DockWidgetArea.LeftDockWidgetArea,
                     "Choose a structure and how it is drawn"),
            DockSpec("physics", "Physics", self.physics_panel,
                     Qt.DockWidgetArea.LeftDockWidgetArea,
                     "Dome geometry, normal modes and morphing"),
            DockSpec("annotation", "Annotation", self.annotation_panel,
                     Qt.DockWidgetArea.RightDockWidgetArea,
                     "Domains, functional sites and curated variants"),
            DockSpec("analysis", "Analysis", self.analysis_panel,
                     Qt.DockWidgetArea.RightDockWidgetArea,
                     "Pore, pockets, conservation and allostery",
                     tabify_with="annotation"),
            DockSpec("measure", "Measure", self.measure_panel,
                     Qt.DockWidgetArea.RightDockWidgetArea,
                     "Click-to-measure distances, angles and dihedrals",
                     tabify_with="annotation"),
            DockSpec("overlay", "Overlay", self.overlay_panel,
                     Qt.DockWidgetArea.RightDockWidgetArea,
                     "Superpose a second structure and compare them",
                     tabify_with="annotation"),
            DockSpec("sites", "Candidate sites", self.site_panel,
                     Qt.DockWidgetArea.RightDockWidgetArea,
                     "Ranked candidate drug sites, with every control",
                     tabify_with="annotation"),
            DockSpec("tour", "Guided tour", self.tour_panel,
                     Qt.DockWidgetArea.LeftDockWidgetArea,
                     "Walk the mechanism, with every number measured live",
                     tabify_with="physics"),
        ):
            self.docks.add(spec)
        self.docks.docks["annotation"].raise_()

        # Proportional, not absolute: a fixed 420+520 split needs a 940 px
        # column, which a laptop does not have once menu and status bars are
        # taken.
        usable = max(self.height() - 120, 320)
        self.resizeDocks([self.docks.docks["model"], self.docks.docks["physics"]],
                         [int(usable * 0.45), int(usable * 0.55)],
                         Qt.Orientation.Vertical)
        self.resizeDocks([self.docks.docks["annotation"]],
                         [min(400, max(self.width() // 4, 280))],
                         Qt.Orientation.Horizontal)
