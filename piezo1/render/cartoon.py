"""Cartoon geometry: oriented ribbons, flat arrows, helix rods and putty.

What separates a cartoon that looks like a journal figure from one that does
not is **which way the flat face points**. Richardson's ribbons, and every
implementation since Carson & Bugg's, turn the ribbon with the peptide plane:
the face is perpendicular to the carbonyl C=O of each residue. A helix drawn
that way shows its broad face along the axis; a strand's face agrees with its
neighbours in a sheet. Carried along by an arbitrary transported frame — which
is what this module replaces — the ribbon rolls as it goes, and a sheet comes
out as a bundle of twisted tapes.

The shapes themselves are data (:mod:`piezo1.render.style_spec`); this module
sweeps them. Nothing here imports Qt or OpenGL.

References: Richardson JS (1981) Adv Protein Chem 34:167; Carson M, Bugg CE
(1986) J Mol Graph 4:121; Li H, Wei X (2024) Curr Issues Mol Biol 46:1318
reviews the representation families this implements.
"""

from __future__ import annotations

import numpy as np

from .cartoon_frames import (
    _unit,
    helix_radials,
    peptide_frames,
    profile_points,
)
from .geometry_builders import Mesh, _cap, build_tube
from .spline import SS_HELIX, SS_STRAND, catmull_rom, smooth_path

__all__ = ["build_cartoon_oriented", "peptide_frames", "profile_points",
           "putty_radii", "helix_runs", "helix_radials"]


# --------------------------------------------------------------------------
# Cross-sections
# --------------------------------------------------------------------------

def _sweep_oriented(path, side, up, half_w, half_h, colors, offs, norms,
                    cap: bool = True) -> Mesh:
    """Sweep one cross-section along a path with a given frame per sample."""
    n = len(path)
    k = len(offs)
    if n < 2:
        return Mesh.empty()
    u = offs[None, :, 0, None] * half_w[:, None, None] * side[:, None, :]
    v = offs[None, :, 1, None] * half_h[:, None, None] * up[:, None, :]
    positions = path[:, None, :] + u + v
    nrm = (norms[None, :, 0, None] * side[:, None, :]
           + norms[None, :, 1, None] * up[:, None, :])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-9)

    i = np.arange(n - 1)[:, None] * k
    j = np.arange(k)[None, :]
    jn = (j + 1) % k
    a, b = i + j, i + jn
    c, d = i + k + jn, i + k + j
    tris = np.concatenate([
        np.stack([a, b, c], axis=-1).reshape(-1, 3),
        np.stack([a, c, d], axis=-1).reshape(-1, 3),
    ]).astype(np.int32)

    mesh = Mesh(positions.reshape(-1, 3).astype(np.float32),
                nrm.reshape(-1, 3).astype(np.float32),
                np.repeat(colors, k, axis=0).astype(np.float32),
                tris.ravel())
    if cap:
        tangent = np.gradient(path, axis=0)
        tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1e-9)
        flat = positions.reshape(-1, 3)
        mesh = mesh.concat(_cap(path[0], -tangent[0], flat[:k],
                                colors[0], flip=True))
        mesh = mesh.concat(_cap(path[-1], tangent[-1], flat[(n - 1) * k: n * k],
                                colors[-1], flip=False))
    return mesh


def _ramp(values: np.ndarray, m: int) -> np.ndarray:
    """Resample a per-residue array onto m path samples."""
    n = len(values)
    if n == m:
        return values
    return np.interp(np.arange(m), np.linspace(0, m - 1, n), values)


def _pick(values: np.ndarray, m: int) -> np.ndarray:
    n = len(values)
    idx = np.clip((np.arange(m) / max(m - 1, 1) * (n - 1)).astype(int), 0, n - 1)
    return np.asarray(values)[idx]


# --------------------------------------------------------------------------
# Putty
# --------------------------------------------------------------------------

