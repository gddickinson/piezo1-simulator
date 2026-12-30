"""Named selection groups: residues kept, styled and coloured as the user wants.

Selections used to be one at a time and always gold spheres. The binding-site
case needs several at once, each looking different from the rest, which is what
these cover.
"""

from __future__ import annotations

import numpy as np
import pytest

from piezo1.ui.residue_paint import STYLES, residue_bonds
from piezo1.ui.selection_groups import SelectionGroup, SelectionGroups

# --------------------------------------------------------------- the model


def test_a_group_remembers_what_was_selected_and_how_it_looks():
    group = SelectionGroup(name="site", residues=frozenset({2483, 2485}),
                           style="sticks", colour=(1.0, 0.2, 0.2))
    assert group.residues == frozenset({2483, 2485})
    assert group.style == "sticks"
    assert group.colour == (1.0, 0.2, 0.2)
    assert group.visible is True


def test_a_new_group_is_gold_spheres_unless_told_otherwise():
    """The convention the old single selection carried: gold says annotation
    rather than structure, so it survives for anyone who does not change it."""
    group = SelectionGroup(name="picked", residues=frozenset({1}))
    assert group.colour == SelectionGroup.DEFAULT_COLOUR
    assert group.style == "spheres"
    assert group.colour[0] > group.colour[2], "gold, not blue"


def test_groups_are_kept_in_the_order_they_were_made():
    groups = SelectionGroups()
    groups.add("pore", {2483})
    groups.add("gate", {2493})
    assert [g.name for g in groups] == ["pore", "gate"]


def test_a_repeated_name_replaces_rather_than_duplicates():
    groups = SelectionGroups()
    groups.add("site", {1, 2})
    groups.add("site", {3})
    assert [g.name for g in groups] == ["site"]
    assert groups["site"].residues == frozenset({3})


def test_a_group_can_be_renamed_restyled_recoloured_hidden_and_removed():
    groups = SelectionGroups()
    groups.add("site", {1})
    groups.restyle("site", "ball_and_stick")
    groups.recolour("site", (0.1, 0.2, 0.9))
    groups.set_visible("site", False)
    assert groups["site"].style == "ball_and_stick"
    assert groups["site"].colour == (0.1, 0.2, 0.9)
    assert groups["site"].visible is False
    groups.rename("site", "binding site")
    assert "site" not in groups and "binding site" in groups
    groups.remove("binding site")
    assert len(groups) == 0


def test_an_unknown_style_is_refused_rather_than_drawn_wrong():
    groups = SelectionGroups()
    groups.add("site", {1})
    with pytest.raises(ValueError):
        groups.restyle("site", "ribbon-ish")


def test_every_offered_style_has_a_label_and_a_way_to_draw_it():
    assert set(STYLES) == {"spheres", "sticks", "ball_and_stick"}
    for key, spec in STYLES.items():
        assert spec.label, key
        assert spec.draws_bonds in (True, False)


# --------------------------------------------------------------- the drawing


def test_bonds_are_within_a_residue_only(human_structure):
    """A bond between two residues would claim a contact, which the
    interaction overlay draws by published criteria. Two overlays claiming the
    same thing by different rules is the duplication this project bans."""
    structure = human_structure
    mask = np.isin(structure.res_seq, [2483, 2484])
    if not mask.any():
        pytest.skip("residues not in this entry")
    starts, ends = residue_bonds(structure, mask)
    if len(starts) == 0:
        pytest.skip("no bonds found")
    for a, b in zip(starts, ends):
        ia = int(np.argmin(np.linalg.norm(structure.xyz - a, axis=1)))
        ib = int(np.argmin(np.linalg.norm(structure.xyz - b, axis=1)))
        assert structure.res_seq[ia] == structure.res_seq[ib], (
            "a bond was drawn between two residues")


# --------------------------------------------------------------- ghosting


def test_the_model_can_be_ghosted_so_the_interior_shows():
    """Every batch of the view takes the alpha, including the ribbon.

    Below 1.0 a batch moves into the scene's blended pass with depth writes
    off, which is what lets a selected site inside the pore be seen through the
    structure around it.
    """
    import types

    from piezo1.render.representations import MolecularView

    uploaded = {}

    class FakeBatch:
        def __init__(self): self.alpha = 1.0

    class FakeScene:
        def get(self, name): return uploaded.setdefault(name, FakeBatch())

    view = types.SimpleNamespace(scene=FakeScene(), name="model")
    MolecularView.set_opacity(view, 0.25)
    assert uploaded, "no batch was touched"
    for name, batch in uploaded.items():
        assert batch.alpha == 0.25, name
    for suffix in ("ribbon", "atoms", "bonds", "ligands", "ligbonds"):
        assert f"model:{suffix}" in uploaded, f"{suffix} was left opaque"


def test_ghosting_is_clamped_and_reversible():
    import types

    from piezo1.render.representations import MolecularView

    class FakeBatch:
        def __init__(self): self.alpha = 1.0

    batches = {}

    class FakeScene:
        def get(self, name): return batches.setdefault(name, FakeBatch())

    view = types.SimpleNamespace(scene=FakeScene(), name="model")
    MolecularView.set_opacity(view, -3.0)
    assert all(b.alpha == 0.0 for b in batches.values())
    MolecularView.set_opacity(view, 9.0)
    assert all(b.alpha == 1.0 for b in batches.values())


def test_the_component_overlay_uses_the_same_painter(human_structure):
    """One implementation of "these residues, this style, this colour".

    A curated component and a user's group are the same drawing job; two copies
    of it would drift, and the bond rule is the part that must not.
    """
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "piezo1" / "ui"
              / "component_controller.py").read_text()
    assert "paint_residues" in source, (
        "component_controller still has its own copy of the drawing code")
    assert "_BOND_CUTOFF" not in source, (
        "the bond cutoff is defined twice and can disagree with itself")
