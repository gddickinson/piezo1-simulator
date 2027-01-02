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

from .radial_labels import radial_offsets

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
        #: Where each anchored label's text landed on this frame, by the
        #: stored label's key. Filled by the painter because the painter is
        #: the only thing that knows: the text is nudged off its neighbours
        #: by `_free_slot`, so its position is not the anchor plus the
        #: offset. Read by `label_at` to say what the reader grabbed.
        self.text_rects: dict[str, object] = {}

    def background(self):
        """The viewport's clear colour, which decides the halo and the ink."""
        settings = getattr(self.viewport, "settings", None)
        return tuple(getattr(settings, "background", (0.05, 0.06, 0.09, 1.0)))

    def halo(self):
        """White behind text on a pale background, near-black on a dark one."""
        from .figure_overlay import halo_for
        return halo_for(self.background())

    def ink(self):
        """The colour unstyled text takes: black on white, pale on dark."""
        r, g, b = (float(x) for x in self.background()[:3])
        light = (0.299 * r + 0.587 * g + 0.114 * b) > 0.5
        return QColor(10, 12, 18) if light else QColor(235, 240, 248)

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
            halo = QPen(self.halo(), 3.5)
            halo.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(halo)
            painter.drawLine(a, b)
            pen = QPen(QColor(*colour), 1.6)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawLine(a, b)

    def leader_for(self, label, offset=None):
        """(anchor, text) points of a label's leader line, in pixels.

        ``None`` when the anchor is off screen, which is also when the
        label is not drawn at all. `offset` overrides the label's own,
        which is how a radial label gets this frame's direction.
        """
        anchor = self.project(label.xyz)
        if anchor is None:
            return None
        if offset is None:
            offset = label.offset
        start = QPointF(*anchor)
        end = QPointF(anchor[0] + offset[0], anchor[1] + offset[1])
        return start, end

    @staticmethod
    def _free_slot(placed, x: float, y: float, width: float, height: float):
        """Move a label off any already drawn, keeping it near its anchor.

        Residues 3 A apart project 10 px apart, so a pore lined with ten of
        them would otherwise print one word of overlapping ink. Each label
        steps away from its own position, alternately up and down, until it
        clears what is already there or it has tried eight steps.
        """
        from PyQt6.QtCore import QRectF

        rect = QRectF(x - 2, y - height, width + 4, height)
        for step in range(9):
            for sign in ((0,) if step == 0 else (-1, 1)):
                moved = rect.translated(0, sign * step * (height + 1))
                if not any(moved.intersects(r) for r in placed):
                    placed.append(moved)
                    return moved.left() + 2, moved.bottom()
        placed.append(rect)
        return x, y

    def label_at(self, point):
        """The key of the anchored label drawn under this widget point.

        The rectangles are this frame's, so what the reader grabs is what
        they see. Later labels win where two overlap, which is the one drawn
        on top. Returns None when the point is over no label.
        """
        hit = None
        for key, rect in self.text_rects.items():
            if key and rect.contains(float(point.x()), float(point.y())):
                hit = key
        return hit

    def _draw_annotations(self, painter: QPainter, labels) -> None:
        """Anchored text with a leader line back to what it names."""
        from PyQt6.QtCore import QRectF

        placed: list = []
        self.text_rects = {}
        # Radial labels are placed against each other, so their direction
        # is worked out once for the whole set, from this frame's camera.
        offsets = radial_offsets(
            [self.project(label.xyz) for label in labels],
            [float(getattr(label, "radial", 0.0)) for label in labels])
        for label, radial in zip(labels, offsets, strict=False):
            # Each label carries its own point size: a figure beside a
            # printed panel needs larger text than the screen default,
            # and the panel next to it is what decides how much larger.
            painter.setFont(QFont("Helvetica", int(getattr(label, "size", 12))))
            metrics = painter.fontMetrics()
            ends = self.leader_for(label, radial)
            if ends is None:
                continue
            start, end = ends
            colour = QColor(*label.colour)
            width = metrics.horizontalAdvance(label.text)
            height = metrics.height()
            x, y = self._free_slot(placed, end.x() - width / 2.0,
                                   end.y() - 4, width, height)
            # The leader is drawn to where the text actually landed: one
            # that still points at the requested spot names the wrong thing
            # as soon as two labels have been moved apart.
            end = QPointF(x + width / 2.0, y - height / 2.0 + 2)
            # Where this text is, for `label_at`. Grown by 3 px so a label
            # can be grabbed by the gap between its letters.
            self.text_rects[getattr(label, "key", "")] = QRectF(
                x - 9, y - height, width + 18, height + 6)
            painter.setPen(QPen(self.halo(), 3.0))
            painter.drawLine(start, end)
            painter.setPen(QPen(colour, 1.4))
            painter.drawLine(start, end)
            if label.style == "arrow":
                self._draw_arrow_head(painter, start, end, colour)
            if label.style == "boxed":
                painter.setPen(QPen(self.halo(), 1.0))
                painter.setBrush(self.halo())
                painter.drawRoundedRect(
                    int(x - 6), int(y - height + 3),
                    int(width + 12), int(height + 2), 4, 4)
                painter.setBrush(Qt.BrushStyle.NoBrush)
            else:
                painter.setPen(QPen(self.halo(), 3))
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
        figure = getattr(self.viewport, "figure_annotations", ())
        if not labels and not lines and not notes and not figure:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self._draw_lines(painter, lines)
        self._draw_annotations(painter, notes)
        if figure:
            from .figure_overlay import paint_annotations
            paint_annotations(painter, self.project, figure,
                              self.background(), (self.width(), self.height()))
        painter.setFont(QFont("Helvetica", 11))
        for xyz, text, colour in labels:
            pos = self.project(xyz)
            if pos is None:
                continue
            x, y = int(pos[0]), int(pos[1])
            # A halo in the background's own colour, so labels stay readable
            # over a pale ribbon on a dark page and over a dark one on white.
            painter.setPen(QPen(self.halo(), 3))
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                painter.drawText(x + dx, y + dy, text)
            painter.setPen(QPen(self.ink() if colour is None
                                else QColor(*colour)))
            painter.drawText(x, y, text)
        painter.end()
