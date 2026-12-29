"""The positive control: does the blind scorer find the one proposed site?

This is the module *allowed* to read ``ligands.json``. ``druggability`` is
not, and must never be: it scored every pocket without knowing where Yoda1 is
supposed to bind, so recovering that pocket here is evidence rather than
arithmetic. Nothing in this module feeds back into a weight.

What the result is entitled to say. Yoda1's site is **inferred** (docking and
mutagenesis, ``docking_md``), not observed, so "the scorer recovers it" can
only mean the scorer agrees with an inference. And the scorer was measured to
lose to the detector's own ordering on the independent benchmark, so each
recovery reports the detector's rank *beside* the score's rank.

Anchor residues are human numbers; the entry's own numbering is established by
``piezo1_numbering`` (``None`` is a refusal) and reached through
``core.sequence`` -- never an offset.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..core.ligands import load_ligands
from ..core.structure import AA3TO1
from ..parameters import PARAMETERS as _P
from .f1715_coverage import NumberingRefused, locate_residue
from .f1715_procedure import load_entry
from .site_survey import StateSurvey, pockets_contacting

__all__ = ["KnownSiteRecovery", "recover_known_sites", "random_pocket_null",
           "unmatched_drug_band_null"]

_ONE_TO_THREE = {v: k for k, v in AA3TO1.items()}


@dataclass
class KnownSiteRecovery:
    agent: str
    evidence: str
    anchor_residues: tuple[int, ...]   # in the entry's own numbering
    rank: int | None                   # best score rank among contacting pockets
    score: float | None
    volume: float | None
    note: str
    # Best (lowest) detector rank over ALL pockets touching an anchor, and the
    # pocket it belongs to. This is a DIFFERENT pocket from ``pocket_index``
    # (the best-scored one): the two orderings are compared as best-of-n each,
    # never read as one cavity's two ranks. Detector rank == Pocket.index
    # (1-based, already a rank).
    best_detector_rank: int | None = None
    best_detector_pocket: int | None = None
    pocket_index: int | None = None    # the pocket with the best score rank
    n_pockets: int = 0                 # pockets contacting any anchor residue
    cross_chain: bool = False          # whether that pocket lines >1 protomer


def _anchors(survey: StateSurvey, ligand) -> tuple[int, ...]:
    """Ligand anchor residues in this entry's numbering; raises
    ``NumberingRefused`` when the entry cannot be read."""
    s = load_entry(survey.entry)
    wt = ligand.site_wild_type
    if len(wt) != len(ligand.site_residues):
        # zip would truncate: empty anchors read as "no pocket found", and a
        # missing wild type silently disables locate_residue's identity gate.
        raise ValueError(
            f"{ligand.name}: {len(ligand.site_residues)} site residues but "
            f"{len(wt)} wild-type letters; refusing a truncated anchor set")
    return tuple(locate_residue(s, int(r), _ONE_TO_THREE.get(w))
                 for r, w in zip(ligand.site_residues, wt))


def recover_known_sites(survey: StateSurvey) -> list[KnownSiteRecovery]:
    """One record per curated agent. An agent with no residue-level site gets
    ``rank=None`` and says so: an empty residue set compared with every pocket
    would score a perfect miss, which reads as a finding. The reported pocket is
    the best-*scored* among those touching any anchor residue; ``n_pockets``
    says how many chances that was picked from (a selection effect the null
    in ``random_pocket_null`` does not remove)."""
    out = []
    for lig in load_ligands().ligands:
        base = dict(agent=lig.name, evidence=lig.site_evidence)
        if not lig.has_site:
            out.append(KnownSiteRecovery(
                anchor_residues=(), rank=None, score=None, volume=None,
                note=f"no residue-level site in ligands.json; not compared. "
                     f"{lig.site_text()}", **base))
            continue
        try:
            anchors = _anchors(survey, lig)
        except NumberingRefused as e:
            out.append(KnownSiteRecovery(
                anchor_residues=(), rank=None, score=None, volume=None,
                note=f"refused: {e}", **base))
            continue
        hits = pockets_contacting(survey, anchors)
        if not hits:
            out.append(KnownSiteRecovery(
                anchor_residues=anchors, rank=None, score=None, volume=None,
                note="no scored pocket lines any anchor residue", **base))
            continue
        ranked = sorted(hits, key=lambda s: survey.score_rank(s.pocket_index))
        best = ranked[0]
        pk = {p.index: p for p in survey.pockets}
        out.append(KnownSiteRecovery(
            anchor_residues=anchors, rank=survey.score_rank(best.pocket_index),
            score=best.score, volume=best.volume,
            note=f"best-scored of {len(hits)} pockets touching an anchor "
                 f"(inferred site, evidence '{lig.site_evidence}')",
            best_detector_rank=min(h.pocket_index for h in hits),
            best_detector_pocket=min(h.pocket_index for h in hits),
            pocket_index=best.pocket_index, n_pockets=len(hits),
            cross_chain=len(pk[best.pocket_index].chains) > 1, **base))
    return out


def random_pocket_null(survey: StateSurvey, n: int = 200, seed: int = 0,
                       *, volume: float) -> np.ndarray:
    """Scores of volume-matched pockets that touch **no** curated anchor.

    ``volume`` is required: only pockets within the registered relative
    tolerance of it are drawn. There is deliberately no default -- the
    drug-sized band holds 556 of 566 pockets on 7WLT and matches almost
    nothing; that comparison is available only as the explicitly named
    ``unmatched_drug_band_null``.

    **Sampling without replacement, and refusal on a small pool.** Drawing
    ``n`` with replacement from a pool of ``m < n`` distinct pockets returns a
    tight-looking distribution that is the same few pockets repeated, and a
    percentile against it has precision it does not have. So at most
    ``min(n, m)`` distinct pockets are returned (the length *is* the pool size
    when it is small), and a pool under ``sites.null_min_pool`` raises
    ``ValueError`` rather than return anything. Pockets are per-protomer
    copies of C3-related cavities, so the pool is not fully independent
    either; the percentile is descriptive.
    """
    tol = _P.value("sites.null_volume_tolerance")
    return _draw(survey, volume * (1 - tol), volume * (1 + tol), n, seed)


def unmatched_drug_band_null(survey: StateSurvey, n: int = 200,
                             seed: int = 0) -> np.ndarray:
    """The NOT volume-matched null: every non-anchor pocket in the registered
    drug-sized band. Near-vacuous (556 of 566 pockets) and kept only so that
    fact can be measured; do not use it for a percentile."""
    return _draw(survey, _P.value("calibration.drug_volume_min"),
                 _P.value("calibration.drug_volume_max"), n, seed)


def _draw(survey: StateSurvey, lo: float, hi: float, n: int,
          seed: int) -> np.ndarray:
    anchored: set[int] = set()
    for lig in load_ligands().with_sites():
        try:
            anchored |= {s.pocket_index for s in
                         pockets_contacting(survey, _anchors(survey, lig))}
        except NumberingRefused as e:
            raise ValueError(f"cannot exclude anchored pockets: {e}") from e
    pool = np.array([s.score for s in survey.scores
                     if s.pocket_index not in anchored and lo <= s.volume <= hi])
    need = int(_P.value("sites.null_min_pool"))
    if len(pool) < need:
        raise ValueError(f"null pool has {len(pool)} distinct pockets "
                         f"(< {need}); refusing a percentile it cannot support")
    rng = np.random.default_rng(seed)
    return rng.choice(pool, size=min(int(n), len(pool)), replace=False)
