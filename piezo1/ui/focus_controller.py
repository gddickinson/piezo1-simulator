"""Isolating a site: the residues that matter solid, their surroundings
ghosted, everything else not drawn.

A close-up of a binding site inside a 120,000-atom trimer is unreadable
without this. Three layers rather than two, because hiding everything but the
site removes the context that says *where* the site is, and fading everything
leaves the clutter in place:

* **the site** — the residues asked for, drawn by the normal representation;
* **its surroundings** — every residue with an atom within the radius, drawn
  as a translucent grey backbone worm: one thin cylinder between consecutive
  C-alphas, at low opacity, so the shape of what surrounds the site is there
  to read and nothing of it competes with the site itself. Drawing every
  atom of the context, even faintly, puts a cloud in front of the thing the
  step is about — which is the complaint this layer answers;
* **the rest** — not drawn at all.

The ghost layer is this controller's own batch, so nothing about the main
view's colouring, picking or export changes while a focus is up.
"""

from __future__ import annotations

import numpy as np

__all__ = ["FocusController", "GHOST_COLOR", "GHOST_ALPHA", "GHOST_RADIUS",
           "DEFAULT_RADIUS"]

#: Grey, because a ghost that carries a colour reads as a claim about the atom.
GHOST_COLOR = (0.62, 0.66, 0.72)
GHOST_ALPHA = 0.30
#: Radius of the backbone worm, in Angstrom. Thin: it is a hint of a fold.
GHOST_RADIUS = 0.30
#: Longest C-alpha step that still counts as consecutive, in Angstrom. 3.8 is
#: the peptide value; beyond this the chain has a break and no bond is drawn.
CA_BREAK = 4.6
#: How far around the site counts as its surroundings, in Angstrom.
DEFAULT_RADIUS = 12.0

BATCH = "focus:context"


class FocusController:
    """Owns the isolated view of one site."""

    def __init__(self, window) -> None:
        self.win = window
        self.residues: list[int] = []
        self.radius = DEFAULT_RADIUS

    @property
    def active(self) -> bool:
        return bool(self.residues)

    def focus(self, residues, radius: float = DEFAULT_RADIUS) -> bool:
        """Isolate these residues. Returns whether anything was drawn."""
        win = self.win
        wanted = sorted({int(r) for r in (residues or [])})
        if not wanted or win.structure is None or win.viewport.scene is None:
            return False
        st = win.structure
        site = np.isin(st.res_seq, np.asarray(wanted, np.int32))
        if not site.any():
            win._set_status(f"focus: none of {len(wanted)} residues is "
                            f"modelled in this entry")
            return False

        near = self._within(st, site, float(radius))
        context = near & ~site
        self.residues, self.radius = wanted, float(radius)
        if win.view is not None:
            win.view.set_visible_residues(wanted)
        self._draw_ghosts(st, context)
        win._set_status(
            f"focus: {len(wanted)} residues drawn, their neighbours within "
            f"{radius:g} Å as a faint backbone, the rest hidden")
        win.viewport.update()
        return True

    def clear(self) -> None:
        """Put the whole model back."""
        win = self.win
        if not self.residues:
            return
        self.residues = []
        if win.view is not None:
            win.view.set_visible_residues(None)
        if win.viewport.scene is not None:
            win.viewport.scene.remove(BATCH)
        win.viewport.update()

    # ----------------------------------------------------------- internals

    @staticmethod
    def _within(structure, site: np.ndarray, radius: float) -> np.ndarray:
        """Every atom of every residue with an atom within ``radius``."""
        from scipy.spatial import cKDTree

        tree = cKDTree(structure.xyz)
        hits: set[int] = set()
        for centre in structure.xyz[site]:
            hits.update(tree.query_ball_point(centre, radius))
        if not hits:
            return np.zeros(structure.n_atoms, bool)
        index = np.fromiter(hits, dtype=int, count=len(hits))
        # Whole residues, so a side chain is never cut in half by the radius.
        keys = {(str(c), int(r)) for c, r
                in zip(structure.chain[index], structure.res_seq[index])}
        chains = np.array([k[0] for k in keys])
        numbers = np.array([k[1] for k in keys], dtype=np.int32)
        mask = np.zeros(structure.n_atoms, bool)
        for chain in set(chains.tolist()):
            here = structure.chain == chain
            mask |= here & np.isin(structure.res_seq,
                                   numbers[chains == chain])
        return mask

    def _draw_ghosts(self, structure, context: np.ndarray) -> None:
        """The context as a translucent C-alpha worm, not as a cloud."""
        scene = self.win.viewport.scene
        scene.remove(BATCH)
        starts, ends = [], []
        trace = context & structure.mask_ca()
        for chain in sorted(set(structure.chain[trace].tolist())):
            here = trace & (structure.chain == chain)
            order = np.argsort(structure.res_seq[here])
            xyz = structure.xyz[here][order]
            if len(xyz) < 2:
                continue
            step = np.linalg.norm(xyz[1:] - xyz[:-1], axis=1)
            keep = step <= CA_BREAK
            starts.append(xyz[:-1][keep])
            ends.append(xyz[1:][keep])
        if not starts:
            return
        a = np.concatenate(starts)
        b = np.concatenate(ends)
        if not len(a):
            return
        colour = np.tile(np.asarray(GHOST_COLOR, np.float32), (len(a), 1))
        batch = scene.cylinders(BATCH)
        batch.alpha = GHOST_ALPHA
        batch.upload(a, b, np.full(len(a), GHOST_RADIUS, np.float32),
                     colour, colour)
