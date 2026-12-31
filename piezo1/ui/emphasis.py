"""Emphasis recipes: one click that makes a picture answer one question.

A representation is a choice about what to hide. These recipes bundle the
choices that go together for a particular question — where the membrane is,
what lines a pocket, what moved between two states, how well the model fits
its map — so the question can be asked without setting six controls, and so
the same question is always asked the same way twice.

Each recipe says, on the status line, what it changed and what it did not:
nothing here touches a coordinate, a measurement or an analysis.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace

import numpy as np

from ..config import RESOURCE_DIR
from ..render.representation_types import Style

__all__ = ["EMPHASES", "EMPHASIS_LABELS", "EmphasisMixin",
           "transmembrane_residues"]


@dataclass(frozen=True)
class Emphasis:
    key: str
    label: str
    summary: str


EMPHASES: tuple[Emphasis, ...] = (
    Emphasis(
        "transmembrane", "Transmembrane helices",
        "Helices as straight rods and loops as thin tubes, with UniProt's "
        "transmembrane spans selected. The shape answers 'how many helices "
        "and where do they cross', which a wound ribbon buries."),
    Emphasis(
        "pocket", "Ligand pocket",
        "Ligands in ball-and-stick, the chain as a thin tube, and every "
        "residue within 5 A of a ligand atom selected. What lines the site "
        "is then the only thing with any width."),
    Emphasis(
        "morph", "Conformational morph",
        "A plain tube with no arrowheads, matte lighting and no highlight. "
        "An arrowhead that grows and shrinks between two frames reads as "
        "motion that the backbone did not make."),
    Emphasis(
        "density", "Fit to cryo-EM density",
        "Backbone sticks under a wire surface, so the model and the map can "
        "be judged against each other. Open the map itself under "
        "Structure \u25b8 Show density as wire mesh."),
    Emphasis(
        "figure", "Journal figure",
        "Coiled helices, flat arrows, round loops and illustrative, "
        "outlined shading: the convention most structure papers print."),
)

EMPHASIS_LABELS = tuple((e.key, e.label) for e in EMPHASES)


def transmembrane_residues(species: str = "human") -> list[tuple[int, int]]:
    """UniProt's transmembrane spans for one species, as residue ranges."""
    key = "mouse" if str(species).startswith("mouse") else "human"
    path = RESOURCE_DIR / f"uniprot_{key}.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    return [(int(t["start"]), int(t["end"]))
            for t in data.get("transmembrane", [])]


def pocket_residues(structure, cutoff: float = 5.0) -> list[int]:
    """Residue numbers with an atom within ``cutoff`` of any ligand atom."""
    from scipy.spatial import cKDTree
    hetero = structure.hetero
    if not hetero.any() or hetero.all():
        return []
    tree = cKDTree(structure.xyz[hetero])
    near = tree.query_ball_point(structure.xyz[~hetero], r=cutoff)
    hit = np.array([len(n) > 0 for n in near], bool)
    return sorted({int(r) for r in structure.res_seq[~hetero][hit]})


class EmphasisMixin:
    """Mixed into MainWindow: `Structure ▸ Emphasise`."""

    def _apply_emphasis(self, key: str) -> None:
        if self.view is None or self.structure is None:
            self._set_status("load a structure first")
            return
        recipe = {e.key: e for e in EMPHASES}.get(key)
        if recipe is None:
            return
        getattr(self, f"_emphasise_{key}")()
        self.viewport.update()

    # ------------------------------------------------------------ recipes

    def _emphasise_transmembrane(self) -> None:
        self._apply_preset("topology")
        self._set_style(Style.CARTOON)
        species = (self.record.numbering_species if self.record else "human")
        spans = transmembrane_residues(species)
        residues = sorted({r for lo, hi in spans for r in range(lo, hi + 1)})
        drawn = set(int(r) for r in self.structure.res_seq)
        shown = [r for r in residues if r in drawn]
        self._highlight(shown, f"transmembrane helices ({species} UniProt)")
        self._set_status(
            f"transmembrane emphasis: {len(spans)} UniProt spans, "
            f"{len(shown)} of {len(residues)} residues modelled in "
            f"{self.structure.name}; helices drawn as "
            f"{self.view.cartoon_spec.rod_radius:.1f} A rods")

    def _emphasise_pocket(self) -> None:
        self._apply_preset("molstar")
        self.view.cartoon_spec = replace(self.view.cartoon_spec,
                                         helix="tube", strand="tube",
                                         loop_radius=0.25)
        self._set_style(Style.CARTOON)
        self._set_ligand_style("ball_and_stick")
        self._set_ligands(True)
        residues = pocket_residues(self.structure)
        self._highlight(residues, "residues within 5 A of a ligand")
        n_lig = int(np.unique(
            self.structure.res_seq[self.structure.hetero]).size)
        self._set_status(
            f"pocket emphasis: {len(residues)} residues within 5 A of "
            f"{n_lig} ligand or lipid groups in {self.structure.name}; "
            f"the chain is a 0.25 A tube so the site is what has width")

    def _emphasise_morph(self) -> None:
        self._apply_preset("viewer")
        self.view.cartoon_spec = replace(self.view.cartoon_spec,
                                         helix="tube", strand="tube",
                                         loop_radius=0.45)
        self._set_style(Style.CARTOON)
        self._set_shading(1)
        self._highlight([], "")
        self._set_status(
            "morph emphasis: one 0.45 A tube for helix, strand and loop, "
            "matte lighting, selection cleared — the shape no longer "
            "changes between frames, so only the backbone does")

    def _emphasise_density(self) -> None:
        self._apply_preset("pymol")
        self._set_style(Style.STICKS)
        self._set_shading(1)
        self._set_status(
            "density emphasis: backbone sticks at "
            f"{self.view.atom_spec.stick_radius:.3f} A and matte lighting; "
            "open the map under Structure \u25b8 Show density as wire mesh "
            "to judge the fit")

    def _emphasise_figure(self) -> None:
        self._apply_preset("paper")
        self._set_style(Style.CARTOON)
        self._set_shading(2)
        self._set_status(
            "figure emphasis: coiled helices, flat arrows, round loops and "
            "flat outlined shading — the convention most structure papers "
            "print, and the one that survives greyscale")
