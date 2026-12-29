"""What each entry models at residue 1715, from the deposited coordinates.

The pre-registration records these as facts about the files (§1): 7WLT models
all eleven atoms of F1715 in all three protomers, 7WLU five. The tag that
rides on every supported verdict has to be *computed* from them at the point
it is applied, and this checks that the computation can come out either way.
"""
from __future__ import annotations

import numpy as np
import pytest

from piezo1.analysis import f1715_coverage as C
from piezo1.analysis.f1715_coverage import (NumberingRefused, confound_tag,
                                            has_side_chain, locate_residue,
                                            residue_atoms, side_chain_centroid,
                                            side_chain_complete)
from piezo1.structure.protomers import well_resolved_chains

ALL11 = {"N", "CA", "C", "O", "CB", "CG", "CD1", "CD2", "CE1", "CE2", "CZ"}
BB_CB = {"N", "CA", "C", "O", "CB"}


@pytest.fixture(scope="module")
def e(structure_by_id):
    out = {k: structure_by_id(k) for k in ("7WLT", "7WLU", "11ZC", "6KG7", "8YEZ")}
    if any(v is None for v in out.values()):
        pytest.skip("structures not downloaded; run python -m piezo1.io.fetch")
    return out


def test_7wlt_models_the_whole_phenylalanine_and_7wlu_only_to_cb(e):
    for entry, expect in (("7WLT", ALL11), ("7WLU", BB_CB)):
        s = e[entry]
        num = locate_residue(s, 1715, "PHE")
        assert num == 1715
        chains = well_resolved_chains(s)
        assert len(chains) == 3
        for ch in chains:
            assert set(residue_atoms(s, ch, num)) == expect, (entry, ch)


def test_the_tag_is_computed_and_comes_out_both_ways(e):
    flat, curved = e["7WLU"], e["7WLT"]
    assert confound_tag(flat, 1715, well_resolved_chains(flat), "PHE") == "confounded"
    # the same function on an entry that does model the ring: no tag
    assert confound_tag(curved, 1715, well_resolved_chains(curved), "PHE") is None


def test_the_tag_follows_the_protomers_the_verdict_rests_on(e):
    """Planted: remove CZ from one chain of the curved entry. Asking about the
    other two chains must stay untagged and including the damaged one must tag."""
    s = e["7WLT"]
    a, b, c = well_resolved_chains(s)
    hit = (s.chain == a) & (s.res_seq == 1715) & (s.atom_name == "CZ")
    assert hit.sum() == 1
    damaged = s.subset(~hit)
    assert confound_tag(damaged, 1715, [b, c], "PHE") is None
    assert confound_tag(damaged, 1715, [a, b, c], "PHE") == "confounded"
    assert confound_tag(damaged, 1715, [a], "PHE") == "confounded"


def test_an_empty_protomer_list_is_refused(e):
    with pytest.raises(ValueError):
        confound_tag(e["7WLU"], 1715, [], "PHE")


def test_11zc_models_no_side_chain_and_the_tag_would_apply(e):
    s = e["11ZC"]
    num = locate_residue(s, 1715, "PHE")
    ch = well_resolved_chains(s)[0]
    assert not has_side_chain(s, ch, num)
    assert not side_chain_complete(s, ch, num)


def test_has_side_chain_is_the_weak_test_cb_satisfies_and_complete_is_not(e):
    s = e["7WLU"]
    ch = well_resolved_chains(s)[0]
    assert has_side_chain(s, ch, 1715) and not side_chain_complete(s, ch, 1715)


def test_the_centroid_is_cb_alone_where_the_ring_is_missing(e):
    s = e["7WLU"]
    ch = well_resolved_chains(s)[0]
    m = (s.chain == ch) & (s.res_seq == 1715) & (s.atom_name == "CB")
    assert np.allclose(side_chain_centroid(s, ch, 1715), s.xyz[m][0])
    t = e["7WLT"]
    ch = well_resolved_chains(t)[0]
    m = (t.chain == ch) & (t.res_seq == 1715) & ~np.isin(t.atom_name, list(C.BACKBONE))
    assert m.sum() == 7
    assert np.allclose(side_chain_centroid(t, ch, 1715), t.xyz[m].mean(axis=0))
    assert side_chain_centroid(t, ch, 999999) is None


def test_the_control_is_located_through_the_alignment_not_an_offset(e):
    assert locate_residue(e["7WLT"], 2223, "PHE") == 2239      # human F2223 = mouse F2239
    human = e["8YEZ"]                                          # a human entry
    from piezo1.core.numbering_check import piezo1_numbering
    assert piezo1_numbering(human) == "human"
    assert locate_residue(human, 2223, "PHE") == 2223
    with pytest.raises(NumberingRefused):                      # right number, wrong residue
        locate_residue(e["7WLT"], 2223 + 1, "PHE")


def test_an_entry_whose_numbering_cannot_be_read_is_refused(e):
    with pytest.raises(NumberingRefused):
        locate_residue(e["6KG7"], 1715)                        # mouse PIEZO2


def test_glycine_is_complete_with_no_side_chain_and_unknown_residues_raise():
    assert C.SIDE_CHAIN_ATOMS["GLY"] == ()
    assert len(C.SIDE_CHAIN_ATOMS["PHE"]) == 7
    assert len(C.SIDE_CHAIN_ATOMS) == 20
