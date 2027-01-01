"""The fitter, calibrated on data whose parameters are known, and on refusals.

A fitter returns a plausible number for any input at all, including inputs that
contain no information about the quantity — which is the shape of every
expensive mistake this project has made. So before it is believed against a
reader's recording it is run on data generated *from* a known slope and a known
midpoint, and on three inputs it must turn down.

The calibration has to be able to fail, so each known-answer case is paired
with the broken instrument it would catch: a fitter returning its own initial
guess would pass a "the midpoint is about 36" test and fail the planted-value
one, and a fitter that reported numbers from two points would pass everything
here except :func:`test_two_points_are_refused_because_they_have_no_error`.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis.patch_fit import (Fit, boltzmann, fit_boltzmann,
                                       fit_line)
from piezo1.parameters import PARAMETERS

#: The planted truth. A conductance in the published range and a midpoint at
#: the one this repository holds, so a test that silently read the registry
#: instead of the data would still have to get the slope factor right.
TRUE_CONDUCTANCE_PS = 29.6
TRUE_MIDPOINT_MMHG = 36.4
TRUE_SLOPE_FACTOR = 8.0


def _iv(conductance_pS=TRUE_CONDUCTANCE_PS, noise=0.0, seed=1):
    voltage = np.array([-80.0, -60, -40, -20, 20, 40, 60, 80])
    current = conductance_pS / 1000.0 * voltage
    if noise:
        current = current + np.random.default_rng(seed).normal(0, noise,
                                                               voltage.size)
    return voltage, current


def _po(midpoint=TRUE_MIDPOINT_MMHG, slope=TRUE_SLOPE_FACTOR, noise=0.0,
        seed=2):
    pressure = np.arange(10.0, 75.0, 8.0)
    po = boltzmann(pressure, midpoint, slope)
    if noise:
        po = np.clip(po + np.random.default_rng(seed).normal(0, noise,
                                                             po.size), 0, 1)
    return pressure, po


# ------------------------------------------- the line, on a known slope


def test_a_line_of_known_slope_comes_back_as_that_conductance():
    """29.6 pS in, 29.6 pS out, to six figures and with r^2 = 1."""
    fit = fit_line(*_iv())
    assert fit
    assert fit.values["slope_conductance_pS"] == pytest.approx(
        TRUE_CONDUCTANCE_PS, rel=1e-6)
    assert fit.r_squared == pytest.approx(1.0, abs=1e-12)
    assert fit.n_points == 8


def test_the_slope_error_widens_with_the_scatter_and_covers_the_truth():
    """Noise in, a standard error out that contains the planted slope.

    The control that makes the error meaningful rather than decorative: on
    noiseless data it is zero, on noisy data it is not, and the planted value
    lies inside two of them.
    """
    clean = fit_line(*_iv())
    noisy = fit_line(*_iv(noise=0.08))
    assert clean.errors["slope_conductance_pS"] == pytest.approx(0.0, abs=1e-9)
    error = noisy.errors["slope_conductance_pS"]
    assert error > 0.0, "scattered points must not give a zero error"
    assert abs(noisy.values["slope_conductance_pS"]
               - TRUE_CONDUCTANCE_PS) < 2 * error, (
        f"the planted {TRUE_CONDUCTANCE_PS} pS is outside two standard errors "
        f"of {noisy.values['slope_conductance_pS']:.3f} +- {error:.3f}")


def test_a_reversal_potential_is_recovered_from_an_offset_line():
    """Shift the line and the zero-current voltage moves with it, exactly."""
    voltage, current = _iv()
    offset = TRUE_CONDUCTANCE_PS / 1000.0 * 12.0     # zero crosses at +12 mV
    fit = fit_line(voltage, current - offset)
    assert fit.values["reversal_potential_mV"] == pytest.approx(12.0, abs=1e-6)


# ------------------------------------- the Boltzmann, on a known midpoint


def test_a_boltzmann_of_known_midpoint_comes_back_as_that_midpoint():
    fit = fit_boltzmann(*_po())
    assert fit
    assert fit.values["midpoint"] == pytest.approx(TRUE_MIDPOINT_MMHG,
                                                   abs=1e-4)
    assert fit.values["slope_factor"] == pytest.approx(TRUE_SLOPE_FACTOR,
                                                       abs=1e-4)
    assert fit.r_squared == pytest.approx(1.0, abs=1e-9)


def test_the_midpoint_is_not_the_starting_guess():
    """The instrument must move off its own initialisation.

    Its guess is the interpolated crossing of 0.5; a fitter that returned the
    guess would pass the test above. Planting a midpoint the interpolation
    cannot land on separates the two.
    """
    pressure = np.array([10.0, 20, 30, 40, 50, 60, 70])
    po = boltzmann(pressure, 43.7, 5.0)
    guess = float(np.interp(0.5, po, pressure))
    fit = fit_boltzmann(pressure, po)
    assert fit.values["midpoint"] == pytest.approx(43.7, abs=1e-3)
    assert abs(fit.values["midpoint"] - guess) > 1e-6, (
        f"the fit returned its own interpolated guess, {guess:.4f}")


def test_noise_widens_the_midpoint_error_and_it_covers_the_truth():
    fit = fit_boltzmann(*_po(noise=0.03))
    assert fit
    error = fit.errors["midpoint"]
    assert error > 0.0
    assert abs(fit.values["midpoint"] - TRUE_MIDPOINT_MMHG) < 2 * error


# ------------------------------------------------ what it has to refuse


def test_two_points_are_refused_because_they_have_no_error():
    """The case the instrument must say no to, in both fits."""
    voltage, current = _iv()
    line = fit_line(voltage[:2], current[:2])
    assert not line and not line.values
    assert "standard error" in line.refusal and "2 usable points" in line.refusal

    pressure, po = _po()
    curve = fit_boltzmann(pressure[:2], po[:2])
    assert not curve and not curve.values
    assert "2 usable points" in curve.refusal


def test_a_flat_pressure_series_is_refused_as_extrapolation():
    """A Po series that never crosses its midpoint has no midpoint to report."""
    pressure = np.array([10.0, 20, 30, 40, 50])
    flat = fit_boltzmann(pressure, np.full(pressure.size, 0.5))
    assert not flat
    assert "spans only 0" in flat.refusal

    narrow = fit_boltzmann(pressure, np.array([0.50, 0.52, 0.54, 0.56, 0.58]))
    assert not narrow, "a 0.08 span is below the registered 0.2 minimum"
    assert f"{PARAMETERS.value('patch.min_po_range'):g}" in narrow.refusal

    # The control: widen the same series past the limit and it fits.
    wide = fit_boltzmann(pressure, np.array([0.05, 0.2, 0.5, 0.8, 0.95]))
    assert wide, f"a 0.9 span must be fittable, got: {wide.refusal}"


def test_one_voltage_repeated_is_refused_rather_than_fitted():
    refused = fit_line([-40.0, -40, -40, -40], [1.0, 2, 3, 4])
    assert not refused and "same x value" in refused.refusal


def test_a_probability_outside_zero_to_one_is_named_rather_than_squeezed():
    """Percentages are the common case and must not be silently rescaled here."""
    pressure, po = _po()
    refused = fit_boltzmann(pressure, po * 100.0)
    assert not refused
    assert "percentage" in refused.refusal


def test_a_refusal_carries_no_numbers_at_all():
    """A number beside a warning gets quoted; the warning does not."""
    refused = fit_line([1.0, 2.0], [1.0, 2.0])
    assert refused.values == {} and refused.errors == {}
    assert refused.r_squared is None and refused.residual_sd is None
    assert refused.stated("slope_conductance_pS", "pS") == refused.refusal


def test_every_stated_parameter_carries_its_error_and_its_point_count():
    """The rule the whole module exists for, checked on the string itself."""
    fit = fit_line(*_iv(noise=0.05))
    stated = fit.stated("slope_conductance_pS", "pS")
    assert "+-" in stated and "pS" in stated and "n = 8" in stated


def test_the_minimum_point_counts_come_from_the_registry():
    """Not from a literal in the fitter, or they could not be inspected."""
    assert PARAMETERS.value("patch.min_points_line") == 3
    assert PARAMETERS.value("patch.min_points_boltzmann") == 4
    voltage, current = _iv()
    assert fit_line(voltage[:3], current[:3])
    assert not fit_line(voltage[:2], current[:2])
    # Raising the floor must move the refusal, or the parameter is decorative.
    assert not fit_line(voltage[:3], current[:3], min_points=5)


def test_a_fit_is_falsy_exactly_when_it_was_refused():
    assert bool(fit_line(*_iv())) is True
    assert bool(Fit(kind="line", n_points=0, refusal="no")) is False
