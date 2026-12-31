"""Ghosting and side-chain sticks: what a figure panel adds to a view.

Two drawing paths that no representation owns, because both are *on top of*
whichever representation is chosen. A ghost repaints the cartoon that is
already there; a stick panel adds atoms to a picture that has none.

Split from :mod:`piezo1.render.representations` for the 500-line limit, and
because these two fail differently from the representations: a broken
representation draws the wrong shape, a broken ghost draws the right shape
in a colour that says something false about which part of the protein it is.
"""

from __future__ import annotations

import numpy as np

from .figure_style import GHOST, ghosted, sidechain_mask, stick_colors

__all__ = ["FigureMixin", "ghost_mask_of", "apply_ghost_to"]


def ghost_mask_of(view) -> np.ndarray | None:
    """Atoms of `view` that keep their colour, or None when none are ghosted.

    A function rather than only a method because the colour path is called
    on stand-ins in tests, and a colouring rule that works on the real view
    but raises on a stand-in is a rule nobody can check cheaply.
    """
    residues = getattr(view, "ghost_residues", None)
    if residues is None:
        return None
    res = np.asarray(sorted(residues), dtype=np.int64)
    keep = np.isin(view.structure.res_seq, res)
    chains = getattr(view, "ghost_chains", ())
    if chains:
        keep &= np.isin(view.structure.chain, list(chains))
    return keep


def apply_ghost_to(view, colors: np.ndarray) -> np.ndarray:
    """Pale everything outside `view`'s emphasis, in place of its colour."""
    keep = ghost_mask_of(view)
    if keep is None:
        return colors
    return ghosted(colors, keep, getattr(view, "ghost_color", GHOST))


class FigureMixin:
    """Mixed into `MolecularView`: the figure-panel extras."""

    # ------------------------------------------------------------- ghosting

    def ghost_mask(self) -> np.ndarray | None:
        """Atoms that keep their colour, or None when nothing is ghosted."""
        return ghost_mask_of(self)

    def apply_ghost(self, colors: np.ndarray) -> np.ndarray:
        """Pale everything outside the emphasis, in place of its colour."""
        return apply_ghost_to(self, colors)

    # -------------------------------------------------------- side chains

    def _build_sidechains(self, colors: np.ndarray) -> None:
        """Sticks for the named residues, over whatever else is drawn.

        Carbons take the figure colour, oxygens red and nitrogens blue, which
        is the convention of every stick panel in Saotome 2018 and of PyMOL's
        own defaults. Drawn in batches of their own so that clearing them
        cannot disturb the representation underneath.
        """
        st = self.structure
        name = f"{self.name}:sidechains"
        bond_name = f"{self.name}:sidechainbonds"
        mask = (sidechain_mask(st, self.sidechain_residues,
                               self.sidechain_chains)
                if self.sidechain_residues else
                np.zeros(st.n_atoms, dtype=bool))
        mask = mask & self._entity_filter(np.ones(st.n_atoms, dtype=bool))
        if not mask.any():
            empty = np.zeros((0, 3), np.float32)
            self.scene.spheres(name).upload(empty, np.zeros(0, np.float32),
                                            empty, np.zeros(0, np.float32))
            self.scene.cylinders(bond_name).upload(empty, empty,
                                                   np.zeros(0, np.float32),
                                                   empty, empty)
            return

        carbon = (self.sidechain_color if self.sidechain_color is not None
                  else None)
        if carbon is None:
            # No colour named: keep each atom's own, so a stick panel over a
            # domain colouring stays in the domain's colours.
            atom_rgb = np.array(colors, dtype=np.float32, copy=True)
            from .figure_style import STICK_ELEMENTS
            element = np.asarray(st.element)
            for symbol, rgb in STICK_ELEMENTS.items():
                where = element == symbol
                if where.any():
                    atom_rgb[where] = np.asarray(rgb, dtype=np.float32)
        else:
            atom_rgb = stick_colors(st, carbon, base=colors)

        radius = float(getattr(self.atom_spec, 'sidechain_radius',
                                self.atom_spec.stick_radius))
        self.scene.spheres(name).upload(
            st.xyz[mask], np.full(int(mask.sum()), radius, np.float32),
            atom_rgb[mask], np.zeros(int(mask.sum()), np.float32))

        pairs = self._bond_pairs(mask=mask)
        if pairs is None:
            empty = np.zeros((0, 3), np.float32)
            self.scene.cylinders(bond_name).upload(empty, empty,
                                                   np.zeros(0, np.float32),
                                                   empty, empty)
            return
        starts = st.xyz[pairs[:, 0]]
        ends = st.xyz[pairs[:, 1]]
        mids = 0.5 * (starts + ends)
        radii = np.full(len(pairs) * 2, radius, np.float32)
        self.scene.cylinders(bond_name).upload(
            np.vstack([starts, mids]).astype(np.float32),
            np.vstack([mids, ends]).astype(np.float32),
            radii,
            np.vstack([atom_rgb[pairs[:, 0]], atom_rgb[pairs[:, 1]]]),
            np.vstack([atom_rgb[pairs[:, 0]], atom_rgb[pairs[:, 1]]]))

    # ---------------------------------------------------------- reporting

    def figure_summary(self) -> str:
        """What the figure extras are doing, for the status line."""
        bits = []
        keep = self.ghost_mask()
        if keep is not None:
            st = self.structure
            shown = int(len(np.unique(st.res_seq[keep])))
            total = int(len(np.unique(st.res_seq)))
            bits.append(f"{shown} of {total} residues coloured, the rest "
                        f"ghosted at {self.ghost_color[0]:.2f} grey")
        if self.sidechain_residues:
            radius = getattr(self.atom_spec, "sidechain_radius",
                             self.atom_spec.stick_radius)
            bits.append(f"{len(self.sidechain_residues)} side chains as "
                        f"{radius:.2f} A sticks")
        return "; ".join(bits)


#: Re-exported so callers need one import for the default.
DEFAULT_GHOST = GHOST
