"""Hold distance-to-the-gate fixed before reading a pocket's mechanics.

``prs_gate_response`` falls off with distance from the gate by construction, so
a pocket near the gate scores high for being near it. Measured on 7WLT over
1353 residues: rho(prs_gate_response, distance_to_gate) = -0.701,
rho(gating_amplitude, distance) = +0.497, rho(betweenness, distance) = +0.208.
The size-matched null cannot repair that: it matches how *big* a patch is, not
where it sits.

The control follows ``constraint_mechanics.partial_spearman`` and its reason:
the confounder is monotone and not linear, so **rank first, then regress**.
Each per-residue column is replaced by the residual of its rank (scaled to
[0, 1]) after the rank of ``distance_to_gate`` is regressed out; a pocket is
aggregated over those residuals exactly as it is over the raw column, and a
null is drawn on the same residuals. Raw and controlled values are always
reported together -- never one alone.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import rankdata

from .constraint_mechanics import partial_spearman
from .features import ResidueFeatures

__all__ = ["rank_residual", "controlled_columns", "distance_partial",
           "CONTROLLED"]

#: columns whose distance dependence is removed (distance itself is the control)
CONTROLLED = ("gating_amplitude", "prs_gate_response", "betweenness")

_CACHE: dict = {}


def rank_residual(values: np.ndarray, distance: np.ndarray) -> np.ndarray:
    """Rank of ``values`` with the rank of ``distance`` regressed out.

    In rank units divided by n, so the result is comparable between columns.
    Rows where either input is not finite come back NaN. Mean is 0 over the
    scored rows by construction (an intercept is fitted).
    """
    v = np.asarray(values, float)
    d = np.asarray(distance, float)
    ok = np.isfinite(v) & np.isfinite(d)
    out = np.full(v.shape, np.nan)
    if ok.sum() < 3:
        return out
    n = ok.sum()
    rv = rankdata(v[ok]) / n
    rd = rankdata(d[ok]) / n
    design = np.column_stack([np.ones(n), rd])
    coef, *_ = np.linalg.lstsq(design, rv, rcond=None)
    out[ok] = rv - design @ coef
    return out


def controlled_columns(table: ResidueFeatures) -> dict[str, np.ndarray]:
    """Distance-controlled version of every column in :data:`CONTROLLED`."""
    key = id(table)
    if key not in _CACHE:
        d = table.column("distance_to_gate")
        _CACHE[key] = (table, {n: rank_residual(table.column(n), d)
                               for n in CONTROLLED})
    return _CACHE[key][1]


def distance_partial(values: np.ndarray, target: np.ndarray,
                     distance: np.ndarray) -> float:
    """Spearman of ``values`` with ``target``, ``distance`` held fixed.

    A thin wrapper of ``constraint_mechanics.partial_spearman`` (one control),
    NaN rows dropped. Used for per-pocket statistics (the wedge) that have no
    per-residue column to residualise.
    """
    v, t, d = (np.asarray(a, float) for a in (values, target, distance))
    ok = np.isfinite(v) & np.isfinite(t) & np.isfinite(d)
    return partial_spearman(v[ok], t[ok], d[ok][:, None])
