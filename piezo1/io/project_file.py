"""One file that carries a whole working session, hand-over included.

A session file (:mod:`piezo1.io.session`) records *what you were looking at* and
deliberately records no results: a file that carried its own copy of the
numbers would drift out of step with the code that produced them. That decision
is right for a view and wrong for a hand-over. Giving a colleague a session
hands them the camera and nothing they were meant to read from it — not the
bottleneck radius that was measured, not the sentence explaining why it
matters, not the order the views were meant to be shown in.

A project file is therefore a **superset** of a session, and it keeps the
original decision visible instead of discarding it:

* the session is live state and is re-derived on load, exactly as before;
* a measurement is a **frozen record** — the value, the structure it was
  measured on, and whether the parameter registry was at its documented
  defaults at the time — and is never re-applied to the model, only shown;
* a note, a caption and a file reference are the **reader's own** and this
  application never writes into them or computes from them.

Which is which is stated twice over: in :data:`WHAT_IS_WHAT`, written into
every file under that key, and in the interface that opens one.

**It never half-loads.** :func:`load_project` parses, validates and builds the
whole object before anything is handed back; a file this build cannot read is
refused with a sentence naming what it is and what this build reads, and the
caller's state is untouched. That rule exists because a partly applied project
is indistinguishable on screen from a correct one.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .. import __version__
from .session import Session
from .storyboard import Storyboard, StoryboardError

__all__ = ["ProjectFile", "ProjectFileError", "Measurement", "ReaderNote",
           "ReaderFile", "StoredLabel", "save_project", "load_project",
           "PROJECT_FORMAT", "PROJECT_MARKER", "READABLE_FORMATS",
           "WHAT_IS_WHAT"]

#: Bumped whenever the stored fields change incompatibly. 2 adds `labels`:
#: the reader's labels with the position they put each one in. A build that
#: reads only 1 would drop those placements silently, which is the half-load
#: this module exists to refuse, so the number goes up rather than the key
#: being added quietly.
PROJECT_FORMAT = 2

#: The key that makes a project file identifiable as one. A session file and a
#: storyboard both carry ``format_version``, so a version number alone cannot
#: tell the three apart, and guessing would be the half-load this module
#: refuses to do.
PROJECT_MARKER = "piezo1_project"

#: Every format this build can read, after upgrades. Named in the refusal so a
#: reader holding an unreadable file knows what to ask for.
READABLE_FORMATS: tuple[int, ...] = (1, 2)

#: Written into every file, so the file itself says which half is which.
WHAT_IS_WHAT: dict[str, str] = {
    "session": "MEASURED STATE — what was on screen: structure, style, "
               "colouring, camera, selection. Re-derived from the structure "
               "when the project is opened; no coordinates are stored.",
    "measurements": "MEASURED BY THIS APPLICATION — frozen records of values "
                    "computed from deposited coordinates, each with the "
                    "structure it was measured on and whether the parameter "
                    "registry was at its documented defaults. Shown as a "
                    "record; never recomputed on load and never applied to "
                    "the model.",
    "storyboard": "THE READER'S OWN — views the reader saved in an order, "
                  "with the caption the reader wrote on each.",
    "notes": "THE READER'S OWN — prose the reader wrote. This application "
             "never writes into a note and never computes from one.",
    "files": "THE READER'S OWN — references to the reader's data files. Paths "
             "only: no file contents are copied into the project.",
    "labels": "THE READER'S OWN — the text the reader wrote on the model, "
              "what each label is anchored to, and where the reader placed "
              "it. Re-anchored by residue number on load, so a label whose "
              "residue the entry does not have is kept in the file and not "
              "drawn.",
}


class ProjectFileError(ValueError):
    """A project file that cannot be read, with the reason, having loaded none of it."""


@dataclass
class Measurement:
    """One frozen measured value, with what it was measured on."""

    key: str
    structure: str = ""
    species: str = ""
    values: dict = field(default_factory=dict)
    #: Whether the parameter registry was at its documented defaults when this
    #: was computed. A number produced under an override is not comparable with
    #: the documented ones, and the record has to carry that with it.
    parameters_default: bool = True
    parameter_overrides: dict = field(default_factory=dict)
    measured_at: str = ""

    def as_dict(self) -> dict:
        return {"key": self.key, "structure": self.structure,
                "species": self.species, "values": dict(self.values),
                "parameters_default": bool(self.parameters_default),
                "parameter_overrides": dict(self.parameter_overrides),
                "measured_at": self.measured_at}

    @classmethod
    def from_dict(cls, data: dict) -> "Measurement":
        if not isinstance(data, dict) or "key" not in data:
            raise ProjectFileError(
                "a measurement record must name what was measured (key); "
                "nothing was loaded")
        return cls(key=str(data["key"]),
                   structure=str(data.get("structure", "")),
                   species=str(data.get("species", "")),
                   values=dict(data.get("values", {})),
                   parameters_default=bool(data.get("parameters_default", True)),
                   parameter_overrides=dict(data.get("parameter_overrides", {})),
                   measured_at=str(data.get("measured_at", "")))

    def summary(self) -> str:
        where = self.structure or "unknown structure"
        if self.species:
            where += f" ({self.species} numbering)"
        flag = ("" if self.parameters_default else
                f" · NON-DEFAULT PARAMETERS: "
                f"{', '.join(sorted(self.parameter_overrides))}")
        return f"{self.key} on {where}{flag}"


@dataclass
class ReaderNote:
    """Prose the reader wrote. Never touched by any analysis."""

    text: str = ""
    #: What the note is about, in the reader's own words — a residue, a panel,
    #: a question. Free text on purpose: constraining it would make the
    #: application the author of half the note.
    about: str = ""
    written_at: str = ""

    def as_dict(self) -> dict:
        return {"text": self.text, "about": self.about,
                "written_at": self.written_at}

    @classmethod
    def from_dict(cls, data: dict) -> "ReaderNote":
        if not isinstance(data, dict):
            raise ProjectFileError(
                f"a note is an object, not a {type(data).__name__}; "
                f"nothing was loaded")
        return cls(text=str(data.get("text", "")),
                   about=str(data.get("about", "")),
                   written_at=str(data.get("written_at", "")))


@dataclass
class ReaderFile:
    """A path to one of the reader's own files. The bytes stay where they are."""

    path: str = ""
    description: str = ""
    kind: str = ""

    def as_dict(self) -> dict:
        return {"path": self.path, "description": self.description,
                "kind": self.kind}

    @classmethod
    def from_dict(cls, data: dict) -> "ReaderFile":
        if not isinstance(data, dict) or "path" not in data:
            raise ProjectFileError(
                "a file reference must carry a path; nothing was loaded")
        return cls(path=str(data["path"]),
                   description=str(data.get("description", "")),
                   kind=str(data.get("kind", "")))


