"""The published panel and the rebuild, side by side, at the same height.

Why side by side rather than a note claiming a match: a reader can see in one
look what a sentence takes a paragraph to qualify. Where the rebuild differs —
a protomer turned the other way, a mark the paper drew by hand, density this
project does not hold — the difference is visible, and the fidelity line under
the pictures says which differences are expected.

The published image is cut from the reader's own PDF by
:mod:`piezo1.ui.panel_extract` and lives under the git-ignored reference tree.
None is shipped, and with none extracted this window says so and offers the
button that makes them.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QImage, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..papers.panels import all_panels, panel_image_path
from .panels_colours import rgb255
from .panels_marks import unplaced_note
from .theme import tone

__all__ = ["PanelCompareDialog", "side_by_side", "crop_to_aspect",
           "offer_comparison", "on_paper"]

#: Height both pictures are drawn at in the window. Big enough to read a
#: residue label in the published panel, small enough for two of them plus
#: the controls on a laptop screen.
PANE_HEIGHT = 420


def offer_comparison(button, figure) -> None:
    """Enable a Compare button for a printed figure; otherwise say why not."""
    printed = bool(getattr(figure, "panel", ""))
    button.setEnabled(printed)
    button.setToolTip(
        "Your own copy of the published panel beside this viewer's\n"
        "picture, at the same height and the panel's printed proportions."
        if printed else
        "There is no printed panel catalogued for this entry, so there is\n"
        "nothing to set beside it.")


def crop_to_aspect(image, aspect: float):
    """The middle of `image` at the published panel's width-to-height ratio.

    The recipe frames the camera at that ratio, so cropping to it shows the
    field the panel shows. A viewport narrower than the panel cannot be
    cropped into a wider one without losing the sides, so this crops the
    other way — it takes height off — and what is missing is the width the
    window does not have. Widening the window fixes it.
    """
    if image is None or image.isNull() or aspect <= 0:
        return image
    width, height = image.width(), image.height()
    if width / max(height, 1) > aspect:
        keep = int(round(height * aspect))
        return image.copy((width - keep) // 2, 0, keep, height)
    keep = int(round(width / aspect))
    return image.copy(0, (height - keep) // 2, width, keep)


def on_paper(image: QImage) -> QImage:
    """The crop on white, as it was printed.

    Qt renders a PDF page with nothing where no ink is, so a plot's black
    axes and lettering were drawn straight onto this window's dark ground.
    """
    out = QImage(image.size(), QImage.Format.Format_RGB32)
    out.fill(Qt.GlobalColor.white)
    painter = QPainter(out)
    painter.drawImage(0, 0, image)
    painter.end()
    return out


def side_by_side(left: QImage, right: QImage, height: int = PANE_HEIGHT,
                 gap: int = 12, background=Qt.GlobalColor.white) -> QImage:
    """One image of the two, scaled to a common height — what Save writes."""
    pair = []
    for image in (left, right):
        if image is None or image.isNull():
            continue
        pair.append(image.scaledToHeight(
            int(height), Qt.TransformationMode.SmoothTransformation))
    if not pair:
        return QImage()
    width = sum(i.width() for i in pair) + gap * (len(pair) - 1)
    out = QImage(width, int(height), QImage.Format.Format_RGB888)
    out.fill(background)
    painter = QPainter(out)
    x = 0
    for image in pair:
        painter.drawImage(x, 0, image)
        x += image.width() + gap
    painter.end()
    return out


class _Pane(QFrame):
    """One captioned picture with an optional coloured border."""

    def __init__(self, caption: str, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.title = QLabel(caption)
        tone(self.title, "muted", "font-size:11px;")
        layout.addWidget(self.title)
        self.view = QLabel()
        self.view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.view.setMinimumSize(320, PANE_HEIGHT)
        self.view.setWordWrap(True)
        self._source = QPixmap()
        layout.addWidget(self.view, 1)

    def set_image(self, image) -> None:
        if image is None or (hasattr(image, "isNull") and image.isNull()):
            return
        pixmap = (image if isinstance(image, QPixmap)
                  else QPixmap.fromImage(image))
        # A grab on a high-density screen carries that density, and was drawn
        # at half the height of the published panel beside it.
        pixmap.setDevicePixelRatio(1.0)
        self._source = pixmap
        self._fit()

    def _fit(self) -> None:
        """The picture at the pane's height, or its width if that is less."""
        if self._source.isNull():
            return
        density = self.devicePixelRatioF()
        scaled = self._source.scaled(
            int(self.view.width() * density), int(PANE_HEIGHT * density),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation)
        scaled.setDevicePixelRatio(density)
        self.view.setPixmap(scaled)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._fit()

    def set_message(self, text: str) -> None:
        self._source = QPixmap()
        self.view.setPixmap(QPixmap())
        self.view.setText(text)

    def set_border(self, colour: str) -> None:
        """The colour of this panel's box in its figure's overview panel."""
        if not colour:
            self.view.setStyleSheet("")
            return
        r, g, b = rgb255(colour)
        self.view.setStyleSheet(
            f"border: 3px solid rgb({r},{g},{b});")


