"""**A lesson**: somebody else's teaching order over this application's parts.

A tutorial is ours and fixed. A lesson is a teacher's: a named, ordered list of
things already in this viewer — a tutorial, one chapter of one, a guided
investigation, a glossary term — each with the teacher's own note about why it
is there and what to say. It saves as one small JSON file a colleague can open,
and it prints as a handout.

Three rules keep a lesson honest and safe to pass around.

**A lesson holds references, never content.** An item names a tutorial key or
an investigation key; the text, the steps and every number come from this
build at the moment the lesson runs. A file that carried its own copy of a
measurement would go stale silently, which is the same decision
:mod:`piezo1.io.project_file` makes about sessions.

**It never half-loads.** :func:`load_lesson` validates every reference against
what this build holds before returning anything, and refuses the whole file
with a sentence naming what it could not resolve. A lesson that opened with
three of its five items missing would teach a class a gap.

**Only the note is the teacher's prose.** The application writes nothing into
it and computes nothing from it.

Qt-free: the builder window is :mod:`piezo1.ui.lesson_builder`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from . import __version__

__all__ = ["Item", "Lesson", "LessonError", "KINDS", "available_items",
           "resolve", "save_lesson", "load_lesson", "handout"]

#: What an item may point at. Each kind resolves through one function below,
#: so a lesson cannot name a kind of thing this application does not have.
KINDS = ("tutorial", "chapter", "investigation", "glossary", "note")


class LessonError(Exception):
    """A lesson file this build cannot read, with the reason in the text."""


@dataclass(frozen=True)
class Item:
    """One thing in the lesson, and the teacher's own note about it."""

    kind: str
    #: Which one: a tutorial key, ``tutorial/step`` for a chapter, an
    #: investigation key, a glossary term, or "" for a note.
    ref: str = ""
    #: The teacher's words. Never written to by this application.
    note: str = ""
    #: Minutes the teacher expects to spend, 0 when they did not say.
    minutes: int = 0

    def as_dict(self) -> dict:
        return {"kind": self.kind, "ref": self.ref, "note": self.note,
                "minutes": self.minutes}


@dataclass
class Lesson:
    """A named, ordered lesson. Everything in it is a reference or a note."""

    title: str = "Untitled lesson"
    author: str = ""
    audience: str = ""
    items: list = field(default_factory=list)
    made_with: str = __version__
    made_on: str = field(default_factory=lambda: date.today().isoformat())

    @property
    def minutes(self) -> int:
        return sum(int(i.minutes) for i in self.items)

    def as_dict(self) -> dict:
        return {"format": "piezo1-lesson", "version": 1,
                "title": self.title, "author": self.author,
                "audience": self.audience, "made_with": self.made_with,
                "made_on": self.made_on,
                "items": [i.as_dict() for i in self.items]}


# ------------------------------------------------------- what can go in one

def available_items() -> list[tuple[str, str, str]]:
    """Everything a lesson may point at, as ``(kind, ref, label)``.

    Read from the registries at call time, so a lesson builder cannot offer a
    tutorial this build has dropped or miss one it has gained.
    """
    from .glossary import TERMS
    from .investigations import INVESTIGATIONS
    from .tutorials import TUTORIALS

    out: list[tuple[str, str, str]] = []
    for tutorial in TUTORIALS:
        out.append(("tutorial", tutorial.key,
                    f"{tutorial.title} ({len(tutorial.steps)} steps)"))
        for step in tutorial.steps:
            out.append(("chapter", f"{tutorial.key}/{step.key}",
                        f"    {tutorial.title}: {step.title}"))
    for investigation in INVESTIGATIONS:
        out.append(("investigation", investigation.key,
                    investigation.question))
    for term in sorted(TERMS, key=lambda t: t.word):
        out.append(("glossary", term.word, f"{term.word} — {term.plain[:60]}"))
    return out


def resolve(item: Item):
    """What this item points at, or raise :class:`LessonError` saying why not.

    A note resolves to its own text: it points at nothing, which is the point.
    """
    from .glossary import term_by_word
    from .investigations import investigation_by_key
    from .tutorials import tutorial_by_key

    if item.kind == "note":
        return item.note
    if item.kind == "tutorial":
        found = tutorial_by_key(item.ref)
        if found is None:
            raise LessonError(f"this build has no tutorial called "
                              f"{item.ref!r}")
        return found
    if item.kind == "chapter":
        key, _, step_key = item.ref.partition("/")
        tutorial = tutorial_by_key(key)
        if tutorial is None:
            raise LessonError(f"this build has no tutorial called {key!r}, "
                              f"so it has no chapter {item.ref!r}")
        step = next((s for s in tutorial.steps if s.key == step_key), None)
        if step is None:
            raise LessonError(f"{tutorial.title} has no chapter "
                              f"{step_key!r} in this build")
        return step
    if item.kind == "investigation":
        found = investigation_by_key(item.ref)
        if found is None:
            raise LessonError(f"this build has no investigation called "
                              f"{item.ref!r}")
        return found
    if item.kind == "glossary":
        term = term_by_word(item.ref)
        if term is None:
            raise LessonError(f"{item.ref!r} is not a glossary term in this "
                              f"build")
        return term
    raise LessonError(f"{item.kind!r} is not something a lesson can hold; "
                      f"this build reads {', '.join(KINDS)}")


