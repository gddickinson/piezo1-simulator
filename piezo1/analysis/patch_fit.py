"""Fitting a handful of patch-clamp points, and refusing when there are too few.

Two fits, and one rule that matters more than either: **a fitted parameter is
reported with its standard error and the number of points behind it, or it is
not reported.** A slope conductance quoted as "31 pS" from four points looks
exactly like one from four hundred, and the whole question a reader brings to
this window — does my recording agree with the published value — cannot be
answered without the spread on both sides.

So this module is a measuring instrument in the strict sense this project uses
the phrase: it returns a plausible number for any input at all, including
inputs that contain no information about the quantity. A line through two
points has zero residual degrees of freedom and therefore *no* standard error,
and a Boltzmann fitted to a series that never crosses its own midpoint places
that midpoint by extrapolation. Both are refused by name rather than returned:

* fewer than ``patch.min_points_line`` (3) current-voltage pairs;
* fewer than ``patch.min_points_boltzmann`` (4) pressure/open-probability pairs;
* every x identical — a fit with nothing to fit against;
* an open-probability range below ``patch.min_po_range`` (0.2) — a flat series.

A refusal carries the reason and no numbers. Returning a number beside a
warning is what makes an uncalibrated instrument dangerous: the number gets
quoted and the warning does not.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..parameters import PARAMETERS as _P

__all__ = ["Fit", "fit_line", "fit_boltzmann", "boltzmann"]


@dataclass(frozen=True)
class Fit:
    """One fit: its parameters with standard errors, or a refusal.

    ``values`` and ``errors`` share their keys. ``refusal`` being non-empty
    means both are empty — there is no partial answer here.
    """

    kind: str
    n_points: int
    values: dict = field(default_factory=dict)
    errors: dict = field(default_factory=dict)
    r_squared: float | None = None
    residual_sd: float | None = None
    refusal: str = ""

    def __bool__(self) -> bool:
        return not self.refusal

    def stated(self, name: str, unit: str = "") -> str:
        """``31.4 +- 2.7 pS (n = 5)`` — never a value without its error."""
        if self.refusal or name not in self.values:
            return self.refusal or f"{name} was not fitted"
        error = self.errors.get(name)
        tail = f" {unit}" if unit else ""
        if name not in self.errors:
            # A derived quantity — the reversal potential is -intercept/slope
            # — whose error this fit does not propagate. Saying "not
            # computable from n points" there would blame the point count for
            # a choice made here.
            return (f"{self.values[name]:.4g}{tail} (n = {self.n_points}); "
                    f"no standard error is propagated for this quantity")
        if error is None or not np.isfinite(error):
            return (f"{self.values[name]:.4g}{tail}, standard error not "
                    f"computable from {self.n_points} points")
        return (f"{self.values[name]:.4g} +- {error:.3g}{tail} "
                f"(n = {self.n_points})")


def _refuse(kind: str, n: int, reason: str) -> Fit:
    return Fit(kind=kind, n_points=n, refusal=reason)


def _clean(x, y) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    keep = np.isfinite(x) & np.isfinite(y)
    return x[keep], y[keep]


def fit_line(x, y, min_points: int | None = None) -> Fit:
    """Least squares through current-voltage pairs, with the slope's error.

    ``x`` in mV and ``y`` in pA gives a slope in pA/mV, which is nS; the
    conductance is reported in pS because that is the unit the single-channel
    literature uses. The conversion is exact and definitional, not a
    parameter.

    The standard error is the textbook one, s/sqrt(Sxx) with
    s^2 = SSR/(n-2). Its denominator is why two points are refused: at n = 2
    the residual sum of squares is identically zero and so is n-2.
    """
    if min_points is None:
        min_points = int(_P.value("patch.min_points_line"))
    x, y = _clean(x, y)
    n = int(x.size)
    if n < min_points:
        return _refuse("line", n, (
            f"{n} usable point{'s' if n != 1 else ''}: a line needs at least "
            f"{min_points} before its slope has a standard error at all "
            f"(at n = 2 the residual sum of squares is identically zero)"))
    sxx = float(((x - x.mean()) ** 2).sum())
    if sxx <= 0.0:
        return _refuse("line", n, (
            f"all {n} points are at the same x value ({x[0]:.4g}), so there "
            f"is no slope to fit"))

    slope = float(((x - x.mean()) * (y - y.mean())).sum() / sxx)
    intercept = float(y.mean() - slope * x.mean())
    residual = y - (slope * x + intercept)
    dof = n - 2
    s2 = float((residual ** 2).sum() / dof)
    se_slope = float(np.sqrt(s2 / sxx))
    se_intercept = float(np.sqrt(s2 * (1.0 / n + x.mean() ** 2 / sxx)))
    syy = float(((y - y.mean()) ** 2).sum())
    r2 = None if syy <= 0.0 else float(1.0 - (residual ** 2).sum() / syy)

    # pA/mV is nS; the literature quotes pS.
    per_nano = 1000.0
    return Fit(kind="line", n_points=n,
               values={"slope_conductance_pS": slope * per_nano,
                       "reversal_potential_mV": (float("nan") if slope == 0.0
                                                 else -intercept / slope),
                       "intercept_pA": intercept},
               errors={"slope_conductance_pS": se_slope * per_nano,
                       "intercept_pA": se_intercept},
               r_squared=r2, residual_sd=float(np.sqrt(s2)))


def boltzmann(pressure, midpoint: float, slope: float) -> np.ndarray:
    """P_open = 1 / (1 + exp(-(P - P50)/k)). ``slope`` is k, in x's units."""
    z = -(np.asarray(pressure, dtype=float) - midpoint) / slope
    return 1.0 / (1.0 + np.exp(np.clip(z, -700.0, 700.0)))


