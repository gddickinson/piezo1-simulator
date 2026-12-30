"""The structural aligner, calibrated before it is believed.

This is a measuring instrument of exactly the kind `CLAUDE.md` warns about: it
returns a plausible number for any pair of structures, including ones that
have nothing to do with each other, and the number arrives with no indication
of which case it came from. So every test that reports a real comparison
depends on the calibration fixture, which runs four cases whose answers are
known independently:

- a span against **itself** — RMSD 0, TM-score 1, every residue paired;
- a span against a **rotated and translated copy of itself** — the same
  answer, because the score is of a shape and not of a position;
- a real span against a **random walk** at C-alpha spacing — a true null, and
  the case that makes this a calibration rather than a demonstration: an
  instrument that scored noise as a fold would be caught here;
- a span **too short to compare** — refused, rather than given an RMSD over
  twelve atoms.
"""

from __future__ import annotations

import itertools

import numpy as np
import pytest

from piezo1.structure.align import Alignment, align_structures, ca_frame, tm_score

#: Mouse numbering, from `piezo1/resources/domains.json`: the three Piezo
#: repeats nearest the pore, which Saotome 2018 Figure 2d superposes.
REPEAT_SPANS = {"A": (1977, 2092), "B": (1657, 1801), "C": (1149, 1297)}
#: The cap — a beta-rich extracellular domain, not a 4-TM unit.
CAP_SPAN = (2214, 2457)


def _synthetic(xyz, name="synthetic"):
    from piezo1.core.structure import Structure
    xyz = np.asarray(xyz, dtype=np.float32)
    n = len(xyz)
    return Structure(
        xyz=xyz, element=np.array(["C"] * n), res_name=np.array(["ALA"] * n),
        res_seq=np.arange(1, n + 1, dtype=np.int64),
        chain=np.array(["A"] * n), atom_name=np.array(["CA"] * n),
        hetero=np.zeros(n, dtype=bool),
        b_factor=np.zeros(n, dtype=np.float32),
        occupancy=np.ones(n, dtype=np.float32),
        alt_loc=np.array([""] * n), entity=np.array(["1"] * n), name=name)


def _random_walk(length: int, seed: int = 0):
    """A C-alpha trace with the right spacing and no fold at all."""
    rng = np.random.default_rng(seed)
    steps = rng.normal(size=(length, 3))
    steps /= np.linalg.norm(steps, axis=1)[:, None]
    return _synthetic(np.cumsum(steps, axis=0) * 3.8, name="random walk")


def _rotated(xyz, seed: int = 1):
    rng = np.random.default_rng(seed)
    q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
    if np.linalg.det(q) < 0:
        q[:, 0] *= -1
    return xyz @ q.T + np.array([37.0, -12.0, 5.0])


@pytest.fixture(scope="module")
def structure_a(structure_by_id):
    st = structure_by_id("6B3R")
    if st is None:
        pytest.skip("6B3R not downloaded; run python -m piezo1.io.fetch")
    return st


@pytest.fixture(scope="module")
def chain(structure_a):
    return sorted({c for c in structure_a.chains
                   if (structure_a.mask_ca()
                       & (structure_a.chain == c)).sum() > 100})[0]


@pytest.fixture(scope="module")
def calibrated(structure_a, chain):
    """Four knowns. Nothing below this line is believed until they pass."""
    span = REPEAT_SPANS["A"]
    xyz, _seq, _name = ca_frame(structure_a, chain, *span)

    itself = align_structures(structure_a, structure_a, chain, chain, span, span)
    assert itself is not None, "the aligner cannot align a span to itself"
    assert itself.rmsd == pytest.approx(0.0, abs=0.05)
    assert itself.tm_score == pytest.approx(1.0, abs=0.01)
    assert itself.aligned == itself.target_length
    assert itself.identity == pytest.approx(1.0)

    moved = align_structures(_synthetic(_rotated(xyz)), structure_a,
                             "A", chain, None, span)
    assert moved is not None, "a rotated copy of a span did not align to it"
    assert moved.rmsd == pytest.approx(0.0, abs=0.1), (
        "the score is of a shape, not of a position")
    assert moved.tm_score == pytest.approx(1.0, abs=0.01)

    noise = align_structures(_random_walk(len(xyz)), structure_a,
                             "A", chain, None, span)
    noise_score = 0.0 if noise is None else noise.tm_score
    assert noise_score < 0.3, (
        f"a random walk scored {noise_score:.2f} against a real repeat; this "
        f"instrument would report noise as a fold and must not be used")

    short = align_structures(structure_a, structure_a, chain, chain,
                             (1977, 1986), span)
    assert short is None, "ten residues were given an RMSD and a TM-score"

    return {"self": itself, "rotated": moved, "noise": noise_score}


# ------------------------------------------------------- the calibration

def test_the_aligner_is_calibrated(calibrated):
    assert calibrated["self"].tm_score == pytest.approx(1.0, abs=0.01)
    assert calibrated["noise"] < 0.3


