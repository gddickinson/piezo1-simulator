"""Does a pocket have mechanical leverage on the gating coordinate?

Shape alone did not discriminate (see ``druggability`` and ``site_controls``);
this asks the project's own question instead: PIEZO1's shape is its mechanism,
so a cavity worth a ligand is one whose occupation could move the gate.

**Nothing here recomputes a per-residue quantity.** Four are aggregated over a
pocket's lining from :func:`piezo1.analysis.features.build_feature_table`:
``gating_amplitude``, ``prs_gate_response``, ``betweenness`` (summed, because
it is a fraction of paths *through* a residue) and ``distance_to_gate``. That
table is in the entry's own numbering because an earlier round found a second
implementation reading human annotation on mouse entries (a non-constant
offset reaching 26 residues). The only new computation is
``stiffening_overlap_shift``, the wedge: scale the springs among the lining
residues, rebuild the Hessian, and report how far the gating mode moves.

**Limitation, stated rather than hidden.** The feature table is **averaged over
the three protomers**, so a pocket's value is that of the *protomer-averaged*
residue, not of the particular copies lining it. Most of PIEZO1's cavities are
at protomer interfaces (15 of 30 at one setting), where a lining that spans two
chains is read as three identical ones. ``SiteMechanics.n_protomers_lined``
records how many chains the pocket touches and ``protomer_averaged`` is always
``True``. The wedge is likewise applied to all three copies at once -- the
symmetric perturbation, which is what an A-symmetric gating mode can feel.

The gate is the curated ``hydrophobic_gate`` group, with the numbering decided
by ``pore_regions.gate_numbering`` (``None`` is a refusal, never human).
Everything is a *candidate site* measurement: coupling is not binding and not
gating.

**The confound, the control and the result (7WLT, read this first).** Three of
the four statistics are largely proximity to the gate: per residue,
``prs_gate_response`` has rho = -0.701 with ``distance_to_gate``,
``gating_amplitude`` +0.497, ``betweenness`` +0.208, and a size-matched null
matches how big a patch is, not where it sits. So ``site_distance_control``
holds distance fixed (rank first, then regress) and ``SiteMechanics.controlled``
/ ``controlled_null_percentile`` carry that form BESIDE the raw one. Under it a
15-residue gate patch falls from the 87.5th to the 65th null percentile (inside
the null) and ``gating_amplitude`` reverses sign: **with these instruments,
mechanical leverage on the gate is not separable from proximity to it.** That
negative stands; nothing was tuned toward it.

Two limits on the control itself. (1) It is exact per residue (rho -0.062 for
``prs_gate_response``) but **aggregated over 400 compact patches the controlled
statistic still correlates -0.186 with mean lining distance** (raw -0.732):
compact patches reinstate part of the confound, so the controlled 65th
percentile is, if anything, still flattered by proximity and the negative is
understated, not overstated. (2) **``stiffening_overlap_shift`` (the wedge) has
NO controlled form.** It is not a table column, so it cannot be residualised
and ``controlled=True`` raises for it. It is not exempt for being distance-free
either: measured over 150 pockets evenly spaced across the 566-pocket 7WLT
survey (about 8.6 min, ~3.4 s each; regenerate with
``scripts/wedge_distance_dependence.py``), its Spearman with mean lining
distance is **-0.44 (bootstrap 95% CI -0.57 to -0.29), -0.46 (-0.58 to -0.32)
with lining size partialled out** -- nearer the gate, larger shift. The
interval treats pockets as independent and they are not (neighbours share
lining residues), so it is somewhat optimistic. An earlier "-0.080 over 30
pockets" was not estimable at that n (subsamples gave -0.53 to +0.10).

What this does and does not establish. Three statistics (``prs_gate_response``,
``gating_amplitude``, ``betweenness``) FAIL the distance control. The fourth,
the wedge, was never put through a control: it has no controlled form and a
measured distance dependence of rho about -0.45. That shows only that it
**cannot be called distance-free**; it does not show the wedge is purely
proximity, and rho = -0.45 leaves most of its variance unexplained.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp

from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from ..physics.anm import ANM, ModeSet, build_hessian
from .f1715_coverage import NumberingRefused
from .features import ResidueFeatures, _protomer_blocks, build_feature_table
from .pockets import Pocket
from .site_distance_control import CONTROLLED, controlled_columns

__all__ = ["SiteMechanics", "site_mechanics", "size_matched_null",
           "mechanics_table", "calibration", "STATISTICS"]

#: per-residue columns aggregated, and how: betweenness is a sum because a
#: lining that touches more residues sits on more paths for no gating reason.
_MEAN = ("gating_amplitude", "prs_gate_response", "distance_to_gate")
_SUM = ("betweenness",)
STATISTICS = _MEAN + _SUM + ("stiffening_overlap_shift",)

_TABLES: dict = {}


@dataclass
class SiteMechanics:
    pocket_index: int
    gating_amplitude: float
    prs_gate_response: float
    path_betweenness: float
    stiffening_overlap_shift: float
    null_percentile: float          # of prs_gate_response, against the size-matched null
    n_lining: int                   # lining residues in the pocket
    n_scored: int                   # of those, present in the protomer-common table
    n_protomers_lined: int          # chains the pocket touches
    components: dict[str, float] = field(default_factory=dict)
    protomer_averaged: bool = True  # always: see the module docstring
    #: the same three statistics with distance_to_gate held fixed (rank-first
    #: residuals, see site_distance_control); reported BESIDE the raw ones.
    #: ``stiffening_overlap_shift`` is NOT in here and has NO controlled form
    #: (not a table column). It is not distance-free: rho -0.44 with mean lining
    #: distance over 150 pockets (95% CI -0.57..-0.29), so read it as uncontrolled
    #: and distance-driven. Aggregated over compact patches even these three keep
    #: some distance dependence (prs controlled vs distance -0.186 over 400
    #: patches), which flatters the gate if anything.
    controlled: dict[str, float] = field(default_factory=dict)
    controlled_null_percentile: float = float("nan")  # of prs_gate_response, controlled


def mechanics_table(structure: Structure) -> ResidueFeatures:
    """The per-residue table, built once per structure (about 5 s)."""
    key = (structure.name, len(structure.xyz))
    if key not in _TABLES:
        _TABLES[key] = build_feature_table(structure, include_sasa=False,
                                           include_conservation=False)
    return _TABLES[key]


def _require_readable(structure: Structure) -> None:
    from ..core.numbering_check import piezo1_numbering
    from .pore_regions import gate_numbering
    # None is a refusal, never a default to human: pocket residues are read in
    # the structure's own numbering and that must be one annotation can read.
    if piezo1_numbering(structure) is None or gate_numbering(structure) is None:
        raise NumberingRefused(
            f"{structure.name}: numbering cannot be read; refusing to read the "
            "gate or any residue annotation at whatever sits at PIEZO1's numbers")


def _aggregate(table: ResidueFeatures, residues,
               columns=None) -> tuple[dict[str, float], int]:
    """Mean/sum over ``residues``; ``columns`` (name -> array) replaces the
    table's own, which is how the distance-controlled form is read."""
    col = columns.get if columns is not None else table.column
    names = [n for n in _MEAN if n in CONTROLLED] if columns is not None else _MEAN
    idx = np.flatnonzero(np.isin(table.residues, list(residues)))
    out = {}
    for name in names:
        v = col(name)[idx]
        out[name] = float(np.nanmean(v)) if len(idx) and np.isfinite(v).any() else float("nan")
    for name in _SUM:
        out[name] = float(np.nansum(col(name)[idx])) if len(idx) else float("nan")
    return out, len(idx)


