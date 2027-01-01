"""The verdict on a route: lining and radius both judged where the ions go.

The load-bearing test is that **the axial pathway is unchanged on every
downloaded entry**, because most conduction numbers this project has recorded
were computed that way. The lateral route is checked against somebody else's
data, Liu et al.'s Figure 5D, including where it disagrees.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

from piezo1.analysis.conduction import RULE, conduction_verdict
from piezo1.analysis.hydration import load_grid, predict_wetting
from piezo1.config import STRUCTURE_DIR
from piezo1.core import Structure


def _grid():
    grid = load_grid()
    if not grid.available:
        pytest.skip("CHAP grid not downloaded — run python -m piezo1.io.fetch")
    return grid


def _load(pdb: str) -> Structure:
    path = STRUCTURE_DIR / f"{pdb}.cif"
    if not path.exists():
        pytest.skip(f"{pdb}.cif not downloaded — run python -m piezo1.io.fetch")
    return Structure.from_file(path)


def _profile(structure):
    from piezo1.structure.pore import pore_profile
    from piezo1.structure.protomers import protomer_blocks
    from piezo1.structure.superpose import detect_c3_axis

    blocks, _ = protomer_blocks(structure)
    return pore_profile(structure, detect_c3_axis(blocks))


def _piezo1_entries():
    path = STRUCTURE_DIR.parent / "structures.json"
    del path
    from piezo1.config import RESOURCE_DIR

    entries = json.loads((RESOURCE_DIR / "structures.json").read_text())["entries"]
    return [e["pdb"] for e in entries
            if e.get("protein") == "PIEZO1"
            and e.get("state") not in ("predicted", "fragment")]


# ---------------------------------------------------- the rule comes first

def test_the_rule_is_stated():
    """A model-form change has to say what it is before what it produces."""
    assert "conduction path" in RULE and "cutoff" in RULE


def test_the_module_records_what_the_rule_costs():
    """The lining now refuses nothing on the lateral route. The module has to
    say so, and say what the source does and does not support."""
    from piezo1.analysis import conduction

    text = " ".join(conduction.__doc__.split())
    assert "refuses no entry on the lateral route" in text
    assert "does not mention side openings" in text
    assert "superseded" in text, (
        "the Round 84d lateral numbers must be marked superseded, not deleted")


# ------------------------------------------- the property that keeps it safe

@pytest.mark.parametrize("pdb", _piezo1_entries())
def test_the_axial_pathway_is_unchanged(pdb):
    """Every recorded conduction number was computed this way.

    Checked on every entry rather than one, because the two profiles being the
    same object is what makes it true and a single entry would not show a case
    where they were not.
    """
    grid = _grid()
    structure = _load(pdb)
    profile = _profile(structure)
    before = predict_wetting(structure, profile, grid=grid)
    after = conduction_verdict(structure, profile, "axial", grid=grid)

    assert after.conductive == before.conductive
    assert after.hydrophobic_gate == before.hydrophobic_gate
    assert after.sterically_occluded == before.sterically_occluded
    assert after.steric_radius == before.min_radius


def test_the_axial_pathway_uses_one_profile_for_both_halves():
    grid = _grid()
    structure = _load("8IXO")
    profile = _profile(structure)
    verdict = conduction_verdict(structure, profile, "axial", grid=grid)
    assert verdict.path.profile is profile


# ------------------------------- calibration: the composition can say either

def test_a_pore_can_be_refused_on_chemistry():
    """11YE's whole axis scores 2.44, so the axial pathway refuses its lining."""
    grid = _grid()
    structure = _load("11YE")
    verdict = conduction_verdict(structure, _profile(structure), "axial",
                                 grid=grid)
    assert not verdict.conductive and verdict.hydrophobic_gate
    assert "dewet" in " ".join(verdict.reasons)


def test_the_lining_is_judged_on_the_route_and_the_axis_score_kept():
    """8IXO: 0.98 on the axis, all of it from ends the lateral route avoids."""
    grid = _grid()
    structure = _load("8IXO")
    verdict = conduction_verdict(structure, _profile(structure), "lateral",
                                 grid=grid)
    assert verdict.axis_wetting.score > 0.9
    assert verdict.wetting.score < 0.05
    assert verdict.conductive


def test_a_pore_can_be_refused_on_the_route_with_passable_chemistry():
    """The other half, or the composition asserts nothing.

    7WLU's lining clears the cutoff at 0.25 and its *axial* route is 0.99 A —
    so on the axial pathway it is refused for sterics alone.
    """
    grid = _grid()
    structure = _load("7WLU")
    verdict = conduction_verdict(structure, _profile(structure), "axial",
                                 grid=grid)
    assert not verdict.conductive
    assert not verdict.hydrophobic_gate
    assert verdict.sterically_occluded
    assert "narrows" in " ".join(verdict.reasons)


def test_the_summary_gives_the_route_score_and_the_axis_score():
    grid = _grid()
    structure = _load("8IXO")
    text = conduction_verdict(structure, _profile(structure), "lateral",
                              grid=grid).summary()
    assert "lateral route" in text
    assert "0.98 on the full axis" in text


