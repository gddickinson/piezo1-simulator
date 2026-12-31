"""The reader's own copy of a published figure, over the viewport.

The point is to let a reader check a recreation against the panel it came
from. Nothing is bundled with this application: a published figure is the
publisher's, and this repository is public. The reader opens their own
copy, and only the path is remembered — the pixels are never written
anywhere by this class.

Deliberately dumb: no automatic registration, no feature matching. A
reader's eye is better at matching a projection than anything we would
write, and a fit that is subtly wrong is worse than none at all.
"""

from __future__ import annotations

from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QPainter, QPixmap, QTransform
from PyQt6.QtWidgets import QWidget

__all__ = ["ReferenceOverlay"]


class ReferenceOverlay(QWidget):
    """A translucent image laid over its parent, movable and scalable."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents,
                          True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        if parent is not None:
            self.setGeometry(parent.rect())
        self._pixmap: QPixmap | None = None
        self.loaded_path = ""
        self.opacity = 0.5
        self.scale = 1.0
        self.flipped = False
        self._offset = [0, 0]

    # -------------------------------------------------------------- loading

    def load(self, path: str) -> bool:
        """Show this image file. ``False`` when it cannot be read.

        The file is read, never copied: the reader's figure stays where
        the reader keeps it.
        """
        pixmap = QPixmap(str(path))
        if pixmap.isNull():
            return False
        self._pixmap = pixmap
        self.loaded_path = str(path)
        self._offset = [0, 0]
        self.update()
        return True

    def clear(self) -> None:
        self._pixmap = None
        self.loaded_path = ""
        self._offset = [0, 0]
        self.update()

    # ------------------------------------------------------------- controls

    def set_opacity(self, value: float) -> None:
        self.opacity = min(1.0, max(0.0, float(value)))
        self.update()

    def set_scale(self, value: float) -> None:
        self.scale = max(0.05, float(value))
        self.update()

    def nudge(self, dx: int, dy: int) -> None:
        self._offset[0] += int(dx)
        self._offset[1] += int(dy)
        self.update()

    def flip(self) -> None:
        """Mirror left to right, for a panel printed the other way round."""
        self.flipped = not self.flipped
        self.update()

    # ------------------------------------------------------------- geometry

    def fitted_rect(self) -> QRect:
        """Where the image sits, letterboxed inside this widget.

        Keeping the aspect ratio is what stops a tall multi-panel page
        being squashed into a wide viewport, which would make every
        comparison drawn from it wrong.
        """
        if self._pixmap is None or self._pixmap.isNull():
            return QRect()
        own_w, own_h = max(self.width(), 1), max(self.height(), 1)
        img_w = max(self._pixmap.width(), 1)
        img_h = max(self._pixmap.height(), 1)
        ratio = min(own_w / img_w, own_h / img_h) * self.scale
        width = max(1, int(round(img_w * ratio)))
        height = max(1, int(round(img_h * ratio)))
        left = (own_w - width) // 2 + self._offset[0]
        top = (own_h - height) // 2 + self._offset[1]
        return QRect(left, top, width, height)

    # ------------------------------------------------------------- painting

    def shown_pixmap(self) -> QPixmap | None:
        """The image as it will be drawn, mirrored when flipped."""
        if self._pixmap is None or self._pixmap.isNull():
            return None
        if not self.flipped:
            return self._pixmap
        return self._pixmap.transformed(QTransform().scale(-1.0, 1.0),
                                        Qt.TransformationMode.SmoothTransformation)

    def rendered(self) -> QPixmap:
        """Just the image at its fitted rect, for tests and for export."""
        rect = self.fitted_rect()
        out = QPixmap(max(rect.width(), 1), max(rect.height(), 1))
        out.fill(Qt.GlobalColor.transparent)
        pixmap = self.shown_pixmap()
        if pixmap is None:
            return out
        painter = QPainter(out)
        painter.drawPixmap(out.rect(), pixmap)
        painter.end()
        return out

    def paintEvent(self, _event) -> None:
        pixmap = self.shown_pixmap()
        if pixmap is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform,
                              True)
        painter.setOpacity(self.opacity)
        painter.drawPixmap(self.fitted_rect(), pixmap)
        painter.end()