def putty_radii(values: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Per-residue tube radii from a per-residue quantity, clipped to [lo, hi].

    The MolMol "sausage" and PyMOL "putty" convention: a thicker tube is a
    less certain position. The scaling is linear between the 5th and 95th
    percentiles of the values present, so one outlying B-factor cannot flatten
    everything else onto the minimum.
    """
    v = np.asarray(values, float)
    finite = v[np.isfinite(v)]
    if finite.size == 0:
        return np.full(len(v), (lo + hi) * 0.5)
    p5, p95 = np.percentile(finite, [5, 95])
    if p95 - p5 < 1e-9:
        return np.full(len(v), (lo + hi) * 0.5)
    t = np.clip((v - p5) / (p95 - p5), 0.0, 1.0)
    t[~np.isfinite(t)] = 0.5
    return lo + t * (hi - lo)


# --------------------------------------------------------------------------
# Secondary-structure runs
# --------------------------------------------------------------------------

def helix_runs(ss: np.ndarray, kind: int = SS_HELIX):
    """Index ranges ``(start, stop)`` of consecutive residues of one class."""
    ss = np.asarray(ss)
    runs = []
    start = None
    for i, s in enumerate(ss):
        if s == kind and start is None:
            start = i
        elif s != kind and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(ss)))
    return runs


def _rod(ca: np.ndarray, colors: np.ndarray, radius: float,
         sides: int) -> Mesh:
    """One helix as a straight cylinder along its own axis.

    The axis is the first principal component of the helix's C-alpha
    positions, and the rod runs between the projections of the first and last
    residue onto it — so the rod starts and ends where the helix does rather
    than at a fitted midpoint.
    """
    if len(ca) < 3:
        return Mesh.empty()
    centre = ca.mean(axis=0)
    axis = np.linalg.svd(ca - centre, full_matrices=False)[2][0]
    t = (ca - centre) @ axis
    if t[-1] < t[0]:
        axis, t = -axis, -t
    ends = np.array([centre + t.min() * axis, centre + t.max() * axis])
    path = np.linspace(ends[0], ends[1], max(len(ca), 4))
    col = _pick(colors, len(path))
    return build_tube(path, col, radius=radius, sides=sides, subdivisions=1,
                      smoothing=0)


# --------------------------------------------------------------------------
# The builder
# --------------------------------------------------------------------------

def build_cartoon_oriented(ca: np.ndarray, ss: np.ndarray, colors: np.ndarray,
                           spec, o: np.ndarray | None = None,
                           values: np.ndarray | None = None) -> Mesh:
    """One chain segment as a cartoon, shaped by ``spec``.

    ``o`` is the per-residue backbone oxygen (NaN where absent) and drives the
    orientation; ``values`` is the per-residue quantity a putty tube is sized
    by. Helices drawn as rods are emitted separately and the ribbon carries
    straight through behind them, so a rod never leaves a gap in the chain.
    """
    ca = np.asarray(ca, float)
    ss = np.asarray(ss)
    n = len(ca)
    if n < 3:
        return Mesh.empty()

    control = smooth_path(ca, passes=max(int(spec.helix_smoothing), 1))
    is_helix = ss == SS_HELIX
    if spec.helix == "ribbon" and is_helix.any():
        # Pull each helix towards its own axis, keeping `helix_coil_fraction`
        # of the coil. The ribbon has to wind round something, and the real
        # 3.3 A radius is too wide for a 2.6 A ribbon at a 5.4 A pitch.
        radial = helix_radials(ca, is_helix)
        control = control.copy()
        f = spec.helix_coil_fraction
        if f < 0.0:
            mean_r = float(np.linalg.norm(radial[is_helix], axis=1).mean())
            f = float(np.clip(spec.helix_width / max(mean_r, 1e-6), 0.0, 1.0))
        control[is_helix] = (ca[is_helix] - radial[is_helix]
                             + f * radial[is_helix])

    sub = max(int(spec.subdivisions), 1)
    path = catmull_rom(control, sub)
    m = len(path)

    # The carbonyl belongs to the residue, but the tangent belongs to the
    # curve actually being swept: a helix is swept along its smoothed axis,
    # and a frame built on the raw tangent would not lie on it.
    _t, side, up = peptide_frames(
        ca, o if spec.orient == "peptide" else None, control=control,
        helix=is_helix if spec.helix == "ribbon" else None)
    tan_p = np.gradient(path, axis=0)
    tan_p /= np.maximum(np.linalg.norm(tan_p, axis=1, keepdims=True), 1e-9)
    # Interpolate the face normal linearly between residues and rebuild the
    # frame from it, so the ribbon turns evenly along a residue rather than
    # in steps at each one.
    up_p = _interp_vectors(up, m)
    up_p = _unit(up_p - np.einsum("ij,ij->i", up_p, tan_p)[:, None] * tan_p)
    side_p = _unit(np.cross(up_p, tan_p))

    col = _pick(np.asarray(colors, float), m)
    hw, hh, section = _dimensions(ss, spec, values, m)

    mesh = Mesh.empty()
    if spec.helix == "rod":
        for lo, hi in helix_runs(ss):
            if hi - lo >= 4:
                mesh = mesh.concat(_rod(ca[lo:hi], colors[lo:hi],
                                        spec.rod_radius, max(spec.sides, 8)))
    if spec.helix == "coil":
        # The turns are the point, so the helix is swept from the raw trace
        # as a round tube and the ribbon skips it.
        for lo, hi in helix_runs(ss):
            if hi - lo >= 4:
                mesh = mesh.concat(build_tube(ca[lo:hi], colors[lo:hi],
                                              radius=spec.coil_radius,
                                              sides=max(spec.sides // 2, 6),
                                              subdivisions=sub, smoothing=0))

    for kind, mask in _sections(section):
        if mask.sum() < 2:
            continue
        offs, norms = profile_points(kind, spec.sides, spec.barbell_factor)
        for lo, hi in _mask_runs(mask):
            if hi - lo < 2:
                continue
            mesh = mesh.concat(_sweep_oriented(
                path[lo:hi], side_p[lo:hi], up_p[lo:hi], hw[lo:hi], hh[lo:hi],
                col[lo:hi], offs, norms))
    return mesh


def _interp_vectors(v: np.ndarray, m: int) -> np.ndarray:
    """Linear interpolation of a unit-vector series onto m samples."""
    n = len(v)
    if n == m:
        return np.asarray(v, float)
    t = np.linspace(0.0, n - 1, m)
    lo = np.clip(np.floor(t).astype(int), 0, n - 1)
    hi = np.clip(lo + 1, 0, n - 1)
    f = (t - lo)[:, None]
    return _unit((1.0 - f) * v[lo] + f * v[hi])


def _sections(section: np.ndarray):
    for kind in ("oval", "rectangle", "barbell", "none"):
        if kind == "none":
            continue
        yield kind, section == kind


def _mask_runs(mask: np.ndarray):
    """Contiguous True runs, extended by one sample so pieces meet."""
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(idx) > 1)
    runs = []
    start = idx[0]
    for b in breaks:
        runs.append((start, idx[b] + 2))
        start = idx[b + 1]
    runs.append((start, idx[-1] + 2))
    return [(lo, min(hi, len(mask) + 1)) for lo, hi in runs]


def _dimensions(ss: np.ndarray, spec, values, m: int):
    """Half-width, half-height and cross-section name for every path sample."""
    n = len(ss)
    hw = np.full(n, spec.loop_radius)
    hh = np.full(n, spec.loop_radius)
    section = np.full(n, "oval", dtype=object)

    if spec.loop == "thin":
        hw[:] = hh[:] = spec.loop_radius * 0.5

    if spec.putty and values is not None:
        r = putty_radii(np.asarray(values, float), spec.putty_min,
                        spec.putty_max)
        hw[:] = hh[:] = r

    helix = ss == SS_HELIX
    strand = ss == SS_STRAND
    if spec.helix == "ribbon" and not spec.putty:
        hw[helix] = spec.helix_width
        hh[helix] = spec.helix_thickness
        section[helix] = spec.xsection
    elif spec.helix == "tube" and not spec.putty:
        hw[helix] = hh[helix] = spec.loop_radius

    if spec.strand in ("arrow", "ribbon") and not spec.putty:
        hw[strand] = spec.strand_width
        hh[strand] = spec.strand_thickness
        section[strand] = spec.strand_section()
        if spec.strand == "arrow":
            hw = _arrowheads(hw, strand, spec)

    hw_p = _ramp(hw, m)
    hh_p = _ramp(hh, m)
    sec_p = _pick(section, m)
    if spec.helix in ("rod", "coil"):
        # The helix is drawn by its own builder; blank it from the sweep but
        # keep the first and last sample so the loop meets it.
        helix_p = _pick(helix.astype(int), m).astype(bool)
        sec_p[helix_p] = "none"
    return hw_p, hh_p, sec_p


def _arrowheads(hw: np.ndarray, strand: np.ndarray, spec) -> np.ndarray:
    """Widen the last residues of each strand into a head, then taper.

    A head needs a *step*: the shaft stays its own width right up to the
    base, the base jumps out to `arrow_scale`, and the point narrows to
    nothing. Ramping the width from the middle of the strand — which is what
    an interpolated width does on its own — gives a leaf, not an arrow.
    """
    hw = hw.copy()
    k = max(int(spec.arrow_residues), 1)
    # `strand & ~roll(strand, -1)` alone wraps: a chain whose last residue is
    # a strand has no "next" to compare with, the wrap makes it look like the
    # middle of one, and the last strand of the chain loses its head.
    nxt = np.zeros(len(strand), bool)
    nxt[:-1] = strand[1:]
    ends = np.flatnonzero(strand & ~nxt)
    for e in ends:
        lo = max(e - k + 1, 0)
        span = e - lo + 1
        hw[lo:e + 1] = np.linspace(spec.strand_width * spec.arrow_scale,
                                   spec.strand_width * 0.15, span)
    return hw