def label_for(item: Item) -> str:
    """How the item reads in a list, with its reference intact."""
    if item.kind == "note":
        first = item.note.strip().splitlines()[0] if item.note.strip() else ""
        return f"Note — {first[:70]}" if first else "Note (empty)"
    try:
        found = resolve(item)
    except LessonError as exc:
        return f"{item.kind} {item.ref} — MISSING: {exc}"
    title = (getattr(found, "title", None) or getattr(found, "question", None)
             or getattr(found, "word", None))
    return f"{item.kind}: {title or item.ref}"


# ----------------------------------------------------------- file in, out

def save_lesson(path, lesson: Lesson) -> Path:
    """Write the lesson. Small, readable JSON somebody can diff or edit."""
    path = Path(path)
    path.write_text(json.dumps(lesson.as_dict(), indent=2) + "\n",
                    encoding="utf-8")
    return path


def load_lesson(path) -> Lesson:
    """Read a lesson, or refuse the whole file with the reason.

    Every item is resolved before anything is returned, so a lesson never
    opens with holes in it.
    """
    path = Path(path)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LessonError(f"{path.name} is not a readable JSON file: "
                          f"{exc}") from exc
    if not isinstance(raw, dict) or raw.get("format") != "piezo1-lesson":
        raise LessonError(f"{path.name} is not a PIEZO1 lesson file: it does "
                          f"not say 'format': 'piezo1-lesson'")
    if raw.get("version") != 1:
        raise LessonError(f"{path.name} is lesson format version "
                          f"{raw.get('version')!r}; this build reads 1")
    items, problems = [], []
    for n, entry in enumerate(raw.get("items", []), 1):
        if not isinstance(entry, dict) or entry.get("kind") not in KINDS:
            problems.append(f"item {n} has no kind this build reads")
            continue
        item = Item(kind=str(entry["kind"]), ref=str(entry.get("ref", "")),
                    note=str(entry.get("note", "")),
                    minutes=int(entry.get("minutes", 0) or 0))
        try:
            resolve(item)
        except LessonError as exc:
            problems.append(f"item {n}: {exc}")
            continue
        items.append(item)
    if problems:
        raise LessonError(
            f"{path.name} was written for a different build of this "
            f"application and nothing has been loaded. "
            + "; ".join(problems))
    return Lesson(title=str(raw.get("title", "Untitled lesson")),
                  author=str(raw.get("author", "")),
                  audience=str(raw.get("audience", "")),
                  items=items,
                  made_with=str(raw.get("made_with", "")),
                  made_on=str(raw.get("made_on", "")))


# ------------------------------------------------------------- the handout

def handout(lesson: Lesson) -> str:
    """The lesson as text to print: the order, the notes, what each part is."""
    out = [f"# {lesson.title}", ""]
    stamp = [p for p in (lesson.author, lesson.audience) if p]
    if stamp:
        out += [" · ".join(stamp), ""]
    if lesson.minutes:
        out += [f"Planned length: {lesson.minutes} minutes across "
                f"{len(lesson.items)} parts.", ""]
    for n, item in enumerate(lesson.items, 1):
        try:
            found = resolve(item)
        except LessonError as exc:
            out += [f"## {n}. MISSING", "", str(exc), ""]
            continue
        if item.kind == "note":
            out += [f"## {n}. The teacher's note", "", item.note, ""]
            continue
        title = (getattr(found, "title", None)
                 or getattr(found, "question", None)
                 or getattr(found, "word", None) or str(found))
        out.append(f"## {n}. {title}")
        out.append("")
        if item.minutes:
            out.append(f"*{item.minutes} minutes* · {item.kind}")
        else:
            out.append(f"*{item.kind}*")
        out.append("")
        if item.kind == "investigation":
            out.append(found.aim)
            out.append("")
            for step_n, task in enumerate(found.tasks, 1):
                out.append(f"{step_n}. {task.prompt} — record "
                           f"**{task.record}**")
            out.append("")
        elif item.kind == "tutorial":
            out += [found.summary, ""]
        elif item.kind == "glossary":
            out += [f"{found.plain} ({found.source})", ""]
        if item.note:
            out += [f"> {item.note}", ""]
    out += ["---", "",
            f"Built with PIEZO1 Dynamic Structural Simulator "
            f"{lesson.made_with} on {lesson.made_on}. Every number this "
            f"lesson shows is measured when it runs, on the build it runs "
            f"on — the lesson file holds no results of its own.", ""]
    return "\n".join(out)