def _gating_index(modes: ModeSet) -> int:
    # None is a refusal, never a default: without symmetry labels "the gating
    # mode" would silently be the lowest non-rigid mode, whatever it is.
    if modes.symmetry is None:
        raise ValueError("modes carry no symmetry labels: call "
                         "ANM.label_symmetry(modes) first; the gating mode is "
                         "the lowest A-symmetric one and cannot be guessed")
    a = [i for i, s in enumerate(modes.symmetry) if s == "A"]
    if not a:
        raise ValueError("no A-symmetric mode among those computed")
    return a[0]


def _wedge(structure: Structure, modes: ModeSet, residues, scale: float) -> float:
    """1 - max_k |<g, g'_k>|: how far stiffening the lining springs rotates the
    gating mode g into the perturbed low modes g'_k. 0 means unmoved."""
    blocks, common = _protomer_blocks(structure)
    per = len(common)
    if modes.n_sites != 3 * per:
        raise ValueError(f"modes cover {modes.n_sites} sites, structure has {3 * per}")
    coords = np.vstack(blocks)
    pick = np.flatnonzero(np.isin(np.tile(common, 3), list(residues)))
    if len(pick) < 4:
        return float("nan")
    m = modes.meta
    kw = dict(cutoff=m["cutoff"], gamma=m["gamma"], spring=m["spring"], d0=m["d0"])
    try:
        sub = build_hessian(coords[pick], **kw)       # springs among the lining only
    except ValueError:                                # no pair within the cutoff
        return float("nan")
    cols = (3 * pick[:, None] + np.arange(3)[None, :]).ravel()
    sel = sp.csr_matrix((np.ones(len(cols)), (cols, np.arange(len(cols)))),
                        shape=(3 * len(coords), len(cols)))
    # Springs are linear in k, so H' = H + (s - 1) * H_lining, exactly.
    h = build_hessian(coords, **kw) + (scale - 1.0) * (sel @ sub @ sel.T)
    anm = ANM(coords, cutoff=kw["cutoff"], gamma=kw["gamma"], spring=kw["spring"],
              d0=kw["d0"], hessian=h.tocsr())
    g = _gating_index(modes)
    n = max(int(_P.value("sites.n_modes_mechanics")), g + 1)
    new = anm.calc_modes(n_modes=n)
    g0 = modes.vectors[g].ravel()
    g0 = g0 / np.linalg.norm(g0)
    ov = np.abs(new.vectors.reshape(new.n_modes, -1) @ g0)   # eigenvectors are unit
    return float(1.0 - ov.max())


