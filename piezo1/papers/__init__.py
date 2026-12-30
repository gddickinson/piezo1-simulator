"""The paper interpreter: published figures next to recomputed ones.

Each module here is one paper, catalogued figure by figure. :data:`PAPERS` is
the registry the UI reads; :func:`tutorials` turns every paper into a
walk-through that uses the ordinary tutorial machinery, so reading a paper in
the viewer looks and behaves like every other guided tour.

Contents
--------
``base``                 the vocabulary: :class:`Scene`, :class:`PaperFigure`,
                         :class:`Paper`, the four statuses, ``walk_through``.
``saotome2018``          Nature 554:481, the first Piezo1 core model (6B3R),
                         with ``saotome2018_measures`` recomputing its numbers.
``wu2026``               Molecular Biomedicine 7:144, a review, with
                         ``wu2026_measures``.

The older per-paper registries, :mod:`piezo1.analysis.guo2017` and
:mod:`piezo1.analysis.liu2025`, catalogue their papers for the Analysis menu's
reports. They are not duplicated here: this package is the *reading* surface,
those are the *reporting* ones, and a figure appearing in both would drift.
"""

from __future__ import annotations

from .base import STATUSES, Paper, PaperFigure, Scene, status_counts, walk_through
from .saotome2018 import SAOTOME2018
from .wu2026 import WU2026

__all__ = ["PAPERS", "Paper", "PaperFigure", "STATUSES", "Scene",
           "paper_by_key", "status_counts", "tutorials", "walk_through"]

#: Every paper the interpreter can read, newest first.
PAPERS: tuple[Paper, ...] = (WU2026, SAOTOME2018)


def paper_by_key(key: str) -> Paper | None:
    return next((p for p in PAPERS if p.key == key), None)


def tutorials() -> list:
    """One :class:`piezo1.tutorials.Tutorial` per paper, for the panel."""
    from ..tutorials import Tutorial

    out = []
    for paper in PAPERS:
        counts = status_counts(paper)
        out.append(Tutorial(
            key=f"paper:{paper.key}",
            title=f"Paper: {paper.authors.split(',')[0]} {paper.year}",
            summary=(f"{paper.title}. {paper.journal}. "
                     f"{counts['recreated']} figures rebuilt from the "
                     f"coordinates, {counts['analogue']} shown as an "
                     f"analogue, {counts['explanatory']} added here, "
                     f"{counts['not_recreatable']} that need data this "
                     f"project does not hold."),
            steps=walk_through(paper)))
    return out
