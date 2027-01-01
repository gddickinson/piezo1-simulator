"""**The difference table, calibrated before it is believed.**

A table that turns a superposition into "this domain moved 4.3 Å" is a measuring
instrument, and this project's rule is that an instrument is calibrated on a
case whose answer is known independently before its output is acted on. Three
such cases are here, and each can fail:

* a structure against **itself** — every displacement must be exactly 0.00 Å,
  and a table that reported anything else would be broken in a way no real pair
  would reveal;
* a **planted** per-residue map, one domain displaced by exactly 5.0 Å and the
  rest by 0.0 — the per-domain mean, median and maximum must come back as
  5.00 Å for that domain and 0.00 Å for the others;
* a copy with **one residue moved by exactly 7.0 Å** — the instrument must say
  7.0 Å at that residue, which is what shows it can detect a change at all
  rather than always answering zero.

The numbering half is checked separately, because its failure mode is the one
that looks right: two entries in different numbering joined by an offset
produce a full table of plausible wrong positions. The test asserts the
counterpart comes from ``piezo1.core.sequence``'s curated map, position by
position, and that a pair with no curated conversion is refused.
"""

from __future__ import annotations

import dataclasses
import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PyQt6.QtCore")

from piezo1.config import STRUCTURE_DIR                      # noqa: E402
from piezo1.core.annotations import load_annotations         # noqa: E402
from piezo1.core.structure import Structure                  # noqa: E402
from piezo1.ui.difference_table import (                     # noqa: E402
    PoreComparison, build_difference_table, measure_pore_pair)
from piezo1.ui.overlay_controller import OverlayResult, OverlayWorker  # noqa: E402

REFERENCE = "7WLT"
PARTNER = "7WLU"


def _structure(pdb: str) -> Structure:
    path = STRUCTURE_DIR / f"{pdb}.cif"
    if not path.exists():
        pytest.skip(f"{pdb} not downloaded — run python -m piezo1.io.fetch")
    return Structure.from_file(path)


def _fit(reference: Structure, mobile: Structure, mode: str = "chain"):
    """The project's own superposition, through its own signals."""
    done: list = []
    failed: list = []
    worker = OverlayWorker(reference, mobile, mode)
    worker.finished.connect(done.append)
    worker.failed.connect(failed.append)
    worker.run()
    assert not failed, failed
    assert done, "the superposition returned nothing"
    return done[0]


def _planted(per_residue: dict, mode: str = "chain") -> OverlayResult:
    """An OverlayResult whose deviations are known by construction."""
    return OverlayResult(
        structure=None, rotation=np.eye(3), translation=np.zeros(3),
        centroid=np.zeros(3), rmsd=0.0, rmsd_by_label=0.0,
        n_common=len(per_residue), per_residue=dict(per_residue),
        meta={"mode": mode, "reference": REFERENCE})


@pytest.fixture(scope="module")
def reference() -> Structure:
    return _structure(REFERENCE)


# ------------------------------------------------------- calibration: zero

def test_a_structure_against_itself_moves_nowhere(reference):
    """The inert input. Every displacement is exactly 0.00 Å, or it is broken."""
    result = _fit(reference, reference)
    table = build_difference_table(result, REFERENCE, REFERENCE,
                                   "human", "human")
    assert table.rmsd == pytest.approx(0.0, abs=1e-6)
    assert table.max_displacement == pytest.approx(0.0, abs=1e-6)
    assert table.residues, "no rows at all: the table saw nothing to aggregate"
    assert table.domains, "no domains: the per-domain half is not being built"
    for domain in table.domains:
        assert domain.mean == pytest.approx(0.0, abs=1e-6), domain.name
        assert domain.maximum == pytest.approx(0.0, abs=1e-6), domain.name


def test_a_rigidly_moved_copy_still_moves_nowhere(reference):
    """A known answer of zero that the fit has to work for.

    The copy is turned 30° about z and carried 12.0 Å along x. The two are the
    same molecule, so the answer is zero everywhere — and a table built on a
    superposition that ignored the rotation would report tens of Angstrom.
    """
    angle = np.radians(30.0)
    rot = np.array([[np.cos(angle), -np.sin(angle), 0.0],
                    [np.sin(angle), np.cos(angle), 0.0],
                    [0.0, 0.0, 1.0]])
    moved = dataclasses.replace(
        reference,
        xyz=(reference.xyz @ rot.T + np.array([12.0, 0.0, 0.0])
             ).astype(np.float32))
    table = build_difference_table(_fit(reference, moved), REFERENCE,
                                  "rotated copy", "human", "human")
    assert table.max_displacement < 0.01, (
        f"a rigid move reads as {table.max_displacement:.3f} Å of change")


# --------------------------------------------- calibration: planted signal

def test_a_planted_domain_displacement_comes_back_exactly(reference):
    """5.0 Å planted in one domain, 0.0 elsewhere, read back as 5.00 and 0.00."""
    annotations = load_annotations("human")

    def members(d) -> list[int]:
        """Residues `domain_at` really attributes to this domain.

        Asked by number rather than by range: `domain_at` returns the smallest
        containing domain, so a range's residues are not all its own.
        """
        return [r for r in range(d.start, d.end + 1)
                if (hit := annotations.domain_at(r)) is not None
                and hit.name == d.name][:30]

    candidates = [d for d in annotations.domains
                  if not d.sub_element and d.start and d.end
                  and d.end - d.start > 50]
    pairs = [(a, b) for a in candidates for b in candidates
             if a.name != b.name and members(a) and members(b)]
    assert pairs, "the fixture found no two distinct domains"
    domain, other = pairs[0]
    inside, outside = members(domain), members(other)

    planted = {r: 5.0 for r in inside}
    planted.update({r: 0.0 for r in outside})
    table = build_difference_table(_planted(planted), REFERENCE, PARTNER,
                                   "human", "human", annotations=annotations)

    by_name = {d.name: d for d in table.domains}
    target = by_name[domain.name]
    assert target.n_residues == len(inside)
    assert target.mean == pytest.approx(5.0)
    assert target.median == pytest.approx(5.0)
    assert target.maximum == pytest.approx(5.0)
    assert target.at_residue in inside
    for name, other in by_name.items():
        if name != domain.name:
            assert other.mean == pytest.approx(0.0), name
    # Largest mean first: the reader's question is which part moved.
    assert table.domains[0].name == domain.name
    assert "5.00 Å" in table.headline()