@dataclass
class StoredLabel:
    """One label the reader wrote, with where they put it.

    Anchored the way the live label is — residue number, optionally a chain
    and an atom — rather than by coordinate, so the label survives reopening
    against the same entry re-downloaded, and is simply not drawn against an
    entry that has no such residue. `offset` is the reader's own placement in
    pixels, which is the whole reason this record exists: a label dragged
    into the clear and saved must come back where it was left.
    """

    text: str = ""
    set_name: str = ""
    res_seq: int | None = None
    chain: str = ""
    atom: str = ""
    xyz: tuple = ()
    offset: tuple = (0.0, -28.0)
    radial: float = 0.0
    style: str = "plain"
    size: int = 12
    colour: tuple = (235, 240, 248)
    visible: bool = True

    def as_dict(self) -> dict:
        return {"text": self.text, "set": self.set_name,
                "res_seq": self.res_seq, "chain": self.chain,
                "atom": self.atom, "xyz": list(self.xyz),
                "offset": [float(self.offset[0]), float(self.offset[1])],
                "radial": float(self.radial), "style": self.style,
                "size": int(self.size), "colour": list(self.colour),
                "visible": bool(self.visible)}

    @classmethod
    def from_dict(cls, data: dict) -> "StoredLabel":
        if not isinstance(data, dict):
            raise ProjectFileError(
                f"a label is an object, not a {type(data).__name__}; "
                f"nothing was loaded")
        if data.get("res_seq") is None and not data.get("xyz"):
            raise ProjectFileError(
                "a label must say what it is anchored to — a residue number "
                "or a point; nothing was loaded")
        offset = data.get("offset", [0.0, -28.0])
        if len(offset) != 2:
            raise ProjectFileError(
                f"a label's offset is two numbers, not {len(offset)}; "
                f"nothing was loaded")
        res = data.get("res_seq")
        return cls(text=str(data.get("text", "")),
                   set_name=str(data.get("set", "")),
                   res_seq=None if res is None else int(res),
                   chain=str(data.get("chain", "")),
                   atom=str(data.get("atom", "")),
                   xyz=tuple(float(v) for v in data.get("xyz", ())),
                   offset=(float(offset[0]), float(offset[1])),
                   radial=float(data.get("radial", 0.0)),
                   style=str(data.get("style", "plain")),
                   size=int(data.get("size", 12)),
                   colour=tuple(int(v) for v in
                                data.get("colour", (235, 240, 248))),
                   visible=bool(data.get("visible", True)))


