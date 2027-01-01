"""Colour schemes for molecular representations.

Every scheme maps a :class:`~piezo1.core.structure.Structure` (plus optional
annotation) onto an ``(n_atoms, 3)`` float array in 0-1 RGB. Schemes are
deliberately dark-background-first: the viewport is near-black, so mid-to-light
saturated hues read best and pure white is reserved for highlights.
"""

from __future__ import annotations

import colorsys
import json
from dataclasses import dataclass

import numpy as np

from ..config import RESOURCE_DIR
from ..core.structure import Structure

__all__ = ["hydrophobicity_colors", "potential_colors", "hex_to_rgb", "chain_colors", "domain_colors", "bfactor_colors",
           "plddt_band_colors", "has_prediction",
           "plddt_colors", "value_colors", "uniform_color", "SEQUENCE_COLORS",
           "DomainPalette", "load_domain_palette", "PLDDT_BANDS",
           "PROVENANCE_COLORS", "provenance_colors"]


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    v = value.lstrip("#")
    return tuple(int(v[i:i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


#: Chain palette — distinguishable, and consistent between light and dark.
SEQUENCE_COLORS = [
    (0.31, 0.60, 0.94), (0.95, 0.55, 0.28), (0.44, 0.80, 0.45),
    (0.90, 0.40, 0.45), (0.66, 0.52, 0.92), (0.35, 0.78, 0.80),
    (0.93, 0.75, 0.30), (0.80, 0.50, 0.72),
]

#: AlphaFold's own pLDDT bands, so our colouring matches the AFDB viewer.
PLDDT_BANDS = [
    (90.0, (0.05, 0.34, 0.75)),   # very high
    (70.0, (0.40, 0.79, 0.94)),   # confident
    (50.0, (0.99, 0.86, 0.36)),   # low
    (0.0, (0.99, 0.49, 0.25)),    # very low
]


def uniform_color(structure: Structure, color=(0.55, 0.62, 0.75)) -> np.ndarray:
    return np.tile(np.asarray(color, np.float32), (structure.n_atoms, 1))


def chain_colors(structure: Structure) -> np.ndarray:
    out = np.zeros((structure.n_atoms, 3), np.float32)
    for i, ch in enumerate(structure.chains):
        out[structure.chain == ch] = SEQUENCE_COLORS[i % len(SEQUENCE_COLORS)]
    return out


# --------------------------------------------------------------------------
# Domains
# --------------------------------------------------------------------------

@dataclass
class DomainPalette:
    """Domain definitions with colours, in one species' numbering.

    ``species`` is a *numbering* — one of ``core.annotations``'
    ``ANNOTATED_NUMBERINGS``. For anything else this palette is **empty**, and
    :attr:`annotated` says so rather than the lookups raising: ``domains.json``
    carries spans under ``human`` and ``mouse`` keys only, and every access here
    used to index them directly. Loading any PIEZO2, PEZO-1 or dPIEZO entry
    therefore crashed the renderer with ``KeyError`` at the moment it tried to
    colour by domain, which is the default colouring.
    """

    species: str
    domains: list[dict]

    @property
    def annotated(self) -> bool:
        from ..core.annotations import is_annotated

        return is_annotated(self.species)

    def _span(self, d: dict) -> dict:
        """This domain's span in the palette's numbering, or an empty one."""
        return d.get(self.species) or {}

    def color_of(self, residue: int) -> tuple[float, float, float] | None:
        for d in self.domains:
            span = self._span(d)
            if span["start"] is None or span["end"] is None:
                continue
            if span["start"] <= residue <= span["end"]:
                return hex_to_rgb(d["color"])
        return None

    def lookup_table(self, length: int) -> np.ndarray:
        """Per-residue colour table indexed by residue number (1-based)."""
        table = np.tile(np.array([0.42, 0.45, 0.52], np.float32), (length + 1, 1))
        # Later, more specific domains win: sort by span width, widest first.
        ordered = sorted(
            (d for d in self.domains
             if self._span(d).get("start") and self._span(d).get("end")),
            key=lambda d: self._span(d)["end"] - self._span(d)["start"],
            reverse=True,
        )
        for d in ordered:
            s, e = self._span(d)["start"], self._span(d)["end"]
            lo, hi = max(1, int(s)), min(length, int(e))
            if lo <= hi:
                table[lo:hi + 1] = hex_to_rgb(d["color"])
        return table

    def domain_of(self, residue: int) -> dict | None:
        best = None
        for d in self.domains:
            span = self._span(d)
            if span["start"] is None or span["end"] is None:
                continue
            if span["start"] <= residue <= span["end"]:
                width = span["end"] - span["start"]
                if best is None or width < best[0]:
                    best = (width, d)
        return best[1] if best else None


def load_domain_palette(species: str = "human") -> DomainPalette:
    data = json.loads((RESOURCE_DIR / "domains.json").read_text())
    return DomainPalette(species=species, domains=data["domains"])


def domain_colors(structure: Structure, palette: DomainPalette,
                  max_residue: int = 3000) -> np.ndarray:
    table = palette.lookup_table(max_residue)
    idx = np.clip(structure.res_seq, 0, max_residue)
    out = table[idx]
    # Ligands and other heteroatoms keep element colouring.
    het = structure.hetero
    if het.any():
        out[het] = structure.element_colors()[het]
    return out.astype(np.float32)


# --------------------------------------------------------------------------
# Scalar mappings
# --------------------------------------------------------------------------

def _viridis(t: np.ndarray) -> np.ndarray:
    """Compact viridis approximation — perceptually uniform, colour-blind safe."""
    t = np.clip(t, 0.0, 1.0)[:, None]
    c0 = np.array([0.2777, 0.0055, 0.3341])
    c1 = np.array([0.1050, 1.4046, 1.3845])
    c2 = np.array([-0.3308, 0.2148, 0.0952])
    c3 = np.array([-4.6342, -5.7991, -19.3324])
    c4 = np.array([6.2282, 14.1799, 56.6905])
    c5 = np.array([4.7763, -13.7451, -65.3532])
    c6 = np.array([-5.4354, 4.6456, 26.3125])
    return np.clip(c0 + t * (c1 + t * (c2 + t * (c3 + t * (c4 + t * (c5 + t * c6))))),
                   0.0, 1.0)


def value_colors(values: np.ndarray, vmin: float | None = None,
                 vmax: float | None = None) -> np.ndarray:
    """Viridis over the 2nd-98th percentile of whatever it is handed.

    An atom with **no** value arrives as ``nan`` and comes out mid-grey, the
    convention the constraint and hydropathy maps already use: "not measured"
    must not be reachable through the colour that means "measured low". Until
    a reader's own table could be painted, every caller filled unmeasured
    residues with the map floor to avoid a ``nan`` reaching the shader, which
    made an unmeasured residue indistinguishable from the lowest-scoring one.
    """
    v = np.asarray(values, dtype=np.float64)
    missing = np.isnan(v)
    if missing.all():
        return np.tile(np.array([0.55, 0.55, 0.55], dtype=np.float32),
                       (len(v), 1))
    lo = np.nanpercentile(v, 2) if vmin is None else vmin
    hi = np.nanpercentile(v, 98) if vmax is None else vmax
    if hi <= lo:
        hi = lo + 1.0
    fraction = np.nan_to_num((v - lo) / (hi - lo), nan=0.0)
    colors = _viridis(fraction).astype(np.float32)
    colors[missing] = np.array([0.55, 0.55, 0.55], dtype=np.float32)
    return colors


def constraint_colors(values: np.ndarray,
                      scale: tuple[float, float] = (0.0, 1.0)) -> np.ndarray:
    """Viridis over a **fixed** 0-1 range, for evolutionary constraint.

    A separate function rather than another call to :func:`value_colors` for
    the same reason :func:`potential_colors` is: that one auto-ranges to the
    2nd and 98th percentiles, so the same protein would be painted differently
    depending on how much blade the entry resolved, and two structures could
    not be compared with each other. Jensen-Shannon divergence is already
    bounded in [0, 1] and its absolute value means something, so there is
    nothing to fit.

    An unscored residue arrives as ``nan`` and comes out mid-grey — the same
    convention the hydropathy map uses, and for the same reason: "not scored"
    must not be reachable through the colour that means "scored low".
    """
    v = np.asarray(values, dtype=np.float64)
    lo, hi = scale
    if hi <= lo:
        hi = lo + 1.0
    fraction = np.clip((v - lo) / (hi - lo), 0.0, 1.0)
    colors = _viridis(np.nan_to_num(fraction, nan=0.0)).astype(np.float32)
    colors[np.isnan(v)] = np.array([0.55, 0.55, 0.55], dtype=np.float32)
    return colors


def potential_colors(values: np.ndarray, scale: float | None = None
                     ) -> np.ndarray:
    """Red-white-blue diverging colours for an electrostatic potential.

    Negative red, neutral white, positive blue, saturating at ``+-scale`` —
    the convention and the scale of Guo & MacKinnon 2017's Figure 4c, whose
    colour bar runs -5 to +5 k_BT/e.

    **The scale is fixed, not fitted to the data**, and that is the whole
    reason this is a separate function rather than another call to
    :func:`value_colors`. That one auto-ranges to the 2nd and 98th percentiles,
    which is right for a quantity with no natural zero and badly wrong here: a
    protein whose surface never leaves +-1 k_BT/e would be painted in full
    saturated red and blue and would read as violently charged. A potential
    map that rescales itself cannot be compared with a published one, or with
    the same protein in a different state.

    NaN — an atom with no accessible surface, so no potential — is painted the
    neutral colour rather than an extreme of the scale.
    """
    if scale is None:
        from ..parameters import PARAMETERS

        scale = PARAMETERS.value("electrostatics.colour_scale")
    v = np.asarray(values, dtype=np.float64)
    t = np.clip(np.nan_to_num(v, nan=0.0) / max(float(scale), 1e-12), -1.0, 1.0)
    out = np.empty((len(t), 3), dtype=np.float32)
    negative = t < 0.0
    # White at zero, saturating to red one way and blue the other.
    out[:, 0] = np.where(negative, 1.0, 1.0 + t * (0.20 - 1.0))
    out[:, 1] = 1.0 - np.abs(t) * (1.0 - 0.22)
    out[:, 2] = np.where(negative, 1.0 + t * (1.0 - 0.20), 1.0)
    return np.clip(out, 0.0, 1.0)


def bfactor_colors(structure: Structure) -> np.ndarray:
    return value_colors(structure.b_factor)


def plddt_band_colors(values: np.ndarray) -> np.ndarray:
    """AlphaFold's confidence bands for an array of pLDDT values.

    The bands are **applied in ascending order**, so each value ends up with
    the colour of the highest threshold it clears. Applying them in the order
    `PLDDT_BANDS` declares them — highest first — makes the final pass, at
    ``>= 0.0``, overwrite every atom with the "very low" colour. That is what
    this function did until Round 76: "Colour by AlphaFold pLDDT" painted the
    whole model flat orange, and a confidence colouring that shows no
    variation is worse than none, because it reads as uniformly bad.
    """
    values = np.asarray(values)
    out = np.zeros((len(values), 3), np.float32)
    for threshold, color in sorted(PLDDT_BANDS):
        out[values >= threshold] = color
    return out


def plddt_colors(structure: Structure) -> np.ndarray:
    """AlphaFold confidence colouring; ``b_factor`` holds pLDDT in AFDB files.

    **Only the predicted atoms are banded.** In a part-predicted model the same
    column holds cryo-EM B-factors for everything the experiment resolved, and
    those are not pLDDT: on the filled 8YEZ, 32% of the measured atoms carry a
    B-factor above 90 and were painted "very high confidence". Measured atoms
    are drawn in the measured grey instead, so the bands mean one thing.
    """
    out = plddt_band_colors(structure.b_factor)
    predicted = _predicted(structure)
    if predicted is None:
        # Nothing here is a prediction, so nothing here has a pLDDT: a plain
        # cryo-EM entry was banded on its B-factors until the 2026-12-31 review.
        predicted = np.zeros(structure.n_atoms, dtype=bool)
    out[~predicted] = PROVENANCE_COLORS["measured"]
    return out


#: Where an atom came from, for :attr:`ColorBy.PROVENANCE`. The grey is the
#: deliberately dull one `ui/hybrid_controller.py` uses for the same job: the
#: measured part is context, and the filled-in parts are what the colouring is
#: about. Blade and gap differ because the claims differ — a gap has measured
#: structure on both sides, a blade only at one end.
PROVENANCE_COLORS = {
    "measured": (0.62, 0.68, 0.78),
    "blade": (0.95, 0.60, 0.20),
    "gap": (0.37, 0.79, 0.77),
}


def _predicted(structure: Structure):
    """Per-atom "this is prediction", or None when the question does not apply.

    None is not False: a deposited entry has no predicted atoms, and an
    AlphaFold entry on its own is predicted end to end. Returning None for a
    structure that is neither filled nor an AFDB model keeps a caller from
    painting a plain cryo-EM entry as if the distinction had been checked.
    """
    import numpy as _np

    from ..structure.full_length import is_full_length, predicted_mask

    if is_full_length(structure):
        return predicted_mask(structure)
    if str(structure.name).upper().startswith("AF-"):
        return _np.ones(structure.n_atoms, dtype=bool)
    return None


def has_prediction(structure: Structure) -> bool:
    """Whether any atom here came from AlphaFold, so has a pLDDT at all."""
    predicted = _predicted(structure)
    return predicted is not None and bool(predicted.any())


def provenance_colors(structure: Structure) -> np.ndarray:
    """Grey where an experiment measured the atom, colour where AlphaFold filled it in.

    The same three colours as the lab-meeting slide, and they come from the
    recorded seams and gaps rather than from a stored mask, so they survive
    every operation that makes a new structure from this one.
    """
    from ..structure.full_length import GAP_KEY, SEAM_KEY

    out = np.tile(np.float32(PROVENANCE_COLORS["measured"]),
                  (structure.n_atoms, 1))
    meta = getattr(structure, "meta", {}) or {}
    if not meta.get(SEAM_KEY) and not meta.get(GAP_KEY):
        predicted = _predicted(structure)
        if predicted is not None:
            out[predicted] = PROVENANCE_COLORS["blade"]
        return out
    for chain, gaps in (meta.get(GAP_KEY) or {}).items():
        for first, last in gaps:
            out[(structure.chain == chain)
                & (structure.res_seq >= int(first))
                & (structure.res_seq <= int(last))] = PROVENANCE_COLORS["gap"]
    # After the gaps: the blade is the stronger claim about the atom, and the
    # two cannot overlap anyway.
    for chain, seam in (meta.get(SEAM_KEY) or {}).items():
        out[(structure.chain == chain)
            & (structure.res_seq < int(seam))] = PROVENANCE_COLORS["blade"]
    return out


#: Kyte-Doolittle runs -4.5 (arginine) to +4.5 (isoleucine), so the scale is
#: **fixed** at that range rather than auto-ranged over whatever is on screen.
#: Same reasoning as `potential_colors`: an auto-ranged hydropathy map paints
#: a uniformly polar loop in full orange, and two structures coloured that way
#: cannot be compared with each other or with a published panel.
KYTE_DOOLITTLE_RANGE = 4.5


def hydrophobicity_colors(structure) -> np.ndarray:
    """Per-atom Kyte-Doolittle hydropathy, blue polar to orange apolar.

    Residue-level, because the scale is: every atom of a residue takes its
    residue's value, which is what makes a hydrophobic belt legible as a band
    rather than as speckle. Anything the scale does not name — a modified
    residue, a ligand, a water — comes out mid-grey rather than at zero on the
    colour ramp, so "not scored" cannot be read as "neutral".
    """
    from ..analysis.hydropathy import KYTE_DOOLITTLE
    from ..core.structure import AA3TO1

    values = np.full(structure.n_atoms, np.nan, dtype=np.float64)
    for three, one in AA3TO1.items():
        score = KYTE_DOOLITTLE.get(one)
        if score is None:
            continue
        values[structure.res_name == three] = score

    scaled = np.clip(values / KYTE_DOOLITTLE_RANGE, -1.0, 1.0)
    out = np.empty((structure.n_atoms, 3), dtype=np.float32)
    polar = np.array([0.30, 0.55, 0.95], dtype=np.float32)
    apolar = np.array([0.95, 0.60, 0.20], dtype=np.float32)
    middle = np.array([0.94, 0.94, 0.92], dtype=np.float32)
    unknown = np.array([0.55, 0.55, 0.58], dtype=np.float32)

    known = np.isfinite(scaled)
    t = np.abs(np.nan_to_num(scaled))[:, None]
    towards = np.where((np.nan_to_num(scaled) >= 0)[:, None], apolar, polar)
    out[:] = middle * (1.0 - t) + towards * t
    out[~known] = unknown
    return out


# ------------------------------------------------------- colour by residue

#: The twenty standard residues grouped by side-chain chemistry. The grouping
#: is the conventional one (Taylor 1986's Venn diagram of amino-acid
#: properties, as every textbook draws it); glycine and proline are held apart
#: because what matters about them is backbone behaviour, not side-chain
#: chemistry — glycine has no side chain to classify and proline's ring fixes
#: the backbone angle.
RESIDUE_CLASSES: dict[str, tuple[str, ...]] = {
    "hydrophobic": ("ALA", "VAL", "LEU", "ILE", "MET", "PHE", "TRP"),
    "polar": ("SER", "THR", "ASN", "GLN", "TYR", "CYS"),
    "acidic": ("ASP", "GLU"),
    "basic": ("LYS", "ARG", "HIS"),
    "special": ("GLY", "PRO"),
}

#: One hue per class, so a legend of twenty colours reads as five families.
#: Chosen to carry the same meanings the rest of the application uses: orange
#: apolar and blue polar, as in `hydrophobicity_colors`, with acidic red and
#: basic blue the convention every structure viewer shares.
_CLASS_HUES = {"hydrophobic": 0.09, "polar": 0.33, "acidic": 0.00,
               "basic": 0.60, "special": 0.78}


def _residue_palette() -> dict[str, tuple[float, float, float]]:
    """Twenty distinct colours, derived rather than listed.

    Within a class the hue is held exactly and the saturation and value are
    spread, so every member is distinguishable while the class still reads as
    one family. Deriving them means the two cannot drift apart as residues are
    regrouped.
    """
    import colorsys

    out: dict[str, tuple[float, float, float]] = {}
    for name, members in RESIDUE_CLASSES.items():
        hue = _CLASS_HUES[name]
        count = max(len(members), 1)
        for index, residue in enumerate(members):
            fraction = index / count
            saturation = 0.95 - 0.45 * fraction
            value = 0.95 - 0.35 * fraction
            out[residue] = colorsys.hsv_to_rgb(hue, saturation, value)
    return out


RESIDUE_COLORS = _residue_palette()

#: Modified residues that ARE one of the twenty, and take its colour. A
#: crystal structure phased with selenomethionine is full of MSE; leaving it
#: grey would paint every methionine as "not an amino acid". UNK is left out
#: deliberately: it is genuinely unknown, and grey is the honest answer.
RESIDUE_SYNONYMS = {"MSE": "MET", "SEC": "CYS", "PYL": "LYS"}
for _modified, _parent in RESIDUE_SYNONYMS.items():
    RESIDUE_COLORS[_modified] = RESIDUE_COLORS[_parent]

#: What a residue colour must never be mistaken for. Same mid-grey the
#: hydrophobicity map uses, for the same reason.
_NOT_A_RESIDUE = (0.55, 0.55, 0.55)


def residue_colors(structure) -> np.ndarray:
    """Per-atom colour by amino-acid identity, by class and then by member.

    Residue-level: every atom of a residue takes its residue's colour, which is
    what makes a glycine hinge or a charged cluster legible as a patch rather
    than as speckle. A ligand, a water or a modified residue comes out mid-grey,
    so "not an amino acid" cannot be read as one.
    """
    out = np.tile(np.array(_NOT_A_RESIDUE, dtype=np.float32),
                  (structure.n_atoms, 1))
    for three, rgb in RESIDUE_COLORS.items():
        out[structure.res_name == three] = np.array(rgb, dtype=np.float32)
    return out
