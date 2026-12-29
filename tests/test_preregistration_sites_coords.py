"""The measured premises of the F1715 pre-registration, recomputed.

``test_preregistration_sites.py`` guards the document's *prose*: a clause
cannot be softened without a check failing. Nothing there can tell whether the
statements the prose makes about the deposited files are true. These do, and
they fail differently — a failure here means the document asserts something
about 7WLT or 7WLU that the coordinates do not support, which no amount of
reading would catch.

The load-bearing test is the last kind: the control residue is not *asserted*
to be the answer, the **selection rule of §4 item 4 is applied over the whole
candidate set and must return it**. A document that merely named a residue
could have named a worse one without any test noticing, and the burial
tolerance a premise check uses is looser than "closest rounded value", which
is what the rule actually says.

Cost: one Shrake–Rupley pass over the 7WLT trimer (~1.6 s) and two mmCIF
loads, shared across the file by a name-keyed cache. In the ``records`` tier
with the document it checks, not in ``science``: these numbers are claims made
in a document, so they have to be re-derived whenever the document is touched,
and a tier that runs on a science change would not do that.
"""
from __future__ import annotations

import json
from functools import lru_cache

import numpy as np
import pytest

BACKBONE = ("N", "CA", "C", "O")
TARGET = 1715                 # mouse numbering, as 7WLT and 7WLU are deposited
CONTROL = 2239                # mouse; human F2223 through core.sequence
SEPARATION_MIN = 20.0         # control_min_separation_A, from the RULE block
PHE_SIDE_CHAIN = ("CB", "CG", "CD1", "CD2", "CE1", "CE2", "CZ")


@lru_cache(maxsize=4)
def _entry(name: str):
    from piezo1.config import REF_DIR
    from piezo1.core.structure import Structure
    path = REF_DIR / "structures" / f"{name}.cif"
    if not path.exists():
        pytest.skip(f"{name} not downloaded; run python -m piezo1.io.fetch")
    return Structure.from_file(path)


def _protein(s) -> np.ndarray:
    return s.mask_protein() & ~s.hetero


def _side_chain(s) -> np.ndarray:
    """§1.1: every heavy atom whose name is not N, CA, C or O."""
    return ~np.isin(s.atom_name, list(BACKBONE))


def _centroids(s, res: int = TARGET) -> list[np.ndarray]:
    """The side-chain centroid of ``res`` in each protomer that models one."""
    prot = _protein(s)
    out = []
    for chain in sorted({str(c) for c in s.chain[prot]}):
        m = prot & _side_chain(s) & (s.chain == chain) & (s.res_seq == res)
        if m.any():
            out.append(s.xyz[m].mean(axis=0))
    return out


def _separation(s, res: int, centroids) -> float | None:
    """Nearest heavy atom of ``res``, any protomer copy, to any centroid."""
    m = _protein(s) & (s.res_seq == res)
    if not m.any():
        return None
    return min(float(np.linalg.norm(s.xyz[m] - c, axis=1).min()) for c in centroids)


def _phe_in_all_three(s) -> set[int]:
    """Residues that are PHE with at least one side-chain atom in all 3 chains."""
    prot = _protein(s)
    m = prot & _side_chain(s) & (s.res_name == "PHE")
    seen: dict[int, set[str]] = {}
    for r, c in zip(s.res_seq[m], s.chain[m]):
        seen.setdefault(int(r), set()).add(str(c))
    return {r for r, chains in seen.items() if len(chains) == 3}


@lru_cache(maxsize=2)
def _relative_sasa(name: str) -> dict[int, float]:
    """§4 item 4(ii): residue SASA / MAX_ASA, mean over protomers, 3 d.p."""
    from piezo1.analysis.features import MAX_ASA
    from piezo1.analysis.measure import sasa
    s = _entry(name)
    prot = _protein(s)
    result = sasa(s, mask=prot)
    names = s.subset(prot).residue_name
    acc: dict[int, list[float]] = {}
    for q, area, nm in zip(result.residue_seq, result.residue, names):
        ref = MAX_ASA.get(str(nm))
        if ref:
            acc.setdefault(int(q), []).append(float(area) / ref)
    return {r: round(float(np.mean(v)), 3) for r, v in acc.items()}


def _selection_rule() -> tuple[int, list[tuple[float, int, int, float]]]:
    """Apply §4 item 4 end to end and return its winner and the ranking.

    Candidates, pre-filter, burial match and tie-break exactly as written: no
    cavity detection of any kind, only distances and solvent accessibility.
    """
    t, u = _entry("7WLT"), _entry("7WLU")
    candidates = _phe_in_all_three(t) & _phe_in_all_three(u)
    ct, cu = _centroids(t), _centroids(u)
    passed = [r for r in sorted(candidates)
              if (_separation(t, r, ct) or 0.0) >= SEPARATION_MIN
              and (_separation(u, r, cu) or 0.0) >= SEPARATION_MIN]
    rel = _relative_sasa("7WLT")
    target = rel[TARGET]
    ranked = sorted((abs(rel[r] - target), abs(r - TARGET), r, rel[r])
                    for r in passed if r in rel)
    return ranked[0][2], ranked


