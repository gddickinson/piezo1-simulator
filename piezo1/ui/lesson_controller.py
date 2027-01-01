"""Teaching a lesson: play its parts, in order, in the main window.

The builder owns the list; this owns what happens when it runs. Each kind of
part has one way of being taught, and each is the same route the reader would
take through the menus — a tutorial through the Learn panel, an investigation
through its worksheet window, a glossary term through the glossary. Nothing
here computes or renders anything of its own.

The lesson advances on a press, not a timer. A teacher talking over a part
should never be interrupted by the application deciding the part is finished.
"""

from __future__ import annotations

from ..lessons import LessonError, resolve

__all__ = ["LessonController"]


class LessonController:
    """Opens the builder, and teaches the lesson it holds."""

    def __init__(self, window) -> None:
        self.win = window
        self.builder = None
        self.lesson = None
        self.at = -1

    # ------------------------------------------------------------ opening

    def build(self) -> None:
        """Open the builder. The one menu entry."""
        from .lesson_builder import LessonBuilderWindow

        if self.builder is None:
            self.builder = LessonBuilderWindow(self, self.win)
        self.builder.show()
        self.builder.raise_()

    def open_file(self, path) -> bool:
        """Open a lesson file into the builder, refusing it whole if stale."""
        from ..lessons import load_lesson

        try:
            lesson = load_lesson(path)
        except LessonError as exc:
            self.win._set_status(str(exc))
            return False
        self.build()
        self.builder.lesson = lesson
        self.builder.title.setText(lesson.title)
        self.builder.audience.setText(lesson.audience)
        self.builder.author.setText(lesson.author)
        self.builder._refresh(select=0)
        return True

    # ----------------------------------------------------------- teaching

    def run(self, lesson, at: int = 0) -> None:
        """Start teaching, at the chosen part or the first."""
        self.lesson = lesson
        self.at = max(0, at)
        self.teach(self.at)

    def teach(self, index: int) -> str:
        """Put one part up. Returns what was done, for the status line."""
        if self.lesson is None or not (0 <= index < len(self.lesson.items)):
            return "that part is not in this lesson"
        self.at = index
        item = self.lesson.items[index]
        try:
            found = resolve(item)
        except LessonError as exc:
            said = f"part {index + 1} is missing: {exc}"
            self.win._set_status(said)
            return said
        said = self._put_up(item, found)
        where = f"lesson part {index + 1} of {len(self.lesson.items)}"
        self.win._set_status(f"{where}: {said}")
        return said

    def next_part(self) -> str:
        return self.teach(self.at + 1)

    def _put_up(self, item, found) -> str:
        win = self.win
        if item.kind == "note":
            first = item.note.strip().splitlines()[0] if item.note else ""
            return f"your note — {first}" if first else "your note (empty)"
        if item.kind == "tutorial":
            win._start_tour(found.key)
            return f"tutorial “{found.title}”"
        if item.kind == "chapter":
            tutorial_key = item.ref.partition("/")[0]
            win._start_tour(tutorial_key)
            keys = [s.key for s in win.tour_panel.tutorial.steps]
            if found.key in keys:
                win.tour_panel.steps.setCurrentRow(keys.index(found.key))
            return f"chapter “{found.title}”"
        if item.kind == "investigation":
            win.investigation.open(found.key)
            return f"investigation “{found.question}”"
        if item.kind == "glossary":
            win._show_glossary(found.word)
            return f"glossary: {found.word}"
        return f"nothing this build can teach: {item.kind}"
