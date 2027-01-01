"""The paper interpreter: a published figure, next to what we can recompute.

A structure paper's figure is an argument made of coordinates. This package
holds, per paper, one record per figure: what the published panel shows, which
**status** it has here, and — where it can be recreated — a *scene* that puts
the viewer in front of the same thing, plus a *measure* that recomputes the
number the panel states.

Statuses, the same four everywhere, because the refusals are half the point:

``recreated``       the panel is rebuilt from deposited coordinates, and where
                    it states a number, that number is recomputed and compared.
``analogue``        we can show the same idea, but what we draw is a different
                    quantity from what the panel plots — said plainly, never
                    filed as a reproduction.
``explanatory``     not a panel of the paper at all: a scene this project adds
                    to explain a mechanism the text describes.
``not_recreatable`` needs data this project does not hold — a micrograph, an
                    FSC curve, a patch-clamp trace — with the reason recorded.

A paper becomes a tutorial by :func:`walk_through`, so reading it in the viewer
uses the same machinery, the same prose panel and the same live measurements as
every other tutorial.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from ..tour import Results, TourStep

__all__ = ["Scene", "PaperFigure", "Paper", "STATUSES", "walk_through",
           "status_counts"]

STATUSES = {
    "recreated": "rebuilt from the deposited coordinates",
    "analogue": "the same idea, a different quantity",
    "explanatory": "added here to explain the mechanism, not a panel",
    "not_recreatable": "needs data this project does not hold",
}


@dataclass(frozen=True)
class Scene:
    """How the viewer should set itself up for one figure.

    Deliberately the same vocabulary as :class:`piezo1.tour.TourStep`, so a
    figure is turned into a tutorial step without translation.
    """

    structure: str = ""
    style: str = ""
    color_by: str = ""
    fill: str = ""
    ligand_style: str = ""
    highlight: tuple[int, ...] = field(default_factory=tuple)
    highlight_group: str = ""
    zoom: bool = False
    isolate: float = 0.0
    pairs: tuple[tuple[str, str], ...] = field(default_factory=tuple)
    show: tuple[str, ...] = field(default_factory=tuple)
    run: str = ""
    try_this: str = ""

    # -- What it takes to match the published panel, rather than approximate it.
    #: The camera, as :meth:`piezo1.render.camera.Camera.to_dict`. Without
    #: one a figure opens at whatever view the reader was already using.
    orientation: dict = field(default_factory=dict)
    #: ``(selector, "#rrggbb")`` pairs: the panel's own palette, rather
    #: than the nearest named scheme.
    colours: tuple[tuple[str, str], ...] = field(default_factory=tuple)
    #: Anchored text, as the published panel labels it.
    labels: tuple = field(default_factory=tuple)
    #: RGBA. Papers are white-on-white; the viewer is dark.
    background: tuple[float, float, float, float] | None = None
    #: How close this is to the published panel, in our own words: which
    #: entry, which protomer, what differs. A recreation that does not say
    #: where it departs from the paper is the thing worth preventing.
    fidelity: str = ""

    def camera(self, scene_radius: float = 0.0, current: dict | None = None):
        """The stored view, or ``None`` when the figure stores none.

        ``scene_radius`` guards a view authored against one entry and
        applied to a bigger one: the camera is pushed back to at least
        that radius rather than ending up inside the model.

        ``current`` is the live camera's own description, and the stored
        orientation is laid over it. A figure may state a direction and
        no distance — a close-up panel that says "top-down" has named
        one and not the other — and then the framing that was already
        there is kept rather than replaced by a default.
        """
        if not self.orientation:
            return None
        from ..render.camera import Camera
        spec = dict(current or {})
        spec.update(self.orientation)
        cam = Camera.from_dict(spec)
        if scene_radius and cam.distance < scene_radius:
            cam.distance = float(scene_radius)
        return cam


@dataclass(frozen=True)
class PaperFigure:
    """One figure of one paper, and this project's relationship to it."""

    key: str
    label: str
    title: str
    shows: str
    status: str
    #: What the viewer does for this figure. Absent for a refusal.
    scene: Scene | None = None
    #: Recomputes the panel's number. Receives the tour's collected results.
    measure: Callable[[Results], str] | None = None
    #: What the published panel states, for comparison. Free-form.
    published: dict = field(default_factory=dict)
    #: Why it cannot be recreated, in the author's own terms.
    reason: str = ""
    #: What it would need.
    needs: tuple[str, ...] = field(default_factory=tuple)
    #: Prose for the step: the paper's claim, then what to look at.
    body: str = ""
    #: Key of the catalogued panel whose recipe rebuilds this figure, from
    #: :mod:`piezo1.papers.panels`. When set, both routes that show a
    #: figure — this window and the walk-through — set the viewer up from
    #: that recipe, so the picture a reader meets in a tutorial is the one
    #: the comparison window draws beside the print, and not an earlier,
    #: looser setting of the same topic. A figure covering several panels
    #: names the one its recipe is for.
    panel: str = ""

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"{self.key}: unknown status {self.status!r}")
        if self.status == "not_recreatable" and not self.reason:
            raise ValueError(f"{self.key}: a refusal must give its reason")
        if self.status in ("recreated", "analogue", "explanatory") \
                and self.scene is None:
            raise ValueError(f"{self.key}: {self.status} needs a scene")
        # A figure that stores a camera is claiming to reproduce the
        # published view, and a reproduction that does not say where it
        # departs from the paper reads as the paper's own figure. A figure
        # with no orientation makes no such claim: it sets the viewer up
        # for the topic, which is what the catalogue has always done.
        if (self.scene is not None and self.scene.orientation
                and not self.scene.fidelity):
            raise ValueError(
                f"{self.key}: a figure that stores a camera is claiming to "
                f"reproduce the published view, so it must say how faithful "
                f"it is — set scene.fidelity")


