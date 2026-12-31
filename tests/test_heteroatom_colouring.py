"""Carbons take the scheme's colour; oxygens and nitrogens stay red and blue.

This is how Saotome 2018 draws every stick panel — Figure 3d's pore
lining in yellow with red oxygens, Figure 4b-e's contacts coloured by
domain with heteroatoms by element. Colouring *every* atom by domain
loses the chemistry; colouring every atom by element loses which domain
the residue belongs to. The convention keeps both.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.core.structure import ELEMENT_COLORS
from piezo1.render.representations import ColorBy, MolecularView


@pytest.fixture
def rep(human_structure):
    return MolecularView(structure=human_structure, scene=None,
                          name="t", color_by=ColorBy.CHAIN)


def _carbon_and_oxygen(st):
    el = np.asarray(st.element)
    return np.flatnonzero(el == "C"), np.flatnonzero(el == "O")


def test_it_is_off_by_default(rep):
    assert rep.heteroatoms_by_element is False


def test_off_leaves_every_atom_on_the_scheme(rep, human_structure):
    carbons, oxygens = _carbon_and_oxygen(human_structure)
    if not len(oxygens):
        pytest.skip("no oxygens in this structure")
    colors = rep.atom_colors()
    plain = MolecularView(structure=human_structure, scene=None, name="t",
                           color_by=ColorBy.CHAIN).atom_colors()
    assert np.allclose(colors, plain)


def test_on_gives_oxygens_the_element_colour(rep, human_structure):
    _carbons, oxygens = _carbon_and_oxygen(human_structure)
    if not len(oxygens):
        pytest.skip("no oxygens in this structure")
    rep.heteroatoms_by_element = True
    colors = rep.atom_colors()
    wanted = np.asarray(ELEMENT_COLORS["O"], dtype=float)
    assert np.allclose(colors[oxygens[0]], wanted, atol=1e-6)


def test_on_leaves_carbons_on_the_scheme(rep, human_structure):
    """The whole point: the domain or chain is still readable."""
    carbons, _oxygens = _carbon_and_oxygen(human_structure)
    if not len(carbons):
        pytest.skip("no carbons in this structure")
    before = rep.atom_colors()[carbons].copy()
    rep.heteroatoms_by_element = True
    assert np.allclose(rep.atom_colors()[carbons], before)


def test_it_does_not_touch_element_colouring(human_structure):
    """Already by element: turning it on must change nothing at all."""
    a = MolecularView(structure=human_structure, scene=None, name="t",
                       color_by=ColorBy.ELEMENT)
    b = MolecularView(structure=human_structure, scene=None, name="t",
                       color_by=ColorBy.ELEMENT)
    b.heteroatoms_by_element = True
    assert np.allclose(a.atom_colors(), b.atom_colors())


def test_an_explicit_colour_override_still_wins(human_structure):
    """An override is a caller saying 'these exact colours'."""
    override = np.tile(np.array([1.0, 0.0, 1.0]),
                       (human_structure.n_atoms, 1))
    rep = MolecularView(structure=human_structure, scene=None, name="t",
                         color_by=ColorBy.CHAIN, color_override=override)
    rep.heteroatoms_by_element = True
    assert np.allclose(rep.atom_colors(), override)