def test_f1715_is_phenylalanine_at_the_stated_number_in_both_numberings():
    from piezo1.config import RESOURCE_DIR
    from piezo1.core.sequence import human_to_mouse, mouse_to_human
    h = json.loads((RESOURCE_DIR / "uniprot_human.json").read_text())["sequence"]
    m = json.loads((RESOURCE_DIR / "uniprot_mouse.json").read_text())["sequence"]
    assert mouse_to_human(1715) == 1715 and human_to_mouse(1715) == 1715
    assert m[1714] == "F" and h[1714] == "F"
    # the agreement is local: the document's own claim that it is not constant
    assert mouse_to_human(2091) == 2075


def test_the_control_residue_is_phenylalanine_in_both_numberings():
    from piezo1.config import RESOURCE_DIR
    from piezo1.core.sequence import mouse_to_human
    h = json.loads((RESOURCE_DIR / "uniprot_human.json").read_text())["sequence"]
    m = json.loads((RESOURCE_DIR / "uniprot_mouse.json").read_text())["sequence"]
    assert mouse_to_human(CONTROL) == 2223 != CONTROL   # the numbers genuinely differ
    assert m[CONTROL - 1] == "F" and h[2222] == "F"


def test_the_control_meets_the_premises_the_document_states():
    """Separation and burial, recomputed, with the two rejected residues.

    The calibration is the rejections: F1729 must violate the separation rule
    and F1769 must be unmodelled in 7WLU, or "F2239 satisfies the premises"
    would be equally consistent with premises nothing can fail.
    """
    t, u = _entry("7WLT"), _entry("7WLU")
    ct, cu = _centroids(t), _centroids(u)
    assert _separation(t, CONTROL, ct) == pytest.approx(67.4, abs=0.1)
    assert _separation(u, CONTROL, cu) == pytest.approx(75.5, abs=0.1)
    rel = _relative_sasa("7WLT")
    assert rel[CONTROL] == 0.033 and rel[TARGET] == 0.034
    # rejected, and for the reasons the document gives
    inside = _separation(t, 1729, ct)
    assert inside == pytest.approx(9.9, abs=0.1)
    assert inside < 10, "F1729 must be inside the 10 A shell, as the document says"
    assert _separation(u, 1769, cu) is None


def test_applying_the_selection_rule_returns_the_named_control():
    """The rule's own output, not an assertion about its answer.

    Four ways for this to fail: the pool could be empty, the winner could be
    another residue, the win could be a tie resolved by the tie-break rather
    than on burial, or the two residues the document says were rejected could
    turn out to be in the surviving pool.
    """
    winner, ranked = _selection_rule()
    t, u = _entry("7WLT"), _entry("7WLU")

    # the rule is choosing from a real field, not from one survivor
    assert len(_phe_in_all_three(t) & _phe_in_all_three(u)) == 91
    assert len(ranked) == 74

    assert winner == CONTROL
    # a strict win on burial: the tie-break (iii) is not what decided it
    assert ranked[0][0] < ranked[1][0]
    assert ranked[1][2] != CONTROL

    # the target itself and the two rejected residues are out of the pool
    survivors = {r for _, _, r, _ in ranked}
    assert TARGET not in survivors        # excluded by the separation pre-filter
    assert 1729 not in survivors          # inside the 10 A shell
    assert 1769 not in survivors          # not modelled in 7WLU at all
    assert 1769 not in _phe_in_all_three(u)


@pytest.mark.parametrize("entry,expected", [("7WLT", 7), ("7WLU", 1),
                                            ("8IXO", 7), ("11ZC", 0)])
def test_which_atoms_of_f1715_each_entry_models(entry, expected):
    """§1: 7WLU models F1715 as backbone plus CB, in every protomer.

    This is the confound the document was written around, present at the
    target residue in the primary flattened entry, and it is a fact about the
    files rather than a judgement. 7WLT and 8IXO are the controls that let it
    fail: if the ring were missing everywhere, the comparison would say
    nothing about 7WLU.
    """
    s = _entry(entry)
    prot = _protein(s)
    counts = []
    for chain in sorted({str(c) for c in s.chain[prot]}):
        m = prot & (s.chain == chain) & (s.res_seq == TARGET)
        if not m.any():
            continue
        names = {str(n) for n in s.atom_name[m]}
        assert "CA" in names, f"{entry} chain {chain} does not model residue 1715"
        counts.append(len(names & set(PHE_SIDE_CHAIN)))
    assert len(counts) == 3, f"{entry} does not model residue 1715 in 3 protomers"
    assert counts == [expected] * 3, f"{entry}: side-chain atom counts {counts}"
    if entry == "7WLU":
        # the specific claim: backbone plus CB, so the ring is the part missing
        m = prot & (s.res_seq == TARGET)
        assert {str(n) for n in s.atom_name[m]} == set(BACKBONE) | {"CB"}
