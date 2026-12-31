"""Controls for the reader's own copy of a figure, over the viewport.

No published figure is bundled with this application: the figures are
their publishers' and this repository is public. The reader opens their
own copy, and the application reads it without copying it anywhere.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

__all__ = ["ReferencePanel"]

#: Pixels a nudge moves the image.
STEP = 8


class ReferencePanel(QWidget):
    """Open, fade, scale, move and flip a reference image."""

    def __init__(self, win, parent=None) -> None:
        super().__init__(parent)
        self._win = win

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        note = QLabel(
            "Open your own copy of a published figure and fade it over the "
            "view, then turn the model until the two line up. Export a PDF "
            "page as an image first — this reads images, not PDFs. Nothing "
            "you open is copied into the project.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#9aa3b2; font-size:11px;")
        layout.addWidget(note)

        self.open_button = QPushButton("Open an image\u2026")
        self.open_button.clicked.connect(self.choose_file)
        layout.addWidget(self.open_button)

        layout.addWidget(self._caption("Opacity"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(50)
        self.opacity_slider.valueChanged.connect(
            lambda v: self._overlay().set_opacity(v / 100.0))
        layout.addWidget(self.opacity_slider)

        layout.addWidget(self._caption("Size"))
        self.scale_slider = QSlider(Qt.Orientation.Horizontal)
        self.scale_slider.setRange(20, 300)
        self.scale_slider.setValue(100)
        self.scale_slider.valueChanged.connect(
            lambda v: self._overlay().set_scale(v / 100.0))
        layout.addWidget(self.scale_slider)

        arrows = QHBoxLayout()
        for label, dx, dy in (("\u2190", -STEP, 0), ("\u2192", STEP, 0),
                              ("\u2191", 0, -STEP), ("\u2193", 0, STEP)):
            button = QPushButton(label)
            button.setFixedWidth(34)
            button.clicked.connect(
                lambda _checked=False, x=dx, y=dy: self._overlay().nudge(x, y))
            arrows.addWidget(button)
        layout.addLayout(arrows)

        buttons = QHBoxLayout()
        self.flip_button = QPushButton("Mirror")
        self.flip_button.clicked.connect(lambda: self._overlay().flip())
        buttons.addWidget(self.flip_button)
        self.clear_button = QPushButton("Remove")
        self.clear_button.clicked.connect(self.clear)
        buttons.addWidget(self.clear_button)
        layout.addLayout(buttons)

        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color:#8a919e; font-size:11px;")
        layout.addWidget(self.status)

    @staticmethod
    def _caption(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet("color:#9aa3b2; font-size:11px;")
        return label

    def _overlay(self):
        return self._win.viewport.reference

    def choose_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open a figure image", "",
            "Images (*.png *.jpg *.jpeg *.tif *.tiff *.bmp)")
        if path:
            self.load(path)

    def load(self, path: str) -> bool:
        ok = self._overlay().load(path)
        self.status.setText(
            f"Showing {path}" if ok
            else f"Could not read {path} as an image. Export a PDF page as "
                 f"a PNG first.")
        if ok:
            self._overlay().set_opacity(self.opacity_slider.value() / 100.0)
        return ok

    def clear(self) -> None:
        self._overlay().clear()
        self.status.setText("Reference image removed.")
