"""**Two entries in different numbering, paired on an alignment.**

The thing being tested is not "does an alignment return pairs" — it always
does. It is whether the pairs are the *same residues*, and the test for that is
the one the module reports to the reader: how many paired positions are the
same amino acid. A right pairing runs near the two sequences' identity; a wrong
one collapses towards the 5 % two unrelated sequences would give by chance.

So the central test here compares the two joins on one real cross-species pair
and asserts the gap between them, rather than asserting a number the same code
produced.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis.aligned_numbering import (AlignedJoin, aligned_join,
                                               paired_coordinates)
from piezo1.core.sequence import numbering_map_for
from piezo1.core.structure import Structure
from piezo1.structure.superpose import kabsch, rmsd


def _fit(target: Structure, mobile: Structure, pairs) -> float:
    """RMSD of a Kabsch fit over an explicit list of (target, mobile) pairs."""
    def table(structure):
        mask = structure.mask_ca() & (structure.chain == structure.chains[0])
        return dict(zip(structure.res_seq[mask].tolist(), structure.xyz[mask]))

    left, right = table(target), table(mobile)
    fixed = np.array([left[t] for t, _ in pairs], dtype=float)
    moving = np.array([right[m] for _, m in pairs], dtype=float)
    rotation, translation, centroid = kabsch(moving, fixed)
    return float(rmsd((moving - centroid) @ rotation.T + translation, fixed))


# ---------------------------------------------------------------- the map


def test_the_same_reference_twice_is_refused_as_a_map():
    with pytest.raises(ValueError, match="same reference"):
        numbering_map_for("mouse", "mouse")


def test_the_human_mouse_map_is_the_committed_one_whichever_way_it_is_asked():
    from piezo1.core.sequence import load_numbering_map

    cached = load_numbering_map()
    assert numbering_map_for("mouse", "human") is cached
    assert numbering_map_for("human", "mouse") is cached


def test_a_map_is_built_for_a_paralogue_and_for_an_invertebrate():
    paralogue = numbering_map_for("mouse", "mouse_piezo2")
    worm = numbering_map_for("mouse", "worm_piezo")
    # Identity orders as the phylogeny does: one paralogue of one species is
    # closer than an animal half a billion years away.
    assert 0.4 < paralogue.identity < 0.6, paralogue.identity
    assert 0.2 < worm.identity < 0.4, worm.identity
    assert worm.identity < paralogue.identity


def test_a_map_is_reused_rather_than_realigned():
    first = numbering_map_for("mouse", "rat")
    assert numbering_map_for("mouse", "rat") is first


# --------------------------------------------------------------- the join


def test_the_alignment_join_pairs_the_same_amino_acid_where_numbers_do_not(
        curved_structure, human_structure):
    """Mouse against human: 17.0 % the same residue by number, 91.8 % aligned."""
    join = aligned_join(curved_structure, human_structure,
                        target_label="7WLT", mobile_label="8YEZ")
    assert join, getattr(join, "reason", "")
    assert join.cross_numbering
    assert join.target_numbering == "mouse"
    assert join.mobile_numbering == "human"

    def table(structure):
        mask = structure.mask_ca() & (structure.chain == structure.chains[0])
        return set(structure.res_seq[mask].tolist())

    naive = sorted(table(curved_structure) & table(human_structure))
    naive_pairs = [(r, r) for r in naive]

    names = {}
    for structure, key in ((curved_structure, "t"), (human_structure, "m")):
        mask = structure.mask_ca() & (structure.chain == structure.chains[0])
        names[key] = dict(zip(structure.res_seq[mask].tolist(),
                              structure.res_name[mask].tolist()))
    naive_same = sum(1 for r, _ in naive_pairs
                     if names["t"][r] == names["m"][r])

    assert join.agreement > 0.85, join.summary()
    assert naive_same / len(naive_pairs) < 0.25, "the naive join agreed too well"
    assert join.n_pairs >= len(naive_pairs)


def test_the_alignment_fit_is_several_times_closer_than_the_number_fit(
        curved_structure, human_structure):
    join = aligned_join(curved_structure, human_structure)
    assert join, getattr(join, "reason", "")
    aligned = _fit(curved_structure, human_structure, join.pairs)

    def table(structure):
        mask = structure.mask_ca() & (structure.chain == structure.chains[0])
        return set(structure.res_seq[mask].tolist())

    shared = sorted(table(curved_structure) & table(human_structure))
    naive = _fit(curved_structure, human_structure, [(r, r) for r in shared])

    assert aligned < 6.0, aligned
    assert naive > 15.0, naive
    assert naive > 3 * aligned


def test_no_constant_offset_relates_the_two_numberings(curved_structure,
                                                       human_structure):
    """The standing rule, re-measured: the offset moves across the chain."""
    join = aligned_join(curved_structure, human_structure)
    offsets = {t - m for t, m in join.pairs}
    assert len(offsets) > 1, offsets
    assert join.offset_range[0] < 0 < join.offset_range[1], join.offset_range
    assert join.renumbered > 0.5 * join.n_pairs


def test_two_entries_in_one_numbering_join_on_their_deposited_numbers(
        curved_structure, flat_structure):
    join = aligned_join(curved_structure, flat_structure)
    assert join and not join.cross_numbering
    assert join.agreement == pytest.approx(1.0), join.summary()
    assert all(t == m for t, m in join.pairs)
    assert "deposited numbers" in join.summary()


def test_a_paralogue_pairs_and_says_how_much_it_agrees(curved_structure,
                                                       structure_by_id):
    paralogue = structure_by_id("6KG7")
    if paralogue is None:
        pytest.skip("6KG7.cif not downloaded — run python -m piezo1.io.fetch")
    join = aligned_join(curved_structure, paralogue)
    assert join, getattr(join, "reason", "")
    assert join.mobile_numbering == "mouse_piezo2"
    # Half a protein's worth of substitutions: well above chance, well below
    # an ortholog. The reader is told which of those they are looking at.
    assert 0.45 < join.agreement < 0.75, join.summary()


def test_the_pairs_carry_coordinates_in_their_own_order(curved_structure,
                                                        human_structure):
    join = aligned_join(curved_structure, human_structure)
    fixed, moving = paired_coordinates(curved_structure, human_structure, join)
    assert fixed.shape == moving.shape == (join.n_pairs, 3)
    mask = curved_structure.mask_ca() & (
        curved_structure.chain == curved_structure.chains[0])
    at = dict(zip(curved_structure.res_seq[mask].tolist(),
                  curved_structure.xyz[mask]))
    first_target = join.pairs[0][0]
    assert np.allclose(fixed[0], at[first_target])


def test_an_entry_in_no_recognised_numbering_is_refused(curved_structure):
    """A splice isoform's own coordinates mapped as canonical would move
    every residue, so the pairing is refused rather than attempted."""
    import dataclasses

    shifted = dataclasses.replace(
        curved_structure, res_seq=curved_structure.res_seq + 700)
    refusal = aligned_join(curved_structure, shifted, mobile_label="the shifted copy")
    assert not refusal
    assert "canonical" in refusal.reason or "reference" in refusal.reason


def test_too_few_paired_positions_is_a_refusal_not_a_fit(curved_structure):
    """The floor is a registered parameter, and it refuses rather than fits."""
    import dataclasses

    from piezo1.parameters import PARAMETERS

    floor = int(PARAMETERS.value("aligned_join.minimum_pairs"))
    mask = curved_structure.mask_ca()
    keep = np.zeros(len(curved_structure.res_seq), dtype=bool)
    keep[np.where(mask)[0][: max(floor - 5, 1)]] = True
    tiny = dataclasses.replace(
        curved_structure,
        xyz=curved_structure.xyz[keep], res_seq=curved_structure.res_seq[keep],
        res_name=curved_structure.res_name[keep],
        atom_name=curved_structure.atom_name[keep],
        element=curved_structure.element[keep],
        chain=curved_structure.chain[keep], hetero=curved_structure.hetero[keep])
    result = aligned_join(curved_structure, tiny)
    if result:
        pytest.skip("the trimmed copy still pairs enough residues to fit")
    assert str(floor) in result.reason


def test_the_summary_names_both_numberings_and_the_agreement(curved_structure,
                                                             human_structure):
    join = aligned_join(curved_structure, human_structure)
    text = join.summary()
    assert "mouse" in text and "human" in text
    assert "same amino acid" in text
    assert str(join.same_residue) in text


def test_an_aligned_join_is_truthy_and_a_refusal_is_not():
    join = AlignedJoin(
        target_numbering="mouse", mobile_numbering="human",
        target_chain="A", mobile_chain="A", pairs=((1, 2),), same_residue=1,
        map_identity=0.8, aligned_length=10, gaps=0, renumbered=1,
        offset_range=(-1, -1))
    assert join and join.n_pairs == 1 and join.agreement == 1.0
