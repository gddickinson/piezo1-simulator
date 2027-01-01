"""The default categorical colours collapse under red-green colour blindness.

This is the calibration of a checking instrument and the measurement it makes,
in one file. :func:`piezo1.render.accessible.simulate` is the instrument: it is
calibrated here on colours whose simulated answer is known independently — a
grey is unchanged by any dichromacy, and a pure red and a pure green must
become the same thing to a deuteranope — and it must be able to say *no*, which
the default palette is what makes it do.

The numbers: the default contact kinds' closest pair is 0.030 apart in
simulated sRGB for a deuteranope and 0.119 for a protanope — both times a salt
bridge against a pi-stack — against 0.210 and 0.202 for the accessible
assignment. For extra structures the default closest pair is 0.188 (protanope)
and the accessible one 0.268.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.render.accessible import (ACCESSIBLE_COMPANIONS,
                                      ACCESSIBLE_KIND_COLORS, DEUTERANOPE,
                                      OKABE_ITO, PROTANOPE, is_accessible,
                                      set_accessible, simulate, worst_pair)
from piezo1.ui.companions import COMPANION_COLORS
from piezo1.ui.interaction_controller import KIND_COLORS, kind_colors

#: Below this, two categories drawn in the same picture are not told apart.
#: A guard rather than a perceptual threshold: it is set where the default
#: palette fails it and the replacement clears it, which is what a guard on a
#: preference has to do.
FLOOR = 0.19


# ------------------------------------------------- calibrating the simulator


def test_each_simulation_loses_exactly_one_dimension():
    """A dichromacy is a projection: an invertible matrix models nothing.

    The first version of this module used invertible RGB-space matrices and
    reported that a deuteranope separates pure red from pure green easily,
    which is the instrument being wrong rather than a finding.
    """
    for matrix in (DEUTERANOPE, PROTANOPE):
        assert abs(float(np.linalg.det(matrix))) < 1e-12
        assert np.linalg.matrix_rank(matrix, tol=1e-9) == 2


def test_grey_is_unchanged_by_either_dichromacy():
    """A neutral has no red-green information to lose: the known-answer case."""
    for matrix in (DEUTERANOPE, PROTANOPE):
        seen = simulate([(0.5, 0.5, 0.5)], matrix)[0]
        assert np.allclose(seen, [0.5, 0.5, 0.5], atol=0.02), seen


def test_red_and_green_lose_their_hue_difference():
    """Both become the same hue; what is left is a brightness difference.

    The known answer: a deuteranope's red and green differ in lightness, not in
    hue, so the simulated pair must agree on the red and green channels to
    within a few per cent of each other's ratio while differing in level.
    """
    seen = simulate([(1.0, 0.0, 0.0), (0.0, 1.0, 0.0)], DEUTERANOPE)
    for colour in seen:
        assert abs(colour[0] - colour[1]) < 0.02, colour
    assert abs(seen[0][0] - seen[1][0]) > 0.1, seen


def test_blue_against_yellow_survives():
    """And it must not call everything a collapse."""
    seen = simulate([(0.0, 0.45, 0.70), (0.95, 0.90, 0.25)], DEUTERANOPE)
    assert float(np.linalg.norm(seen[0] - seen[1])) > 0.5, seen


# --------------------------------------------------------- the measurement


def test_the_default_contact_palette_fails_the_floor():
    """The finding this option exists for, with both numbers."""
    deuteranope = worst_pair(KIND_COLORS, DEUTERANOPE)
    protanope = worst_pair(KIND_COLORS, PROTANOPE)
    assert protanope[2] < FLOOR and deuteranope[2] < FLOOR, (
        deuteranope, protanope)
    assert deuteranope[2] == pytest.approx(0.030, abs=0.01), deuteranope
    assert protanope[2] == pytest.approx(0.119, abs=0.01), protanope
    assert {deuteranope[0], deuteranope[1]} == {"salt_bridge", "pi_stack"}


def test_the_accessible_contact_palette_clears_it():
    for matrix, expected in ((DEUTERANOPE, 0.210), (PROTANOPE, 0.202)):
        pair = worst_pair(ACCESSIBLE_KIND_COLORS, matrix)
        assert pair[2] >= FLOOR, pair
        assert pair[2] == pytest.approx(expected, abs=0.01), pair


def test_the_accessible_companion_colours_clear_it_where_the_defaults_do_not():
    default = {str(i): c for i, c in enumerate(COMPANION_COLORS)}
    accessible = {str(i): c for i, c in enumerate(ACCESSIBLE_COMPANIONS)}
    assert worst_pair(default, PROTANOPE)[2] == pytest.approx(0.188, abs=0.01)
    assert worst_pair(accessible, PROTANOPE)[2] >= FLOOR
    assert worst_pair(accessible, DEUTERANOPE)[2] >= FLOOR


def test_every_kind_keeps_a_colour_in_both_palettes():
    """A kind with no colour is a contact that silently fails to draw."""
    assert set(ACCESSIBLE_KIND_COLORS) == set(KIND_COLORS)


def test_the_accessible_colours_come_from_the_published_eight():
    published = set(OKABE_ITO.values())
    chosen = set(ACCESSIBLE_KIND_COLORS.values()) | set(ACCESSIBLE_COMPANIONS)
    outside = {c for c in chosen if c not in published}
    # The grey for hydrophobic contacts is deliberately outside the set: it is
    # there to recede, not to be told apart.
    assert outside == {(0.55, 0.55, 0.60)}, outside


# ------------------------------------------------------------- the switch


def test_the_switch_changes_which_table_the_renderer_reads():
    was = is_accessible()
    try:
        set_accessible(False)
        assert kind_colors()["disulfide"] == KIND_COLORS["disulfide"]
        set_accessible(True)
        assert kind_colors()["disulfide"] == ACCESSIBLE_KIND_COLORS["disulfide"]
        assert kind_colors() != KIND_COLORS
    finally:
        set_accessible(was)


def test_the_scalar_maps_need_no_switch():
    """Viridis rises at least 0.44 in simulated lightness, never falling 0.01.

    A sequential map is read by order, not by hue, so the question is whether
    its lightness still climbs for a dichromat. Over nine samples it climbs
    from 0.166 to 0.655 for a deuteranope and from 0.208 to 0.657 for a
    protanope; the largest step backwards is 0.006, at the pale end where the
    map's own lightness flattens. That is why the accessible switch covers the
    categorical palettes only.
    """
    from piezo1.render.colormaps import value_colors

    ramp = value_colors(np.linspace(0.0, 1.0, 9))
    for matrix in (DEUTERANOPE, PROTANOPE):
        brightness = simulate(ramp, matrix).mean(axis=1)
        assert brightness[-1] - brightness[0] > 0.44, brightness
        assert np.diff(brightness).min() > -0.01, brightness
