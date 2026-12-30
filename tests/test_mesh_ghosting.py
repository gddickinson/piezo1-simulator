"""Ghosting has to reach the protein, not only the ligands.

`set_opacity` set `batch.alpha` on every batch, and the sphere and cylinder
shaders honour it through a `u_alpha` uniform. The mesh shader had no such
uniform and `MeshBatch` had no `alpha` at all, so the assignment landed on a
stray attribute: in cartoon style the ligands and lipids faded and the protein
ribbon — the thing the user was trying to see past — stayed solid.
"""

from __future__ import annotations

import numpy as np
import pytest


def test_the_mesh_shader_can_be_told_an_opacity():
    """Without the uniform there is nothing for the batch to set."""
    from pathlib import Path

    from piezo1 import render
    source = (Path(render.__file__).parent / "shaders" / "mesh.frag").read_text()
    assert "u_alpha" in source, "the mesh shader cannot be faded"
    assert "v_alpha * u_alpha" in source or "u_alpha * v_alpha" in source, (
        "per-vertex alpha and the batch opacity must multiply, so a sheet "
        "that is already translucent does not become opaque when ghosted")


def test_a_mesh_batch_has_an_opacity_like_the_other_batches():
    from piezo1.render.primitives import MeshBatch

    assert hasattr(MeshBatch, "alpha"), "MeshBatch has no alpha"
    assert MeshBatch.alpha == 1.0


class _FakeMesh:
    """A MeshBatch's transparency logic without a GL context."""

    def __init__(self, explicit=False):
        from piezo1.render.primitives import MeshBatch
        self.__class__ = type("_M", (MeshBatch,), {})
        self._transparent = explicit
        self.alpha = 1.0


def test_fading_a_mesh_moves_it_into_the_blended_pass():
    """A translucent batch drawn in the opaque pass writes depth and hides
    what it was meant to reveal."""
    from piezo1.render.primitives import MeshBatch

    mesh = MeshBatch.__new__(MeshBatch)
    mesh._transparent = False
    mesh.alpha = 1.0
    assert mesh.transparent is False
    mesh.alpha = 0.25
    assert mesh.transparent is True, (
        "a faded mesh still claims to be opaque")


def test_a_mesh_asked_to_be_transparent_stays_so_at_full_opacity():
    """Membrane sheets are built transparent; ghosting must not be the only
    thing that makes a mesh blend."""
    from piezo1.render.primitives import MeshBatch

    mesh = MeshBatch.__new__(MeshBatch)
    mesh._transparent = True
    mesh.alpha = 1.0
    assert mesh.transparent is True


def test_set_opacity_fades_the_ribbon_not_just_the_ligands():
    """What the user reported: only the ligand and lipid went translucent."""
    from piezo1.render.representations import MolecularView

    class _B:
        def __init__(self):
            self.alpha = 1.0

    class _View:
        name = "model"

    batches = {f"model:{s}": _B()
               for s in ("ribbon", "atoms", "bonds", "ligands", "ligbonds")}

    class _Scene:
        def get(self, name):
            return batches.get(name)

    view = _View()
    view.scene = _Scene()
    MolecularView.set_opacity(view, 0.25)
    assert batches["model:ribbon"].alpha == pytest.approx(0.25), (
        "the protein ribbon was left solid")
    for name, batch in batches.items():
        assert batch.alpha == pytest.approx(0.25), name


def test_the_membrane_and_any_other_mesh_fade_too(tmp_path):
    """"Everything apart from the selected items" includes the membrane."""
    from piezo1.ui.selection_groups import SelectionGroupsController

    names = []

    class _Batch:
        def __init__(self):
            self.alpha = 1.0

    class _Scene:
        def __init__(self):
            self.batches = {f"model:{s}": _Batch() for s in
                            ("ribbon", "atoms", "ligands", "membrane")}

        def get(self, name):
            names.append(name)
            return self.batches.get(name)

    class _View:
        name = "model"

        def set_opacity(self, value):
            for batch in scene.batches.values():
                batch.alpha = value

    scene = _Scene()
    view = _View()

    class _Win:
        structure = None

    win = _Win()
    win.view = view
    win.viewport = type("V", (), {"scene": scene, "update": lambda self: None})()
    controller = SelectionGroupsController(win)
    controller.set_rest_opacity(0.25)
    assert all(b.alpha == pytest.approx(0.25)
               for b in scene.batches.values()), "something stayed solid"


