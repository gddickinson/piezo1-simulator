"""A measurement should show what it measured, not only its number.

A distance currently draws two marker spheres and a value floating between
them, which leaves the reader to guess which two atoms it joined when
several are close together. A dashed line says so.
"""

from __future__ import annotations

import pytest


def _set(kind="distance"):
    from piezo1.analysis.measure import MeasurementSet
    s = MeasurementSet()
    s.kind = kind
    return s


def test_a_finished_distance_offers_one_line_between_its_two_atoms():
    from piezo1.analysis.measure import Measurement, measurement_lines

    m = Measurement(kind="distance", value=6.66, units="Å", atoms=(1, 2),
                    positions=((0.0, 0.0, 0.0), (6.66, 0.0, 0.0)))
    lines = measurement_lines([m])
    assert len(lines) == 1
    a, b = lines[0][0], lines[0][1]
    assert tuple(a) == (0.0, 0.0, 0.0)
    assert tuple(b) == (6.66, 0.0, 0.0)


def test_an_angle_is_drawn_as_its_two_arms():
    """Three atoms, so two segments meeting at the vertex — not a triangle,
    which would draw a side that was never measured."""
    from piezo1.analysis.measure import Measurement, measurement_lines

    m = Measurement(kind="angle", value=104.5, units="°", atoms=(1, 2, 3),
                    positions=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0),
                               (1.0, 1.0, 0.0)))
    assert len(measurement_lines([m])) == 2


def test_a_measurement_with_one_position_draws_nothing():
    from piezo1.analysis.measure import Measurement, measurement_lines

    m = Measurement(kind="distance", value=0.0, units="Å", atoms=(1,),
                    positions=((0.0, 0.0, 0.0),))
    assert measurement_lines([m]) == []


def test_each_line_carries_a_colour_for_the_painter():
    from piezo1.analysis.measure import Measurement, measurement_lines

    m = Measurement(kind="distance", value=1.0, units="Å", atoms=(1, 2),
                    positions=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0)))
    assert len(measurement_lines([m])[0]) == 3


# ------------------------------------------------------------------ the panel

pytest.importorskip("PyQt6")


@pytest.fixture
def window(qapp):
    from piezo1.ui.main_window import MainWindow
    win = MainWindow()
    yield win
    win.close()


def test_the_measure_panel_offers_the_dashed_line(window):
    panel = window.measure_panel
    assert hasattr(panel, "line_check")
    assert "line" in panel.line_check.text().lower()


def test_the_lines_reach_the_viewport_when_the_box_is_ticked(window):
    from piezo1.analysis.measure import Measurement

    panel = window.measure_panel
    panel.set.measurements.append(
        Measurement(kind="distance", value=6.66, units="Å", atoms=(1, 2),
                    positions=((0.0, 0.0, 0.0), (6.66, 0.0, 0.0))))
    panel.line_check.setChecked(True)
    assert len(panel.overlay_lines()) == 1


def test_unticking_it_draws_no_lines(window):
    from piezo1.analysis.measure import Measurement

    panel = window.measure_panel
    panel.set.measurements.append(
        Measurement(kind="distance", value=6.66, units="Å", atoms=(1, 2),
                    positions=((0.0, 0.0, 0.0), (6.66, 0.0, 0.0))))
    panel.line_check.setChecked(False)
    assert panel.overlay_lines() == []
