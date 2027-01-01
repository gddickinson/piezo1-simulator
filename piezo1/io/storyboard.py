"""A storyboard: saved views in order, each carrying its own caption.

A single saved session answers "where was I looking"; a talk, a figure legend
or a teaching sequence needs several of them in an order, each with a sentence
saying what the reader is looking at. That is all a storyboard is — an ordered
list of :class:`piezo1.io.session.Session` objects with a caption and a dwell
on each — and keeping it here rather than in the interface means the ordering,
the persistence and the frame plan can be tested without a display.

**A view is a session, not a picture.** The same decision ``session.py`` makes
applies with more force here: a storyboard that stored rendered frames would be
a movie already, could not be re-rendered at another size, and would go stale
against the structure the moment anything was re-fetched. So a view stores the
session and the movie is built by replaying it.

**What the frames must admit.** Between two views the camera is moved by
interpolation. Interpolated motion is not a trajectory, and this project
requires every interpolated frame to say so on the frame itself — see
:mod:`piezo1.render.storyboard_movie`, which burns that label in. A move
between two views of *different structures* is not interpolated at all: nothing
meaningful lies between two different sets of coordinates, so it is a cut, and
:meth:`Storyboard.transition_kind` says which of the two a gap is.

Qt-free and render-free on purpose: ``io`` sits at the tail of the dependency
arrow, so this module may not import the renderer that consumes it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .. import __version__
from .session import Session

__all__ = ["StoryView", "Storyboard", "save_storyboard", "load_storyboard",
           "StoryboardError", "STORYBOARD_FORMAT", "DEFAULT_HOLD_FRAMES",
           "DEFAULT_MOVE_FRAMES"]

#: Bumped whenever the stored fields change incompatibly.
STORYBOARD_FORMAT = 1

# Frame counts are interface geometry — how long a reader looks at a frame,
# in frames — and are exempt from the registered-parameter rule for the same
# reason a pixel size and a frame rate are. No calculation depends on them:
# changing either changes the length of the movie and nothing it reports.
DEFAULT_HOLD_FRAMES = 24
DEFAULT_MOVE_FRAMES = 18


class StoryboardError(ValueError):
    """A storyboard file that cannot be read, with the reason."""


@dataclass
class StoryView:
    """One view in the order: a session, a caption, and how long it is held."""

    caption: str = ""
    session: Session = field(default_factory=Session)
    #: Frames the view is held still. Interface geometry; see the module note.
    hold_frames: int = DEFAULT_HOLD_FRAMES
    #: Frames spent moving from the *previous* view to this one.
    move_frames: int = DEFAULT_MOVE_FRAMES
    #: Show the caption as a full title card before the view rather than as a
    #: strip burned over it.
    title_card: bool = False

    def as_dict(self) -> dict:
        return {"caption": self.caption,
                "session": self.session.as_dict(),
                "hold_frames": int(self.hold_frames),
                "move_frames": int(self.move_frames),
                "title_card": bool(self.title_card)}

    @classmethod
    def from_dict(cls, data: dict) -> "StoryView":
        if not isinstance(data, dict) or "session" not in data:
            raise StoryboardError(
                "a storyboard view must carry a session; this one has "
                f"{sorted(data) if isinstance(data, dict) else type(data).__name__}")
        return cls(caption=str(data.get("caption", "")),
                   session=Session.from_dict(data["session"]),
                   hold_frames=int(data.get("hold_frames",
                                            DEFAULT_HOLD_FRAMES)),
                   move_frames=int(data.get("move_frames",
                                            DEFAULT_MOVE_FRAMES)),
                   title_card=bool(data.get("title_card", False)))

    def describe(self) -> str:
        """What this view is of, for a list the reader reads."""
        where = self.session.structure or "no structure"
        text = self.caption.strip() or "(no caption)"
        return f"{text} — {where}, {self.session.style}/{self.session.color_by}"


@dataclass
class Storyboard:
    """Views in order, with the notes and provenance the file carries."""

    title: str = "Untitled storyboard"
    views: list[StoryView] = field(default_factory=list)
    #: The reader's own words about the sequence as a whole. Never a
    #: measurement; see :mod:`piezo1.io.project_file`, which keeps the two
    #: apart in the file it writes.
    notes: str = ""

    format_version: int = STORYBOARD_FORMAT
    software_version: str = __version__
    saved_at: str = ""

    # ------------------------------------------------------------- ordering

    def add(self, view: StoryView, index: int | None = None) -> int:
        """Insert a view and return where it landed."""
        at = len(self.views) if index is None else max(0, min(index, len(self.views)))
        self.views.insert(at, view)
        return at

    def remove(self, index: int) -> StoryView | None:
        if not 0 <= index < len(self.views):
            return None
        return self.views.pop(index)

    def move(self, index: int, delta: int) -> int:
        """Shift one view up or down; returns its new index.

        Clamped rather than wrapped: a view dragged off the top of a six-view
        storyboard belongs at the top, not at the bottom, and a wrap would
        reorder the talk without the reader asking.
        """
        if not 0 <= index < len(self.views):
            return index
        target = max(0, min(index + delta, len(self.views) - 1))
        if target == index:
            return index
        self.views.insert(target, self.views.pop(index))
        return target

    # ----------------------------------------------------------- the frames

    def transition_kind(self, index: int) -> str:
        """How the movie gets from view ``index - 1`` to view ``index``.

        ``"cut"`` when there is nothing before it, when the two views are of
        different structures, or when the view asked for a title card;
        ``"interpolated"`` otherwise. Nothing lies between two different sets
        of coordinates, so a change of structure is never a move.
        """
        if index <= 0 or index >= len(self.views):
            return "cut"
        view = self.views[index]
        if view.title_card or view.move_frames <= 0:
            return "cut"
        if view.session.structure != self.views[index - 1].session.structure:
            return "cut"
        return "interpolated"

    def n_frames(self) -> int:
        """How long the movie will be, in frames."""
        total = 0
        for index, view in enumerate(self.views):
            if self.transition_kind(index) == "interpolated":
                total += max(int(view.move_frames), 0)
            if view.title_card:
                total += 1
            total += max(int(view.hold_frames), 1)
        return total

    def summary(self) -> str:
        moves = sum(1 for i in range(len(self.views))
                    if self.transition_kind(i) == "interpolated")
        cuts = len(self.views) - moves
        return (f"{len(self.views)} views, {self.n_frames()} frames, "
                f"{moves} interpolated move(s) and {cuts} cut(s)")

    # --------------------------------------------------------- persistence

    def as_dict(self) -> dict:
        return {"title": self.title,
                "views": [v.as_dict() for v in self.views],
                "notes": self.notes,
                "format_version": int(self.format_version),
                "software_version": self.software_version,
                "saved_at": self.saved_at}

    @classmethod
    def from_dict(cls, data: dict) -> "Storyboard":
        if not isinstance(data, dict):
            raise StoryboardError(
                f"a storyboard is a JSON object, not a {type(data).__name__}")
        version = data.get("format_version")
        if version is None:
            raise StoryboardError(
                "no format_version: this file was not written as a storyboard "
                "by this application, and nothing was loaded")
        if int(version) > STORYBOARD_FORMAT:
            raise StoryboardError(
                f"storyboard format {int(version)} is newer than this build "
                f"understands ({STORYBOARD_FORMAT}); upgrade piezo1 to open "
                f"it. Nothing was loaded")
        views = [StoryView.from_dict(v) for v in data.get("views", [])]
        return cls(title=str(data.get("title", "Untitled storyboard")),
                   views=views, notes=str(data.get("notes", "")),
                   format_version=int(version),
                   software_version=str(data.get("software_version", "")),
                   saved_at=str(data.get("saved_at", "")))


def save_storyboard(storyboard: Storyboard, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    storyboard.saved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    storyboard.software_version = __version__
    storyboard.format_version = STORYBOARD_FORMAT
    path.write_text(json.dumps(storyboard.as_dict(), indent=1))
    return path


def load_storyboard(path: str | Path) -> Storyboard:
    """Read a storyboard, or refuse with a reason. Never half-loads."""
    path = Path(path)
    if not path.exists():
        raise StoryboardError(f"no storyboard at {path}")
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise StoryboardError(
            f"{path.name} is not readable JSON ({exc}); nothing was loaded"
        ) from exc
    return Storyboard.from_dict(data)
