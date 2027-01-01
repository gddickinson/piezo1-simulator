"""Painting the figure annotations over the 3-D view.

One function per annotation kind, all taking the same two things: the
painter, and a `project` callable that turns a world point into widget
pixels or returns None when it is off screen. That shape is what lets the
whole module be driven in a test with a stub projection and no window.

The ink colour is passed in rather than fixed, because these are drawn on
either a dark viewport or the white background a figure needs, and black
text on black is the most common way a labelling tool fails.
"""

from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPolygonF

from .figure_annotations import (
    ArrowNote,
    BoxNote,
    ColourBar,
    CurveNote,
    Dimension,
    EllipseNote,
    RotationNote,
    ScreenText,
    TextNote,
)
from .radial_labels import radial_offsets

__all__ = ["paint_annotations", "halo_for", "ramp_colour"]


def halo_for(background) -> QColor:
    """The colour text is outlined in, given the viewport's background.

    White text on a white page is the failure this exists to stop: the halo
    follows the background, so a label stays readable whichever way the
    reader has set it.
    """
    r, g, b = (float(x) for x in background[:3])
    light = (0.299 * r + 0.587 * g + 0.114 * b) > 0.5
    return QColor(255, 255, 255, 210) if light else QColor(8, 10, 16, 220)


def _qcolour(rgb) -> QColor:
    if len(rgb) and max(rgb) <= 1.0 and isinstance(rgb[0], float):
        return QColor(*[int(round(255 * c)) for c in rgb[:3]])
    return QColor(*[int(c) for c in rgb[:3]])


def _text(painter: QPainter, x: float, y: float, text: str, colour: QColor,
          halo: QColor, size: int = 12, bold: bool = False) -> None:
    font = QFont("Helvetica", size)
    font.setBold(bold)
    painter.setFont(font)
    painter.setPen(QPen(halo, 3))
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        painter.drawText(int(x + dx), int(y + dy), text)
    painter.setPen(QPen(colour))
    painter.drawText(int(x), int(y), text)


def _pen(colour: QColor, width: float, dashed: bool) -> QPen:
    pen = QPen(colour, width)
    if dashed:
        pen.setStyle(Qt.PenStyle.DashLine)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    return pen


def _screen_box(project, points, padding: float):
    """Pixel bounds of the projection of some world points."""
    xs, ys = [], []
    for point in points:
        pos = project(point)
        if pos is None:
            continue
        xs.append(pos[0])
        ys.append(pos[1])
    if len(xs) < 2:
        return None
    return QRectF(min(xs) - padding, min(ys) - padding,
                  max(xs) - min(xs) + 2 * padding,
                  max(ys) - min(ys) + 2 * padding)


def _draw_dimension(painter, project, note, halo) -> None:
    start, end = project(note.a), project(note.b)
    if start is None or end is None:
        return
    colour = _qcolour(note.colour)
    a, b = QPointF(*start), QPointF(*end)
    painter.setPen(_pen(halo, note.width + 2.5, False))
    painter.drawLine(a, b)
    painter.setPen(_pen(colour, note.width, False))
    painter.drawLine(a, b)
    if note.caps:
        # End caps perpendicular to the bar, as a drawn dimension has.
        angle = math.atan2(b.y() - a.y(), b.x() - a.x()) + math.pi / 2
        dx, dy = 5.0 * math.cos(angle), 5.0 * math.sin(angle)
        for point in (a, b):
            painter.drawLine(QPointF(point.x() - dx, point.y() - dy),
                             QPointF(point.x() + dx, point.y() + dy))
    text = note.text or note.default_text()
    mid = QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2)
    horizontal = abs(b.x() - a.x()) > abs(b.y() - a.y())
    _text(painter, mid.x() + (0 if horizontal else 14),
          mid.y() - (12 if horizontal else 0), text, colour, halo)


