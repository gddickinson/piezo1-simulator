"""Profiles and frames: the cross-section swept along a chain, and how it is turned.

Split from :mod:`piezo1.render.cartoon` at the project's 500-line limit, along
the seam the module already had: this is the geometry that decides **which way
a ribbon faces**, and the rest of the builder is what sweeps it. The two fail
differently. A mistake here corrugates every helix in the picture at once -- it
did, twice -- and a mistake there loses one arrowhead.
"""

from __future__ import annotations

import numpy as np

__all__ = ["profile_points", "peptide_frames", "helix_radials", "_runs",
           "_transport_side", "_unit"]


def _unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n > 1e-9, n, 1.0)


def profile_points(kind: str, sides: int, barbell: float = 0.5):
    """Unit cross-section as ``(offsets, normals)``, each ``(k, 2)``.

    The two differ wherever an edge is sharp: a rectangle's corner needs the
    same point twice, once with each face's normal, or the lighting rounds
    the corner off and the "sharp edges" of a PyMOL strand are lost.
    """
    if kind == "rectangle":
        offs, norms = [], []
        # Four sides, each a pair of corners carrying that side's normal.
        corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
        normals = [(0, 1), (-1, 0), (0, -1), (1, 0)]
        for i in range(4):
            a = corners[i]
            b = corners[(i + 1) % 4]
            offs += [a, b]
            norms += [normals[(i + 1) % 4], normals[(i + 1) % 4]]
        return np.array(offs, float), np.array(norms, float)
    if kind == "barbell":
        # A rectangle whose middle is pinched: two rails joined by a thin bar.
        f = float(barbell)
        us = np.array([1.0, 0.45, -0.45, -1.0])
        vs = np.array([1.0, f, f, 1.0])
        top = np.stack([us, vs], axis=1)
        bottom = np.stack([us[::-1], -vs[::-1]], axis=1)
        offs = np.vstack([top, bottom])
        norms = np.vstack([np.tile([0.0, 1.0], (4, 1)),
                           np.tile([0.0, -1.0], (4, 1))])
        return offs, norms
    theta = np.linspace(0.0, 2.0 * np.pi, max(int(sides), 4), endpoint=False)
    offs = np.stack([np.cos(theta), np.sin(theta)], axis=1)
    return offs, offs.copy()


# --------------------------------------------------------------------------
# Orientation
# --------------------------------------------------------------------------

