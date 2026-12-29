"""Tutorials a lab keeps to itself: read from a folder git ignores.

A group using this viewer has constructs and models it has not published, and
this repository is public. So a tutorial can also be a **pack**: a folder with
a ``tutorial.json`` and the model files it shows, dropped into
``local_tutorials/`` in the project folder. Nothing in that folder is ever
committed. ``PIEZO1_TUTORIALS`` names a different folder.

A pack is data, never code, and its model files must be inside the pack: a
folder passed between colleagues should not be able to run anything or open
anything else on the machine.

The built-in tutorials measure every number live. A pack may instead **state**
one that came from elsewhere, as ``fact``, but only with a ``source``; the
panel says it was stated and not measured here.

The format, with one step shown::

    {"key": "ours", "title": "Our construct", "summary": "Three steps.",
     "steps": [{
        "key": "site", "title": "1 · Where it goes",
        "body": "<p>One short paragraph.</p>",
        "try_this": "Turn it over.",
        "model": "construct.pdb.gz", "numbering": "human",
        "highlight": [100, 101],
        "marks": [{"chains": ["S", "T"], "color": "#e05fb0", "label": "our tag"}],
        "fact": "The tags are 10 nm apart.", "source": "our notes, 2026"}]}

``structure`` (a PDB id) can be given instead of ``model``. Qt-free.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from .config import PROJECT_ROOT
from .tour import ChainMark, TourStep
from .tutorials import TUTORIALS, Tutorial

__all__ = ["pack_folder", "load_pack", "all_tutorials"]


def pack_folder() -> Path:
    return Path(os.environ.get("PIEZO1_TUTORIALS")
                or PROJECT_ROOT / "local_tutorials")


def all_tutorials() -> tuple[list[Tutorial], list[str]]:
    """The built-in tutorials then every readable pack, and what was refused."""
    found, problems = list(TUTORIALS), []
    for path in sorted(pack_folder().glob("*/tutorial.json")):
        try:
            pack = load_pack(path)
            if any(t.key == pack.key for t in found):
                raise ValueError(f"another tutorial is already called {pack.key!r}")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            reason = f"missing {exc}" if isinstance(exc, KeyError) else str(exc)
            problems.append(f"tutorial {path.parent.name!r} not loaded: {reason}")
        else:
            found.append(pack)
    return found, problems


def load_pack(path: Path) -> Tutorial:
    """One pack. Raises with a reason a person can act on."""
    data = json.loads(path.read_text(encoding="utf-8"))
    steps = [_step(raw, path.parent) for raw in data["steps"]]
    if not steps:
        raise ValueError("it has no steps")
    return Tutorial(data["key"], data["title"], data.get("summary", ""), steps)


def _step(raw: dict, folder: Path) -> TourStep:
    where = f"step {raw['key']!r}"
    model = ""
    if raw.get("model"):
        file = (folder / raw["model"]).resolve()
        if not file.is_relative_to(folder.resolve()):
            raise ValueError(f"{where}: the model must be inside the pack")
        if not file.is_file():
            raise ValueError(f"{where}: no file called {raw['model']}")
        model = str(file)
    if not model and not raw.get("structure"):
        raise ValueError(f"{where}: give it a model or a structure")
    numbering = raw.get("numbering", "human")
    if numbering not in ("human", "mouse"):
        raise ValueError(f"{where}: numbering must be human or mouse")

    fact, source = raw.get("fact", ""), raw.get("source", "")
    if fact and not source:
        raise ValueError(f"{where}: a stated fact needs a source")
    measure = None
    if fact:
        text = f"{fact}<br><i>Stated, not measured here. Source: {source}</i>"
        measure = lambda _results, text=text: text       # noqa: E731

    marks = tuple(ChainMark(tuple(m["chains"]), _rgb(m["color"], where),
                            m.get("label", "")) for m in raw.get("marks", ()))
    return TourStep(
        key=raw["key"], title=raw["title"], body=raw["body"],
        structure=raw.get("structure", ""), model_file=model,
        numbering=numbering, style=raw.get("style", "cartoon"),
        color_by=raw.get("color_by", "domain"),
        highlight=tuple(int(r) for r in raw.get("highlight", ())),
        marks=marks, try_this=raw.get("try_this", ""), measure=measure)


def _rgb(text: str, where: str) -> tuple[float, float, float]:
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        raise ValueError(f"{where}: colour {text!r} is not like #e05fb0")
    return tuple(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5))