# --------------------------------- every rendering option, not a fixed list


def test_ghosting_reaches_every_batch_in_the_scene_whatever_it_is():
    """The model is not the only thing drawn. Pore linings, probes, ion
    streams, dye tags, envelopes, seams and a second structure are each their
    own batch, and "everything apart from the selected items" means all of
    them — a hardcoded list of the five the model makes would leave the rest
    solid and the user still unable to see in."""
    from piezo1.ui.selection_groups import SelectionGroupsController

    class _Batch:
        def __init__(self):
            self.alpha = 1.0

    drawn = ["8YEZ:ribbon", "8YEZ:atoms", "8YEZ:bonds", "8YEZ:ligands",
             "8YEZ:ligbonds", "pore:lining", "pore:probe", "flux:ions",
             "snap:dyes", "snap:tags", "map:envelope", "full:seam",
             "full:fold", "other:tube", "network:nodes", "membrane:sheet"]

    class _Scene:
        def __init__(self):
            self.batches = {name: _Batch() for name in drawn}

        def get(self, name):
            return self.batches.get(name)

    scene = _Scene()

    class _Win:
        structure = None
        view = None

    win = _Win()
    win.viewport = type("V", (), {"scene": scene,
                                  "update": lambda self: None})()
    controller = SelectionGroupsController(win)
    controller.set_rest_opacity(0.25)

    solid = [name for name, b in scene.batches.items() if b.alpha != 0.25]
    assert not solid, f"these stayed solid: {solid}"


def test_the_selection_and_its_groups_stay_solid():
    """Ghosting the selection too would defeat the point of it."""
    from piezo1.ui.selection_groups import SelectionGroupsController

    class _Batch:
        def __init__(self):
            self.alpha = 1.0

    class _Scene:
        def __init__(self):
            self.batches = {
                "8YEZ:ribbon": _Batch(),
                "8YEZ:selection:atoms": _Batch(),
                "8YEZ:selection:bonds": _Batch(),
                "selgroup:0:atoms": _Batch(),
                "selgroup:1:bonds": _Batch(),
                "feature:selection": _Batch(),
            }

        def get(self, name):
            return self.batches.get(name)

    scene = _Scene()

    class _Win:
        structure = None
        view = None

    win = _Win()
    win.viewport = type("V", (), {"scene": scene,
                                  "update": lambda self: None})()
    SelectionGroupsController(win).set_rest_opacity(0.25)

    assert scene.batches["8YEZ:ribbon"].alpha == 0.25
    for kept in ("8YEZ:selection:atoms", "8YEZ:selection:bonds",
                 "selgroup:0:atoms", "selgroup:1:bonds", "feature:selection"):
        assert scene.batches[kept].alpha == 1.0, f"{kept} was faded"


def test_a_batch_added_after_ghosting_is_faded_too():
    """Loading a surface, or switching style, must not come back solid."""
    from piezo1.ui.selection_groups import SelectionGroupsController

    class _Batch:
        def __init__(self):
            self.alpha = 1.0

    class _Scene:
        def __init__(self):
            self.batches = {"8YEZ:ribbon": _Batch()}

        def get(self, name):
            return self.batches.get(name)

    scene = _Scene()

    class _Win:
        structure = None
        view = None

    win = _Win()
    win.viewport = type("V", (), {"scene": scene,
                                  "update": lambda self: None})()
    controller = SelectionGroupsController(win)
    controller.set_rest_opacity(0.25)

    scene.batches["8YEZ:surface"] = _Batch()
    controller.refresh()
    assert scene.batches["8YEZ:surface"].alpha == 0.25, (
        "a batch drawn after ghosting came back solid")


