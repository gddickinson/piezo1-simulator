"""The register for the instruments that fit a reader's own data.

Split from ``calibration_register.py``, which is already at the project's
500-line limit, and along a seam the register itself draws: every instrument
there judges something *this project* computed, and these judge numbers that
arrived from outside it.

A fitter belongs in the register for the plainest possible reason. It returns a
number for any input at all — including an input carrying no information about
the quantity — and the number looks the same either way. A line through two
points has a slope and no standard error; a Boltzmann through a flat series has
a midpoint that is pure extrapolation. So before it is believed against a
recording it is run on data generated from a planted slope and a planted
midpoint, and on the three inputs it must turn down.
"""

from __future__ import annotations

__all__ = ["FIT_CALIBRATED"]

#: instrument -> the test that drives it against a known answer.
FIT_CALIBRATED = {
    # --- patch_fit: planted parameters recovered, and three refusals
    "patch_fit.fit_line":
        "test_patch_fit.py::test_a_line_of_known_slope_comes_back_as_that_conductance",
    "patch_fit.fit_boltzmann":
        "test_patch_fit.py::test_a_boltzmann_of_known_midpoint_comes_back_as_that_midpoint",
    # The generator the two above plant with. Calibrated in its own right:
    # if it were wrong, both recoveries would agree with each other and with
    # nothing else — the exact shape of a self-confirming instrument.
    "patch_fit.boltzmann":
        "test_patch_fit.py::test_the_midpoint_is_not_the_starting_guess",
}
