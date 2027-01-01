"""Assemble a lesson from what this viewer already has, then run or print it.

Left: everything a lesson may point at, read from the registries when the
window opens — every tutorial, every chapter of every tutorial, every guided
investigation, every glossary term. Right: the lesson, in teaching order, each
part carrying the teacher's own note and their estimate in minutes.

**Run it** plays the lesson part by part in the main window: a tutorial starts
in the Learn panel, a chapter jumps to that one step, an investigation opens
its worksheet, a glossary term opens the glossary at that word. Nothing is
copied into the lesson file, so a lesson taught next year teaches next year's
numbers.
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                             QListWidget, QListWidgetItem, QMessageBox,
                             QPlainTextEdit, QPushButton, QSpinBox,
                             QVBoxLayout, QWidget)

from ..lessons import (Item, Lesson, LessonError, available_items, handout,
                       label_for, load_lesson, save_lesson)
from .theme import tone

__all__ = ["LessonBuilderWindow"]


class LessonBuilderWindow(QWidget):
    """Build, save, open, print and run a lesson."""

    def __init__(self, controller, parent=None) -> None:
        super().__init__(parent, Qt.WindowType.Window)
        self.controller = controller
        self.lesson = Lesson()
        self.setWindowTitle("Build a lesson")
        self.resize(1020, 660)

        layout = QVBoxLayout(self)
        head = QLabel(
            "A lesson is an order over what this viewer already has. It "
            "holds <b>references, not content</b>: when it runs, every "
            "number is measured again on the build it runs on, so a lesson "
            "cannot teach a stale figure.")
        head.setWordWrap(True)
        layout.addWidget(head)

        details = QHBoxLayout()
        self.title = QLineEdit(self.lesson.title)
        self.title.setPlaceholderText("What the lesson is called")
        self.audience = QLineEdit()
        self.audience.setPlaceholderText("Who it is for")
        self.author = QLineEdit()
        self.author.setPlaceholderText("Who wrote it")
        for label, field in (("Title", self.title), ("For", self.audience),
                             ("By", self.author)):
            details.addWidget(QLabel(label))
            details.addWidget(field, 1)
        layout.addLayout(details)

        columns = QHBoxLayout()
        left = QVBoxLayout()
        left.addWidget(QLabel("Everything this build holds"))
        self.available = QListWidget()
        for kind, ref, label in available_items():
            entry = QListWidgetItem(label)
            entry.setData(Qt.ItemDataRole.UserRole, (kind, ref))
            self.available.addItem(entry)
        left.addWidget(self.available, 1)
        columns.addLayout(left, 1)

        middle = QVBoxLayout()
        middle.addStretch(1)
        self.add = QPushButton("Add →")
        self.add.clicked.connect(self._add)
        middle.addWidget(self.add)
        self.add_note = QPushButton("Add a note")
        self.add_note.setToolTip("A part that is your own words, not ours.")
        self.add_note.clicked.connect(self._add_note)
        middle.addWidget(self.add_note)
        self.up = QPushButton("Move up")
        self.up.clicked.connect(lambda: self._move(-1))
        middle.addWidget(self.up)
        self.down = QPushButton("Move down")
        self.down.clicked.connect(lambda: self._move(1))
        middle.addWidget(self.down)
        self.remove = QPushButton("Remove")
        self.remove.clicked.connect(self._remove)
        middle.addWidget(self.remove)
        middle.addStretch(1)
        columns.addLayout(middle)

        right = QVBoxLayout()
        right.addWidget(QLabel("The lesson, in teaching order"))
        self.order = QListWidget()
        self.order.currentRowChanged.connect(self._show_note)
        right.addWidget(self.order, 1)
        right.addWidget(QLabel("Your note on this part"))
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText(
            "What to say, what to watch for, what to ask them. Yours — this "
            "application never writes here.")
        self.note.setMaximumHeight(90)
        self.note.textChanged.connect(self._note_changed)
        right.addWidget(self.note)
        minutes = QHBoxLayout()
        minutes.addWidget(QLabel("Minutes for this part"))
        self.minutes = QSpinBox()
        self.minutes.setRange(0, 240)
        self.minutes.valueChanged.connect(self._minutes_changed)
        minutes.addWidget(self.minutes)
        minutes.addStretch(1)
        right.addLayout(minutes)
        columns.addLayout(right, 1)
        layout.addLayout(columns, 1)

        buttons = QHBoxLayout()
        for label, slot, tip in (
                ("Run the lesson", self._run,
                 "Plays each part in the main window, in order."),
                ("Save the lesson…", self._save,
                 "One small JSON file holding references, not content."),
                ("Open a lesson…", self._open,
                 "Refuses the whole file rather than opening it with gaps."),
                ("Print the handout…", self._handout,
                 "Markdown: the order, your notes, and each part's steps.")):
            button = QPushButton(label)
            button.setToolTip(tip)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        buttons.addStretch(1)
        layout.addLayout(buttons)

        self.status = QLabel("")
        tone(self.status, "muted")
        layout.addWidget(self.status)
        self._refresh()

    # ------------------------------------------------------------ editing

    def _add(self) -> None:
        chosen = self.available.currentItem()
        if chosen is None:
            self.status.setText("pick something on the left first")
            return
        kind, ref = chosen.data(Qt.ItemDataRole.UserRole)
        self.lesson.items.append(Item(kind=kind, ref=ref))
        self._refresh(select=len(self.lesson.items) - 1)

    def _add_note(self) -> None:
        self.lesson.items.append(Item(kind="note", note=""))
        self._refresh(select=len(self.lesson.items) - 1)
        self.note.setFocus()

    def _remove(self) -> None:
        row = self.order.currentRow()
        if 0 <= row < len(self.lesson.items):
            self.lesson.items.pop(row)
            self._refresh(select=min(row, len(self.lesson.items) - 1))

    def _move(self, by: int) -> None:
        row = self.order.currentRow()
        target = row + by
        if 0 <= row < len(self.lesson.items) and 0 <= target < len(
                self.lesson.items):
            items = self.lesson.items
            items[row], items[target] = items[target], items[row]
            self._refresh(select=target)

    def _current(self) -> Item | None:
        row = self.order.currentRow()
        if 0 <= row < len(self.lesson.items):
            return self.lesson.items[row]
        return None

    def _replace_current(self, **changes) -> None:
        row = self.order.currentRow()
        item = self._current()
        if item is None:
            return
        self.lesson.items[row] = Item(
            kind=changes.get("kind", item.kind),
            ref=changes.get("ref", item.ref),
            note=changes.get("note", item.note),
            minutes=changes.get("minutes", item.minutes))

    def _note_changed(self) -> None:
        if self._current() is not None:
            self._replace_current(note=self.note.toPlainText())
            row = self.order.currentRow()
            if self.lesson.items[row].kind == "note":
                self.order.item(row).setText(
                    label_for(self.lesson.items[row]))

    def _minutes_changed(self, value: int) -> None:
        if self._current() is not None:
            self._replace_current(minutes=int(value))
            self._stamp()

    def _show_note(self, row: int) -> None:
        item = self._current()
        self.note.blockSignals(True)
        self.minutes.blockSignals(True)
        self.note.setPlainText(item.note if item else "")
        self.minutes.setValue(item.minutes if item else 0)
        self.note.blockSignals(False)
        self.minutes.blockSignals(False)

    def _refresh(self, select: int = -1) -> None:
        self.order.blockSignals(True)
        self.order.clear()
        for item in self.lesson.items:
            self.order.addItem(label_for(item))
        self.order.blockSignals(False)
        if 0 <= select < len(self.lesson.items):
            self.order.setCurrentRow(select)
        self._show_note(self.order.currentRow())
        self._stamp()

    def _stamp(self) -> None:
        self._read_details()
        self.status.setText(
            f"{len(self.lesson.items)} parts, {self.lesson.minutes} minutes "
            f"planned. Saved lessons hold references only, so this one will "
            f"teach whatever the build it opens on measures.")

    def _read_details(self) -> None:
        self.lesson.title = self.title.text().strip() or "Untitled lesson"
        self.lesson.audience = self.audience.text().strip()
        self.lesson.author = self.author.text().strip()

    # -------------------------------------------------------------- files

    def _save(self) -> None:
        self._read_details()
        path, _ = QFileDialog.getSaveFileName(
            self, "Save the lesson", "lesson.json", "Lesson (*.json)")
        if not path:
            return
        save_lesson(path, self.lesson)
        self.status.setText(f"written: {path}")

    def _open(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open a lesson", "", "Lesson (*.json)")
        if not path:
            return
        try:
            self.lesson = load_lesson(path)
        except LessonError as exc:
            QMessageBox.warning(self, "That lesson was not opened", str(exc))
            self.status.setText("nothing was loaded; the lesson on screen is "
                                "unchanged")
            return
        self.title.setText(self.lesson.title)
        self.audience.setText(self.lesson.audience)
        self.author.setText(self.lesson.author)
        self._refresh(select=0)
        self.status.setText(f"opened: {path}")

    def _handout(self) -> None:
        self._read_details()
        path, _ = QFileDialog.getSaveFileName(
            self, "Save the handout", "handout.md", "Markdown (*.md)")
        if not path:
            return
        with open(path, "w", encoding="utf-8") as output:
            output.write(handout(self.lesson))
        self.status.setText(f"written: {path}")

    # ---------------------------------------------------------- teaching

    def _run(self) -> None:
        self._read_details()
        if not self.lesson.items:
            self.status.setText("the lesson is empty")
            return
        self.controller.run(self.lesson, self.order.currentRow())
