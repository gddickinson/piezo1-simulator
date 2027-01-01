"""Reading a patch-clamp summary, and the comparison it is allowed to make.

The fitter itself is calibrated in ``test_patch_fit.py``. What is checked here
is everything around it: that the protocol is **measured** off the file's
headers rather than guessed, that the published values come from the registry
and carry the citation the registry names, and — the load-bearing half — that
no row claims agreement where only one side has an error.

Three of the four comparisons this window can make structurally cannot have
one, and each must say so by name: the model is one deterministic run, two of
the three published conductances are quoted without an error, and the model's
half-activation is a tension in mN/m against a pressure in mmHg.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.config import STRUCTURE_DIR
from piezo1.core.structure import Structure
from piezo1.parameters import PARAMETERS
from piezo1.analysis.patch_clamp import (cited, comparison, model_block,
                                         patch_summary, published_block)
from piezo1.analysis.patch_fit import boltzmann, fit_line
from piezo1.io.patch_table import read_patch_table

ENTRY = "8YEZ"


@pytest.fixture(scope="module")
def structure():
    path = STRUCTURE_DIR / f"{ENTRY}.cif"
    if not path.exists():
        pytest.skip("no structures downloaded; run python -m piezo1.io.fetch")
    return Structure.from_file(path, name=ENTRY)


def _iv_file(tmp_path, conductance_pS=30.0, name="iv.csv", headers=None):
    voltage = np.array([-80.0, -60, -40, -20, 20, 40, 60, 80])
    current = conductance_pS / 1000.0 * voltage
    head = headers or ("voltage_mV", "current_pA")
    path = tmp_path / name
    path.write_text(f"{head[0]},{head[1]}\n" + "".join(
        f"{v:g},{c:.6f}\n" for v, c in zip(voltage, current)))
    return path


def _po_file(tmp_path, midpoint=36.4, slope=8.0, name="po.csv", scale=1.0,
             header="Po"):
    pressure = np.arange(10.0, 75.0, 8.0)
    po = boltzmann(pressure, midpoint, slope) * scale
    path = tmp_path / name
    path.write_text(f"pressure_mmHg,{header}\n" + "".join(
        f"{p:g},{q:.6f}\n" for p, q in zip(pressure, po)))
    return path


# ------------------------------------------------------- reading the file


def test_the_protocol_is_read_off_the_headers(tmp_path):
    assert read_patch_table(_iv_file(tmp_path)).kind == "iv"
    assert read_patch_table(_po_file(tmp_path)).kind == "po_pressure"


def test_unlabelled_columns_are_refused_rather_than_guessed(tmp_path):
    """Two columns of numbers could be either protocol, and the wrong fit
    returns a midpoint in millivolts — a plausible number in the wrong unit."""
    path = _iv_file(tmp_path, headers=("a", "b"), name="bare.csv")
    with pytest.raises(ValueError) as raised:
        read_patch_table(path)
    assert "no pair of columns names a protocol" in str(raised.value)
    assert "voltage/current" in str(raised.value)


def test_a_percentage_column_is_divided_and_says_so(tmp_path):
    series = read_patch_table(_po_file(tmp_path, scale=100.0,
                                       header="activation %"))
    assert max(series.y) <= 1.0
    assert "divided by 100" in series.rescaled
    assert "divided by 100" in series.summary()


def test_nothing_else_is_rescaled(tmp_path):
    """A current in nA stays in nA: guessing would move a conductance 1000x."""
    series = read_patch_table(_iv_file(tmp_path, conductance_pS=30000.0))
    assert max(series.y) == pytest.approx(2400.0, rel=1e-6)
    assert series.rescaled == ""


def test_rows_with_a_blank_cell_are_skipped_and_counted(tmp_path):
    path = tmp_path / "holes.csv"
    path.write_text("voltage_mV,current_pA\n-40,-1.2\n-20,\n20,0.6\n40,1.2\n")
    series = read_patch_table(path)
    assert series.n_points == 3 and series.n_rows == 4
    assert "3 of 4 rows" in series.summary()


# --------------------------------------------- the published side, cited


def test_every_published_value_comes_from_the_registry_with_its_citation():
    for kind, key in (("iv", "value_pS"), ("po_pressure", "value_mmHg")):
        entries = published_block(kind)
        assert entries
        for entry in entries:
            if entry[key] is None:
                assert "MISSING FROM THIS REPOSITORY" in entry["source"]
                continue
            registered = PARAMETERS.value(entry["registry key"])
            assert entry[key] == pytest.approx(registered)
            assert len(entry["source"]) > 30, entry


def test_the_two_values_with_errors_are_the_ones_the_papers_quote():
    conductance = published_block("iv")[0]
    assert conductance["value_pS"] == pytest.approx(29.1)
    assert conductance["error_pS"] == pytest.approx(0.4)
    assert "Coste" in conductance["source"]

    midpoint = published_block("po_pressure")[0]
    assert midpoint["value_mmHg"] == pytest.approx(36.4)
    assert midpoint["error_mmHg"] == pytest.approx(3.0)
    assert "Ridone" in midpoint["source"]


def test_the_missing_slope_factor_is_said_to_be_missing():
    slope = published_block("po_pressure")[1]
    assert slope["value_mmHg"] is None
    assert "no PIEZO1 pressure-response slope factor is registered" in \
        slope["source"]


def test_a_citation_resolves_to_a_reference_line():
    line = cited("patch.published_p50_mmHg")
    assert "Ridone" in line and "2020" in line
    assert cited("patch.min_points_line") == "method_choice"


# ---------------------------------------------- the comparison's refusals


def test_no_agreement_is_claimed_where_only_one_side_has_an_error(tmp_path):
    series = read_patch_table(_iv_file(tmp_path))
    fit = fit_line(series.x, series.y)
    rows = comparison(fit, "slope_conductance_pS", "pS",
                      published_block("iv"), {})
    with_error = [r for r in rows if "combined standard error" in r]
    without = [r for r in rows if r.get("outcome", "").startswith("NOT COMPARED")]
    assert len(with_error) == 1, "only Coste 2015 carries an error"
    assert len(without) >= 2
    for row in without:
        assert "cannot be read as agreement or disagreement" in row["outcome"] \
            or "deterministic run" in row["outcome"] \
            or "no conductance for this entry" in row["outcome"]


def test_a_compared_row_gives_the_difference_the_combined_error_and_n(tmp_path):
    series = read_patch_table(_iv_file(tmp_path, conductance_pS=31.0))
    fit = fit_line(series.x, series.y)
    row = comparison(fit, "slope_conductance_pS", "pS",
                     published_block("iv"), {})[0]
    assert "+1.9 pS" in row["difference"]
    assert "n = 8" in row["your fit"]
    assert "29.1 pS +- 0.4" == row["published"]
    assert "combined standard errors apart, on 8 points" in row["outcome"]


def test_a_refused_fit_compares_against_nothing(tmp_path):
    series = read_patch_table(_iv_file(tmp_path))
    fit = fit_line(series.x[:2], series.y[:2])
    rows = comparison(fit, "slope_conductance_pS", "pS",
                      published_block("iv"), {})
    assert len(rows) == 1 and rows[0]["against"] == "anything"
    assert "standard error" in rows[0]["outcome"]


def test_a_pressure_midpoint_is_never_compared_with_a_tension(tmp_path):
    """The units do not match and no patch radius is registered to bridge them."""
    series = read_patch_table(_po_file(tmp_path))
    data = patch_summary(series)
    model_row = [r for r in data["comparison"]
                 if "model" in r["against"]][0]
    assert "TENSION in mN/m" in model_row["outcome"]
    assert "patch radius" in model_row["outcome"]
    assert "NOT COMPARED" in model_row["outcome"]
    assert "patch.radius" not in PARAMETERS


# ---------------------------------------------------- the model, on-entry


def test_the_conductance_model_is_this_entry_and_says_when_it_has_none(structure):
    block = model_block(structure, "human", "iv")
    assert block["bottleneck_radius_A"] == pytest.approx(1.018, abs=0.01)
    assert block["conducting"] is False
    assert "sterically occluded" in block["why there is no conductance"]
    assert block["standard error"].startswith("none")


def test_the_half_activation_says_it_is_not_a_function_of_the_coordinates(
        structure):
    block = model_block(structure, "human", "po_pressure")
    assert block["half_activation_tension_mNm"] == pytest.approx(
        PARAMETERS.value("dome.delta_g0")
        / PARAMETERS.value("dome.delta_area") * 4.114, rel=0.01)
    assert "NOT a function of the coordinates" in block["from"]
    assert block["this entry's measured dome"]["radius_of_curvature_nm"] > 5.0


# -------------------------------------------------------- the whole result


def test_the_summary_carries_the_value_its_error_and_the_point_count(tmp_path,
                                                                    structure):
    data = patch_summary(read_patch_table(_iv_file(tmp_path)), structure)
    assert "+-" in data["summary"] and "n = 8" in data["summary"]
    assert "8 points" in data["how far to trust it"]
    assert "6 residual degrees of freedom" in data["how far to trust it"]


def test_a_refused_fit_still_produces_a_readable_result(tmp_path, structure):
    path = tmp_path / "two.csv"
    path.write_text("voltage_mV,current_pA\n-40,-1.2\n40,1.2\n")
    data = patch_summary(read_patch_table(path), structure)
    assert "no slope conductance was fitted" in data["summary"]
    assert "error" in data["your fit"]
    assert data["drawable"]["refusal"]


def test_a_derived_quantity_says_no_error_is_propagated_not_too_few_points(
        tmp_path):
    """Blaming the point count for a choice made in the fitter is a lie the
    reader would act on by taking more sweeps."""
    series = read_patch_table(_iv_file(tmp_path))
    fit = fit_line(series.x, series.y)
    said = fit.stated("reversal_potential_mV", "mV")
    assert "no standard error is propagated" in said
    assert "not computable" not in said
    assert "n = 8" in said


def test_the_drawable_block_holds_the_same_numbers_as_the_table(tmp_path):
    """A chart that parses the sentences back into numbers could disagree."""
    data = patch_summary(read_patch_table(_po_file(tmp_path)))
    block = data["drawable"]
    assert block["kind"] == "po_pressure"
    assert block["fit"]["midpoint"] == pytest.approx(36.4, abs=1e-3)
    assert f"{block['fit']['midpoint']:.4g}" in data["your fit"]["midpoint"]
    assert block["published"][0]["value"] == pytest.approx(36.4)
    assert len(block["x"]) == len(block["y"]) == 9
