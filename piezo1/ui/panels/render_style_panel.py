"""Choosing how the model is drawn: a preset, then the shapes behind it.

A preset is the fast path — "draw it the way PyMOL would" — and the controls
under it are the same numbers the preset set, so a reader can start from a
familiar picture and change one thing. Nothing here decides *what* is drawn;
that is the representation combo above it in the same panel.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...render.style_spec import (
    HELIX_MODES,
    LOOP_MODES,
    PRESET_LABELS,
    PRESETS,
    SHADING_MODES,
    STRAND_MODES,
    SURFACE_FINISHES,
    SURFACE_KINDS,
    XSECTIONS,
)
from ..theme import follow, tone

__all__ = ["RenderStylePanel"]


def _combo(pairs, tip: str = "") -> QComboBox:
    box = QComboBox()
    for key, label in pairs:
        box.addItem(label, key)
    if tip:
        box.setToolTip(tip)
    return box


class RenderStylePanel(QWidget):
    """The Rendering section of the Structure panel."""

    #: A preset's key: every shape and radius changes together.
    preset_chosen = pyqtSignal(str)
    #: One field of the cartoon spec: ``(field, value)``.
    cartoon_changed = pyqtSignal(str, object)
    #: One field of the surface spec: ``(field, value)``.
    surface_changed = pyqtSignal(str, object)
    #: The lighting mode's index into `SHADING_MODES`.
    shading_changed = pyqtSignal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        form = QFormLayout()
        layout.addLayout(form)

        self.preset_combo = _combo(
            PRESET_LABELS,
            "Every shape and radius at once, matched to another program's\n"
            "defaults where that program publishes them. Change anything\n"
            "below afterwards; the preset is where the numbers started.")
        self.preset_combo.currentIndexChanged.connect(
            lambda i: self.preset_chosen.emit(self.preset_combo.itemData(i)))
        form.addRow("Preset", self.preset_combo)

        self.note = QLabel(PRESETS["viewer"].note)
        self.note.setWordWrap(True)
        tone(self.note, "muted", "font-size: 11px;")
        follow(self.note)
        form.addRow(self.note)

        self.shading_combo = _combo(
            tuple(enumerate(label for _key, label in SHADING_MODES)),
            "Illustrative drops the highlight and darkens the silhouette,\n"
            "which is what survives printing in black and white.")
        self.shading_combo.currentIndexChanged.connect(self.shading_changed.emit)
        form.addRow("Shading", self.shading_combo)

        self.helix_combo = _combo(HELIX_MODES)
        self.helix_combo.currentIndexChanged.connect(
            lambda i: self.cartoon_changed.emit(
                "helix", self.helix_combo.itemData(i)))
        form.addRow("Helices", self.helix_combo)

        self.strand_combo = _combo(STRAND_MODES)
        self.strand_combo.currentIndexChanged.connect(
            lambda i: self.cartoon_changed.emit(
                "strand", self.strand_combo.itemData(i)))
        form.addRow("Strands", self.strand_combo)

        self.loop_combo = _combo(LOOP_MODES)
        self.loop_combo.currentIndexChanged.connect(
            lambda i: self.cartoon_changed.emit(
                "loop", self.loop_combo.itemData(i)))
        form.addRow("Loops", self.loop_combo)

        self.section_combo = _combo(
            XSECTIONS,
            "The shape swept along the chain. A rectangle keeps its edges\n"
            "sharp, which is how PyMOL and ChimeraX draw a strand.")
        self.section_combo.currentIndexChanged.connect(
            lambda i: self.cartoon_changed.emit(
                "xsection", self.section_combo.itemData(i)))
        form.addRow("Cross-section", self.section_combo)

        self.width_spin = self._spin(form, "Helix width", 0.1, 3.0, 0.05,
                                     "helix_width",
                                     "Half-width in Angstrom: 1.3 draws a "
                                     "ribbon 2.6 A across.")
        self.thickness_spin = self._spin(form, "Ribbon thickness", 0.05, 1.5,
                                         0.05, "helix_thickness")
        self.loop_spin = self._spin(form, "Loop radius", 0.05, 1.5, 0.05,
                                    "loop_radius")
        self.arrow_spin = self._spin(form, "Arrowhead", 1.0, 4.0, 0.1,
                                     "arrow_scale",
                                     "How far the head flares, as a multiple "
                                     "of the strand's width.")

        self.putty_check = QCheckBox("Putty: thickness carries the uncertainty")
        self.putty_check.setToolTip(
            "The MolMol sausage and PyMOL putty convention: the tube is\n"
            "thicker where the quantity being coloured is higher — the\n"
            "B-factor, or AlphaFold's pLDDT. Colour a category and every\n"
            "radius comes out the same, because there is no quantity to\n"
            "carry.")
        self.putty_check.toggled.connect(
            lambda on: self.cartoon_changed.emit("putty", bool(on)))
        form.addRow(self.putty_check)

        self.surface_kind = _combo(
            SURFACE_KINDS,
            "Gaussian smooths the atoms into a density and contours it, "
            "which is both the fastest here and the one that looks like a "
            "map. Used by the Molecular surface representation.")
        self.surface_kind.currentIndexChanged.connect(
            lambda i: self.surface_changed.emit(
                "kind", self.surface_kind.itemData(i)))
        form.addRow("Surface", self.surface_kind)

        self.surface_finish = _combo(SURFACE_FINISHES)
        self.surface_finish.currentIndexChanged.connect(
            lambda i: self.surface_changed.emit(
                "finish", self.surface_finish.itemData(i)))
        form.addRow("Surface finish", self.surface_finish)

        self.grid_spin = QDoubleSpinBox()
        self.grid_spin.setRange(0.6, 3.0)
        self.grid_spin.setSingleStep(0.1)
        self.grid_spin.setValue(1.5)
        self.grid_spin.setSuffix(" A")
        self.grid_spin.setToolTip(
            "Grid spacing for the surface. The cost is cubic in it: the whole "
            "trimer is about 2.3 million points at 1.5 A and 8 million at "
            "1.0 A, so halving this is eight times the work.")
        self.grid_spin.valueChanged.connect(
            lambda v: self.surface_changed.emit("grid", float(v)))
        form.addRow("Surface grid", self.grid_spin)

        self.reset_button = QPushButton("Back to the preset")
        self.reset_button.clicked.connect(
            lambda: self.preset_chosen.emit(self.preset_combo.currentData()))
        layout.addWidget(self.reset_button)

        self.summary = QLabel("")
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.TextFormat.RichText)
        tone(self.summary, "muted", "font-size: 11px;")
        follow(self.summary)
        layout.addWidget(self.summary)

    def _spin(self, form, label, lo, hi, step, field, tip=""):
        spin = QDoubleSpinBox()
        spin.setRange(lo, hi)
        spin.setSingleStep(step)
        spin.setDecimals(2)
        spin.setSuffix(" A")
        if tip:
            spin.setToolTip(tip)
        spin.valueChanged.connect(
            lambda v, f=field: self.cartoon_changed.emit(f, float(v)))
        form.addRow(label, spin)
        return spin

    # ----------------------------------------------------------------- state

    def show_spec(self, preset_key: str, cartoon, surface) -> None:
        """Put the current numbers in the boxes without re-emitting them."""
        widgets = [self.preset_combo, self.helix_combo, self.strand_combo,
                   self.loop_combo, self.section_combo, self.width_spin,
                   self.thickness_spin, self.loop_spin, self.arrow_spin,
                   self.putty_check, self.surface_kind, self.surface_finish,
                   self.grid_spin]
        for w in widgets:
            w.blockSignals(True)
        try:
            self._select(self.preset_combo, preset_key)
            self._select(self.helix_combo, cartoon.helix)
            self._select(self.strand_combo, cartoon.strand)
            self._select(self.loop_combo, cartoon.loop)
            self._select(self.section_combo, cartoon.xsection)
            self.width_spin.setValue(cartoon.helix_width)
            self.thickness_spin.setValue(cartoon.helix_thickness)
            self.loop_spin.setValue(cartoon.loop_radius)
            self.arrow_spin.setValue(cartoon.arrow_scale)
            self.putty_check.setChecked(bool(cartoon.putty))
            self._select(self.surface_kind, surface.kind)
            self._select(self.surface_finish, surface.finish)
            self.grid_spin.setValue(surface.grid)
            self.note.setText(PRESETS[preset_key].note
                              if preset_key in PRESETS else "")
        finally:
            for w in widgets:
                w.blockSignals(False)

    def set_summary(self, text: str) -> None:
        self.summary.setText(text)

    @staticmethod
    def _select(combo: QComboBox, key) -> None:
        index = combo.findData(key)
        if index >= 0:
            combo.setCurrentIndex(index)