def test_the_answer_does_not_depend_on_where_the_slices_fall():
    """5Z10 read 1.46-1.50 A, either side of the 1.5 A water radius."""
    from piezo1.structure.pore import pore_profile
    from piezo1.structure.protomers import protomer_blocks
    from piezo1.structure.superpose import detect_c3_axis

    grid = _grid()
    structure = _load("5Z10")
    axis = detect_c3_axis(protomer_blocks(structure)[0])
    radii = [conduction_verdict(structure,
                                pore_profile(structure, axis, offset=offset),
                                "lateral", grid=grid).steric_radius
             for offset in (0.0, 0.25, 0.5, 0.75)]
    assert max(radii) - min(radii) < 0.01
    assert max(radii) < 1.5


# ----------------------------------------- what the route model leaves out

@pytest.mark.parametrize("pdb,expected,state", [
    ("7WLT", 4.8, "closed"), ("8IXO", 16.1, "open"),
    ("8YEZ", 4.0, "closed"), ("11ZC", 17.0, "open")])
def test_the_side_entrance_is_read_in_the_entrys_own_numbering(
        pdb, expected, state):
    """8YEZ is human: read with the paper's mouse numbers it came out 40 A
    apart, and a closed entrance was called open."""
    from piezo1.analysis.conduction import side_entrance

    gap, nearer = side_entrance(_load(pdb))
    assert gap == pytest.approx(expected, abs=1.0)
    assert nearer == state


def test_a_closed_entrance_is_stated_and_decides_nothing():
    grid = _grid()
    structure = _load("7WLT")
    verdict = conduction_verdict(structure, _profile(structure), "lateral",
                                 grid=grid)
    assert verdict.conductive
    assert "looks closed" in verdict.caveat()
    axial = conduction_verdict(structure, _profile(structure), "axial",
                               grid=grid)
    assert not axial.entrance_note(), "the axial route has no side entrance"


# ------------------------------------------ the check, against their Figure 5D

def test_the_states_against_their_figure_5d():
    """Liu et al.'s Figure 5D at -0.5 V over a microsecond: PIEZO1-Curved
    passes ~0 Na+, PIEZO1-Flattened ~10, S2472E-Intermediate ~20.

    Flattened and intermediate agree. Curved does not: nothing on its route is
    narrow or dry enough to stop it, and its closed side entrance is not in
    the model.
    """
    from piezo1.analysis.liu2025_permeation import sweep_voltages

    grid = _grid()
    sweeps = {name: sweep_voltages(_load(pdb), grid=grid)
              for name, pdb in (("curved", "7WLT"), ("flattened", "7WLU"),
                                ("intermediate", "8IXO"))}
    slopes = {name: sweep.slope_pS() for name, sweep in sweeps.items()}

    assert slopes["flattened"] == pytest.approx(10.2, abs=0.5)
    assert slopes["intermediate"] == pytest.approx(40.5, abs=1.5)
    assert slopes["curved"] == pytest.approx(25.7, abs=1.0)
    assert "looks closed" in sweeps["curved"].caveat()


def test_the_intermediate_score_comes_from_the_ends_its_route_bypasses():
    from piezo1.physics.conduction_path import conduction_path

    grid = _grid()
    structure = _load("8IXO")
    profile = _profile(structure)
    route = conduction_path(structure, profile, "lateral").profile
    assert predict_wetting(structure, profile, grid=grid).score > 0.9
    assert predict_wetting(structure, route, grid=grid).score < 0.05


def test_how_many_curved_entries_the_route_lets_through():
    """9 of 16, where Liu et al. find none conducting.

    Pinned because it is the cost of judging the lining on the route: none of
    the nine is refused by its lining. All nine have a closed side entrance.
    """
    from piezo1.config import RESOURCE_DIR

    grid = _grid()
    conducting = {}
    entries = json.loads((RESOURCE_DIR / "structures.json").read_text())["entries"]
    curved = [e["pdb"] for e in entries
              if e.get("protein") == "PIEZO1" and e.get("state") == "curved"]
    for pdb in curved:
        structure = _load(pdb)
        verdict = conduction_verdict(structure, _profile(structure), "lateral",
                                     grid=grid)
        if verdict.conductive:
            conducting[pdb] = verdict.entrance[1]
    assert sorted(conducting) == ["11YE", "3JAC", "6B3R", "6BPZ", "7WLT",
                                  "8IMZ", "8IXN", "8YFG", "9VED"]
    assert set(conducting.values()) == {"closed"}


# ------------------------------------------------ the mistake, pinned

def test_the_solver_is_given_the_composed_verdict_not_the_axial_one():
    """The bug this had on its first attempt, worth a test of its own.

    Passing the raw full-axis prediction into `solve_pnp` re-imposes the axial
    steric block on a route chosen to avoid it, and the sweep silently returned
    **0.0 pS** for 7WLU while the verdict said it conducts.
    """
    from piezo1.analysis.liu2025_permeation import sweep_voltages

    grid = _grid()
    for pdb in ("8IXN", "7WLU"):
        sweep = sweep_voltages(_load(pdb), pathway="lateral", grid=grid)
        assert sweep.conducts, f"{pdb} should conduct on the lateral route"
        assert sweep.slope_pS() > 1.0, (
            f"{pdb} came back at {sweep.slope_pS():.1f} pS — the solver is "
            f"being handed the axial verdict again")


def test_an_entry_whose_pathway_is_refused_does_not_silently_conduct():
    """6LQI's splice numbering makes the truncation impossible."""
    grid = _grid()
    structure = _load("6LQI")
    verdict = conduction_verdict(structure, _profile(structure), "lateral",
                                 grid=grid)
    assert verdict.path.refused
    assert not verdict.conductive, (
        "a refused pathway falls back to the whole axis, which is occluded")
