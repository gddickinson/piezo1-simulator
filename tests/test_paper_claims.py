"""Claims the replications make about the papers must match the papers.

Each assertion here was checked by reading the published text. They are
pinned because a sentence about someone else's experiment is the one kind of
claim this project cannot re-derive from the coordinates.
"""

from __future__ import annotations

import re

import pytest


def _text(fn, structure):
    return re.sub("<[^>]+>", "", fn({"structure": structure}))


@pytest.fixture(scope="module")
def mouse():
    from piezo1.config import STRUCTURE_DIR
    from piezo1.core.structure import Structure

    path = STRUCTURE_DIR / "6B3R.cif"
    if not path.exists():
        pytest.skip("6B3R not downloaded")
    return Structure.from_file(path)


def test_only_f2494a_is_said_to_slow_inactivation(mouse):
    """Saotome 2018: "Both of the single mutants expressed as functional
    channels, with F2494A having significantly slower inactivation kinetics
    than wild-type" — and "The M2493A mutant did not show altered permeation
    properties". Saying either residue slows inactivation overstates it."""
    from piezo1.papers import saotome2018_measures as m

    said = _text(m.inner_gate, mouse)
    assert "F2494A" in said, "the mutant that does slow inactivation is unnamed"
    assert not re.search(r"[Mm]utating either", said), (
        "the paper attributes slower inactivation to F2494A alone")


def test_the_closed_pore_agrees_with_the_published_radius(mouse):
    """The paper defines the closed state by a minimum van der Waals radius
    of less than 1 Å."""
    from piezo1.analysis.claims_structural import _pore_bottleneck

    radius = _pore_bottleneck("6B3R")
    assert radius < 1.0, (
        f"bottleneck {radius:.2f} Å, but Saotome 2018 reports the closed "
        f"pore below 1 Å")


def test_the_wu_topology_matches_the_review(mouse):
    """Wu 2026: "nine transmembrane helical units (THUs), with each THU
    composed of four transmembrane helices ... a total of 36 TM helices",
    plus the outer and inner helix at the pore — 38 in all."""
    from piezo1.config import STRUCTURE_DIR
    from piezo1.core.structure import Structure
    from piezo1.papers import wu2026_measures as m

    path = STRUCTURE_DIR / f"{m.ENTRY}.cif"
    if not path.exists():
        pytest.skip(f"{m.ENTRY} not downloaded")
    said = _text(m.topology, Structure.from_file(path))
    assert "38" in said and "36" in said and "nine" in said


def test_yoda1_matches_the_reviews_value(mouse):
    """Wu 2026 Table 2: Yoda1 EC50 26.6 μM (hPiezo1)."""
    from piezo1.config import STRUCTURE_DIR
    from piezo1.core.structure import Structure
    from piezo1.papers import wu2026_measures as m

    path = STRUCTURE_DIR / f"{m.ENTRY}.cif"
    if not path.exists():
        pytest.skip(f"{m.ENTRY} not downloaded")
    said = _text(m.pharmacology, Structure.from_file(path))
    assert "26.6" in said


def test_gsmtx4_says_what_its_number_measures(mouse):
    """Our 155 nM is a bilayer-partitioning Kd (Bae 2011). The review tables
    ~2 μM as a potency. Printing the two side by side without saying they
    measure different things invites the reader to compare them."""
    from piezo1.config import STRUCTURE_DIR
    from piezo1.core.structure import Structure
    from piezo1.papers import wu2026_measures as m

    path = STRUCTURE_DIR / f"{m.ENTRY}.cif"
    if not path.exists():
        pytest.skip(f"{m.ENTRY} not downloaded")
    said = _text(m.pharmacology, Structure.from_file(path))
    if "155" in said:
        assert "partition" in said.lower() or "bilayer" in said.lower(), (
            "the GsMTx4 figure is a bilayer-partitioning Kd, not a channel "
            "potency, and the sentence does not say so")