def _draw_curve(painter, project, note, halo) -> None:
    pts = [project(p) for p in note.points]
    pts = [QPointF(*p) for p in pts if p is not None]
    if len(pts) < 2:
        return
    colour = _qcolour(note.colour)
    poly = QPolygonF(pts)
    painter.setPen(_pen(halo, note.width + 2.0, note.dashed))
    painter.drawPolyline(poly)
    painter.setPen(_pen(colour, note.width, note.dashed))
    painter.drawPolyline(poly)
    if note.label:
        _text(painter, pts[0].x() - 28, pts[0].y() - 6, note.label,
              colour, halo)


def _arrow_head(painter, tip: QPointF, tail: QPointF, colour: QColor,
                size: float = 10.0) -> None:
    angle = math.atan2(tip.y() - tail.y(), tip.x() - tail.x())
    spread = 0.40
    painter.setBrush(QBrush(colour))
    painter.setPen(QPen(colour, 1.0))
    painter.drawPolygon(QPolygonF([
        tip,
        QPointF(tip.x() - size * math.cos(angle - spread),
                tip.y() - size * math.sin(angle - spread)),
        QPointF(tip.x() - size * math.cos(angle + spread),
                tip.y() - size * math.sin(angle + spread))]))
    painter.setBrush(Qt.BrushStyle.NoBrush)


def _draw_arrow(painter, project, note, halo) -> None:
    start, end = project(note.a), project(note.b)
    if start is None or end is None:
        return
    colour = _qcolour(note.colour)
    a, b = QPointF(*start), QPointF(*end)
    painter.setPen(_pen(halo, note.width + 2.5, note.dashed))
    painter.drawLine(a, b)
    painter.setPen(_pen(colour, note.width, note.dashed))
    painter.drawLine(a, b)
    _arrow_head(painter, b, a, colour)
    if note.text:
        _text(painter, (a.x() + b.x()) / 2, (a.y() + b.y()) / 2 - 8,
              note.text, colour, halo)


def _draw_box(painter, project, note, halo) -> None:
    rect = _screen_box(project, note.points, note.padding)
    if rect is None:
        return
    colour = _qcolour(note.colour)
    painter.setPen(_pen(colour, note.width + 0.6, note.dashed))
    if isinstance(note, EllipseNote):
        painter.drawEllipse(rect)
    else:
        painter.drawRect(rect)
    if note.label:
        _text(painter, rect.left(), rect.top() - 6, note.label, colour, halo,
              bold=True)


def _draw_text(painter, project, note, halo, offset=None) -> None:
    pos = project(note.xyz)
    if pos is None:
        return
    colour = _qcolour(note.colour)
    anchor = QPointF(*pos)
    if offset is None:
        offset = note.offset
    end = QPointF(pos[0] + offset[0], pos[1] + offset[1])
    if note.leader:
        painter.setPen(_pen(halo, 3.0, False))
        painter.drawLine(anchor, end)
        painter.setPen(_pen(colour, 1.2, False))
        painter.drawLine(anchor, end)
    font = QFont("Helvetica", note.size)
    font.setBold(note.bold)
    painter.setFont(font)
    width = painter.fontMetrics().horizontalAdvance(note.text)
    _text(painter, end.x() - width / 2.0, end.y() - 3, note.text, colour,
          halo, size=note.size, bold=note.bold)


def _corner_origin(note, width: float, height: float, box: tuple) -> tuple:
    mx, my = note.margin
    bw, bh = box
    if note.corner == "top-left":
        return mx, my + bh
    if note.corner == "top-right":
        return width - mx - bw, my + bh
    if note.corner == "bottom-left":
        return mx, height - my
    return width - mx - bw, height - my


def _draw_screen_text(painter, note, halo, size: tuple) -> None:
    font = QFont("Helvetica", note.size)
    font.setBold(note.bold)
    painter.setFont(font)
    metrics = painter.fontMetrics()
    box = (metrics.horizontalAdvance(note.text), metrics.height())
    x, y = _corner_origin(note, size[0], size[1], box)
    _text(painter, x, y, note.text, _qcolour(note.colour), halo,
          size=note.size, bold=note.bold)