def peptide_frames(ca: np.ndarray, o: np.ndarray | None,
                   control: np.ndarray | None = None,
                   helix: np.ndarray | None = None):
    """Per-residue ``(tangent, side, up)`` from the chain and its carbonyls.

    ``up`` is the flat face's normal and ``side`` its width direction.

    Outside helices the construction is Carson & Bugg's: with A the chain
    direction and B the carbonyl, the face normal is A x B and the width
    runs along B with A taken out of it. In a sheet that puts the broad face
    across the sheet and the width along the hydrogen bonds, which is what
    makes neighbouring strands agree instead of each twisting its own way.

    A helix is the exception, and it has to be. Its ribbon is swept along
    the *smoothed* axis, where the chain direction is the axis itself and
    the carbonyls run parallel to it — A x B is then ill-conditioned, and
    the frame it gives turns the ribbon into a stack of fins. So inside a
    helix the face normal is the radius, from the smoothed axis out to the
    C-alpha: the ribbon lies on the surface of the helix barrel and turns
    with it, which is the twisted tape every viewer draws.

    ``o`` holds each residue's backbone oxygen, with NaN where the file has
    none. Residues without one borrow their neighbour's side vector, so a
    C-alpha-only model still gets a frame — it is simply a transported one.

    Consecutive side vectors are flipped to agree. In a strand the carbonyls
    alternate from one face to the other, so taking them as they come twists
    the ribbon 180 degrees per residue, which is exactly the artefact this
    function exists to remove.
    """
    ca = np.asarray(ca, float)
    n = len(ca)
    path = ca if control is None else np.asarray(control, float)
    tangent = np.gradient(path, axis=0)
    tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1e-9)

    up = np.full((n, 3), np.nan)
    if o is not None:
        co = np.asarray(o, float) - ca
        good = np.isfinite(co).all(axis=1)
        if good.any():
            normal = np.cross(tangent, co)
            norm = np.linalg.norm(normal, axis=1)
            ok = good & (norm > 1e-6)
            up[ok] = normal[ok] / norm[ok][:, None]

    if helix is not None and np.any(helix):
        radial = helix_radials(ca, np.asarray(helix, bool))
        norm = np.linalg.norm(radial, axis=1)
        take = np.asarray(helix, bool) & (norm > 1e-3)
        up[take] = radial[take] / norm[take][:, None]

    # Fill the gaps, then make neighbours agree.
    if not np.isfinite(up).all():
        fallback = _transport_side(path, tangent)
        missing = ~np.isfinite(up).all(axis=1)
        up[missing] = fallback[missing]
    # Make neighbouring faces agree — but never inside a helix. There the
    # radius legitimately turns about 100 degrees per residue, so a rule that
    # flips anything past 90 flips every residue, and the ribbon tears into
    # the shreds that this guard exists to prevent. A carbonyl, by contrast,
    # really does alternate from face to face along a strand.
    in_helix = (np.zeros(n, bool) if helix is None
                else np.asarray(helix, bool))
    for i in range(1, n):
        if not in_helix[i] and np.dot(up[i], up[i - 1]) < 0.0:
            up[i] = -up[i]
    # Two smoothing passes over the face normals. A real helix is not an
    # ideal one: its radius wobbles by a few degrees per residue, and the
    # ribbon picks that up as a serrated edge.
    for _ in range(2):
        nbr = np.vstack([up[:1], up[:-1]]) + np.vstack([up[1:], up[-1:]])
        up = _unit(up + 0.5 * nbr)
    up -= np.einsum("ij,ij->i", up, tangent)[:, None] * tangent
    up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-9)
    side = np.cross(up, tangent)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    return tangent, side, up


def helix_radials(ca: np.ndarray, helix: np.ndarray) -> np.ndarray:
    """Outward radius of each helix residue from its own helix's axis.

    One axis per run of helix, fitted as the first principal component of
    that run's C-alpha positions. The radius turns about 100 degrees per
    residue, which is what makes the ribbon wind round the barrel once every
    3.6 residues — the spiral every viewer draws. Taking the radius from the
    smoothed path instead would be measuring the coil against itself.
    """
    out = np.zeros_like(ca)
    for lo, hi in _runs(helix):
        block = ca[lo:hi]
        if len(block) < 4:
            continue
        centre = block.mean(axis=0)
        axis = np.linalg.svd(block - centre, full_matrices=False)[2][0]
        rel = block - centre
        out[lo:hi] = rel - np.outer(rel @ axis, axis)
    return out


def _runs(mask: np.ndarray):
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(idx) > 1)
    starts = np.concatenate([[idx[0]], idx[breaks + 1]])
    ends = np.concatenate([idx[breaks], [idx[-1]]]) + 1
    return list(zip(starts, ends, strict=True))


def _transport_side(ca: np.ndarray, tangent: np.ndarray) -> np.ndarray:
    """A side vector carried along the chain, for residues with no carbonyl."""
    n = len(ca)
    out = np.zeros((n, 3))
    ref = np.array([0.0, 0.0, 1.0])
    if abs(np.dot(ref, tangent[0])) > 0.9:
        ref = np.array([0.0, 1.0, 0.0])
    prev = np.cross(tangent[0], ref)
    prev /= max(np.linalg.norm(prev), 1e-9)
    for i in range(n):
        v = prev - np.dot(prev, tangent[i]) * tangent[i]
        nrm = np.linalg.norm(v)
        prev = v / nrm if nrm > 1e-9 else prev
        out[i] = prev
    return out


# --------------------------------------------------------------------------
# Sweeping
# --------------------------------------------------------------------------