def test_one_residue_moved_seven_angstrom_reads_as_seven(reference):
    """The detector must be able to say something other than zero.

    One C-alpha of chain A is carried exactly 7.0 Å along x. Over the ~1,900
    residues the fit uses, one displaced atom moves the superposition by far
    less than a tenth of an Angstrom, so the planted value has to come back.
    """
    chain = reference.chain[0]
    mask = reference.mask_ca() & (reference.chain == chain)
    index = int(np.flatnonzero(mask)[400])
    residue = int(reference.res_seq[index])
    xyz = np.array(reference.xyz, dtype=np.float32)
    xyz[index] = xyz[index] + np.array([7.0, 0.0, 0.0], dtype=np.float32)
    moved = dataclasses.replace(reference, xyz=xyz)

    table = build_difference_table(_fit(reference, moved), REFERENCE,
                                   "one residue moved", "human", "human")
    rows = {r.reference_residue: r.displacement for r in table.residues}
    assert rows[residue] == pytest.approx(7.0, abs=0.1), (
        f"planted 7.0 Å at residue {residue}, read back {rows[residue]:.2f} Å")
    others = sorted(v for k, v in rows.items() if k != residue)
    assert others[-1] < 0.1, (
        f"the rest of the model should not move; largest is {others[-1]:.3f} Å")


# ----------------------------------------------------------- the numbering

def test_one_numbering_is_said_to_be_one_numbering(reference):
    table = build_difference_table(_planted({2456: 1.0, 2457: 2.0}),
                                   REFERENCE, PARTNER, "human", "human")
    assert table.comparable
    assert "one numbering" in table.numbering_route
    assert all(not r.converted for r in table.residues)
    assert all(r.mobile_residue == r.reference_residue for r in table.residues)
    said = table.numbering_statement()
    assert "human numbering" in said and "LEFT" in said and "RIGHT" in said


def test_two_numberings_are_joined_by_the_curated_map_not_an_offset():
    """The failure this guards: a constant offset produces a plausible table.

    Every counterpart must equal the curated global alignment's answer at that
    position, and the offset must *not* be constant along the chain — which is
    the whole reason the map exists.
    """
    from piezo1.core.sequence import load_numbering_map

    numbering = load_numbering_map()
    positions = [700, 1200, 1800, 2456]
    table = build_difference_table(
        _planted({r: 1.0 for r in positions}, mode="structural"),
        REFERENCE, "6B3R", "human", "mouse")

    assert table.comparable
    assert "curated" in table.numbering_route
    assert "load_numbering_map" in table.numbering_route
    for row in table.residues:
        assert row.converted
        assert row.mobile_residue == numbering.to_b(row.reference_residue)
    offsets = {row.mobile_residue - row.reference_residue
               for row in table.residues if row.mobile_residue is not None}
    assert len(offsets) > 1, (
        f"the human-mouse offset came back constant ({offsets}); an offset "
        f"that never changes is the error this map exists to prevent")
    assert "DIFFERENT NUMBERING" in table.numbering_statement()


def test_a_pair_with_no_curated_conversion_is_refused_not_converted():
    table = build_difference_table(_planted({2456: 1.0}), REFERENCE, "6KG7",
                                   "human", "fly")
    assert not table.comparable
    assert table.residues == [] and table.domains == []
    assert "no curated conversion" in table.numbering_route
    assert "no per-residue comparison" in table.headline()


def test_an_unmatched_position_is_counted_rather_than_guessed():
    """A position the alignment has no counterpart for reads as an em dash."""
    from piezo1.core.sequence import load_numbering_map

    numbering = load_numbering_map()
    missing = next((r for r, v in sorted(numbering.a_to_b.items())
                    if v is None), None)
    if missing is None:
        pytest.skip("the curated map has no human insertion to test with")
    table = build_difference_table(_planted({missing: 3.0}, mode="structural"),
                                   REFERENCE, "6B3R", "human", "mouse")
    assert table.n_unmatched == 1
    assert table.residue_rows()[0][1] == "—"


# ------------------------------------------------------------- both pores

def test_both_pore_profiles_are_measured_on_one_grid(reference):
    """Each on its own three-fold axis, then resampled onto the overlap."""
    partner = _structure(PARTNER)
    pore = measure_pore_pair(reference, partner)
    assert pore.available, pore.note
    assert len(pore.rows) == 80
    z = [row[0] for row in pore.rows]
    assert z == sorted(z)
    assert pore.reference_bottleneck > 0.0 and pore.mobile_bottleneck > 0.0
    said = pore.summary()
    assert "bottleneck" in said and "Å" in said
    assert ("wider" in said) or ("narrower" in said)


def test_a_table_says_so_when_the_pores_were_not_measured():
    table = build_difference_table(
        _planted({2456: 1.0}), REFERENCE, PARTNER, "human", "human",
        pore=PoreComparison(available=False, note="no three-fold axis"))
    assert "no three-fold axis" in table.pore.summary()