# ------------------------------- what stays solid: the derived features


def _ghost(batch_names, opacity=0.25):
    from piezo1.ui.selection_groups import SelectionGroupsController

    class _Batch:
        def __init__(self):
            self.alpha = 1.0

    class _Scene:
        def __init__(self):
            self.batches = {name: _Batch() for name in batch_names}

        def get(self, name):
            return self.batches.get(name)

    scene = _Scene()

    class _Win:
        structure = None
        view = None

    win = _Win()
    win.viewport = type("V", (), {"scene": scene,
                                  "update": lambda self: None})()
    controller = SelectionGroupsController(win)
    controller.set_rest_opacity(opacity)
    return scene.batches


def test_a_pore_surface_or_pocket_stays_solid_when_the_protein_is_ghosted():
    """Ghosting exists to show what is inside. Fading the pore surface and
    the pockets along with the protein hides the very thing being looked
    for."""
    batches = _ghost(["8YEZ:ribbon", "8YEZ:atoms", "8YEZ:ligands",
                      "pore_surface:lining", "pockets:nodes"])
    assert batches["8YEZ:ribbon"].alpha == 0.25
    assert batches["pore_surface:lining"].alpha == 1.0, "the pore faded"
    assert batches["pockets:nodes"].alpha == 1.0, "the pockets faded"


def test_every_derived_feature_namespace_stays_solid():
    from piezo1.ui.selection_groups import FEATURE_PREFIXES

    names = ["8YEZ:ribbon"] + [f"{p}:thing" for p in FEATURE_PREFIXES]
    batches = _ghost(names)
    assert batches["8YEZ:ribbon"].alpha == 0.25
    for prefix in FEATURE_PREFIXES:
        assert batches[f"{prefix}:thing"].alpha == 1.0, prefix


def test_the_feature_list_covers_every_controller_that_draws_one():
    """A new controller with a new namespace would otherwise be ghosted
    silently, and nobody would know until they could not see their pocket."""
    import re
    from pathlib import Path

    from piezo1 import ui
    from piezo1.ui.selection_groups import (FEATURE_PREFIXES,
                                            GHOSTED_PREFIXES)

    # Indented too: micelle_controller declares its namespace inside the
    # class, and an anchored pattern missed exactly the one real gap.
    pattern = re.compile(r'^\s*[A-Z_]*NAME[A-Z_]*\s*=\s*"([a-z_]+)"', re.M)
    classified = FEATURE_PREFIXES | GHOSTED_PREFIXES
    unclassified = []
    for path in sorted(Path(ui.__file__).parent.glob("*.py")):
        for name in pattern.findall(path.read_text()):
            if name not in classified:
                unclassified.append(f"{path.name}: {name}")
    assert not unclassified, (
        "these namespaces are neither kept solid nor deliberately ghosted; "
        "add each to FEATURE_PREFIXES or GHOSTED_PREFIXES: "
        + ", ".join(unclassified))


def test_the_two_lists_do_not_overlap():
    from piezo1.ui.selection_groups import (FEATURE_PREFIXES,
                                            GHOSTED_PREFIXES)

    assert not (FEATURE_PREFIXES & GHOSTED_PREFIXES)


def test_an_enclosing_surface_fades_rather_than_hiding_the_protein():
    batches = _ghost(["8YEZ:ribbon", "micelle_envelope:fold"])
    assert batches["micelle_envelope:fold"].alpha == 0.25


def test_a_second_structure_is_still_ghosted():
    """A companion or an overlay is structure, not a derived feature: it is
    part of "everything else" and fades with the rest."""
    batches = _ghost(["8YEZ:ribbon", "extra:7WLT:ribbon"])
    assert batches["extra:7WLT:ribbon"].alpha == 0.25
