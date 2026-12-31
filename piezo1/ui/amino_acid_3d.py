"""A pop-up 3-D view of one amino acid, opened from the chart.

Drawn with QPainter, not a second GL context. The app keeps one moderngl
context for the main viewport, and a free amino acid is at most 27 atoms:
a depth-sorted painter draws that at any frame rate, costs no GL state,
and works offscreen where a second context does not.

The molecule is the Chemical Component Dictionary's idealised residue (see
:mod:`piezo1.ui.amino_acid_geometry`), so the chart teaches what the
residue *is* rather than how one copy of it was refined into a map.
"""

from __future__ import annotations

import math

import numpy as np
from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QRadialGradient
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ..core.structure import ELEMENT_COLORS
from .amino_acid_geometry import AminoAcidModel, geometry_for, provenance
from .amino_acids import AMINO_ACIDS

__all__ = ["AminoAcidView", "AminoAcid3DDialog"]

#: Drawn radius per element, in Angstrom, scaled down from van der Waals so
#: the bonds stay visible. Ball-and-stick, not space filling.
_RADII = {"H": 0.26, "C": 0.42, "N": 0.40, "O": 0.39, "S": 0.52}
_DEFAULT_RADIUS = 0.42
_BOND_WIDTH = 0.16          # Angstrom, as drawn
_MARGIN = 0.7               # Angstrom of air around the molecule
#: Extra air when atom names are shown: they are drawn beside the atom.
_LABEL_MARGIN = 1.6


def _element_colour(element: str) -> QColor:
    rgb = ELEMENT_COLORS.get(element.upper()) or ELEMENT_COLORS.get(element)
    if rgb is None:
        return QColor(200, 205, 215)
    if max(rgb) <= 1.0:
        rgb = tuple(c * 255.0 for c in rgb)
    return QColor(int(rgb[0]), int(rgb[1]), int(rgb[2]))


