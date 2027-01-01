"""Building a storyboard from the running window, and rendering it to a movie.

A view is captured with ``SessionController._capture`` — the same state a saved
session holds, captured by the same code — so a storyboard frame and a reopened
session are the same view by construction. Restoring one goes back through
``SessionController.apply`` for the same reason.

The movie is rendered by :class:`piezo1.render.animation.Animator`, which owns
its own offscreen context, and written by the project's own GIF and MP4
writers. Only the **camera** is interpolated between two views: style,
colouring and what is drawn change at the cut that begins each move, and every
interpolated frame carries ``INTERPOLATED CAMERA MOVE — not a trajectory``
burned into it, because this project does not show interpolated motion without
saying that is what it is.

**The export blocks the window and says so first.** Rendering tens of frames of
a trimer takes seconds; a worker thread cannot own a GL context that the main
thread also draws into, and the alternative — a silent freeze — is the one
outcome a user reads as a crash.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox

from ..config import PROJECT_ROOT
from ..core.structure import Structure
from ..io.storyboard import (Storyboard, StoryboardError, StoryView,
                             load_storyboard, save_storyboard)
from ..render.representations import ColorBy, MolecularView, Style

__all__ = ["StoryboardController", "MOVIE_SIZE", "MOVIE_FPS"]

# Interface geometry: the rendered frame size and the playback rate. Exempt
# from the registered-parameter rule — no measured quantity depends on either,
# and both are what a slide or an issue thread wants rather than what any
# calculation says. See CLAUDE.md on pure interface geometry.
MOVIE_SIZE = (900, 700)
MOVIE_FPS = 20


class StoryboardController:
    """Owns the storyboard, the panel that shows it, and the movie export."""

    def __init__(self, window) -> None:
        self.win = window
        self.board = Storyboard()
        self.path: Path | None = None

    # ------------------------------------------------------------ editing

    def add_view(self, caption: str, title_card: bool = False) -> None:
        """Save what is on screen as the next view."""
        if self.win.structure is None:
            self.win._set_status("nothing to save — load a structure first")
            return
        view = StoryView(caption=caption.strip(),
                         session=self.win.session._capture(),
                         title_card=bool(title_card))
        index = self.board.add(view)
        self._refresh(index)
        self.win._set_status(
            f"view {index + 1} saved — {self.board.summary()}")

    def move_view(self, index: int, delta: int) -> None:
        if not 0 <= index < len(self.board.views):
            self.win._set_status("select a view to move it")
            return
        landed = self.board.move(index, delta)
        self._refresh(landed)
        self.win._set_status(
            f"view moved to position {landed + 1} of {len(self.board.views)}")

    def remove_view(self, index: int) -> None:
        removed = self.board.remove(index)
        if removed is None:
            self.win._set_status("select a view to remove it")
            return
        self._refresh(min(index, len(self.board.views) - 1))
        self.win._set_status(
            f"view removed — {len(self.board.views)} left")

    def restore_view(self, index: int) -> None:
        """Put the window back into one saved view."""
        if not 0 <= index < len(self.board.views):
            self.win._set_status("select a view to go to it")
            return
        view = self.board.views[index]
        self.win.session.apply(view.session)
        self.win.storyboard_panel.set_caption(view.caption)
        self.win._set_status(
            f"view {index + 1} of {len(self.board.views)}: "
            f"{view.caption or 'no caption'}")

    def _refresh(self, selected: int = -1) -> None:
        panel = getattr(self.win, "storyboard_panel", None)
        if panel is not None:
            panel.show_storyboard(self.board, selected)

    # ------------------------------------------------------------- files

    def save(self) -> None:
        if not self.board.views:
            self.win._set_status("nothing to save — the storyboard is empty")
            return
        start = str(self.path or (PROJECT_ROOT / "storyboard.json"))
        name, _ = QFileDialog.getSaveFileName(
            self.win, "Save storyboard", start, "Storyboard (*.json)")
        if not name:
            return
        save_storyboard(self.board, Path(name))
        self.path = Path(name)
        self.win._set_status(f"storyboard saved to {name}")

    def load(self) -> None:
        start = str(self.path or PROJECT_ROOT)
        name, _ = QFileDialog.getOpenFileName(
            self.win, "Open storyboard", start, "Storyboard (*.json)")
        if not name:
            return
        try:
            board = load_storyboard(Path(name))
        except StoryboardError as exc:
            QMessageBox.warning(self.win, "Could not read that storyboard",
                                str(exc))
            self.win._set_status(f"storyboard not read — {exc}")
            return
        self.board = board
        self.path = Path(name)
        self._refresh(0)
        self.win._set_status(f"storyboard opened — {board.summary()}")

    # ------------------------------------------------------------- movie

    def export_movie(self) -> None:
        if not self.board.views:
            self.win._set_status(
                "nothing to export — save a view into the storyboard first")
            return
        name, _ = QFileDialog.getSaveFileName(
            self.win, "Export storyboard movie",
            str(PROJECT_ROOT / "storyboard.gif"),
            "Animated GIF (*.gif);;MP4 (*.mp4)")
        if not name:
            return
        self.win._set_status(
            f"rendering {self.board.n_frames()} frames — the window is "
            f"unresponsive until it finishes")
        QApplication.processEvents()
        try:
            written = self.render_movie(Path(name))
        except Exception as exc:
            QMessageBox.warning(self.win, "Could not write the movie",
                                f"{type(exc).__name__}: {exc}")
            self.win._set_status(f"movie not written — {exc}")
            return
        self.win._set_status(
            f"movie written to {written} — {self.board.summary()}")

    def render_movie(self, path: Path, size: tuple[int, int] = MOVIE_SIZE,
                     fps: int = MOVIE_FPS) -> Path:
        """Render every frame and write the file. Returns the path written."""
        from ..render.animation import AnimationSpec
        from ..render.storyboard_movie import frame_plan, write_storyboard

        plan = frame_plan(self.board)
        spec = AnimationSpec(name="storyboard", n_frames=len(plan), size=size,
                             fps=fps, samples=1)
        images: list = []
        try:
            images = self._render_frames(plan, spec, size)
        finally:
            # The Animator makes its own context current and leaves none
            # current when it is released, so the very next buffer the window
            # tries to upload fails with "cannot create buffer" — the viewport
            # goes blank the first time anything is redrawn after an export.
            self._restore_context()
        return write_storyboard(images, path, fps=fps)

    def _restore_context(self) -> None:
        """Make the window's own GL context current again after an export."""
        viewport = getattr(self.win, "viewport", None)
        if viewport is None:
            return
        valid = getattr(viewport, "isValid", None)
        if callable(valid) and valid():
            # A real window: Qt owns the widget's context and knows how to
            # make it current again.
            viewport.makeCurrent()
            return
        # Offscreen or headless, as the UI suites run: the widget never got a
        # context, and the scene is driven by a standalone one that has to be
        # activated directly or nothing at all is current.
        ctx = getattr(getattr(viewport, "scene", None), "ctx", None)
        if ctx is not None:
            try:
                ctx.__enter__()
            except Exception:
                pass

    def _render_frames(self, plan: list, spec, size: tuple[int, int]) -> list:
        from ..render.animation import Animator
        from ..render.storyboard_movie import (camera_between, caption_frame,
                                               title_card_image)

        images: list = []
        with Animator(spec) as animator:
            drawn_for = None
            current_view = None
            for frame in plan:
                view = self.board.views[frame.view]
                if frame.view != drawn_for:
                    current_view = self._draw(animator, view)
                    drawn_for = frame.view
                if frame.interpolated and frame.moving_from >= 0:
                    rotation, pivot, distance = camera_between(
                        self.board.views[frame.moving_from].session,
                        view.session, frame.t)
                else:
                    session = view.session
                    rotation = np.array(session.camera_rotation, dtype=float)
                    pivot = np.array(session.camera_pivot, dtype=float)
                    distance = float(session.camera_distance)
                camera = animator.scene.camera
                camera.rotation = rotation
                camera.pivot = pivot
                camera.distance = distance
                if frame.title_card:
                    images.append(title_card_image(
                        size, self.board.title, frame.caption,
                        f"{view.session.structure} · "
                        f"{view.session.style}/{view.session.color_by}"))
                    continue
                if current_view is None:
                    images.append(title_card_image(
                        size, self.board.title, frame.caption,
                        "this view's structure could not be drawn"))
                    continue
                images.append(caption_frame(
                    animator.capture(), frame,
                    subcaption=view.session.structure))
        return images

    def _draw(self, animator, view) -> MolecularView | None:
        """Put one view's structure, style and colouring into the scene."""
        animator.scene.clear()
        structure = self._structure_for(view.session.structure)
        if structure is None:
            return None
        drawn = MolecularView(animator.scene, structure,
                              name=view.session.structure or "storyboard")
        drawn.set_species(view.session.species or "human")
        drawn.style = _style(view.session.style)
        drawn.color_by = _colour(view.session.color_by)
        drawn.rebuild()
        return drawn

    def _structure_for(self, pdb: str) -> Structure | None:
        """The same coordinates the window would draw, framed the same way."""
        if not pdb:
            return None
        if (self.win.record is not None and self.win.record.pdb == pdb
                and self.win.structure is not None):
            return self.win.structure
        record = self.win.registry.get(pdb)
        if record is None or not record.available:
            return None
        structure = Structure.from_file(record.path)
        structure, _frame = self.win._standardise(structure, record)
        return structure


def _style(key: str) -> Style:
    try:
        return Style(key)
    except ValueError:
        return Style.CARTOON


def _colour(key: str) -> ColorBy:
    try:
        return ColorBy(key)
    except ValueError:
        return ColorBy.DOMAIN
