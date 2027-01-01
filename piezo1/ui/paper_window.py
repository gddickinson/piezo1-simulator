"""The paper interpreter window: every figure of a paper, and its status here.

A separate top-level window, because it is a thing you read beside the model
rather than glance at. It lists one row per published figure with one of four
statuses, and the point of the window is that the refusals are in the same list
as the reproductions: a reader can see at once that of Saotome 2018's
twenty-four catalogued panels, eight need a density map, a particle stack or a
patch-clamp rig that this project does not have.

Selecting a figure shows what the panel published, what the viewer can put on
screen, and — for a refusal — what it would need. **Show this figure** sets the
scene up on the model and recomputes the number live. **Read it as a
walk-through** hands the paper to the ordinary tutorial machinery, so it steps
through with the same prose panel as every other tutorial.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..papers import PAPERS, STATUSES, status_counts, walk_through
from .markers import render_html
from .theme import ink, theme_events, tone

__all__ = ["PaperWindow"]

#: Row colour per status: the greens are what we can show, grey is what we
#: cannot, and the amber marks the ones that are ours rather than the paper's.
STATUS_COLOR = {
    "recreated": "good",
    "analogue": "warn",
    "explanatory": "link",
    "not_recreatable": "muted",
}
STATUS_LABEL = {
    "recreated": "rebuilt here",
    "analogue": "analogue",
    "explanatory": "added here",
    "not_recreatable": "needs data we lack",
}


class PaperWindow(QMainWindow):
    """One paper's figures, each with what this project can do about it."""

    #: ``(paper key, figure key)`` — the main window sets the scene up.
    figure_chosen = pyqtSignal(str, str)
    #: A paper's tutorial key, to hand to the tour panel.
    walk_chosen = pyqtSignal(str)
    #: A catalogued panel's key, to open the side-by-side comparison on.
    compare_chosen = pyqtSignal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Read a paper in 3-D")
        self.resize(1000, 620)

        self.chooser = QComboBox()
        for paper in PAPERS:
            self.chooser.addItem(
                f"{paper.authors.split(',')[0]} {paper.year} — {paper.journal}",
                paper.key)
        self.chooser.currentIndexChanged.connect(lambda _: self._fill())

        self.counts = QLabel()
        self.counts.setWordWrap(True)
        tone(self.counts, "muted")

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Figure", "What it shows here", "Status"])
        self.tree.setColumnWidth(0, 150)
        self.tree.setColumnWidth(1, 330)
        self.tree.currentItemChanged.connect(lambda *_: self._describe())

        self.detail = QTextBrowser()
        self.detail.setOpenExternalLinks(True)

        self.show_button = QPushButton("&Show this figure")
        self.show_button.clicked.connect(self._emit_figure)
        self.compare_button = QPushButton("&Compare with the printed panel…")
        self.compare_button.setToolTip(
            "Your own copy of the published panel beside this viewer's\n"
            "picture of the same coordinates, at the same height and the\n"
            "panel's printed proportions. Available for the figures that\n"
            "name a catalogued panel.")
        self.compare_button.clicked.connect(self._emit_compare)
        self.walk_button = QPushButton("&Read it as a walk-through")
        self.walk_button.clicked.connect(self._emit_walk)

        buttons = QHBoxLayout()
        buttons.addWidget(self.show_button)
        buttons.addWidget(self.compare_button)
        buttons.addWidget(self.walk_button)
        buttons.addStretch(1)

        split = QSplitter(Qt.Orientation.Vertical)
        top = QWidget()
        top_layout = QVBoxLayout(top)
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.addWidget(self.tree)
        split.addWidget(top)
        split.addWidget(self.detail)
        split.setSizes([360, 240])

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.chooser)
        layout.addWidget(self.counts)
        layout.addWidget(split, 1)
        layout.addLayout(buttons)
        self.setCentralWidget(central)
        self._fill()
        theme_events.changed.connect(self._fill)

    # ------------------------------------------------------------- contents

    @property
    def paper(self):
        key = self.chooser.currentData()
        return next((p for p in PAPERS if p.key == key), PAPERS[0])

    def _fill(self) -> None:
        paper = self.paper
        counts = status_counts(paper)
        self.counts.setText(
            f"<b>{paper.title}</b><br>{paper.citation}<br>"
            f"{len(paper.figures)} figures catalogued: "
            f"{counts['recreated']} rebuilt from the coordinates, "
            f"{counts['analogue']} shown as an analogue, "
            f"{counts['explanatory']} added here, "
            f"{counts['not_recreatable']} needing data this project does not "
            f"hold. {paper.note}")
        self.tree.clear()
        for figure in paper.figures:
            item = QTreeWidgetItem([figure.label, figure.title,
                                    STATUS_LABEL[figure.status]])
            item.setData(0, Qt.ItemDataRole.UserRole, figure.key)
            item.setForeground(
                2, QBrush(QColor(ink(STATUS_COLOR[figure.status]))))
            item.setToolTip(2, STATUSES[figure.status])
            self.tree.addTopLevelItem(item)
        self.tree.setCurrentItem(self.tree.topLevelItem(0))

    @property
    def figure(self):
        item = self.tree.currentItem()
        if item is None:
            return None
        return self.paper.figure(item.data(0, Qt.ItemDataRole.UserRole))

    def _describe(self) -> None:
        figure = self.figure
        if figure is None:
            self.detail.setHtml("")
            return
        colour = ink(STATUS_COLOR[figure.status])
        parts = [f"<h3 style='margin-bottom:2px'>{figure.label} — "
                 f"{figure.title}</h3>",
                 f"<p style='color:{colour}'><b>{STATUS_LABEL[figure.status]}"
                 f"</b> — {STATUSES[figure.status]}</p>",
                 f"<p><b>The published panel:</b> {figure.shows}</p>"]
        if figure.body:
            parts.append(figure.body)
        if figure.status == "not_recreatable":
            parts.append(f"<p><b>Why not:</b> {figure.reason}.</p>")
            parts.append("<p><b>It would need:</b> "
                         + "; ".join(figure.needs) + ".</p>")
        if figure.scene is not None:
            scene = figure.scene
            parts.append(f"<p><b>On screen:</b> {scene.structure}"
                         + (f", {scene.style}" if scene.style else "")
                         + (f", coloured by {scene.color_by}"
                            if scene.color_by else "") + ".</p>")
            if scene.try_this:
                parts.append(f"<p><b>Try this:</b> {scene.try_this}</p>")
        self.detail.setHtml(render_html("".join(parts)))
        self.show_button.setEnabled(figure.scene is not None)
        self.compare_button.setEnabled(bool(getattr(figure, "panel", "")))

    # -------------------------------------------------------------- actions

    def _emit_figure(self) -> None:
        figure = self.figure
        if figure is not None and figure.scene is not None:
            self.figure_chosen.emit(self.paper.key, figure.key)

    def _emit_compare(self) -> None:
        figure = self.figure
        key = str(getattr(figure, "panel", "") or "")
        if key:
            self.compare_chosen.emit(key)

    def _emit_walk(self) -> None:
        if walk_through(self.paper):
            self.walk_chosen.emit(f"paper:{self.paper.key}")