@dataclass
class ProjectFile:
    """Everything one reader's work consists of, ready to hand to another."""

    title: str = "Untitled project"
    session: Session = field(default_factory=Session)
    storyboard: Storyboard = field(default_factory=Storyboard)
    measurements: list[Measurement] = field(default_factory=list)
    notes: list[ReaderNote] = field(default_factory=list)
    files: list[ReaderFile] = field(default_factory=list)
    labels: list[StoredLabel] = field(default_factory=list)

    project_format: int = PROJECT_FORMAT
    software_version: str = __version__
    saved_at: str = ""

    # ------------------------------------------------------------ contents

    def describe(self) -> str:
        """One line naming which half is measured and which is the reader's."""
        return (f"{self.title}: {len(self.measurements)} measured record(s), "
                f"{len(self.storyboard.views)} saved view(s), "
                f"{len(self.notes)} note(s), {len(self.labels)} label(s) "
                f"and {len(self.files)} file reference(s) written by the "
                f"reader")

    def provenance_warning(self) -> str:
        """Which measured records were not produced at the documented defaults."""
        off = [m.key for m in self.measurements if not m.parameters_default]
        if not off:
            return ""
        return (f"{len(off)} of {len(self.measurements)} measured records were "
                f"computed with a non-default parameter registry and are not "
                f"comparable with the documented numbers: {', '.join(sorted(off))}")

    # --------------------------------------------------------- persistence

    def as_dict(self) -> dict:
        return {PROJECT_MARKER: PROJECT_FORMAT,
                "project_format": int(self.project_format),
                "software_version": self.software_version,
                "saved_at": self.saved_at,
                "title": self.title,
                "what_is_what": dict(WHAT_IS_WHAT),
                "session": self.session.as_dict(),
                "storyboard": self.storyboard.as_dict(),
                "measurements": [m.as_dict() for m in self.measurements],
                "notes": [n.as_dict() for n in self.notes],
                "files": [f.as_dict() for f in self.files],
                "labels": [x.as_dict() for x in self.labels]}

    @classmethod
    def from_dict(cls, data: dict) -> "ProjectFile":
        """Build the whole project, or raise having built none of it."""
        version = _readable_version(data)
        try:
            session = Session.from_dict(data.get("session", {}))
            storyboard = Storyboard.from_dict(
                data["storyboard"]) if data.get("storyboard") else Storyboard()
        except StoryboardError as exc:
            raise ProjectFileError(
                f"the storyboard inside this project could not be read: {exc}"
            ) from exc
        except ValueError as exc:
            raise ProjectFileError(
                f"the view inside this project could not be read: {exc}"
            ) from exc
        return cls(
            title=str(data.get("title", "Untitled project")),
            session=session, storyboard=storyboard,
            measurements=[Measurement.from_dict(m)
                          for m in data.get("measurements", [])],
            notes=[ReaderNote.from_dict(n) for n in data.get("notes", [])],
            files=[ReaderFile.from_dict(f) for f in data.get("files", [])],
            # A format-1 file has no labels and loads with none, which is
            # what it meant: the application placed every label itself.
            labels=[StoredLabel.from_dict(x) for x in data.get("labels", [])],
            project_format=version,
            software_version=str(data.get("software_version", "")),
            saved_at=str(data.get("saved_at", "")))


def _readable_version(data: dict) -> int:
    """The format this build will read it as, or refuse saying why."""
    if not isinstance(data, dict):
        raise ProjectFileError(
            f"a project file is a JSON object, not a {type(data).__name__}; "
            f"nothing was loaded")
    if PROJECT_MARKER not in data:
        # A session and a storyboard both carry `format_version`. Saying which
        # one this is beats "unreadable", because the reader has the right
        # command two entries away in the same menu.
        if "camera_rotation" in data or "render_preset" in data:
            raise ProjectFileError(
                "this is a saved session, not a project file — open it with "
                "File ▸ Load session…. Nothing was loaded")
        if "views" in data:
            raise ProjectFileError(
                "this is a saved storyboard, not a project file — open it "
                "from the Storyboard section of the Learn panel. Nothing was "
                "loaded")
        raise ProjectFileError(
            f"no {PROJECT_MARKER!r} key: this file was not written as a "
            f"project by this application, and nothing was loaded")
    version = int(data.get("project_format", data[PROJECT_MARKER]))
    if version > PROJECT_FORMAT:
        raise ProjectFileError(
            f"project format {version} is newer than this build understands "
            f"({PROJECT_FORMAT}); upgrade piezo1 to open it. Nothing was loaded")
    if version not in READABLE_FORMATS:
        raise ProjectFileError(
            f"project format {version} cannot be read by this build, which "
            f"reads {', '.join(str(v) for v in READABLE_FORMATS)}. Nothing "
            f"was loaded, because a partly applied project looks exactly like "
            f"a correct one")
    return version


def save_project(project: ProjectFile, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    project.saved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    project.software_version = __version__
    project.project_format = PROJECT_FORMAT
    path.write_text(json.dumps(project.as_dict(), indent=1))
    return path


def load_project(path: str | Path) -> ProjectFile:
    """Read a project file whole, or refuse with the reason. Never half-loads."""
    path = Path(path)
    if not path.exists():
        raise ProjectFileError(f"no project file at {path}")
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise ProjectFileError(
            f"{path.name} is not readable JSON ({exc}); nothing was loaded"
        ) from exc
    return ProjectFile.from_dict(data)