class AminoAcidView(QWidget):
    """One amino acid, turnable with the mouse."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.model: AminoAcidModel | None = None
        #: Rotation that puts the residue's widest face towards the
        #: reader, applied before yaw and pitch.
        self._frame = None
        self.yaw = 0.35
        self.pitch = -0.25
        self.show_hydrogens = True
        self.show_labels = False
        self._drag: QPoint | None = None
        self.setMinimumSize(260, 240)
        self.setMouseTracking(True)

    # ------------------------------------------------------------- content

    def show_residue(self, code: str) -> None:
        self.model = geometry_for(code)
        self._frame = self._face_on(self.model)
        self.yaw = 0.0
        self.pitch = 0.0
        self.update()

    @staticmethod
    def _face_on(model: AminoAcidModel):
        """Principal axes of the heavy atoms, widest first.

        The deposited coordinates have no preferred orientation, and the
        raw frame shows tryptophan's indole edge-on — the one view that
        hides the ring. Putting the two widest axes in the screen plane
        gives every residue its broadest face.
        """
        import numpy as np

        heavy = model.heavy()
        if len(heavy) < 3:
            return None
        pts = np.array([a.xyz for a in heavy], dtype=float)
        pts = pts - pts.mean(axis=0)
        # Rows of Vt are the axes, already ordered by singular value.
        _u, _s, vt = np.linalg.svd(pts, full_matrices=True)
        if np.linalg.det(vt) < 0:         # keep it a rotation, not a flip
            vt = vt.copy()
            vt[2] *= -1.0
        return vt

    def set_hydrogens(self, on: bool) -> None:
        self.show_hydrogens = bool(on)
        self.update()

    def set_labels(self, on: bool) -> None:
        self.show_labels = bool(on)
        self.update()

    def drawn_atoms(self) -> list:
        """The atoms this view would paint, hydrogens honoured."""
        if self.model is None:
            return []
        return [a for a in self.model.atoms
                if self.show_hydrogens or a.element != "H"]

    # ------------------------------------------------------------ geometry

    def _rotate(self, xyz) -> tuple[float, float, float]:
        if self._frame is not None:
            xyz = self._frame @ np.asarray(xyz, dtype=float)
        x, y, z = xyz
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        x, z = x * cy + z * sy, -x * sy + z * cy
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        y, z = y * cp - z * sp, y * sp + z * cp
        return x, y, z

    def _scale(self) -> float:
        """Pixels per Angstrom that fits the molecule in the widget."""
        if self.model is None:
            return 10.0
        pts = np.array([self._rotate(a.xyz) for a in self.drawn_atoms()])
        if not len(pts):
            return 10.0
        # The projected extent, not the bounding sphere: a flat residue
        # turned face-on wastes two thirds of the widget otherwise.
        margin = _MARGIN + (_LABEL_MARGIN if self.show_labels else 0.0)
        reach = max(float(np.abs(pts[:, :2]).max()), 1.0) + margin
        return min(self.width(), self.height()) / (2.0 * reach)

    def painted_order(self) -> list:
        """(atom, screen point, depth, radius), far to near.

        Back to front: without it a near atom can be painted under a far
        one and the molecule reads inside out.
        """
        if self.model is None:
            return []
        scale = self._scale()
        cx, cy = self.width() / 2.0, self.height() / 2.0
        out = []
        for atom in self.drawn_atoms():
            x, y, z = self._rotate(atom.xyz)
            point = QPointF(cx + x * scale, cy - y * scale)
            radius = _RADII.get(atom.element, _DEFAULT_RADIUS) * scale
            out.append((atom, point, z, radius))
        out.sort(key=lambda item: item[2])
        return out

    # ------------------------------------------------------------- painting

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor(12, 14, 20))
        if self.model is None:
            painter.setPen(QPen(QColor(138, 145, 158)))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Pick an amino acid")
            painter.end()
            return

        order = self.painted_order()
        places = {id(atom): (point, radius) for atom, point, _z, radius
                  in order}
        self._paint_bonds(painter, places)
        self._paint_atoms(painter, order)
        painter.end()

    def _paint_bonds(self, painter: QPainter, places: dict) -> None:
        scale = self._scale()
        width = max(2.0, _BOND_WIDTH * scale)
        painter.setPen(QPen(QColor(176, 183, 196), width,
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for bond in self.model.bonds:
            a = self.model.atoms[bond.a]
            b = self.model.atoms[bond.b]
            if id(a) not in places or id(b) not in places:
                continue        # a hydrogen that is hidden
            painter.drawLine(places[id(a)][0], places[id(b)][0])

    def _paint_atoms(self, painter: QPainter, order) -> None:
        font = QFont("Helvetica", 9)
        painter.setFont(font)
        for atom, point, _z, radius in order:
            colour = _element_colour(atom.element)
            # A little shading, so a sphere reads as a sphere.
            gradient = QRadialGradient(
                point.x() - radius * 0.35, point.y() - radius * 0.35, radius * 1.6)
            gradient.setColorAt(0.0, colour.lighter(150))
            gradient.setColorAt(1.0, colour.darker(135))
            painter.setBrush(QBrush(gradient))
            painter.setPen(QPen(QColor(10, 12, 18, 200), 1.0))
            painter.drawEllipse(point, radius, radius)
            if self.show_labels and atom.element != "H":
                painter.setPen(QPen(QColor(240, 243, 248)))
                painter.drawText(
                    QPointF(point.x() + radius + 2, point.y() - radius - 1),
                    atom.name)

    # ------------------------------------------------------------- the mouse

    def mousePressEvent(self, event) -> None:
        self._drag = event.position().toPoint()

    def mouseMoveEvent(self, event) -> None:
        if self._drag is None:
            return
        point = event.position().toPoint()
        delta = point - self._drag
        self._drag = point
        self.yaw += delta.x() * 0.012
        self.pitch += delta.y() * 0.012
        self.update()

    def mouseReleaseEvent(self, _event) -> None:
        self._drag = None


class AminoAcid3DDialog(QDialog):
    """The pop-up the chart opens: one residue, turnable, with its source."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowFlag(Qt.WindowType.Tool, True)
        self.resize(380, 440)
        self.setWindowTitle("Amino acid")

        layout = QVBoxLayout(self)
        self.view = AminoAcidView(self)
        layout.addWidget(self.view, 1)

        row = QHBoxLayout()
        self.hydrogens = QCheckBox("Hydrogens")
        self.hydrogens.setChecked(True)
        self.hydrogens.setToolTip(
            "The idealised residue carries its hydrogens. No cryo-EM entry "
            "models them, so the main viewer never shows any.")
        self.hydrogens.toggled.connect(self.view.set_hydrogens)
        row.addWidget(self.hydrogens)

        self.labels = QCheckBox("Atom names")
        self.labels.toggled.connect(self.view.set_labels)
        row.addWidget(self.labels)
        row.addStretch(1)
        layout.addLayout(row)

        self.caption = QLabel()
        self.caption.setWordWrap(True)
        self.caption.setStyleSheet("color:#c7cedb; font-size:11px;")
        layout.addWidget(self.caption)

        self.source_label = QLabel()
        self.source_label.setWordWrap(True)
        self.source_label.setStyleSheet("color:#8a919e; font-size:10px;")
        layout.addWidget(self.source_label)

        self.hint = QLabel("Drag to turn.")
        self.hint.setStyleSheet("color:#8a919e; font-size:10px;")
        layout.addWidget(self.hint)

    def show_residue(self, code: str) -> None:
        self.view.show_residue(code)
        three = self.view.model.code
        acid = next((a for a in AMINO_ACIDS if a.three == three), None)
        name = acid.name if acid else three
        self.setWindowTitle(f"{name} ({three})")
        if acid is not None:
            self.caption.setText(
                f"<b>{name}</b> · {acid.one} · {acid.three} — {acid.klass}, "
                f"Kyte-Doolittle {acid.hydropathy:+.1f}. {acid.note}")
        heavy = len(self.view.model.heavy())
        self.source_label.setText(
            f"{heavy} heavy atoms. Idealised coordinates from the PDB "
            f"Chemical Component Dictionary, not measured in any PIEZO1 "
            f"entry.")
        self.source_label.setToolTip(provenance().get("source_url", ""))
        self.show()
        self.raise_()
