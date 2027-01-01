"""Turning a storyboard into one captioned movie.

:mod:`piezo1.io.storyboard` holds the views and their order; this turns that
order into a list of frames and writes them with the same
:func:`piezo1.render.animation.write_gif` and
:func:`piezo1.render.animation.write_mp4` every other animation in this project
uses. Nothing here re-implements an encoder.

Three things the frames have to admit, because a movie is the one output that
leaves the application and is read on its own:

* **The caption is on the frame.** A GIF pasted into a thread or a slide loses
  any text that was beside it, so each held frame carries its view's caption
  burned in, and a view may instead open on a full title card.
* **Interpolated motion says so on the frame.** Between two views the camera is
  moved by interpolation. This project requires interpolated motion to be
  labelled wherever it is shown (``CLAUDE.md`` A2), so every moving frame
  carries ``INTERPOLATED CAMERA MOVE — not a trajectory``. A reader who scrubs
  to the middle of the move sees the label on that very frame.
* **A change of structure is a cut, never a move.** Nothing meaningful lies
  between two different sets of coordinates, so the frame plan refuses to
  interpolate across one and says ``cut`` instead.

Frame sizes, frame counts and the text positions here are **interface
geometry** — pixels and frames — and are exempt from the registered-parameter
rule for the same reason a widget size is: no measured quantity depends on
them. The camera values they interpolate come from the saved sessions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np

from .animation import write_gif, write_mp4

__all__ = ["StoryFrame", "frame_plan", "camera_between", "nlerp_quaternion",
           "title_card_image", "caption_frame", "write_storyboard",
           "INTERPOLATION_LABEL"]

#: Burned onto every frame built by interpolating between two saved views.
INTERPOLATION_LABEL = "INTERPOLATED CAMERA MOVE — not a trajectory"

# Interface geometry: text insets in pixels and the text size as a fraction of
# the frame width. Exempt from the parameter registry — see the module
# docstring.
_MARGIN = 16
_TEXT_FRACTION = 58

#: TrueType faces tried for the burned-in text, in order. Pillow's built-in
#: bitmap font has no em dash and no Å, so ``INTERPOLATED CAMERA MOVE — not a
#: trajectory`` burns in with a missing-glyph box where the dash belongs, and
#: its fixed 11 px height is barely legible on a 900 px frame.
_FONT_CANDIDATES = (
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)


@dataclass
class StoryFrame:
    """One frame of the movie, and what it is a frame of."""

    index: int
    #: Which storyboard view this frame belongs to.
    view: int
    #: The view being moved away from, or ``-1`` on a held or cut frame.
    moving_from: int = -1
    #: 0 at the start of a move, 1 at its end. 1.0 on a held frame.
    t: float = 1.0
    interpolated: bool = False
    title_card: bool = False
    caption: str = ""
    meta: dict = field(default_factory=dict)

    @property
    def held(self) -> bool:
        return not self.interpolated and not self.title_card

    def label(self) -> str:
        """The second line of text the frame carries, or ``""``."""
        return INTERPOLATION_LABEL if self.interpolated else ""


def frame_plan(storyboard) -> list[StoryFrame]:
    """Every frame the storyboard will produce, in order.

    Pure: takes a :class:`piezo1.io.storyboard.Storyboard` and returns
    descriptors, touching no GL context. That is what lets the ordering, the
    interpolation flags and the frame count be checked without a display.
    """
    frames: list[StoryFrame] = []
    for index, view in enumerate(storyboard.views):
        kind = storyboard.transition_kind(index)
        if kind == "interpolated":
            n_move = max(int(view.move_frames), 0)
            for step in range(n_move):
                # (step + 1) / n so the last moving frame lands exactly on the
                # view; a move that stopped short would leave the held frames
                # jumping the remainder.
                frames.append(StoryFrame(
                    index=len(frames), view=index, moving_from=index - 1,
                    t=float(step + 1) / max(n_move, 1), interpolated=True,
                    caption=view.caption))
        if view.title_card:
            frames.append(StoryFrame(index=len(frames), view=index,
                                     title_card=True, caption=view.caption))
        for _ in range(max(int(view.hold_frames), 1)):
            frames.append(StoryFrame(index=len(frames), view=index,
                                     caption=view.caption))
    return frames


def nlerp_quaternion(a, b, t: float) -> np.ndarray:
    """Normalised linear interpolation between two ``(w, x, y, z)`` rotations.

    The sign of ``b`` is flipped when the two point into opposite hemispheres:
    ``q`` and ``-q`` are the same rotation, and interpolating between them
    without the flip swings the camera the long way round — 180° of spin
    between two views a degree apart.
    """
    qa = np.asarray(a, dtype=float)
    qb = np.asarray(b, dtype=float)
    if float(qa @ qb) < 0.0:
        qb = -qb
    out = (1.0 - float(t)) * qa + float(t) * qb
    norm = float(np.linalg.norm(out))
    return qa / max(float(np.linalg.norm(qa)), 1e-12) if norm < 1e-9 else out / norm


def camera_between(session_a, session_b, t: float) -> tuple:
    """Camera state a fraction ``t`` of the way from one session to another.

    Returns ``(rotation, pivot, distance)``. Distance is interpolated
    geometrically rather than linearly: the camera's effect on apparent size is
    multiplicative, so a linear ramp from 600 Å to 150 Å spends most of the
    move almost stationary and then rushes.
    """
    t = float(np.clip(t, 0.0, 1.0))
    rotation = nlerp_quaternion(session_a.camera_rotation,
                                session_b.camera_rotation, t)
    pivot = ((1.0 - t) * np.asarray(session_a.camera_pivot, dtype=float)
             + t * np.asarray(session_b.camera_pivot, dtype=float))
    d0 = max(float(session_a.camera_distance), 1e-6)
    d1 = max(float(session_b.camera_distance), 1e-6)
    distance = float(d0 * (d1 / d0) ** t)
    return rotation, pivot, distance


def title_card_image(size: tuple[int, int], title: str, caption: str,
                     subcaption: str = ""):
    """A plain card carrying one view's caption, for a cut between structures."""
    from PIL import Image, ImageDraw

    width, height = size
    img = Image.new("RGB", (width, height), (14, 17, 23))
    draw = ImageDraw.Draw(img)
    big, big_line = _metrics(width, _TEXT_FRACTION - 22)
    font, line = _metrics(width)
    y = height // 2 - big_line * 2
    draw.text((_MARGIN * 2, y), title, fill=(232, 240, 255), font=big)
    y += big_line
    for text in _wrap(caption, width, big):
        y += big_line
        draw.text((_MARGIN * 2, y), text, fill=(196, 208, 226), font=big)
    if subcaption:
        draw.text((_MARGIN * 2, height - _MARGIN - line), subcaption,
                  fill=(150, 160, 178), font=font)
    return img


