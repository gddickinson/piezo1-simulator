"""The optional colour key drawn over the 3-D view.

A child of the viewport rather than a dock, so it reads as part of the picture
and costs no layout space: a quick reference you glance at and turn off again.
It is off until asked for, because the model is what the window is for.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import QWidget

from .view_key import view_key

__all__ = ["ViewKeyOverlay"]

_MARGIN = 10
_SWATCH = 11
_ROW = 16
_PAD = 8


class ViewKeyOverlay(QWidget):
    """Swatches or a ramp, painted in the corner of the viewport."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.hide()
        self._key = None
        self._max_rows = 14

    def eventFilter(self, obj, event) -> bool:
        """Stay in the corner when the viewport changes size."""
        from PyQt6.QtCore import QEvent

        if event.type() == QEvent.Type.Resize:
            self._place()
        return False

    def show_mode(self, mode, view=None, structure=None) -> None:
        """Rebuild for one colouring mode and resize to fit."""
        self._key = view_key(mode, view=view, structure=structure)
        self._resize_to_fit()
        self.update()

    def body_text(self) -> str:
        """Everything the key says, for tests and for a quick read."""
        if self._key is None:
            return ""
        parts = [self._key.title, self._key.note]
        parts += [entry.label for entry in self._key.entries]
        if self._key.ramp is not None:
            parts += [self._key.ramp.low, self._key.ramp.high]
        return " ".join(p for p in parts if p)

    # ------------------------------------------------------------- painting

    def _rows(self) -> int:
        if self._key is None:
            return 0
        if self._key.ramp is not None:
            return 2
        return min(len(self._key.entries), self._max_rows) + (
            1 if len(self._key.entries) > self._max_rows else 0)

    def _resize_to_fit(self) -> None:
        """Wide enough for the widest line, measured in the font that draws it.

        The title is painted bold, so it is measured bold: measuring it with
        the regular font clipped the last word off every long title. A ramp's
        two end labels sit on one line at opposite ends, so that line's width
        is their sum, not the wider of the two — taking the maximum made them
        overlap in the middle.
        """
        from PyQt6.QtGui import QFontMetrics

        if self._key is None:
            self.resize(120, 40)
            return
        bold = self.font()
        bold.setBold(True)
        widest = QFontMetrics(bold).horizontalAdvance(self._key.title)

        metrics = self.fontMetrics()
        for entry in self._key.entries:
            widest = max(widest,
                         metrics.horizontalAdvance(entry.label)
                         + _SWATCH + _PAD)
        if self._key.ramp is not None:
            widest = max(widest,
                         metrics.horizontalAdvance(self._key.ramp.low)
                         + metrics.horizontalAdvance(self._key.ramp.high)
                         + _PAD * 2)
        # A tenth of slack: the painted text measured a little wider than
        # QFontMetrics predicted, and a key that clips its own title is worse
        # than one a few pixels wider than it needs to be.
        width = min(int(widest * 1.1) + 2 * _PAD, 380)
        height = _PAD * 2 + _ROW + self._rows() * _ROW
        self.resize(int(width), int(height))
        self._place()

    def _place(self) -> None:
        parent = self.parentWidget()
        if parent is not None:
            # The scale bar owns the bottom-left corner; sit above it.
            from .hud import HudOverlay
            floor = max(_MARGIN, HudOverlay.bottom_left_reserved())
            self.move(_MARGIN,
                      max(0, parent.height() - self.height() - floor))

    def paintEvent(self, _event) -> None:
        if self._key is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(18, 21, 29, 215))
        painter.setPen(QPen(QColor(60, 68, 86)))
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 5, 5)

        painter.setPen(QColor(226, 232, 240))
        font = painter.font()
        font.setBold(True)
        painter.setFont(font)
        y = _PAD + _ROW - 4
        painter.drawText(_PAD, y, self._key.title)
        font.setBold(False)
        painter.setFont(font)

        if self._key.ramp is not None:
            self._paint_ramp(painter, y)
        else:
            self._paint_swatches(painter, y)
        painter.end()

    def _paint_swatches(self, painter, y) -> None:
        entries = self._key.entries[:self._max_rows]
        for entry in entries:
            y += _ROW
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor.fromRgbF(*entry.colour))
            painter.drawRect(_PAD, y - _SWATCH + 2, _SWATCH, _SWATCH)
            painter.setPen(QColor(203, 213, 225))
            painter.drawText(_PAD * 2 + _SWATCH, y, entry.label)
        if len(self._key.entries) > self._max_rows:
            y += _ROW
            painter.setPen(QColor(138, 145, 158))
            painter.drawText(
                _PAD, y,
                f"+{len(self._key.entries) - self._max_rows} more")

    def _paint_ramp(self, painter, y) -> None:
        ramp = self._key.ramp
        y += 6
        bar_width = self.width() - 2 * _PAD
        gradient = QLinearGradient(_PAD, 0, _PAD + bar_width, 0)
        n = max(len(ramp.colours) - 1, 1)
        for i, colour in enumerate(ramp.colours):
            gradient.setColorAt(i / n, QColor.fromRgbF(*colour))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawRect(_PAD, y, bar_width, _SWATCH)
        painter.setPen(QColor(203, 213, 225))
        y += _ROW + 2
        painter.drawText(_PAD, y, ramp.low)
        metrics = painter.fontMetrics()
        painter.drawText(
            self.width() - _PAD - metrics.horizontalAdvance(ramp.high), y,
            ramp.high)
