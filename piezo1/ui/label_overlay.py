"""The text drawn over the 3-D view: residue labels and annotations.

A sibling widget rather than QPainter inside ``paintGL``: mixing QPainter
with the GL context costs the context on some drivers, and the overlay
has to sit above the rendered frame in any case.

Split out of ``gl_widget`` to keep both files inside the project's
500-line budget; ``ViewportWidget`` owns the instance and forwards its
geometry.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget

if TYPE_CHECKING:                                   # pragma: no cover
    from .gl_widget import ViewportWidget

__all__ = ["LabelOverlay"]


class LabelOverlay(QWidget):
    """Transparent child widget that draws world-anchored text labels."""

    def __init__(self, viewport: ViewportWidget) -> None:
        super().__init__(viewport)
        self.viewport = viewport
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setGeometry(viewport.rect())

    def project(self, xyz) -> tuple[float, float] | None:
        """World point to widget pixels, or None if it is not on screen."""
        scene = self.viewport.scene
        if scene is None:
            return None
        view, proj = scene.camera.matrices()
        clip = (proj @ view) @ np.append(np.asarray(xyz, dtype=float), 1.0)
        if clip[3] <= 0:
            return None                     # behind the camera
        ndc = clip[:3] / clip[3]
        if not (-1.15 < ndc[0] < 1.15 and -1.15 < ndc[1] < 1.15):
            return None
        return ((ndc[0] * 0.5 + 0.5) * self.width(),
                (1.0 - (ndc[1] * 0.5 + 0.5)) * self.height())

    def _draw_lines(self, painter: QPainter, lines) -> None:
        """Dashed segments between measured atoms, with a dark halo so they
        stay visible over both a pale ribbon and the black background."""
        for xyz_a, xyz_b, colour in lines:
            start, end = self.project(xyz_a), self.project(xyz_b)
            if start is None or end is None:
                continue
            a = QPointF(*start)
            b = QPointF(*end)
            halo = QPen(QColor(8, 10, 16, 200), 3.5)
            halo.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(halo)
            painter.drawLine(a, b)
            pen = QPen(QColor(*colour), 1.6)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawLine(a, b)

    def leader_for(self, label):
        """(anchor, text) points of a label's leader line, in pixels.

        ``None`` when the anchor is off screen, which is also when the
        label is not drawn at all.
        """
        anchor = self.project(label.xyz)
        if anchor is None:
            return None
        start = QPointF(*anchor)
        end = QPointF(anchor[0] + label.offset[0],
                      anchor[1] + label.offset[1])
        return start, end

    def _draw_annotations(self, painter: QPainter, labels) -> None:
        """Anchored text with a leader line back to what it names."""
        painter.setFont(QFont("Helvetica", 12))
        metrics = painter.fontMetrics()
        for label in labels:
            ends = self.leader_for(label)
            if ends is None:
                continue
            start, end = ends
            colour = QColor(*label.colour)
            painter.setPen(QPen(QColor(8, 10, 16, 200), 3.0))
            painter.drawLine(start, end)
            painter.setPen(QPen(colour, 1.4))
            painter.drawLine(start, end)
            if label.style == "arrow":
                self._draw_arrow_head(painter, start, end, colour)
            width = metrics.horizontalAdvance(label.text)
            height = metrics.height()
            x = end.x() - width / 2.0
            y = end.y() - 4
            if label.style == "boxed":
                painter.setPen(QPen(QColor(8, 10, 16, 180), 1.0))
                painter.setBrush(QColor(12, 14, 20, 210))
                painter.drawRoundedRect(
                    int(x - 6), int(y - height + 3),
                    int(width + 12), int(height + 2), 4, 4)
                painter.setBrush(Qt.BrushStyle.NoBrush)
            else:
                painter.setPen(QPen(QColor(8, 10, 16, 220), 3))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    painter.drawText(int(x + dx), int(y + dy), label.text)
            painter.setPen(QPen(colour))
            painter.drawText(int(x), int(y), label.text)

    @staticmethod
    def _draw_arrow_head(painter: QPainter, tip: QPointF, tail: QPointF,
                         colour: QColor) -> None:
        """A filled head at the anchor end, pointing at what is named."""
        import math

        angle = math.atan2(tip.y() - tail.y(), tip.x() - tail.x())
        size = 9.0
        spread = 0.42
        points = [
            tip,
            QPointF(tip.x() - size * math.cos(angle - spread),
                    tip.y() - size * math.sin(angle - spread)),
            QPointF(tip.x() - size * math.cos(angle + spread),
                    tip.y() - size * math.sin(angle + spread)),
        ]
        painter.setBrush(colour)
        painter.setPen(QPen(colour, 1.0))
        painter.drawPolygon(*points)
        painter.setBrush(Qt.BrushStyle.NoBrush)

    def paintEvent(self, event) -> None:
        labels = self.viewport.overlay_labels
        lines = getattr(self.viewport, "overlay_lines", ())
        notes = getattr(self.viewport, "overlay_annotations", ())
        if not labels and not lines and not notes:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._draw_lines(painter, lines)
        self._draw_annotations(painter, notes)
        painter.setFont(QFont("Helvetica", 11))
        for xyz, text, colour in labels:
            pos = self.project(xyz)
            if pos is None:
                continue
            x, y = int(pos[0]), int(pos[1])
            # A dark halo, so labels stay readable over pale cartoon ribbons.
            painter.setPen(QPen(QColor(8, 10, 16, 220), 3))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                painter.drawText(x + dx, y + dy, text)
            painter.setPen(QPen(QColor(*colour)))
            painter.drawText(x, y, text)
        painter.end()