def _draw_rotation(painter, note, halo, size: tuple) -> None:
    """A curved arrow and its angle: "the next panel is this one, turned"."""
    colour = _qcolour(note.colour)
    r = note.radius
    x, y = _corner_origin(note, size[0], size[1], (2 * r + 40, 2 * r))
    centre = QPointF(x + r, y - r)
    rect = QRectF(centre.x() - r, centre.y() - r, 2 * r, 2 * r)
    painter.setPen(_pen(halo, 4.0, False))
    painter.drawArc(rect, 30 * 16, 250 * 16)
    painter.setPen(_pen(colour, 1.8, False))
    painter.drawArc(rect, 30 * 16, 250 * 16)
    angle = math.radians(30)
    tip = QPointF(centre.x() + r * math.cos(angle),
                  centre.y() - r * math.sin(angle))
    tail = QPointF(centre.x() + r * math.cos(angle + 0.4),
                   centre.y() - r * math.sin(angle + 0.4))
    _arrow_head(painter, tip, tail, colour, size=8.0)
    _text(painter, centre.x() + r + 6, centre.y() + 4, note.text, colour,
          halo, size=note.size)


def ramp_colour(fraction: float, ramp: str) -> QColor:
    """One stop of a named ramp, as the legend draws it."""
    f = min(max(float(fraction), 0.0), 1.0)
    if ramp == "potential":
        # Red at the acidic end, white in the middle, blue at the basic end:
        # the convention of every electrostatic surface since GRASP.
        if f < 0.5:
            t = f / 0.5
            return QColor(255, int(60 + 195 * t), int(50 + 205 * t))
        t = (f - 0.5) / 0.5
        return QColor(int(255 - 205 * t), int(255 - 195 * t), 255)
    grey = int(255 * f)
    return QColor(grey, grey, grey)


def _draw_colour_bar(painter, note, halo, size: tuple) -> None:
    length, thickness = note.length, note.thickness
    x, y = _corner_origin(note, size[0], size[1], (length, thickness + 18))
    top = y - thickness
    for i in range(int(length)):
        painter.setPen(QPen(ramp_colour(i / max(length - 1, 1), note.ramp), 1))
        painter.drawLine(int(x + i), int(top), int(x + i), int(y))
    painter.setPen(QPen(_qcolour(note.colour), 1.0))
    painter.drawRect(QRectF(x, top, length, thickness))
    ink = _qcolour(note.colour)
    _text(painter, x - 4, y + 14, f"{note.lo:g}", ink, halo, size=note.size)
    _text(painter, x + length - 18, y + 14, f"{note.hi:g}", ink, halo,
          size=note.size)
    if note.units:
        _text(painter, x + length / 2 - 18, top - 4, note.units, ink, halo,
              size=note.size)


def paint_annotations(painter: QPainter, project, notes, background,
                      size: tuple) -> int:
    """Draw every annotation; returns how many were actually drawn."""
    halo = halo_for(background)
    drawn = 0
    # Text notes set out from the middle of the set need this frame's
    # camera, and each other: they are placed together, before the loop.
    texts = [n for n in notes if isinstance(n, TextNote)]
    radial = dict(zip(
        (id(n) for n in texts),
        radial_offsets([project(n.xyz) for n in texts],
                       [float(getattr(n, "radial", 0.0)) for n in texts]),
        strict=False))
    for note in notes:
        if isinstance(note, Dimension):
            _draw_dimension(painter, project, note, halo)
        elif isinstance(note, CurveNote):
            _draw_curve(painter, project, note, halo)
        elif isinstance(note, ArrowNote):
            _draw_arrow(painter, project, note, halo)
        elif isinstance(note, BoxNote):          # EllipseNote included
            _draw_box(painter, project, note, halo)
        elif isinstance(note, TextNote):
            _draw_text(painter, project, note, halo, radial.get(id(note)))
        elif isinstance(note, ScreenText):
            _draw_screen_text(painter, note, halo, size)
        elif isinstance(note, RotationNote):
            _draw_rotation(painter, note, halo, size)
        elif isinstance(note, ColourBar):
            _draw_colour_bar(painter, note, halo, size)
        else:
            continue
        drawn += 1
    return drawn
