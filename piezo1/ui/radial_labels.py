"""Where a label's text sits when it is pushed out from what it labels.

A label carries a pixel offset: the direction its text sits in, frozen at
the moment the label was made. Turn the model and the text that stood
clear of it swings across it, its leader crossing everything between, and
the label stops looking attached to the residue it names.

A radial label carries a distance instead of a direction. The direction is
worked out for each frame from where the labelled things are on screen
now: out from the middle of the set, so the names stand around the outside
of what they name however the model is turned, and the leader lines are
short and do not cross.
"""

from __future__ import annotations

import math

__all__ = ["radial_offsets", "RADIAL_FALLBACK"]

#: Direction for a label whose anchor lands on the middle of the set,
#: where "outwards" has no answer. To the right, as a page sets a label
#: it cannot place.
RADIAL_FALLBACK = (1.0, 0.0)

#: No label is pushed out less than this, in pixels: closer than two lines
#: of text and the name sits on the thing it names.
MIN_REACH = 34.0


#: Above this ratio of the set's two spreads it is treated as a line, and
#: the labels are set to one side of it rather than outward from its
#: middle. Twelve residues down a pore are a line: outward from their
#: middle puts half the names at one end and half at the other, on top of
#: the thing they label, where the printed panel puts them in a column
#: clear of it.
LINE_RATIO = 4.0


def _axes(points):
    """The set's middle, its long direction and the perpendicular to it."""
    n = len(points)
    cx = sum(p[0] for p in points) / n
    cy = sum(p[1] for p in points) / n
    sxx = sum((p[0] - cx) ** 2 for p in points) / n
    syy = sum((p[1] - cy) ** 2 for p in points) / n
    sxy = sum((p[0] - cx) * (p[1] - cy) for p in points) / n
    # Eigenvalues of the 2x2 covariance, largest first.
    half = (sxx + syy) / 2.0
    root = math.sqrt(max(((sxx - syy) / 2.0) ** 2 + sxy * sxy, 0.0))
    big, small = half + root, max(half - root, 1e-9)
    if abs(sxy) > 1e-9:
        ux, uy = big - syy, sxy
    else:
        ux, uy = (1.0, 0.0) if sxx >= syy else (0.0, 1.0)
    length = math.hypot(ux, uy) or 1.0
    ux, uy = ux / length, uy / length
    return (cx, cy), (ux, uy), (-uy, ux), big / small


def radial_offsets(points, reaches) -> list:
    """One (dx, dy) per point: clear of what the labels name.

    `points` are screen positions, `reaches` the pixels each label is set
    out by; a reach of 0 means the label keeps its own offset and gets
    ``None`` here. A compact set is labelled outward from its middle; a
    set strung out along a line, which is what a pore's lining residues
    are, is labelled to one side of that line, the side most of them
    already lean to.
    """
    live = [p for p, reach in zip(points, reaches, strict=False)
            if reach and p is not None and p[0] is not None]
    if not live:
        return [None] * len(points)
    (cx, cy), _long, perp, ratio = _axes(live)
    # A reach is written for a panel that fills the frame. On a close-up
    # of four side chains the same 86 px throws the names off the edge of
    # the picture, so it is cut to the size of what is being labelled and
    # never below the height of two lines of text.
    spread = max((math.hypot(p[0] - cx, p[1] - cy) for p in live),
                 default=0.0)
    cap = max(MIN_REACH, spread)
    side = 0.0
    if ratio > LINE_RATIO:
        lean = sum((p[0] - cx) * perp[0] + (p[1] - cy) * perp[1]
                   for p in live)
        side = 1.0 if lean >= 0 else -1.0
    out = []
    for (point, reach) in zip(points, reaches, strict=False):
        if not reach or point is None or point[0] is None:
            out.append(None)
            continue
        reach = min(float(reach), cap)
        if side:
            out.append((perp[0] * reach * side, perp[1] * reach * side))
            continue
        dx, dy = point[0] - cx, point[1] - cy
        length = math.hypot(dx, dy)
        if length < 1e-3:
            dx, dy = RADIAL_FALLBACK
            length = 1.0
        out.append((dx / length * reach, dy / length * reach))
    return out
