"""Physics controls: dome geometry, normal modes and mode animation.

This panel is where the application stops being a viewer and starts being an
instrument. It measures the membrane dome from the coordinates on screen,
builds an elastic network model, and animates the low-frequency modes — with
each mode labelled by its C3 symmetry, because only the symmetric ones can
couple to isotropic membrane tension.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox,
                             QHBoxLayout, QLabel, QProgressBar, QPushButton,
                             QSlider, QSpinBox, QVBoxLayout, QWidget)
from ..theme import follow, ink, tone

__all__ = ["PhysicsPanel"]


class PhysicsPanel(QWidget):
    """Dome measurement and elastic-network mode analysis."""

    measure_dome_requested = pyqtSignal()
    compute_modes_requested = pyqtSignal(dict)
    mode_selected = pyqtSignal(int)
    animate_toggled = pyqtSignal(bool)
    amplitude_changed = pyqtSignal(float)
    color_by_mode_requested = pyqtSignal(bool)
    color_by_fluctuation_requested = pyqtSignal(bool)
    morph_requested = pyqtSignal(dict)
    morph_position_changed = pyqtSignal(float)
    morph_play_toggled = pyqtSignal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.dome_result = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)

        # ------------------------------------------------------------- dome
        box = QGroupBox("Membrane dome")
        v = QVBoxLayout(box)
        self.measure_button = QPushButton("Measure dome geometry")
        self.measure_button.setToolTip('Fit a sphere to the transmembrane surface.\nCurved structures give about 9.7 nm against the\npublished 10.2 nm (Haselwandter & MacKinnon 2018).')
        self.measure_button.clicked.connect(self.measure_dome_requested.emit)
        v.addWidget(self.measure_button)
        self.dome_label = QLabel("Not measured.")
        self.dome_label.setWordWrap(True)
        self.dome_label.setTextFormat(Qt.TextFormat.RichText)
        tone(self.dome_label, "soft", "font-size:11px;", box="note")
        follow(self.dome_label)
        v.addWidget(self.dome_label)
        layout.addWidget(box)

        # ---------------------------------------------------- elastic model
        box = QGroupBox("Elastic network model")
        form = QFormLayout(box)

        self.cutoff_spin = QDoubleSpinBox()
        self.cutoff_spin.setRange(8.0, 25.0)
        self.cutoff_spin.setValue(15.0)
        self.cutoff_spin.setSuffix(" Å")
        self.cutoff_spin.setToolTip("C-alpha contact cutoff for the spring network")
        form.addRow("Cutoff", self.cutoff_spin)

        self.spring_combo = QComboBox()
        self.spring_combo.addItems(["inverse_square", "uniform", "inverse_sixth"])
        self.spring_combo.setToolTip(
            "Distance weighting of the springs. inverse_square (parameter-free "
            "ANM) avoids the spurious stiffening a hard cutoff causes at the "
            "edge of a large hollow assembly such as the PIEZO1 blade.")
        form.addRow("Spring model", self.spring_combo)

        self.nmodes_spin = QSpinBox()

        self.nmodes_spin.setToolTip('How many low-frequency modes to solve for. The first\nsix are rigid-body and are discarded automatically\n(more if the network is disconnected).')
        self.nmodes_spin.setRange(6, 60)
        self.nmodes_spin.setValue(24)
        form.addRow("Modes", self.nmodes_spin)

        self.compute_button = QPushButton("Compute normal modes")

        self.compute_button.setToolTip('Build the elastic network and solve its lowest modes.\nRuns on a worker thread; takes a few seconds.')
        self.compute_button.clicked.connect(self._emit_compute)
        form.addRow(self.compute_button)

        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setRange(0, 0)
        form.addRow(self.progress)
        layout.addWidget(box)

        # ------------------------------------------------------------ modes
        box = QGroupBox("Mode animation")
        v = QVBoxLayout(box)
        self.mode_combo = QComboBox()
        self.mode_combo.setToolTip('Each mode is labelled A or E by its behaviour under the\nthree-fold rotation. Membrane tension is isotropic, so\nONLY A modes can couple to it at first order.')
        self.mode_combo.setEnabled(False)
        self.mode_combo.currentIndexChanged.connect(self._on_mode)
        v.addWidget(self.mode_combo)

        self.mode_label = QLabel("Compute modes to begin.")
        self.mode_label.setWordWrap(True)
        self.mode_label.setTextFormat(Qt.TextFormat.RichText)
        tone(self.mode_label, "muted", "font-size:11px;")
        v.addWidget(self.mode_label)

        row = QHBoxLayout()
        row.addWidget(QLabel("Amplitude"))
        self.amp_slider = QSlider(Qt.Orientation.Horizontal)
        self.amp_slider.setToolTip('Visualisation amplitude. This is a display choice, not a\nprediction of how far the protein actually moves.')
        self.amp_slider.setRange(1, 60)
        self.amp_slider.setValue(18)
        self.amp_slider.valueChanged.connect(
            lambda x: self.amplitude_changed.emit(float(x)))
        row.addWidget(self.amp_slider, 1)
        self.amp_value = QLabel("18 Å")
        self.amp_slider.valueChanged.connect(
            lambda x: self.amp_value.setText(f"{x} Å"))
        row.addWidget(self.amp_value)
        v.addLayout(row)

        self.animate_button = QPushButton("Animate")
        self.animate_button.setToolTip('Drive the structure back and forth along the selected\nmode.')
        self.animate_button.setCheckable(True)
        self.animate_button.setEnabled(False)
        self.animate_button.toggled.connect(self._on_animate)
        v.addWidget(self.animate_button)

        # One to a line: abreast, the three need 410 px, which is wider than
        # the panel and cut the last one off.
        self.color_button = QPushButton("Colour by displacement")

        self.color_button.setToolTip('Colour each residue by how far this mode moves it.')
        self.color_button.setCheckable(True)
        self.color_button.setEnabled(False)
        self.color_button.toggled.connect(self.color_by_mode_requested.emit)
        v.addWidget(self.color_button)

        # The whole mode set rather than one mode: sum |v|^2/lambda, which is
        # the quantity Round 82 validated against the deposited B-factors.
        # Deliberately beside "colour by displacement" so the two are one
        # click apart — one mode's motion and the ensemble's amplitude are
        # routinely confused, and seeing them differ is the cheapest cure.
        self.fluctuation_button = QPushButton("Colour by fluctuation")
        self.fluctuation_button.setToolTip(
            'Colour each residue by the elastic network\'s predicted\n'
            'mean-square fluctuation, summed over every computed mode.\n'
            'This is the prediction validated against the deposited\n'
            'B-factors in [[Measure ▸ Fluctuation vs B-factor]].')
        self.fluctuation_button.setCheckable(True)
        self.fluctuation_button.setEnabled(False)
        self.fluctuation_button.toggled.connect(
            self.color_by_fluctuation_requested.emit)
        v.addWidget(self.fluctuation_button)
        layout.addWidget(box)

        # ----------------------------------------------------------- morphing
        box = QGroupBox("Gating morph")
        form = QFormLayout(box)
        self.morph_combo = QComboBox()
        self.morph_combo.setToolTip(
            "Curved and flattened experimental endpoints from the same study")
        form.addRow("Endpoints", self.morph_combo)

        self.morph_method = QComboBox()
        self.morph_method.addItems(["restrained", "modal", "linear"])
        self.morph_method.setToolTip(
            "restrained: linear interpolation with C-alpha distances restored\n"
            "modal: follow the elastic-network subspace\n"
            "linear: straight-line, shown for comparison — it contracts bonds")
        form.addRow("Method", self.morph_method)

        self.morph_button = QPushButton("Build morph")

        self.morph_button.setToolTip('Build the interpolation. This is an interpolation, not a\nsimulated trajectory.')
        self.morph_button.clicked.connect(self._emit_morph)
        form.addRow(self.morph_button)

        self.morph_slider = QSlider(Qt.Orientation.Horizontal)

        self.morph_slider.setToolTip('Scrub along the morph.')
        self.morph_slider.setRange(0, 100)
        self.morph_slider.setEnabled(False)
        self.morph_slider.valueChanged.connect(
            lambda v: self.morph_position_changed.emit(v / 100.0))
        form.addRow("Curved → flat", self.morph_slider)

        self.morph_play = QPushButton("Play")

        self.morph_play.setToolTip('Play the morph as an animation.')
        self.morph_play.setCheckable(True)
        self.morph_play.setEnabled(False)
        self.morph_play.toggled.connect(self.morph_play_toggled.emit)
        form.addRow(self.morph_play)

        self.morph_label = QLabel("No morph built.")
        self.morph_label.setWordWrap(True)
        self.morph_label.setTextFormat(Qt.TextFormat.RichText)
        tone(self.morph_label, "muted", "font-size:11px;")
        form.addRow(self.morph_label)
        layout.addWidget(box)

        layout.addStretch(1)
        self._modes = None

    # ------------------------------------------------------------- emitters

    def _emit_compute(self) -> None:
        self.compute_modes_requested.emit({
            "cutoff": self.cutoff_spin.value(),
            "spring": self.spring_combo.currentText(),
            "n_modes": self.nmodes_spin.value(),
        })

    def _emit_morph(self) -> None:
        pair = self.morph_combo.currentData()
        if pair is None:
            return
        self.morph_requested.emit({
            "start": pair[0], "end": pair[1],
            "method": self.morph_method.currentText(),
        })

    def set_morph_pairs(self, pairs) -> None:
        self.morph_combo.clear()
        for a, b in pairs:
            self.morph_combo.addItem(f"{a} → {b}", (a, b))
        self.morph_button.setEnabled(bool(pairs))
        if not pairs:
            self.morph_label.setText(
                "No curved/flat endpoint pair is available locally.")

    def set_morph(self, trajectory) -> None:
        enabled = trajectory is not None
        self.morph_slider.setEnabled(enabled)
        self.morph_play.setEnabled(enabled)
        if not enabled:
            self.morph_label.setText("No morph built.")
            return
        captured = trajectory.meta.get("fraction_captured_by_modes")
        extra = (f" · elastic-network subspace captures {captured:.0%} of the "
                 f"change" if captured is not None else "")
        self.morph_label.setText(
            f"<b>{len(trajectory)} frames</b> · endpoint RMSD "
            f"{trajectory.endpoint_rmsd:.1f} Å · worst C-alpha bond error "
            f"{trajectory.bond_error.max():.2f} Å{extra}<br>"
            f"<span style='color:{ink('muted')}'>An interpolation between two observed "
            f"states, not a simulated trajectory — it shows a plausible path, "
            f"not the energy barrier or the order of events.</span>")

    def _on_mode(self, index: int) -> None:
        if self._modes is None or index < 0:
            return
        self.mode_selected.emit(index)
        self._describe(index)

    def _on_animate(self, on: bool) -> None:
        self.animate_button.setText("Stop" if on else "Animate")
        self.animate_toggled.emit(on)

    # -------------------------------------------------------------- updates

    def set_busy(self, busy: bool) -> None:
        self.progress.setVisible(busy)
        self.compute_button.setEnabled(not busy)
        self.measure_button.setEnabled(not busy)

    def set_dome(self, dome, reference: str = "") -> None:
        # Kept so anything wanting the numbers rather than the formatted text
        # can read them without reparsing a label.
        self.dome_result = dome
        if dome is None:
            self.dome_label.setText("Could not measure — need three protomers.")
            return
        rc = dome.radius_of_curvature / 10.0
        caution = (f"<span style='color:{ink('warn')}'>{dome.caution}</span>"
                   f"<br>" if dome.caution else "")
        self.dome_label.setText(
            f"<b>radius of curvature {rc:.1f} nm</b><br>"
            f"{caution}"
            f"dome depth {dome.dome_depth / 10:.1f} nm · "
            f"footprint radius {dome.footprint_radius / 10:.1f} nm<br>"
            f"dome area {dome.dome_area / 100:.0f} nm² · "
            f"projected {dome.projected_area / 100:.0f} nm² · "
            f"excess {dome.excess_area / 100:.0f} nm²<br>"
            f"<span style='color:{ink('muted')}'>C3 axis recovered at "
            f"{dome.notes.get('c3_angle_deg', 0):.2f}° "
            f"(RMSD {dome.notes.get('c3_rmsd', 0):.2f} Å); "
            f"sphere fit RMSE {dome.notes.get('sphere_rmse', 0):.1f} Å"
            f"{reference}</span>")

    def set_modes(self, modes) -> None:
        self._modes = modes
        self.mode_combo.blockSignals(True)
        self.mode_combo.clear()
        if modes is None:
            self.mode_combo.setEnabled(False)
            self.animate_button.setEnabled(False)
            self.color_button.setEnabled(False)
            self.fluctuation_button.setEnabled(False)
            self.mode_combo.blockSignals(False)
            return
        for i in range(modes.n_modes):
            sym = modes.symmetry[i] if modes.symmetry is not None else "?"
            self.mode_combo.addItem(
                f"Mode {i + 1}   {sym}   λ={modes.eigenvalues[i]:.5f}")
        self.mode_combo.blockSignals(False)
        self.mode_combo.setEnabled(True)
        self.animate_button.setEnabled(True)
        self.color_button.setEnabled(True)
        self.fluctuation_button.setEnabled(True)
        self.mode_combo.setCurrentIndex(0)
        self._describe(0)

    def _describe(self, index: int) -> None:
        m = self._modes
        if m is None:
            return
        sym = m.symmetry[index] if m.symmetry is not None else "?"
        char = m.character[index] if m.character is not None else float("nan")
        coll = m.collectivity(index)
        if sym == "A":
            meaning = ("three-fold symmetric — <b>can</b> couple to isotropic "
                       "membrane tension, so this is a candidate gating "
                       "coordinate")
        else:
            meaning = ("degenerate E pair — symmetry forbids first-order "
                       "coupling to isotropic tension")
        self.mode_label.setText(
            f"symmetry <b>{sym}</b> (character {char:+.3f}) · "
            f"collectivity {coll:.3f}<br>{meaning}")
