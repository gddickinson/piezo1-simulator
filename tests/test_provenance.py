"""Which atoms the viewer calls measured, and which it calls prediction.

The failure these guard against is one picture: a complete-looking PIEZO1
trimer, half of it AlphaFold, in colours that say nothing about the
difference — or worse, in pLDDT bands that paint the measured half as a
confident prediction, which is what "Colour by AlphaFold pLDDT" did on a
filled model until the measured atoms were greyed out.
"""

import numpy as np
import pytest

from piezo1.config import STRUCTURE_DIR
from piezo1.core.structure import Structure
from piezo1.render.colormaps import (PROVENANCE_COLORS, has_prediction,
                                     plddt_band_colors,
                                     plddt_colors, provenance_colors)
from piezo1.structure.full_length import build_full_length, predicted_mask

MEASURED = np.float32(PROVENANCE_COLORS["measured"])


def _require(pdb: str) -> Structure:
    path = STRUCTURE_DIR / f"{pdb}.cif"
    if not path.exists():
        pytest.skip(f"{pdb}.cif not downloaded — run python -m piezo1.io.fetch")
    return Structure.from_file(path)


def test_a_deposited_entry_is_all_measured():
    """Nothing is called prediction on a structure nothing was added to."""
    colors = provenance_colors(_require("8YEZ"))
    assert (colors == MEASURED).all()


def test_an_alphafold_entry_is_predicted_end_to_end():
    colors = provenance_colors(_require("AF-Q92508-F1-model_v6"))
    assert (colors == np.float32(PROVENANCE_COLORS["blade"])).all()


def test_the_three_populations_are_told_apart_on_a_filled_model():
    model = build_full_length(_require("8YEZ"), "full")
    built = model.structure
    colors = provenance_colors(built)
    predicted = predicted_mask(built)

    assert (colors[~predicted] == MEASURED).all()
    assert not (colors[predicted] == MEASURED).any(), (
        "a predicted atom drawn in the measured colour is the whole hazard")
    blade = np.zeros(built.n_atoms, bool)
    for chain, seam in built.meta["full_length_seams"].items():
        blade |= (built.chain == chain) & (built.res_seq < int(seam))
    assert (colors[blade] == np.float32(PROVENANCE_COLORS["blade"])).all()
    assert (colors[predicted & ~blade]
            == np.float32(PROVENANCE_COLORS["gap"])).all()


def test_the_colouring_survives_taking_a_subset():
    """It is derived from the seams, so a subset cannot scramble it."""
    built = build_full_length(_require("8YEZ"), "full").structure
    keep = np.arange(0, built.n_atoms, 3)
    assert (provenance_colors(built.subset(keep))
            == provenance_colors(built)[keep]).all()


def test_plddt_bands_only_the_predicted_half():
    experimental = _require("8YEZ")
    built = build_full_length(experimental, "full").structure
    predicted = predicted_mask(built)
    high = built.b_factor[~predicted] >= 90.0
    assert high.any(), "the point of the test is B-factors that look like pLDDT"

    colors = plddt_colors(built)
    assert (colors[~predicted] == MEASURED).all()
    assert (colors[predicted]
            == plddt_band_colors(built.b_factor[predicted])).all()


def test_a_deposited_entry_has_no_plddt_to_colour_by():
    """Its B-factor column is a B-factor, and 8YEZ's runs 45-95."""
    entry = _require("8YEZ")
    assert (plddt_colors(entry) == MEASURED).all()
    assert not has_prediction(entry)
    assert has_prediction(_require("AF-Q92508-F1-model_v6"))


def test_an_alphafold_entry_is_still_banded_everywhere():
    """The guard must not grey out a model that is prediction throughout."""
    model = _require("AF-Q92508-F1-model_v6")
    assert (plddt_colors(model)
            == plddt_band_colors(model.b_factor)).all()
