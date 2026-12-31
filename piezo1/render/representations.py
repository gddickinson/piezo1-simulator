"""Turning a :class:`~piezo1.core.structure.Structure` into GPU batches.

A :class:`MolecularView` owns every batch belonging to one loaded model and
knows how to rebuild them when the style or colouring changes. Keeping that
knowledge here means the Qt layer only has to say "cartoon, coloured by
domain" and never touches an OpenGL buffer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

import numpy as np

from ..core.structure import Structure
from . import colormaps
from .geometry_builders import Mesh, build_cartoon, build_coil, build_tube
from .scene import Scene
from .spline import assign_secondary_structure

__all__ = ["Style", "ColorBy", "MolecularView", "LIGAND_STYLES"]


#: Ball radius in ball-and-stick, Angstrom. Roughly a quarter of a carbon's
#: van der Waals radius, the usual convention.
BALL_RADIUS = 0.42
#: Bond cylinder radius in ball-and-stick, Angstrom.
BOND_RADIUS = 0.20
#: Radius for the sticks-only style, used for both the bonds and the joint
#: spheres at each atom so the two are indistinguishable.
STICK_RADIUS = 0.28


class Style(str, Enum):
    CARTOON = "cartoon"
    #: A tube that follows the C-alpha trace without smoothing the
    #: helices onto their axis, so each turn stays visible. This is how
    #: Saotome 2018 and most structure papers draw a cartoon; the
    #: flattened ribbon of CARTOON is the other convention, not the only
    #: one.
    COIL = "coil"
    TUBE = "tube"
    BACKBONE = "backbone"
    SPHERES = "spheres"
    BALLS = "balls"
    STICKS = "sticks"
    BALL_AND_STICK = "ball_and_stick"
    SURFACE_POINTS = "surface_points"


#: Every whole-model style with its menu label, in menu order. Here
#: rather than in the panel so the list has one home: the panel builds
#: its combo from this, and a style added to the enum without a label is
#: caught by a test instead of silently missing from the menu.
STYLE_LABELS = (
    (Style.CARTOON, "Cartoon (flat ribbons)"),
    (Style.COIL, "Coiled helices (paper style)"),
    (Style.TUBE, "Tube"),
    (Style.BACKBONE, "Backbone trace"),
    (Style.SPHERES, "Spheres (van der Waals)"),
    (Style.BALLS, "Balls"),
    (Style.STICKS, "Sticks"),
    (Style.BALL_AND_STICK, "Ball and stick"),
)

#: Styles drawn from the chain trace rather than from atoms.
RIBBON_STYLES = frozenset({Style.CARTOON, Style.COIL, Style.TUBE,
                           Style.BACKBONE})

#: How resolved ligands and lipids may be drawn. A list of (key, label) rather
#: than a second Enum: these are variations on where `_build_ligands` puts its
#: radii, not styles of the whole model, and a key that fell out of this list
#: falls back to spheres rather than raising mid-frame.
LIGAND_STYLES = [
    ("spheres", "Spheres (van der Waals)"),
    ("balls", "Balls"),
    ("ball_and_stick", "Ball and stick"),
]


class ColorBy(str, Enum):
    DOMAIN = "domain"
    CHAIN = "chain"
    SECONDARY = "secondary"
    BFACTOR = "bfactor"
    PLDDT = "plddt"
    #: Measured or predicted, from the recorded seams and gaps. Separate from
    #: PLDDT because it answers a different question: pLDDT grades how sure
    #: AlphaFold is, and this says which atoms are AlphaFold's at all.
    PROVENANCE = "provenance"
    ELEMENT = "element"
    #: Amino-acid identity: hue by side-chain class, shade by which member.
    #: Separate from HYDROPHOBICITY, which grades one property on a ramp —
    #: this says which residue, so a glycine hinge or a charged cluster can be
    #: picked out by name rather than by score.
    RESIDUE = "residue"
    UNIFORM = "uniform"
    VALUE = "value"
    #: Kyte-Doolittle hydropathy on a *fixed* -4.5..+4.5 scale, for the same
    #: reason POTENTIAL is fixed: an auto-ranged hydropathy map cannot be
    #: compared with another structure or with a published panel.
    HYDROPHOBICITY = "hydrophobicity"
    #: Electrostatic potential, on a *fixed* diverging scale. Separate from
    #: VALUE because VALUE auto-ranges, and an auto-ranged potential map paints
    #: an almost-neutral surface as violently charged.
    POTENTIAL = "potential"
    #: Evolutionary constraint, on a *fixed* 0-1 scale. Separate from VALUE for
    #: the same reason POTENTIAL is — VALUE auto-ranges, and an auto-ranged
    #: constraint map cannot be compared between two entries that resolve
    #: different amounts of blade.
    CONSTRAINT = "constraint"


SS_COLORS = np.array([
    [0.55, 0.58, 0.66],   # coil
    [0.94, 0.42, 0.42],   # helix
    [0.98, 0.82, 0.35],   # strand
], dtype=np.float32)


@dataclass
class ChainTrace:
    """Per-chain C-alpha data cached so restyling does not re-scan the model."""

    chain: str
    indices: np.ndarray        # atom indices of the CA atoms
    xyz: np.ndarray
    res_seq: np.ndarray
    ss: np.ndarray


@dataclass
class MolecularView:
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
                                          ss=assign_secondary_structure(xyz)))

    # ---------------------------------------------------------------- colours

    def atom_colors(self) -> np.ndarray:
        st = self.structure
        # An override is a caller naming exact colours, so nothing below
        # may repaint any of them.
        if self.color_override is not None:
            return np.asarray(self.color_override, dtype=np.float32)
        # Module functions, not methods: callers that duck-type a view
        # (the tests among them) pass an object that is not a
        # MolecularView, and a method call would be the only thing
        # stopping them.
        colors = scheme_colors(self)
        if (getattr(self, "heteroatoms_by_element", False)
                and self.color_by is not ColorBy.ELEMENT):
            colors = paint_heteroatoms(self, colors)
        return colors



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
        if self.style in (Style.SPHERES, Style.BALLS, Style.STICKS,
                          Style.BALL_AND_STICK, Style.SURFACE_POINTS):
            self._build_atoms(colors)
        if self.ligands_as_spheres:
            self._build_ligands()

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
                if self.style is Style.CARTOON:
                    part = build_cartoon(xyz, tr.ss[seg], col)
                elif self.style is Style.COIL:
                    part = build_coil(xyz, col)
                elif self.style is Style.TUBE:
                    part = build_tube(xyz, col, radius=0.85, sides=10)
                else:
                    part = build_tube(xyz, col, radius=0.35, sides=6,
                                      subdivisions=3)
                mesh = mesh.concat(part)
        if mesh.n_vertices:
            batch = self.scene.mesh(f"{self.name}:ribbon", two_sided=True)
            batch.upload(mesh.positions, mesh.normals, mesh.colors, mesh.indices)

    def _build_atoms(self, colors: np.ndarray) -> None:
        st = self.structure
        if self.style is Style.SURFACE_POINTS:
            mask = ~st.hetero
            radii = st.vdw_radii()
        elif self.style is Style.SPHERES:
            mask = np.ones(st.n_atoms, dtype=bool)
            radii = st.vdw_radii()
        else:
            mask = np.ones(st.n_atoms, dtype=bool)
            radii = np.full(st.n_atoms, BALL_RADIUS, dtype=np.float32)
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
            radii = np.full(st.n_atoms, STICK_RADIUS, dtype=np.float32)

        batch = self.scene.spheres(f"{self.name}:atoms")
        batch.upload(st.xyz[mask], radii[mask], colors[mask], flags[mask])

        if self.style in (Style.STICKS, Style.BALL_AND_STICK):
            self._build_bonds(colors, mask=mask)

    def _build_bonds(self, colors: np.ndarray, cutoff: float = 1.95,
                     mask: np.ndarray | None = None,
                     batch_name: str = "bonds",
                     radius: float | None = None) -> None:
        """Covalent bonds as cylinders, coloured from each end's atom.

        ``mask`` is the atom selection actually drawn. Bonds used to be built
        from every atom regardless, so switching a category off in the Model
        panel hid its spheres and left its bonds hanging in space.
        """
        from scipy.spatial import cKDTree
        st = self.structure
        tree = cKDTree(st.xyz)
        pairs = np.asarray(list(tree.query_pairs(cutoff)), dtype=np.int64)
        if len(pairs) == 0:
            return
        # Skip anything that would bond across chains at this distance.
        keep = st.chain[pairs[:, 0]] == st.chain[pairs[:, 1]]
        if mask is not None:
            keep &= mask[pairs[:, 0]] & mask[pairs[:, 1]]
        pairs = pairs[keep]
        if len(pairs) == 0:
            return
        if radius is None:
            radius = STICK_RADIUS if self.style is Style.STICKS else BOND_RADIUS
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
            radii = st.vdw_radii()[mask] * 0.85
        else:
            radii = np.full(int(mask.sum()), BALL_RADIUS, dtype=np.float32)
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
        for suffix in ("ribbon", "atoms", "bonds", "ligands", "ligbonds"):
            self.scene.remove(f"{self.name}:{suffix}")

    def set_visible(self, visible: bool) -> None:
        for suffix in ("ribbon", "atoms", "bonds", "ligands", "ligbonds"):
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
        for suffix in ("ribbon", "atoms", "bonds", "ligands", "ligbonds"):
            batch = self.scene.get(f"{self.name}:{suffix}")
            if batch is not None:
                batch.alpha = alpha


#: Atoms that take their element colour when the toggle is on. Carbon is
#: deliberately absent: it is what carries the scheme.
HETEROATOMS = ("O", "N", "S", "P")


def paint_heteroatoms(view, colors: np.ndarray) -> np.ndarray:
    """Give O, N, S and P their element colours, leaving carbon alone."""
    element = np.asarray(view.structure.element)
    out = np.array(colors, dtype=np.float32, copy=True)
    table = view.structure.element_colors()
    for symbol in HETEROATOMS:
        where = element == symbol
        if where.any():
            out[where] = table[where]
    return out


def scheme_colors(view) -> np.ndarray:
    st = view.structure
    if view.color_by is ColorBy.DOMAIN:
        return colormaps.domain_colors(st, view._palette)
    if view.color_by is ColorBy.CHAIN:
        return colormaps.chain_colors(st)
    if view.color_by is ColorBy.BFACTOR:
        return colormaps.bfactor_colors(st)
    if view.color_by is ColorBy.PLDDT:
        return colormaps.plddt_colors(st)
    if view.color_by is ColorBy.PROVENANCE:
        return colormaps.provenance_colors(st)
    if view.color_by is ColorBy.HYDROPHOBICITY:
        return colormaps.hydrophobicity_colors(st)
    if view.color_by is ColorBy.ELEMENT:
        return st.element_colors()
    if view.color_by is ColorBy.RESIDUE:
        return colormaps.residue_colors(st)
    if view.color_by is ColorBy.POTENTIAL and view.values is not None:
        return colormaps.potential_colors(view.values)
    if view.color_by is ColorBy.CONSTRAINT and view.values is not None:
        return colormaps.constraint_colors(view.values)
    if view.color_by is ColorBy.VALUE and view.values is not None:
        return colormaps.value_colors(view.values)
    if view.color_by is ColorBy.SECONDARY:
        out = np.tile(SS_COLORS[0], (st.n_atoms, 1))
        for tr in view.traces:
            out[tr.indices] = SS_COLORS[tr.ss]
        return out
    return colormaps.uniform_color(st, view.uniform_color)
