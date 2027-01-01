"""The tutorials panel, driving the real application rather than describing it.

Each step sets up the view and then triggers the *same* analysis the Analysis
and Physics panels use, so the number it reports is the number the application
computes. Nothing is narrated from a literal — see :mod:`piezo1.tour`.

Choosing a tutorial does not start it: starting one loads a structure, and a
person reading what is on offer has not asked for that.
"""

from __future__ import annotations

from html import escape

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..local_tutorials import all_tutorials
from ..parameters import PARAMETERS
from .markers import render_html, unresolved
from .step_check import StepCheck
from .theme import ink, theme_events, tone

__all__ = ["TourPanel"]

NORMAL_PX, LARGE_PX = 13, 18


class TourPanel(QWidget):
    """Tutorial chooser, step list, prose and the live measurement."""

    step_requested = pyqtSignal(object)
    #: The reader turned close-up ghosting on or off.
    ghosting_changed = pyqtSignal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.text_px = NORMAL_PX
        self.tutorials, self.problems = all_tutorials()
        self.tutorial = self.tutorials[0]
        self._step = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)

        row = QHBoxLayout()
        self.chooser = QComboBox()
        for tutorial in self.tutorials:
            self.chooser.addItem(tutorial.title, tutorial.key)
            self.chooser.setItemData(self.chooser.count() - 1,
                                     tutorial.summary,
                                     Qt.ItemDataRole.ToolTipRole)
        # The titles are long and the panel is narrow: the full title is in
        # the list the arrow opens, and in the tooltip.
        self.chooser.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.chooser.setMinimumContentsLength(18)
        self.chooser.currentIndexChanged.connect(self._on_chosen)
        row.addWidget(self.chooser, 1)
        self.larger = QCheckBox("Larger text")
        self.larger.setToolTip("For a projector or a shared screen.")
        self.larger.toggled.connect(self._on_larger)
        row.addWidget(self.larger)

        # A close-up of three side chains says nothing about where in the
        # protein they sit. Ghosted, the whole model stays on screen faint
        # and the site keeps its place in the propeller.
        self.ghost_check = QCheckBox("Ghost the rest")
        self.ghost_check.setChecked(True)
        self.ghost_check.setToolTip(
            "On a close-up, keep the rest of the protein on screen at 25 % "
            "opacity instead of hiding it, so you can see where the site "
            "is. Off, a close-up shows the site and its neighbours alone.")
        self.ghost_check.toggled.connect(self._on_ghost)
        row.addWidget(self.ghost_check)
        layout.addLayout(row)

        self.steps = QListWidget()
        self.steps.currentRowChanged.connect(self._on_row)
        # Given a share of the panel rather than 120 px of it: a paper
        # walk-through has fourteen steps, and five visible rows with the
        # prose box scrolling under them wasted half the panel.
        self.steps.setWordWrap(True)
        self.steps.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.steps.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.steps.setMinimumHeight(90)
        layout.addWidget(self.steps, 2)

        self.body = QTextBrowser()
        self.body.setOpenExternalLinks(True)
        self.body.setMinimumHeight(140)
        layout.addWidget(self.body, 5)

        self.try_this = self._label("body", box="try")
        layout.addWidget(self.try_this)
        # The question a step may ask, below what it told the reader to try
        # and above the measurement: answering it is the last thing a reader
        # does on a step. Hidden on every step that asks nothing.
        self.check = StepCheck()
        layout.addWidget(self.check)
        self.measurement = self._label("body", box="note")
        layout.addWidget(self.measurement)
        self.sources = self._label("muted")
        layout.addWidget(self.sources)

        row = QHBoxLayout()
        self.back_button = QPushButton("← Back")
        self.back_button.clicked.connect(lambda: self._move(-1))
        row.addWidget(self.back_button)
        self.next_button = QPushButton("Start")
        self.next_button.clicked.connect(lambda: self._move(1))
        row.addWidget(self.next_button)
        layout.addLayout(row)

        self.setMinimumWidth(300)
        self.set_tutorial(self.tutorial.key)
        # The prose is HTML with its colours written in, so it is rebuilt
        # when the theme changes rather than left in the other theme's greys.
        theme_events.changed.connect(self._render)

    @staticmethod
    def _label(name: str, box: str = "") -> QLabel:
        label = QLabel("")
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.RichText)
        tone(label, name, box=box)
        label.hide()
        return label

    # ------------------------------------------------------------- navigation

    def set_tutorial(self, key: str) -> None:
        """Offer a tutorial, with no step begun."""
        tutorial = next((t for t in self.tutorials if t.key == key), None)
        if tutorial is None:
            return
        self.tutorial = tutorial
        index = self.chooser.findData(key)
        for widget in (self.chooser, self.steps):
            widget.blockSignals(True)
        self.chooser.setCurrentIndex(index)
        self.steps.clear()
        for step in tutorial.steps:
            item = QListWidgetItem(step.title)
            item.setToolTip(step.title)
            self.steps.addItem(item)
        self.steps.setCurrentRow(-1)
        for widget in (self.chooser, self.steps):
            widget.blockSignals(False)
        self._step = None
        self._render()

    def start(self) -> None:
        self.steps.setCurrentRow(-1)
        self.steps.setCurrentRow(0)

    def _on_chosen(self, index: int) -> None:
        self.set_tutorial(self.chooser.itemData(index))

    def _on_ghost(self, on: bool) -> None:
        """Tell the window, so the step that is up redraws at once."""
        self.ghosting_changed.emit(bool(on))

    def _on_larger(self, on: bool) -> None:
        self.text_px = LARGE_PX if on else NORMAL_PX
        self._render()

    def _move(self, delta: int) -> None:
        row = self.steps.currentRow() + delta
        if 0 <= row < len(self.tutorial.steps):
            self.steps.setCurrentRow(row)

    def _on_row(self, row: int) -> None:
        if not (0 <= row < len(self.tutorial.steps)):
            return
        step = self.tutorial.steps[row]
        self.show_step(step)
        self.step_requested.emit(step)

    # ---------------------------------------------------------------- drawing

    def show_step(self, step) -> None:
        """Put a step's text up. The controller fills in the measurement."""
        self._step = step
        self.check.set_step(step)
        self.set_measurement("<i>measuring…</i>" if step.run or step.measure
                             else "")
        self._render()

    def _render(self) -> None:
        row, last = self.steps.currentRow(), len(self.tutorial.steps) - 1
        self.back_button.setEnabled(row > 0)
        self.next_button.setEnabled(row < last)
        self.next_button.setText("Start" if row < 0 else "Next →")
        font = self.measurement.font()
        font.setPixelSize(self.text_px)
        for label in (self.measurement, self.try_this):
            label.setFont(font)

        step = self._step
        if step is None:
            self.body.setHtml(_style(
                f"<p><b>{self.tutorial.title}</b></p>"
                f"<p>{self.tutorial.summary}</p>"
                + "".join(f"<p><i>{escape(p)}</i></p>" for p in self.problems),
                self.text_px))
            for label in (self.try_this, self.measurement, self.sources):
                label.hide()
            self.check.hide()
            return
        # A name the pack got wrong is said plainly under the step: the pack
        # still loads and the prose still reads, but its author is told which
        # control does not exist. Only a local pack can reach this — every
        # shipped marker is checked by test_prose_markers.
        wrong = self.marker_problems(step)
        notice = "".join(
            f"<p><i>“{escape(name)}” names nothing in this viewer.</i></p>"
            for name in wrong)
        self.body.setHtml(_style(
            render_html(step.body_html()) + notice, self.text_px))
        self.try_this.setText(
            f"<b>Try this:</b> {render_html(step.try_this)}")
        self.try_this.setVisible(bool(step.try_this))
        self._show_sources(step)

    def marker_problems(self, step) -> tuple[str, ...]:
        """Control names this step gives that no feature answers to.

        A lab's own tutorial pack is user data no test can see, so a marker it
        gets wrong must not crash the panel or cause the pack to be refused:
        it renders literally and is reported here, beside the pack's other
        problems.
        """
        return tuple(dict.fromkeys(
            unresolved(step.body) + unresolved(step.try_this)))

    def _show_sources(self, step) -> None:
        parts = []
        for key in step.cites:
            try:
                parameter = PARAMETERS.get(key)
            except KeyError:
                continue
            value = f"{PARAMETERS.value(key):g}"
            unit = f" {parameter.unit}" if parameter.unit else ""
            parts.append(f"{parameter.name} {value}{unit} [{parameter.citation}]")
        self.sources.setText("Values used: " + "; ".join(parts) if parts else "")
        self.sources.setVisible(bool(parts))

    # --------------------------------------------------------------- results

    def set_measurement(self, text: str) -> None:
        # Measurement lines name controls too, so they render like the step.
        self.measurement.setText(render_html(text) if text else "")
        self.measurement.setVisible(bool(text))

    def current_step(self):
        return self._step


def _style(body: str, px: int) -> str:
    return f"""<html><head><style>
      body {{ color:{ink('body')}; font-size:{px}px; line-height:1.5; }}
      b {{ color:{ink('strong')}; }}
      i {{ color:{ink('muted')}; }}
    </style></head><body>{body}</body></html>"""