def caption_frame(img, frame: StoryFrame, subcaption: str = ""):
    """Burn a frame's caption, and its interpolation label, into the image."""
    from PIL import ImageDraw

    draw = ImageDraw.Draw(img)
    width, height = img.size
    font, line = _metrics(width)
    y = _MARGIN
    for text in _wrap(frame.caption, width, font):
        draw.text((_MARGIN, y), text, fill=(232, 240, 255), font=font)
        y += line
    label = frame.label()
    if label:
        # A band in the warning hue: a reader who scrubs to one moving frame
        # must see on that frame that it is not a trajectory.
        draw.rectangle([0, height - _MARGIN - line - 6, width, height],
                       fill=(46, 33, 14))
        draw.text((_MARGIN, height - _MARGIN - line), label,
                  fill=(247, 183, 92), font=font)
    elif subcaption:
        draw.text((_MARGIN, height - _MARGIN - line), subcaption,
                  fill=(150, 160, 178), font=font)
    return img


@lru_cache(maxsize=8)
def _font(size: int):
    """A TrueType face at ``size`` px, or Pillow's bitmap font if none loads."""
    from PIL import ImageFont

    for path in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    try:                                   # matplotlib ships DejaVu Sans
        from matplotlib import font_manager

        return ImageFont.truetype(font_manager.findfont("DejaVu Sans"), size)
    except Exception:
        return ImageFont.load_default()


def _metrics(width_px: int, fraction: int = _TEXT_FRACTION) -> tuple:
    """The face and line height for text burned onto a frame this wide."""
    size = max(11, int(width_px / max(fraction, 1)))
    return _font(size), int(size * 1.5)


def _wrap(text: str, width_px: int, font) -> list[str]:
    """Break a caption into at most four lines that fit the frame."""
    room = width_px - 3 * _MARGIN

    def fits(candidate: str) -> bool:
        try:
            return font.getlength(candidate) <= room
        except Exception:                  # a face without metrics
            return len(candidate) * 6 <= room

    words, lines, current = str(text).split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and not fits(candidate):
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines[:4]


def write_storyboard(frames: list, path: str | Path, fps: int = 20) -> Path:
    """Write the captioned frames as a GIF or an MP4, by suffix.

    Delegates to the project's own writers rather than encoding anything here,
    so a storyboard movie and a morph animation come out of the same code.
    """
    path = Path(path)
    if not frames:
        raise ValueError("no frames to write — the storyboard is empty")
    if path.suffix.lower() == ".gif":
        return write_gif(frames, path, fps=fps)
    return write_mp4(frames, path, fps=fps)