class PanelCompareDialog(QWidget):
    """Pick a panel, set the viewer up for it, and compare the two."""

    def __init__(self, win, parent=None) -> None:
        super().__init__(parent or win, Qt.WindowType.Window)
        self.win = win
        self.setWindowTitle("Compare with the published panel")
        self.resize(1180, 640)

        layout = QVBoxLayout(self)
        intro = QLabel(
            "The published panel on the left, this viewer on the right, at "
            "the same height. Setting the viewer up points the camera down "
            "the panel's own view, frames it on the residues the panel is "
            "about, and adds the colours, sticks and labels it carries.")
        intro.setWordWrap(True)
        tone(intro, "muted", "font-size:11px;")
        layout.addWidget(intro)

        self.panels = [p for p in all_panels()]
        row = QHBoxLayout()
        self.chooser = QComboBox()
        for panel in self.panels:
            mark = "" if panel.buildable else "   (not rebuilt here)"
            self.chooser.addItem(f"{panel.label} — {panel.shows[:60]}…{mark}")
        self.chooser.currentIndexChanged.connect(self._panel_changed)
        row.addWidget(self.chooser, 1)
        self.apply_button = QPushButton("Set the viewer up for this panel")
        self.apply_button.clicked.connect(self.apply_selected)
        row.addWidget(self.apply_button)
        self.refresh_button = QPushButton("Refresh my picture")
        self.refresh_button.clicked.connect(self.refresh_live)
        row.addWidget(self.refresh_button)
        layout.addLayout(row)

        panes = QHBoxLayout()
        self.published = _Pane("The paper")
        self.live = _Pane("This viewer")
        panes.addWidget(self.published, 1)
        panes.addWidget(self.live, 1)
        layout.addLayout(panes, 1)

        self.note = QLabel()
        self.note.setWordWrap(True)
        tone(self.note, "soft", "font-size:11px;")
        layout.addWidget(self.note)

        actions = QHBoxLayout()
        self.extract_button = QPushButton("Extract panels from a PDF…")
        self.extract_button.setToolTip(
            "Cut every catalogued panel out of your own copy of the paper. "
            "The images stay on this machine, under ref/, and are never "
            "committed or shared by this project.")
        self.extract_button.clicked.connect(self.extract)
        actions.addWidget(self.extract_button)
        self.save_button = QPushButton("Save the pair…")
        self.save_button.clicked.connect(self.save_pair)
        actions.addWidget(self.save_button)
        self.restore_button = QPushButton("Put my view back")
        self.restore_button.clicked.connect(self.restore)
        actions.addWidget(self.restore_button)
        actions.addStretch(1)
        layout.addLayout(actions)

        self._panel_changed(0)

    # ------------------------------------------------------------ the panel

    def selected(self):
        row = self.chooser.currentIndex()
        return self.panels[row] if 0 <= row < len(self.panels) else None

    def _panel_changed(self, _row: int) -> None:
        panel = self.selected()
        if panel is None:
            return
        self._show_published(panel)
        self.live.set_border(panel.recipe.border if panel.recipe else "")
        self.apply_button.setEnabled(panel.buildable)
        self.note.setText(panel.fidelity if panel.buildable
                          else f"Not rebuilt here: {panel.reason}.")
        if not panel.buildable:
            self.live.set_message(f"Nothing to show here: {panel.reason}.")

    def _show_published(self, panel) -> None:
        path = panel_image_path(panel)
        if not path.exists():
            self.published.set_message(
                "No image for this panel yet.\n\n"
                "Press “Extract panels from a PDF…” and choose your own copy "
                "of the paper. The panels are cut out on this machine and "
                "kept under ref/, which this project never commits.")
            return
        image = QImage(str(path))
        if image.isNull():
            self.published.set_message(f"Could not read {path.name}")
            return
        self.published.set_image(on_paper(image))

    def show_panel(self, key: str, setup: bool = True) -> bool:
        """Open on this panel, setting the viewer up for it. True if it is
        in the catalogue.

        How the paper window hands a figure over: the reader is already
        looking at that figure, so the comparison opens on it rather than
        on whatever was chosen last.
        """
        index = next((i for i, panel in enumerate(self.panels)
                      if panel.key == key), -1)
        if index < 0:
            return False
        self.chooser.setCurrentIndex(index)
        self._panel_changed(index)
        if setup and self.panels[index].buildable:
            self.apply_selected()
        elif self.panels[index].buildable:
            self.refresh_live()
        return True

    # ------------------------------------------------------------- actions

    def apply_selected(self) -> None:
        panel = self.selected()
        if panel is None:
            return
        message = self.win.panel_setup.apply(panel)
        self.win._set_status(message)
        self.refresh_live()
        # Again once the window has painted, so the pane cannot hold a
        # picture taken while the new entry was still being drawn.
        QTimer.singleShot(0, self.refresh_live)
        # The pore profile is computed on a worker thread, as every
        # calculation in this application is, so a panel that shows the pore
        # surface is not finished drawing when apply() returns. Rather than
        # block the interface, the picture is taken again once it has had
        # time to land; the Refresh button covers a slow machine.
        if panel.recipe is not None and panel.recipe.surface == "pore":
            QTimer.singleShot(2500, self.refresh_live)
        extra = unplaced_note(panel.recipe) if panel.recipe else ""
        self.note.setText(f"{panel.fidelity} {extra}".strip())

    def viewport_image(self) -> QImage:
        """The viewport as the reader sees it now, overlays included.

        ``repaint()`` first, and not ``update()``: setting a panel up
        schedules a redraw and returns, so grabbing in the same turn of
        the event loop hands back the picture from *before* the panel —
        which is what the comparison showed while the window itself
        showed the new one.
        """
        viewport = self.win.viewport
        QApplication.processEvents()
        viewport.repaint()
        return viewport.grab().toImage()

    def refresh_live(self) -> None:
        """Put the viewport's picture in the right-hand pane."""
        panel = self.selected()
        image = self.viewport_image()
        if panel is not None:
            image = crop_to_aspect(image, panel.crop.aspect)
        self.live.set_image(image)

    def restore(self) -> None:
        self.win.panel_setup.restore()
        self.refresh_live()
        self.note.setText("Your own view is back.")

    def save_pair(self) -> None:
        panel = self.selected()
        if panel is None:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save the comparison", f"{panel.key}-comparison.png",
            "PNG image (*.png)")
        if not path:
            return
        left = QImage(str(panel_image_path(panel)))
        right = crop_to_aspect(self.viewport_image(), panel.crop.aspect)
        pair = side_by_side(left, right)
        ok = not pair.isNull() and pair.save(path)
        self.note.setText(f"Saved {path}" if ok
                          else f"Could not write {path}")

    def extract(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Your copy of the paper", "", "PDF (*.pdf);;All files (*)")
        if not path:
            return
        from .panel_extract import ExtractionError, extract_panels
        panel = self.selected()
        paper = panel.paper if panel is not None else ""
        try:
            written = extract_panels(path, paper)
        except ExtractionError as exc:
            self.note.setText(str(exc))
            return
        self.note.setText(
            f"{len(written)} panels cut out of {path.rsplit('/', 1)[-1]} "
            f"into {written[0].parent}. They stay on this machine.")
        self._panel_changed(self.chooser.currentIndex())
