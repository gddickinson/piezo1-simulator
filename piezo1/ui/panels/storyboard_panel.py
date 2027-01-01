"""Saving views in an order, and exporting them as one captioned movie.

The viewer can already write a single image and a single morph animation. What
it could not do is the thing a talk, a figure legend or a teaching sequence is
made of: several views, in an order the reader chose, each with the sentence
that says what is being looked at.

A row in this list is a whole saved view — structure, style, colouring, what is
drawn, camera, selection — not a picture, so reordering the list costs nothing
and the movie can be re-rendered at any size. What a row is *not* is a
measurement: the caption is the reader's own prose and no analysis writes into
it, which is the same separation :mod:`piezo1.io.project_file` makes in the file
it saves.

The summary line under the list states what the movie will be: how many frames,
how many of them are interpolated camera moves, and how many cuts. Interpolated
frames are labelled on the frame itself by
:mod:`piezo1.render.storyboard_movie`, and a change of structure is a cut rather
than a move, because nothing lies between two different sets of coordinates.
"""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QLineEdit,
                             QListWidget, QPushButton, QVBoxLayout, QWidget)

from ..theme import tone

__all__ = ["StoryboardPanel"]


class StoryboardPanel(QWidget):
    """The list of saved views, its ordering controls and the exports."""

    add_requested = pyqtSignal(str, bool)      # caption, open on a title card
    move_requested = pyqtSignal(int, int)      # index, -1 up or +1 down
    remove_requested = pyqtSignal(int)
    restore_requested = pyqtSignal(int)
    export_requested = pyqtSignal()
    save_requested = pyqtSignal()
    load_requested = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        box = QVBoxLayout(self)
        box.setContentsMargins(8, 4, 8, 8)

        self.caption_edit = QLineEdit()
        self.caption_edit.setPlaceholderText(
            "What this view shows — the caption on its frames")
        self.caption_edit.setToolTip(
            "Burned into every frame of this view. Your own words: no "
            "analysis writes into a caption,\nand nothing in it is read as a "
            "measurement.")
        box.addWidget(self.caption_edit)

        self.title_card_check = QCheckBox("Open this view on a title card")
        self.title_card_check.setToolTip(
            "Show the caption alone on a dark card before the view appears, "
            "instead of as a strip over it.\nA title card also makes the "
            "transition into this view a cut rather than a camera move.")
        box.addWidget(self.title_card_check)

        self.add_button = QPushButton("Save this view")
        self.add_button.setToolTip(
            "Add what is on screen now — structure, style, colouring, what is "
            "drawn, camera, selection —\nto the end of the storyboard, with "
            "the caption above.")
        self.add_button.clicked.connect(
            lambda: self.add_requested.emit(
                self.caption_edit.text(),
                self.title_card_check.isChecked()))
        box.addWidget(self.add_button)

        self.list = QListWidget()
        self.list.setToolTip(
            "The views in the order they will be shown. Select one to move "
            "it, remove it, or put the viewer back into it.")
        self.list.itemDoubleClicked.connect(
            lambda _item: self.restore_requested.emit(self.list.currentRow()))
        box.addWidget(self.list, 1)

        order = QHBoxLayout()
        self.up_button = QPushButton("Move up")
        self.up_button.setToolTip("Show the selected view earlier.")
        self.up_button.clicked.connect(
            lambda: self.move_requested.emit(self.list.currentRow(), -1))
        order.addWidget(self.up_button)
        self.down_button = QPushButton("Move down")
        self.down_button.setToolTip("Show the selected view later.")
        self.down_button.clicked.connect(
            lambda: self.move_requested.emit(self.list.currentRow(), 1))
        order.addWidget(self.down_button)
        box.addLayout(order)

        actions = QHBoxLayout()
        self.restore_button = QPushButton("Go to this view")
        self.restore_button.setToolTip(
            "Put the viewer back into the selected view: its structure, "
            "style, colouring and camera.")
        self.restore_button.clicked.connect(
            lambda: self.restore_requested.emit(self.list.currentRow()))
        actions.addWidget(self.restore_button)
        self.remove_button = QPushButton("Remove")
        self.remove_button.setToolTip("Drop the selected view.")
        self.remove_button.clicked.connect(
            lambda: self.remove_requested.emit(self.list.currentRow()))
        actions.addWidget(self.remove_button)
        box.addLayout(actions)

        self.summary = QLabel("no views saved")
        self.summary.setWordWrap(True)
        tone(self.summary, "muted", "font-size:11px;")
        box.addWidget(self.summary)

        files = QHBoxLayout()
        self.export_button = QPushButton("Export movie…")
        self.export_button.setToolTip(
            "Render the storyboard to one GIF or MP4, captions burned in.\n"
            "Frames built by interpolating the camera between two views carry "
            "INTERPOLATED CAMERA MOVE\non the frame, because an interpolation "
            "is not a trajectory.")
        self.export_button.clicked.connect(self.export_requested.emit)
        files.addWidget(self.export_button)
        self.save_button = QPushButton("Save…")
        self.save_button.setToolTip(
            "Write the storyboard to its own file. The views are sessions, "
            "not pictures, so the movie\ncan be re-rendered at any size.")
        self.save_button.clicked.connect(self.save_requested.emit)
        files.addWidget(self.save_button)
        self.load_button = QPushButton("Open…")
        self.load_button.setToolTip("Read a storyboard file back.")
        self.load_button.clicked.connect(self.load_requested.emit)
        files.addWidget(self.load_button)
        box.addLayout(files)

    # ------------------------------------------------------------- filling

    def show_storyboard(self, storyboard, selected: int = -1) -> None:
        """Redraw the list and the summary from the storyboard itself."""
        self.list.clear()
        for index, view in enumerate(storyboard.views):
            kind = storyboard.transition_kind(index)
            mark = {"cut": "cut", "interpolated": "move"}[kind]
            self.list.addItem(f"{index + 1}. [{mark}] {view.describe()}")
        if 0 <= selected < self.list.count():
            self.list.setCurrentRow(selected)
        self.summary.setText(
            storyboard.summary() if storyboard.views else "no views saved")

    def caption(self) -> str:
        return self.caption_edit.text()

    def set_caption(self, text: str) -> None:
        self.caption_edit.setText(text)
