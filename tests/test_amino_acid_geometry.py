"""The twenty amino acids' idealised geometry, as the pop-up draws it.

The coordinates come from the PDB Chemical Component Dictionary, so these
tests check chemistry that the CCD is the authority on: how many heavy
atoms each residue has, that glycine has no side chain and tryptophan the
largest, that every bond names atoms that exist, and that the aromatic
rings are flagged.
"""

from __future__ import annotations

import pytest

from piezo1.ui.amino_acid_geometry import (geometry_for, has_geometry,
                                           load_geometry)

# Heavy atoms of each free amino acid, backbone (N, CA, C, O, OXT) included.
# Counted from the side chains, which are textbook, not from our own file.
HEAVY = {
    "GLY": 5, "ALA": 6, "SER": 7, "CYS": 7, "PRO": 8, "THR": 8, "VAL": 8,
    "ASN": 9, "ASP": 9, "LEU": 9, "ILE": 9, "MET": 9, "GLN": 10, "GLU": 10,
    "LYS": 10, "HIS": 11, "ARG": 12, "PHE": 12, "TYR": 13, "TRP": 15,
}


def test_all_twenty_are_present():
    assert set(load_geometry()) == set(HEAVY)


@pytest.mark.parametrize("code,heavy", sorted(HEAVY.items()))
def test_each_residue_has_the_heavy_atoms_it_should(code, heavy):
    model = geometry_for(code)
    counted = sum(1 for a in model.atoms if a.element != "H")
    assert counted == heavy, f"{code}: {counted} heavy atoms, expected {heavy}"


def test_glycine_has_no_side_chain_and_tryptophan_the_largest():
    """Glycine's side chain is one hydrogen, so it has no CB; tryptophan
    carries the largest side chain of the twenty."""
    glycine = {a.name for a in geometry_for("GLY").atoms}
    assert "CB" not in glycine
    heavy = {c: sum(1 for a in geometry_for(c).atoms if a.element != "H")
             for c in HEAVY}
    assert max(heavy, key=heavy.get) == "TRP"


def test_every_bond_joins_two_atoms_of_that_residue():
    for code in load_geometry():
        model = geometry_for(code)
        n = len(model.atoms)
        for bond in model.bonds:
            assert 0 <= bond.a < n and 0 <= bond.b < n, f"{code}: stray bond"
            assert bond.a != bond.b, f"{code}: an atom bonded to itself"


def test_the_six_aromatic_rings_are_flagged():
    """Only Phe, Tyr, Trp and His carry aromatic bonds."""
    aromatic = {c for c in load_geometry()
                if any(b.aromatic for b in geometry_for(c).bonds)}
    assert aromatic == {"PHE", "TYR", "TRP", "HIS"}


def test_no_residue_is_collapsed_onto_a_point():
    """A component served without ideal coordinates would read as zeros."""
    for code in load_geometry():
        model = geometry_for(code)
        spread = max(max(abs(a.xyz[i]) for a in model.atoms)
                     for i in range(3))
        assert spread > 1.0, f"{code}: all atoms within 1 A of the origin"


def test_bond_lengths_are_chemically_sensible():
    """Every bonded pair sits between 0.8 A (a C-H) and 2.0 A (a C-S)."""
    for code in load_geometry():
        model = geometry_for(code)
        for bond in model.bonds:
            d = model.bond_length(bond)
            assert 0.8 <= d <= 2.0, (
                f"{code}: {model.atoms[bond.a].name}-"
                f"{model.atoms[bond.b].name} is {d:.2f} A")


def test_an_unknown_code_is_reported_not_guessed():
    assert not has_geometry("XYZ")
    with pytest.raises(KeyError):
        geometry_for("XYZ")


def test_lookup_accepts_a_one_letter_code_too():
    assert geometry_for("W").code == "TRP"
    assert geometry_for("trp").code == "TRP"


def test_the_file_says_where_it_came_from():
    """A resource this project did not measure has to name its source."""
    from piezo1.ui.amino_acid_geometry import provenance

    said = provenance()
    assert "Chemical Component Dictionary" in said["source_title"]
    assert said["built_by"].endswith("build_amino_acid_geometry.py")