def test_the_score_scale_matches_the_published_definition():
    """d0 = 1.24 (L - 15)^(1/3) - 1.8, and a perfect match scores 1.

    Checked against the equation rather than against this project's own
    output: the scale is the whole reason a 90-residue comparison and a
    2,500-residue one are on one axis.
    """
    assert tm_score(np.zeros(100), 100) == pytest.approx(1.0)
    d0 = 1.24 * (100 - 15) ** (1 / 3) - 1.8
    assert tm_score(np.full(100, d0), 100) == pytest.approx(0.5)
    assert tm_score(np.zeros(50), 100) == pytest.approx(0.5), (
        "half the target paired must score half, or coverage is being ignored")
    # The floor: equation 5 is negative below about 20 residues.
    assert tm_score(np.zeros(10), 10) == pytest.approx(1.0)


def test_a_fold_boundary_is_a_convention_not_a_verdict(calibrated):
    assert calibrated["self"].same_fold
    assert isinstance(calibrated["self"], Alignment)


# -------------------------------------------------- the real comparison

def test_the_piezo_repeats_superpose_as_one_fold(calibrated, structure_a,
                                                 chain):
    """Saotome 2018 Figure 2d, as a number this project computes.

    The three repeats nearest the pore align over 47-86 residues at 3.4-5.0 Å,
    which is a superposition; superposing the same spans by residue index
    gives 15-18 Å, which is what the walk-through used to have to say instead.
    """
    results = {}
    for first, second in itertools.combinations(sorted(REPEAT_SPANS), 2):
        alignment = align_structures(structure_a, structure_a, chain, chain,
                                     REPEAT_SPANS[first], REPEAT_SPANS[second])
        assert alignment is not None, f"{first}-{second} refused"
        results[(first, second)] = alignment
    rmsds = [a.rmsd for a in results.values()]
    assert 2.0 < min(rmsds) and max(rmsds) < 7.0, (
        f"repeat RMSDs {[f'{r:.2f}' for r in rmsds]} are not a superposition")
    for alignment in results.values():
        assert alignment.aligned >= 40
        assert alignment.coverage > 0.3


def test_an_unrelated_fold_scores_below_the_repeats(calibrated, structure_a,
                                                    chain):
    """The cap is beta-rich; a 4-TM repeat is helical. The order must hold.

    Both directions are reported because the TM-score is normalised by the
    target's length and is therefore asymmetric — the same pair scores 0.37
    one way and 0.17 the other, which is a property of the published
    definition and not of this implementation.
    """
    repeat = REPEAT_SPANS["A"]
    forward = align_structures(structure_a, structure_a, chain, chain,
                               CAP_SPAN, repeat)
    backward = align_structures(structure_a, structure_a, chain, chain,
                                repeat, CAP_SPAN)
    assert forward is not None and backward is not None
    assert backward.tm_score < forward.tm_score, (
        "normalising by the longer target must lower the score")
    assert forward.rmsd > 5.0, (
        "an unrelated fold should not superpose as well as a repeat")
    assert backward.tm_score < 0.3


def test_the_transform_it_returns_is_the_superposition_it_measured(
        calibrated, structure_a, chain):
    """A caller must be able to move a whole structure with it.

    The overlay draws the mobile entry with this transform, so if it did not
    reproduce the RMSD the alignment reports, the picture and the number would
    disagree — which is the failure that looks most like a correct result.
    """
    import numpy as np

    alignment = align_structures(structure_a, structure_a, chain, chain,
                                 REPEAT_SPANS["B"], REPEAT_SPANS["C"])
    assert alignment is not None
    mobile_xyz, mobile_seq, _n = ca_frame(structure_a, chain,
                                          *REPEAT_SPANS["B"])
    target_xyz, target_seq, _m = ca_frame(structure_a, chain,
                                          *REPEAT_SPANS["C"])
    moved = ((mobile_xyz - alignment.centroid) @ alignment.rotation.T
             + alignment.translation)
    mobile_at = {int(r): i for i, r in enumerate(mobile_seq)}
    target_at = {int(r): i for i, r in enumerate(target_seq)}
    deviations = [
        float(np.linalg.norm(moved[mobile_at[a]] - target_xyz[target_at[b]]))
        for a, b in zip(alignment.mobile_residues,
                        alignment.target_residues, strict=True)]
    assert np.sqrt(np.mean(np.square(deviations))) == pytest.approx(
        alignment.fit_rmsd, abs=0.01)


def test_the_pairs_it_reports_are_one_to_one(calibrated, structure_a, chain):
    """A mobile residue standing in for several targets inflates everything."""
    alignment = align_structures(structure_a, structure_a, chain, chain,
                                 REPEAT_SPANS["B"], REPEAT_SPANS["C"])
    assert alignment is not None
    assert len(set(alignment.mobile_residues)) == len(alignment.mobile_residues)
    assert len(set(alignment.target_residues)) == len(alignment.target_residues)
    assert len(alignment.mobile_residues) == alignment.aligned