@dataclass(frozen=True)
class Paper:
    """A paper, its entries, and every figure in it."""

    key: str
    title: str
    authors: str
    journal: str
    year: int
    doi: str
    pmid: str
    #: PDB entries the paper deposited, in this catalogue's spelling.
    entries: tuple[str, ...]
    figures: tuple[PaperFigure, ...]
    #: Numbering the paper's residue numbers are in: human or mouse.
    numbering: str = "human"
    #: One paragraph: what the paper is for, and what reading it here adds.
    note: str = ""

    @property
    def citation(self) -> str:
        return (f"{self.authors} ({self.year}) {self.title}. "
                f"{self.journal}. doi:{self.doi}. PMID {self.pmid}")

    def figure(self, key: str) -> PaperFigure | None:
        return next((f for f in self.figures if f.key == key), None)


def status_counts(paper: Paper) -> dict:
    """How many figures of each status, for the interpreter's summary line."""
    out = {name: 0 for name in STATUSES}
    for figure in paper.figures:
        out[figure.status] += 1
    return out


def walk_through(paper: Paper) -> list[TourStep]:
    """The paper as tutorial steps: every figure the viewer can show.

    A refusal is not a step. It is listed in the interpreter window with its
    reason, which is where a reader looking for it will be — a tutorial step
    that loads nothing and says "we cannot" would be a step the reader has to
    press Next through.
    """
    steps = []
    for figure in paper.figures:
        if figure.scene is None:
            continue
        scene = figure.scene
        steps.append(TourStep(
            key=figure.key,
            title=f"{figure.label} · {figure.title}",
            body=figure.body or f"<p>{figure.shows}</p>",
            structure=scene.structure,
            style=scene.style,
            color_by=scene.color_by,
            fill=scene.fill,
            ligand_style=scene.ligand_style,
            highlight=scene.highlight,
            highlight_group=scene.highlight_group,
            zoom=scene.zoom,
            isolate=scene.isolate,
            pairs=scene.pairs,
            show=scene.show,
            run=scene.run,
            try_this=scene.try_this,
            panel=figure.panel,
            measure=figure.measure,
        ))
    return steps
