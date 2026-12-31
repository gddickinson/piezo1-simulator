"""Turning a :class:`~piezo1.core.structure.Structure` into GPU batches.

A :class:`MolecularView` owns every batch belonging to one loaded model and
knows how to rebuild them when the style or colouring changes. Keeping that
knowledge here means the Qt layer only has to say "cartoon, coloured by
domain" and never touches an OpenGL buffer.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

from ..core.structure import Structure
from . import colormaps
from .cartoon import build_cartoon_oriented
from .color_scheme import HETEROATOMS, SS_COLORS, paint_heteroatoms, scheme_colors
from .figure_style import GHOST
from .geometry_builders import Mesh, build_coil, build_tube
from .representation_types import (
    ATOM_STYLES,
    BALL_RADIUS,
    BOND_RADIUS,
    LIGAND_STYLES,
    LINE_STYLES,
    RIBBON_STYLES,
    STICK_RADIUS,
    STYLE_LABELS,
    ColorBy,
    Style,
)
from .scene import Scene
from .spline import assign_secondary_structure
from .style_spec import AtomSpec, CartoonSpec, SurfaceSpec
from .view_figure import FigureMixin, apply_ghost_to
from .view_lines_surface import LinesAndSurfaceMixin

#: Re-exported: these names lived here before the module was split at the
#: 500-line limit, and every caller in the project imports them from here.
__all__ = ["Style", "ColorBy", "MolecularView", "LIGAND_STYLES",
           "STYLE_LABELS", "RIBBON_STYLES", "BALL_RADIUS", "BOND_RADIUS",
           "STICK_RADIUS", "SS_COLORS", "HETEROATOMS", "paint_heteroatoms",
           "scheme_colors"]


#: Every batch a view may own. One list, used by `clear`, `set_visible` and
#: `set_opacity`: a batch missing from it is a batch that survives a style
#: change, which is how a surface used to be left behind under a cartoon.
_BATCH_SUFFIXES = ("ribbon", "atoms", "bonds", "ligands", "ligbonds",
                   "lines", "surface", "surface_mesh", "surface_dots",
                   "sidechains", "sidechainbonds")


@dataclass
class ChainTrace:
    """Per-chain C-alpha data cached so restyling does not re-scan the model."""

    chain: str
    indices: np.ndarray        # atom indices of the CA atoms
    xyz: np.ndarray
    res_seq: np.ndarray
    ss: np.ndarray
    #: Each residue's backbone oxygen, NaN where the file has none. The
    #: cartoon is turned by these: without them a ribbon rolls along the
    #: chain and a sheet comes out as twisted tapes. A C-alpha-only model
    #: has none and falls back to a transported frame.
    o_xyz: np.ndarray | None = None


@dataclass
class MolecularView(FigureMixin, LinesAndSurfaceMixin):
    """All batches belonging to one structure, plus the styling state."""

    scene: Scene
    structure: Structure
    name: str = "model"
    style: Style = Style.CARTOON
    color_by: ColorBy = ColorBy.DOMAIN
    ligands_as_spheres: bool = True
    #: How the resolved ligands and lipids are drawn when they are drawn at
    #: all. A key from `LIGAND_STYLES`; anything else falls back to spheres.
    ligand_style: str = "spheres"
    #: Entity categories to draw. Empty means "everything", so existing callers
    #: are unaffected. See :mod:`piezo1.core.entities` — a deposited PIEZO1 file
    #: also contains lipids, detergent, glycan and, in six entries, the MDFIC
    #: auxiliary subunit, and which of those to show is a choice.
    visible_entities: frozenset = frozenset()
    #: Residue numbers to draw, or None for all. Set by the component
    #: selector. Applied in `_entity_filter`, which every representation goes
    #: through — cartoon, spheres, bonds and the traces — so a component
    #: cannot be half-applied.
    visible_residues: frozenset | None = None
    #: Carbons keep the colour scheme; oxygen, nitrogen, sulphur and
    #: phosphorus take their element colours. This is the convention
    #: every stick panel in Saotome 2018 uses, and it is a toggle rather
    #: than a colour mode because it composes with all of them: colour
    #: every atom by domain and the chemistry is lost, colour every atom
    #: by element and which domain a residue belongs to is lost.
    heteroatoms_by_element: bool = False
    values: np.ndarray | None = None          # per-atom scalar for ColorBy.VALUE
    highlight: np.ndarray | None = None       # per-atom bool
    #: Per-atom RGB that wins over `color_by` when set. For overlays whose
    #: colours carry meaning of their own — the HaloTag fold's contact atoms,
    #: a graft's confidence bands — so that meaning survives any style change
    #: instead of being re-derived from a palette that knows nothing of it.
    color_override: np.ndarray | None = None
    #: Colour used by :attr:`ColorBy.UNIFORM`. Per-view rather than global, so
    #: several structures shown together can be told apart.
    uniform_color: tuple = (0.55, 0.62, 0.75)
    traces: list[ChainTrace] = field(default_factory=list)
    #: The shape of the cartoon: cross-sections, widths, whether a helix is
    #: a ribbon, a coiled tube or a rod. A preset from
    #: :mod:`piezo1.render.style_spec`, or any spec built from one.
    cartoon_spec: CartoonSpec = field(default_factory=CartoonSpec)
    #: Atom and bond radii, and the line and dot sizes.
    atom_spec: AtomSpec = field(default_factory=AtomSpec)
    #: Which molecular surface, and how it is finished.
    surface_spec: SurfaceSpec = field(default_factory=SurfaceSpec)
    #: Name of the preset these came from, for the session file and the
    #: status line. Changing a dimension by hand does not clear it: the
    #: preset is where the dimensions started, not a promise about now.
    preset_key: str = "viewer"
    #: Residues that keep their colour while everything else goes pale grey:
    #: the one operation every panel of a structure paper performs. None
    #: means nothing is ghosted.
    ghost_residues: frozenset | None = None
    ghost_chains: tuple = ()
    ghost_color: tuple = GHOST
    #: Residues drawn as sticks over whatever else is drawn, and the colour
    #: their carbons take (None keeps each atom's own colour).
    sidechain_residues: frozenset | None = None
    sidechain_chains: tuple = ()
    sidechain_color: tuple | None = None
    #: A surface already computed for this structure and selection, kept so
    #: that changing the finish from solid to mesh to dots does not recompute
    #: a three-second contour. Invalidated by anything that moves an atom.
    _surface: object = None
    _species: str = "human"

    # ------------------------------------------------------------------ init

    def __post_init__(self) -> None:
        self._entities = None
        self._palette = colormaps.load_domain_palette(self._species)
        self._build_traces()

    def _build_traces(self) -> None:
        st = self.structure
        ca = self._entity_filter(st.mask_ca())
        self.traces = []
        for chain in st.chains:
            m = ca & (st.chain == chain)
            n = int(m.sum())
            if n < 4:
                continue
            idx = np.flatnonzero(m)
            xyz = st.xyz[idx].astype(np.float64)
            seq = st.res_seq[idx]
            # Break the trace where the chain is discontinuous, otherwise the
            # spline draws a straight bar across an unmodelled loop. PIEZO1
            # cryo-EM models are full of these gaps.
            self.traces.append(ChainTrace(chain=chain, indices=idx, xyz=xyz,
                                          res_seq=seq,
                                          ss=assign_secondary_structure(xyz),
                                          o_xyz=self._oxygens(chain, seq)))


    def _oxygens(self, chain: str, res_seq: np.ndarray) -> np.ndarray:
        """Backbone oxygen per C-alpha of this chain, NaN where there is none.

        Matched by residue number rather than by order: a cryo-EM model is
        full of gaps, and zipping two differently gapped lists silently
        pairs each residue with somebody else's carbonyl, which turns the
        ribbon by the wrong amount everywhere after the first gap.
        """
        st = self.structure
        m = (st.atom_name == "O") & (st.chain == chain) & ~st.hetero
        out = np.full((len(res_seq), 3), np.nan)
        if not m.any():
            return out
        have = st.res_seq[m]
        xyz = st.xyz[m]
        order = np.argsort(have)
        have, xyz = have[order], xyz[order]
        pos = np.searchsorted(have, res_seq)
        pos_clipped = np.clip(pos, 0, len(have) - 1)
        hit = have[pos_clipped] == res_seq
        out[hit] = xyz[pos_clipped][hit]
        return out

    # ---------------------------------------------------------------- colours

    def atom_colors(self) -> np.ndarray:
        # An override is a caller naming exact colours, so nothing below
        # may repaint any of them — except the ghost, which is a figure
        # saying "this part, not that one" and has to win over everything.
        if self.color_override is not None:
            return apply_ghost_to(
                self, np.asarray(self.color_override, dtype=np.float32))
        # Module functions, not methods: callers that duck-type a view
        # (the tests among them) pass an object that is not a
        # MolecularView, and a method call would be the only thing
        # stopping them.
        colors = scheme_colors(self)
        if (getattr(self, "heteroatoms_by_element", False)
                and self.color_by is not ColorBy.ELEMENT):
            colors = paint_heteroatoms(self, colors)
        # Ghosting goes last, including over an override: a caller naming
        # exact colours is naming them for the part being shown, and a
        # figure that ghosts everything else must ghost that too.
        return apply_ghost_to(self, colors)



    def set_species(self, species: str) -> None:
        self._species = species
        self._palette = colormaps.load_domain_palette(species)

    # ------------------------------------------------------------- rebuilding

    def set_visible_residues(self, residues) -> None:
        """Restrict what is drawn to these residue numbers, or None for all.

        Rebuilds the **traces** as well as the batches. `traces` is built once
        in `__post_init__`, so setting the field and calling `rebuild()` filtered
        the atom representations and left the cartoon drawing the whole chain —
        which is most of what is on screen at the default style, so hiding 97%
        of the atoms changed the picture by about a tenth.
        """
        self.visible_residues = None if residues is None else frozenset(residues)
        self._build_traces()
        self.rebuild()

    def rebuild(self) -> None:
        """Drop and recreate every batch for the current style."""
        self.clear()
        colors = self.atom_colors()
        if self.style in RIBBON_STYLES:
            self._build_ribbons(colors)
        if self.style in ATOM_STYLES:
            self._build_atoms(colors)
        if self.style in LINE_STYLES:
            self._build_lines(colors)
        if self.style is Style.SURFACE:
            self._build_surface(colors)
        if self.ligands_as_spheres:
            self._build_ligands()
        if self.sidechain_residues:
            self._build_sidechains(colors)

    def _segments(self, tr: ChainTrace, max_gap: int = 1):
        """Split a chain trace at unmodelled gaps in residue numbering."""
        breaks = np.flatnonzero(np.diff(tr.res_seq) > max_gap) + 1
        return np.split(np.arange(len(tr.xyz)), breaks)

    def _build_ribbons(self, colors: np.ndarray) -> None:
        mesh = Mesh.empty()
        for tr in self.traces:
            for seg in self._segments(tr):
                if len(seg) < 4:
                    continue
                xyz = tr.xyz[seg]
                col = colors[tr.indices[seg]].astype(np.float64)
                spec = self.cartoon_spec
                o = None if tr.o_xyz is None else tr.o_xyz[seg]
                if self.style is Style.CARTOON:
                    part = build_cartoon_oriented(xyz, tr.ss[seg], col, spec,
                                                  o=o)
                elif self.style is Style.PUTTY:
                    # The quantity the tube's radius carries is the one the
                    # view is already colouring by, so thickness and colour
                    # cannot disagree about which residue is uncertain.
                    part = build_cartoon_oriented(
                        xyz, tr.ss[seg], col,
                        replace(spec, putty=True, helix="tube",
                                strand="tube"),
                        o=o, values=self._trace_values(tr, seg))
                elif self.style is Style.COIL:
                    part = build_coil(xyz, col, radius=spec.coil_radius)
                elif self.style is Style.TUBE:
                    part = build_tube(xyz, col, radius=max(spec.loop_radius,
                                                           0.85), sides=10)
                else:
                    part = build_tube(xyz, col, radius=spec.loop_radius,
                                      sides=6, subdivisions=3)
                mesh = mesh.concat(part)
        if mesh.n_vertices:
            batch = self.scene.mesh(f"{self.name}:ribbon", two_sided=True)
            batch.upload(mesh.positions, mesh.normals, mesh.colors, mesh.indices)


    def _trace_values(self, tr, seg) -> np.ndarray:
        """The per-residue quantity a putty tube is sized by.

        Whatever the view is colouring by, where that is a number: the
        B-factor, AlphaFold's pLDDT, or an analysis result already in
        `values`. Where it is a category — domain, chain, element — there is
        no quantity to carry, and every radius comes out the same, which is
        the honest answer rather than a thickness that means nothing.
        """
        st = self.structure
        idx = tr.indices[seg]
        if self.values is not None and len(self.values) == st.n_atoms:
            return np.asarray(self.values, float)[idx]
        if self.color_by in (ColorBy.BFACTOR, ColorBy.PLDDT, ColorBy.VALUE):
            return np.asarray(st.b_factor, float)[idx]
        return np.zeros(len(idx))

    def _build_atoms(self, colors: np.ndarray) -> None:
        st = self.structure
        spec = self.atom_spec
        vdw = st.vdw_radii()
        if self.style is Style.SURFACE_POINTS:
            mask = ~st.hetero
            radii = vdw * spec.sphere_scale
        elif self.style is Style.SPHERES:
            mask = np.ones(st.n_atoms, dtype=bool)
            radii = vdw * spec.sphere_scale
        else:
            mask = np.ones(st.n_atoms, dtype=bool)
            # ChimeraX sizes a ball as a fraction of the van der Waals
            # radius, PyMOL at one radius for every element. Both are here,
            # and which one is in force is the preset's choice.
            radii = np.asarray(spec.ball_for(vdw), dtype=np.float32)
        mask = self._entity_filter(mask)
        flags = np.zeros(st.n_atoms, dtype=np.float32)
        if self.highlight is not None:
            flags[self.highlight] = 1.0

        if self.style is Style.STICKS:
            # Sticks still need a sphere at every atom, or each bond ends in a
            # flat disc and a branch point shows the seam between two of them.
            # They are drawn at the stick's own radius so they read as joints
            # rather than as balls, which is the whole difference between this
            # style and ball-and-stick.
            radii = np.full(st.n_atoms, spec.stick_radius, dtype=np.float32)

        batch = self.scene.spheres(f"{self.name}:atoms")
        batch.upload(st.xyz[mask], radii[mask], colors[mask], flags[mask])

        if self.style in (Style.STICKS, Style.BALL_AND_STICK):
            self._build_bonds(colors, mask=mask)


    def _bond_pairs(self, mask: np.ndarray | None = None,
                    cutoff: float = 1.95):
        """Index pairs of bonded atoms among those drawn, or None if none.

        One implementation, shared by the cylinder bonds and the line
        representation: two neighbour searches with different cutoffs would
        be two different molecules.
        """
        from scipy.spatial import cKDTree
        st = self.structure
        pairs = np.asarray(list(cKDTree(st.xyz).query_pairs(cutoff)),
                           dtype=np.int64)
        if len(pairs) == 0:
            return None
        keep = st.chain[pairs[:, 0]] == st.chain[pairs[:, 1]]
        if mask is not None:
            keep &= mask[pairs[:, 0]] & mask[pairs[:, 1]]
        pairs = pairs[keep]
        return pairs if len(pairs) else None

    def _build_bonds(self, colors: np.ndarray, cutoff: float = 1.95,
                     mask: np.ndarray | None = None,
                     batch_name: str = "bonds",
                     radius: float | None = None) -> None:
        """Covalent bonds as cylinders, coloured from each end's atom.

        ``mask`` is the atom selection actually drawn. Bonds used to be built
        from every atom regardless, so switching a category off in the Model
        panel hid its spheres and left its bonds hanging in space.
        """
        st = self.structure
        pairs = self._bond_pairs(mask, cutoff)
        if pairs is None:
            return
        if radius is None:
            radius = (self.atom_spec.stick_radius if self.style is Style.STICKS
                      else self.atom_spec.bond_radius)
        batch = self.scene.cylinders(f"{self.name}:{batch_name}")
        batch.upload(st.xyz[pairs[:, 0]], st.xyz[pairs[:, 1]],
                     np.full(len(pairs), radius, np.float32),
                     colors[pairs[:, 0]], colors[pairs[:, 1]])

    def pickable_mask(self) -> np.ndarray:
        """Which atoms a click may answer for: the ones this view draws.

        The pick source is the full atom array, so without this a hidden
        lipid stays pickable in front of the visible helix the user aimed at
        — an identification of something not on screen. Residues whose side
        chains a ribbon style omits stay pickable, deliberately: the residue
        is visible as ribbon, and picking is generous for exactly that case.
        """
        st = self.structure
        mask = self._entity_filter(np.ones(st.n_atoms, dtype=bool))
        if self.style in (Style.CARTOON, Style.TUBE, Style.BACKBONE):
            # Ligand atoms are not part of any trace; they are on screen only
            # through the ligand pass, so its toggle decides their picking.
            if not self.ligands_as_spheres:
                mask &= ~st.mask_ligands()
        elif self.style is Style.SURFACE_POINTS and not self.ligands_as_spheres:
            mask &= ~st.hetero
        return mask

    def entity_map(self):
        """Cached per-atom entity classification for this structure."""
        if getattr(self, "_entities", None) is None:
            from ..core.entities import classify
            self._entities = classify(self.structure)
        return self._entities

    def _entity_filter(self, mask: np.ndarray) -> np.ndarray:
        """Drop atoms the user has switched off, by category or by component."""
        if self.visible_residues is not None:
            mask = mask & np.isin(self.structure.res_seq,
                                  np.fromiter(self.visible_residues, dtype=int))
        if not self.visible_entities:
            return mask
        allowed = self.entity_map().mask(*self.visible_entities)
        return mask & allowed

    def _build_ligands(self) -> None:
        st = self.structure
        mask = self._entity_filter(st.mask_ligands())
        if not mask.any():
            return
        colors = (np.asarray(self.color_override, np.float32)
                  if self.color_override is not None else st.element_colors())
        keys = {key for key, _label in LIGAND_STYLES}
        style = self.ligand_style if self.ligand_style in keys else "spheres"
        if style == "spheres":
            radii = st.vdw_radii()[mask] * 0.85 * self.atom_spec.sphere_scale
        else:
            radii = np.asarray(self.atom_spec.ball_for(st.vdw_radii()[mask]),
                               dtype=np.float32)
        batch = self.scene.spheres(f"{self.name}:ligands")
        batch.upload(st.xyz[mask], radii, colors[mask],
                     np.zeros(int(mask.sum()), np.float32))
        if style == "ball_and_stick":
            self._build_bonds(colors, mask=mask, batch_name="ligbonds",
                              radius=BOND_RADIUS)

    # ------------------------------------------------------------- animation

    def update_coords(self, xyz: np.ndarray) -> None:
        """Push new coordinates. Rebuilds meshes; spheres take the fast path."""
        # Coordinates change but the composition does not, so the cached
        # classification stays valid through a morph or a mode animation.
        self.structure = self.structure.copy_with_coords(xyz)
        for tr in self.traces:
            tr.xyz = self.structure.xyz[tr.indices].astype(np.float64)
        if self.style in (Style.CARTOON, Style.TUBE, Style.BACKBONE):
            self.rebuild()
        else:
            batch = self.scene.get(f"{self.name}:atoms")
            if batch is not None and batch.count:
                mask = (np.ones(self.structure.n_atoms, dtype=bool)
                        if self.style is not Style.SURFACE_POINTS
                        else ~self.structure.hetero)
                batch.update_centers(self.structure.xyz[mask])
            lig = self.scene.get(f"{self.name}:ligands")
            if lig is not None and lig.count:
                lig.update_centers(self.structure.xyz[self.structure.mask_ligands()])

    # ------------------------------------------------------------------ misc

    def clear(self) -> None:
        for suffix in _BATCH_SUFFIXES:
            self.scene.remove(f"{self.name}:{suffix}")

    def set_visible(self, visible: bool) -> None:
        for suffix in _BATCH_SUFFIXES:
            self.scene.set_visible(f"{self.name}:{suffix}", visible)

    def set_opacity(self, alpha: float) -> None:
        """How solid the whole model is drawn, 0 to 1.

        Below 1.0 each batch moves into the scene's blended pass with depth
        writes off, so a residue selected inside the pore can be seen through
        the structure around it. Every batch takes the same value, the ribbon
        included: ghosting the atoms and leaving the cartoon solid hides the
        interior just as effectively.
        """
        alpha = max(0.0, min(1.0, float(alpha)))
        for suffix in _BATCH_SUFFIXES:
            batch = self.scene.get(f"{self.name}:{suffix}")
            if batch is not None:
                batch.alpha = alpha