def fit_boltzmann(pressure, open_probability, min_points: int | None = None,
                  min_range: float | None = None) -> Fit:
    """A two-parameter Boltzmann: the midpoint P50 and the slope factor k.

    Saturation is **not** a third free parameter. A Po series that has not
    saturated cannot distinguish a low maximum from a high midpoint, and
    letting the fit choose between them on four points returns whichever the
    optimiser reached first. The maximum is held at 1, and the refusal below
    is what catches a series that never gets near it.
    """
    from scipy.optimize import curve_fit

    if min_points is None:
        min_points = int(_P.value("patch.min_points_boltzmann"))
    if min_range is None:
        min_range = float(_P.value("patch.min_po_range"))
    x, y = _clean(pressure, open_probability)
    n = int(x.size)
    if n < min_points:
        return _refuse("boltzmann", n, (
            f"{n} usable point{'s' if n != 1 else ''}: two free parameters "
            f"need at least {min_points} points before their covariance "
            f"matrix means anything"))
    if float(np.ptp(x)) <= 0.0:
        return _refuse("boltzmann", n, (
            f"all {n} points are at the same pressure ({x[0]:.4g}), so there "
            f"is no curve to fit"))
    if y.min() < 0.0 or y.max() > 1.0:
        return _refuse("boltzmann", n, (
            f"open probability runs {y.min():.3g} to {y.max():.3g}; a "
            f"probability lies in [0, 1], so this column is something else — "
            f"a current, or a percentage that needs dividing by 100"))
    spread = float(np.ptp(y))
    if spread < min_range:
        return _refuse("boltzmann", n, (
            f"open probability spans only {spread:.3g} over these {n} points, "
            f"below the {min_range:g} a midpoint can be read from; the fit "
            f"would place P50 by extrapolating past the data and return a "
            f"standard error larger than the value"))

    order = np.argsort(x)
    x, y = x[order], y[order]
    guess = (float(np.interp(0.5, y, x)) if y[0] <= 0.5 <= y[-1]
             else float(np.median(x)))
    width = max(float(np.ptp(x)) / 4.0, np.finfo(float).eps)
    try:
        popt, pcov = curve_fit(boltzmann, x, y, p0=(guess, width),
                               maxfev=10000)
    except Exception as exc:                       # pragma: no cover - rare
        return _refuse("boltzmann", n, f"the fit did not converge: {exc}")

    errors = np.sqrt(np.diag(pcov)) if np.all(np.isfinite(pcov)) \
        else np.array([np.nan, np.nan])
    residual = y - boltzmann(x, *popt)
    syy = float(((y - y.mean()) ** 2).sum())
    r2 = None if syy <= 0.0 else float(1.0 - (residual ** 2).sum() / syy)
    dof = max(n - 2, 1)
    return Fit(kind="boltzmann", n_points=n,
               values={"midpoint": float(popt[0]), "slope_factor": float(popt[1])},
               errors={"midpoint": float(errors[0]),
                       "slope_factor": float(errors[1])},
               r_squared=r2,
               residual_sd=float(np.sqrt((residual ** 2).sum() / dof)))