def _patch(rng, xyz: np.ndarray, residues: np.ndarray, k: int,
           exclude: set[int]) -> np.ndarray:
    """k residues nearest a random seed (a compact patch, like a lining)."""
    while True:
        seed = int(rng.integers(len(residues)))
        order = np.argsort(np.linalg.norm(xyz - xyz[seed], axis=1))[:k]
        patch = residues[order]
        if not exclude.intersection(patch.tolist()):
            return patch


def size_matched_null(structure: Structure, pocket: Pocket, modes: ModeSet,
                      n: int | None = None, seed: int = 0,
                      match_size: bool = True,
                      statistic: str = "prs_gate_response",
                      controlled: bool = False) -> np.ndarray:
    """``statistic`` over ``n`` random compact residue patches elsewhere.

    Patch size is drawn within the registered tolerance of the pocket's scored
    lining count (``match_size=True``), or -- the control -- uniformly from the
    registered minimum up to that count, i.e. ignoring size. The Hessian is
    rebuilt per draw for ``stiffening_overlap_shift`` only; the table
    statistics cost nothing per draw. ``controlled=True`` draws on the
    distance-controlled columns (not available for the wedge or distance).
    """
    if statistic not in STATISTICS:
        raise ValueError(f"unknown statistic {statistic!r}")
    if controlled and statistic not in CONTROLLED:
        raise ValueError(f"{statistic!r} has no distance-controlled form")
    _require_readable(structure)
    n = int(_P.value("sites.null_draws")) if n is None else int(n)
    table = mechanics_table(structure)
    cols = controlled_columns(table) if controlled else None
    blocks, common = _protomer_blocks(structure)
    k = int(np.isin(common, list(pocket.residues)).sum())
    lo_min = int(_P.value("sites.min_lining_residues"))
    if k < lo_min:
        raise ValueError(f"pocket has {k} scored lining residues, below the "
                         f"registered minimum {lo_min}")
    tol = _P.value("sites.null_size_tolerance")
    rng = np.random.default_rng(seed)
    out = np.empty(n)
    for i in range(n):
        if match_size:
            kk = int(rng.integers(max(lo_min, round(k * (1 - tol))),
                                  round(k * (1 + tol)) + 1))
        else:
            kk = int(rng.integers(lo_min, k + 1))
        patch = _patch(rng, blocks[0], common, kk, set(pocket.residues))
        if statistic == "stiffening_overlap_shift":
            out[i] = _wedge(structure, modes, patch, _P.value("sites.spring_scale_occupied"))
        else:
            agg, _ = _aggregate(table, patch, cols)
            out[i] = agg[statistic]
    return out


def site_mechanics(structure: Structure, pocket: Pocket, modes: ModeSet,
                   n_null: int | None = None, seed: int = 0) -> SiteMechanics:
    """Aggregate the per-residue mechanics over ``pocket``'s lining."""
    _require_readable(structure)
    table = mechanics_table(structure)
    agg, n_scored = _aggregate(table, pocket.residues)
    if n_scored == 0:
        raise ValueError("no lining residue is in the protomer-common table")
    shift = _wedge(structure, modes, pocket.residues,
                   _P.value("sites.spring_scale_occupied"))
    null = size_matched_null(structure, pocket, modes, n=n_null, seed=seed)
    obs = agg["prs_gate_response"]
    pct = float(100.0 * np.mean(null[np.isfinite(null)] <= obs))
    cols = controlled_columns(table)
    cagg, _ = _aggregate(table, pocket.residues, cols)
    cnull = size_matched_null(structure, pocket, modes, n=n_null, seed=seed,
                              controlled=True)
    cpct = float(100.0 * np.mean(cnull[np.isfinite(cnull)] <= cagg["prs_gate_response"]))
    return SiteMechanics(
        pocket_index=pocket.index, gating_amplitude=agg["gating_amplitude"],
        prs_gate_response=obs, path_betweenness=agg["betweenness"],
        stiffening_overlap_shift=shift, null_percentile=pct,
        components={**agg, "stiffening_overlap_shift": shift},
        n_lining=len(pocket.residues), n_scored=n_scored,
        n_protomers_lined=len(pocket.chains), controlled=cagg,
        controlled_null_percentile=cpct)


def calibration() -> dict:
    """What the instrument is checked against, for the register."""
    return {"planted": "gate lining vs distal blade tip on prs_gate_response",
            "null": "size-matched vs size-ignoring patches",
            "tests": "tests/test_site_mechanics.py"}
