"""How much a detected cavity looks like somewhere a small molecule could sit.

A score over the ``Pocket`` objects ``find_pockets`` returns, computed from
**geometry and lining composition alone**. It reads no curated ligand site and
no residue number: recovering a known site is only evidence if the scorer was
never told where it is (a test enforces this on the source).

What is in the score, and why
-----------------------------
* **enclosure** -- the fraction of directions from the pocket's alpha spheres
  that run into protein (the ray cast ``pockets._buriedness`` uses, averaged
  over spheres rather than taken at the centroid, which is meaningless for a
  curved or elongated pocket). It is the one term that is a property of the
  cavity's shape instead of its walls: a groove is open on one side, a pocket
  is not. Weight ``sites.weight_enclosure``.
* **hydrophobic fraction** -- apolar share of the lining residues. Drug-binding
  pockets are apolar-enriched. Weight ``sites.weight_hydrophobic``. It needs
  side chains: where fewer than ``sites.min_side_chain_fraction`` of the
  lining residues have any (11ZC, the only open structure, is N/CA/C/O only) it
  is **unavailable** -- ``nan`` and listed in ``unavailable`` -- never computed
  from backbone atoms, and the score is renormalised over the terms that exist.
  ``components`` records which weights were applied.

What is deliberately **not** in the score
-----------------------------------------
* **Volume.** Task 3a measured that the drug-sized band separates nothing at
  the two settings examined (every pocket in band at the chosen ones; at the
  registry default it rejects only oversized objects, two of them true sites).
  It is reported in ``volume`` and enters no term. A volume term would add
  nothing the benchmark can vouch for.
* **The detector's burial filter** (``pockets.min_neighbours``). Its value had
  no effect on recovery anywhere in 0-40, so the benchmark did not test it and
  nothing here rests on it or claims it contributes. (The enclosure term above
  is a different thing: a ray cast from the spheres, scored.)
* **Charged and polar fractions** -- reported, not scored. No weight for them
  could be defended before looking at the benchmark.
* **Hull depth** -- reported, not scored: it is the distance from the pocket's
  deepest sphere centre to the **convex hull** of the protein. The hull, not a
  solvent-accessible surface: a rolling probe also reaches *into* an enclosed
  cavity, so its lining atoms count as "surface" and a closed cavity would come
  out zero deep. The hull cannot see a concave bowl (PIEZO1's dome underside),
  and depth is in any case largely the same information as enclosure, so it
  would be a restatement rather than a term.

Combination: linear (weighted mean). A weighted geometric mean was tried on
the analytic cases and the benchmark and is not used: it lets one near-zero
term veto a pocket, and ``hydrophobic_fraction`` is legitimately near zero for
a polar-lined site; the run is recorded in the Task 3 report. This one choice
was made while looking at the benchmark ranking, so that ranking is not fully
independent evidence for it.

Detection settings travel with every score. PIEZO1 fragments (13.9 pockets per
100 residues against the benchmark's 5.9-8.8), so a score is meaningless
without the ``cluster_distance`` that produced the pocket: pass ``settings`` and
``components`` carries ``det_*``; if omitted they are the registry defaults and
``settings_declared`` is 0.

Known limitations -- read before using a rank
---------------------------------------------
* **This score does not beat the detector's own order.** On the four
  benchmark complexes it ranks the true site 4/15, 4/13, 10/32 and 7/39; the
  detector's volume-times-burial order already puts it at 1-2. **Two of the
  four (4EIY, 2RH1) miss the registered ``calibration.max_rank`` of 5.** "Better
  than chance" is the only bar it clears, and that is weaker than the bar the
  detector it scores already sets.
* **Enclosure saturates on small interstitial voids.** On 7WLT at the chosen
  settings the top-ranked pockets have 9-11 lining residues -- no more than the median
  pocket there -- and enclosure near 1.0: a small void between helices is walled in on every side, which is all
  enclosure measures. **Rank 1 on PIEZO1 is not a site and is not a drug-sized
  cavity** -- it is the most completely enclosed fragment of a detector that
  fragments (13.9 pockets per 100 residues). No lining-size floor is applied,
  because that would smuggle volume back in.
* ``hull_depth`` is distance inside the protein's convex hull, **not** burial
  depth: it cannot see a concave bowl such as PIEZO1's dome underside.

A pocket is a **candidate** cavity. Nothing here says it is a binding site.
"""

from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Mapping, Sequence

import numpy as np
from scipy.spatial import ConvexHull, cKDTree

from ..config import DATA_DIR
from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from .pocket_calibration import BENCHMARK, chosen_settings, recovering_settings
from .pockets import Pocket, _buriedness, find_pockets

__all__ = ["DruggabilityScore", "druggability_score", "rank_pockets",
           "detect_and_rank", "chosen_detection_settings",
           "precompute_chosen_settings", "calibration",
           "APOLAR", "CHARGED", "BACKBONE_ATOMS", "KNOWN_LIMITATIONS"]

#: Machine-readable copy of the limitations above, so a caller that displays a
#: rank can display these with it (a test pins that they are present).
KNOWN_LIMITATIONS = (
    "does not beat the detector's own order on the benchmark; 2 of 4 true "
    "sites miss calibration.max_rank",
    "enclosure saturates on small interstitial voids: top-ranked PIEZO1 "
    "pockets are fragments, rank 1 is not a site",
    "hull_depth is distance inside the convex hull, not burial depth",
)

#: Residue classes for the lining composition. A convention (the common
#: three-way split), not a fitted quantity; histidine counts as polar and
#: cysteine as polar-neutral, glycine is excluded because it has no side chain
#: to classify.
APOLAR = ("ALA", "VAL", "LEU", "ILE", "MET", "PHE", "TRP", "PRO")
CHARGED = ("ASP", "GLU", "LYS", "ARG")
BACKBONE_ATOMS = ("N", "CA", "C", "O", "OXT")

#: Detection settings recorded in ``components``, in this order.
_SETTING_KEYS = ("r_max", "min_neighbours", "cluster_distance")


@dataclass
class DruggabilityScore:
    """One pocket's score and everything that produced it."""

    pocket_index: int
    volume: float                  # reported only; enters no term
    enclosure: float               # 0-1, fraction of rays blocked
    hydrophobic_fraction: float    # nan when unavailable
    charged_fraction: float        # nan when unavailable; reported only
    polar_fraction: float          # nan when unavailable; reported only
    hull_depth: float              # A inside the convex hull (NOT burial depth); reported
    n_lining: int
    score: float                   # 0-1
    components: dict[str, float] = field(default_factory=dict)
    unavailable: tuple[str, ...] = ()


# --------------------------------------------------------------------------
# What is known about a structure, computed once
# --------------------------------------------------------------------------

@dataclass
class _Context:
    mask: np.ndarray               # protein, non-hetero: the frame of atom_indices
    coords: np.ndarray
    tree: cKDTree
    res_name: np.ndarray
    chain: np.ndarray
    res_seq: np.ndarray
    has_side_chain: dict           # (chain, res_seq) -> bool
    hull: np.ndarray | None        # (n_facets, 4) plane equations, or None


#: Contexts of the most recently scored structures. Keyed on a **fingerprint
#: of the atom arrays**, not on identity: a morph moves ``structure.xyz`` in
#: place, and a context built on the old coordinates would silently score the
#: new ones against the old hull and ray-cast tree. Bounded so a long session
#: does not hold every structure it has ever scored.
_CACHE_SIZE = 4
_CACHE: "OrderedDict[int, tuple[bytes, _Context]]" = OrderedDict()


def _fingerprint(structure: Structure) -> bytes:
    h = hashlib.blake2b(digest_size=16)
    for a in (structure.xyz, structure.res_name, structure.chain,
              structure.res_seq, structure.atom_name, structure.hetero):
        h.update(np.ascontiguousarray(a).tobytes())
    return h.digest()


def _context(structure: Structure) -> _Context:
    """The protein-only arrays ``find_pockets`` indexed its atoms into.

    ``Pocket.atom_indices`` index the masked arrays, not the structure, so the
    same mask is rebuilt here. Cached because the hull and the side-chain
    table are the same for every pocket of an entry, and revalidated against
    the fingerprint on every call (an in-place change rebuilds it).
    """
    key, finger = id(structure), _fingerprint(structure)
    hit = _CACHE.get(key)
    if hit is not None and hit[0] == finger:
        _CACHE.move_to_end(key)
        return hit[1]
    mask = structure.mask_protein() & ~structure.hetero
    coords = structure.xyz[mask].astype(np.float64)
    names, chain, seq = (structure.atom_name[mask], structure.chain[mask],
                         structure.res_seq[mask])
    side = {}
    for c, s, a in zip(chain.tolist(), seq.tolist(), names.tolist()):
        side[(c, s)] = side.get((c, s), False) or a not in BACKBONE_ATOMS
    try:
        hull = ConvexHull(coords).equations
    except Exception:                  # fewer than four non-coplanar atoms
        hull = None
    ctx = _Context(mask, coords, cKDTree(coords), structure.res_name[mask],
                   chain, seq, side, hull)
    _CACHE[key] = (finger, ctx)
    while len(_CACHE) > _CACHE_SIZE:
        _CACHE.popitem(last=False)
    return ctx


# --------------------------------------------------------------------------
# Terms
# --------------------------------------------------------------------------

def _sample(n: int, limit: int) -> np.ndarray:
    """Evenly spaced indices, deterministic, at most ``limit`` of ``n``."""
    return np.arange(n) if n <= limit else np.unique(
        np.linspace(0, n - 1, limit).astype(int))


def _enclosure(pocket: Pocket, ctx: _Context | None) -> tuple[float, str]:
    """Mean fraction of rays from sampled spheres that hit protein."""
    if ctx is None:
        return float(pocket.buriedness), "pocket_centroid"
    pick = _sample(pocket.n_spheres, int(_P.value("sites.enclosure_max_spheres")))
    vals = [_buriedness(pocket.centers[i], ctx.coords, ctx.tree) for i in pick]
    return float(np.mean(vals)), "sphere_mean"


def _depth(pocket: Pocket, ctx: _Context | None) -> float:
    """Greatest distance of a sphere centre inside the convex hull (A)."""
    if ctx is None or ctx.hull is None:
        return float("nan")
    d = -(pocket.centers @ ctx.hull[:, :3].T + ctx.hull[:, 3]).max(axis=1)
    return float(max(d.max(), 0.0))


def _lining(pocket: Pocket, ctx: _Context | None):
    """Distinct lining residues as (chain, res_seq, res_name), or ``None``."""
    if ctx is None or len(pocket.atom_indices) == 0:
        return None
    idx = np.asarray(pocket.atom_indices, dtype=int)
    seen = {}
    for c, s, n in zip(ctx.chain[idx].tolist(), ctx.res_seq[idx].tolist(),
                       ctx.res_name[idx].tolist()):
        seen[(c, s)] = n
    return [(c, s, n) for (c, s), n in seen.items()]


def _composition(lining, ctx: _Context | None):
    """(apolar, charged, polar) fractions of side-chain-bearing lining residues,
    or ``None`` when side chains are not there to be classified."""
    if lining is None or ctx is None:
        return None
    sided = [(c, s, n) for c, s, n in lining if n != "GLY"]
    if not sided:
        return None
    have = [n for c, s, n in sided if ctx.has_side_chain.get((c, s), False)]
    if len(have) / len(sided) < _P.value("sites.min_side_chain_fraction"):
        return None
    n = len(have)
    apolar = sum(r in APOLAR for r in have) / n
    charged = sum(r in CHARGED for r in have) / n
    return apolar, charged, 1.0 - apolar - charged


# --------------------------------------------------------------------------
# The score
# --------------------------------------------------------------------------

def druggability_score(pocket: Pocket, structure: Structure | None,
                       settings: Mapping[str, float] | None = None
                       ) -> DruggabilityScore:
    """Score one pocket; refuse one that cannot be scored.

    ``structure`` may be ``None`` for a pocket that carries only its spheres
    (the enclosure then falls back to ``pocket.buriedness`` and composition is
    unavailable). A pocket with no alpha spheres, no lining residues or fewer
    than ``sites.min_lining_residues`` raises ``ValueError`` -- there is
    nothing to take a fraction of, and dividing anyway would return a plausible
    number from nothing.
    """
    if pocket.n_spheres == 0:
        raise ValueError("pocket has no alpha spheres")
    ctx = _context(structure) if structure is not None else None
    lining = _lining(pocket, ctx)
    n_lining = len(lining) if lining is not None else len(pocket.residues)
    if n_lining == 0:
        raise ValueError("pocket has no lining residues; nothing to score")
    floor = int(_P.value("sites.min_lining_residues"))
    if n_lining < floor:
        raise ValueError(f"pocket has {n_lining} lining residues, fewer than "
                         f"the {floor} needed to score it")

    enclosure, enclosure_source = _enclosure(pocket, ctx)
    comp = _composition(lining, ctx)
    unavailable = () if comp else ("hydrophobic_fraction", "charged_fraction",
                                   "polar_fraction")
    apolar, charged, polar = comp if comp else (float("nan"),) * 3

    terms = {"enclosure": (enclosure, _P.value("sites.weight_enclosure"))}
    if comp:
        terms["hydrophobic"] = (apolar, _P.value("sites.weight_hydrophobic"))
    total_w = sum(w for _, w in terms.values())
    score = sum(v * w for v, w in terms.values()) / total_w

    settings = dict(settings) if settings else {}
    components: dict[str, float] = {
        "enclosure": enclosure,
        "hydrophobic": apolar,
        # a lining spanning protomers is scored as one pocket, never averaged
        # per chain; this makes it visible
        "n_chains": float(len({c for c, _, _ in lining}) if lining
                          else len(set(pocket.chains))),
        "weight_total_applied": total_w,
        "enclosure_from_spheres": float(enclosure_source == "sphere_mean"),
        "settings_declared": float(bool(settings)),
    }
    for name, (v, w) in terms.items():
        components[f"contrib_{name}"] = v * w / total_w
    for key in _SETTING_KEYS:
        components[f"det_{key}"] = float(settings.get(key, _P.value(f"pockets.{key}")))
    return DruggabilityScore(
        pocket_index=pocket.index, volume=pocket.volume, enclosure=enclosure,
        hydrophobic_fraction=apolar, charged_fraction=charged,
        polar_fraction=polar, hull_depth=_depth(pocket, ctx), n_lining=n_lining,
        score=float(score), components=components, unavailable=unavailable)


def rank_pockets(pockets: Sequence[Pocket], structure: Structure,
                 settings: Mapping[str, float] | None = None
                 ) -> list[DruggabilityScore]:
    """Score every scorable pocket, best first.

    A pocket that cannot be scored (no or too few lining residues) is dropped
    from the ranking rather than given a placeholder; ``len`` of the result
    against the input says how many.
    """
    out = []
    for p in pockets:
        try:
            out.append(druggability_score(p, structure, settings))
        except ValueError:
            continue
    out.sort(key=lambda s: (-s.score, s.pocket_index))
    return out


def _settings_path():
    """Where the chosen settings are kept (a function so a test can move it)."""
    return DATA_DIR / "derived" / "druggability_chosen_settings.json"


def _settings_key() -> str:
    """Everything the choice depends on: the benchmark list and every
    registered parameter the scan, the recovery rule or the detector's
    defaults read. A change to any makes the stored choice stale."""
    keys = sorted(k for k in _P.parameters
                  if k.startswith(("calibration.", "pockets.")))
    payload = {"benchmark": [list(b) for b in BENCHMARK],
               "params": {k: _P.value(k) for k in keys}}
    return hashlib.blake2b(json.dumps(payload, sort_keys=True).encode(),
                           digest_size=16).hexdigest()


def precompute_chosen_settings() -> dict | None:
    """Run the full registered scan (minutes; may download the benchmark
    entries), store the choice and return it. ``None`` when nothing recovers.

    Run this once, off any GUI thread, before ranking: nothing else in this
    module runs the scan.
    """
    found = chosen_settings(recovering_settings())
    path = _settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"key": _settings_key(), "settings": found}))
    return dict(found) if found else None


def chosen_detection_settings() -> dict | None:
    """Task 3a's chosen settings, **read from the stored choice**.

    Cheap (a small JSON read). Raises ``RuntimeError`` if none is stored or the
    stored one is stale (benchmark or a ``calibration.*`` / ``pockets.*``
    parameter changed) rather than silently running a minutes-long scan on
    whatever thread called; call :func:`precompute_chosen_settings` for that.
    ``None`` means the scan ran and no setting recovers the benchmark.
    """
    path = _settings_path()
    try:
        stored = json.loads(path.read_text())
    except (OSError, ValueError):
        stored = None
    if not stored or stored.get("key") != _settings_key():
        raise RuntimeError(
            "no current chosen detection settings stored; run "
            "piezo1.analysis.druggability.precompute_chosen_settings() once "
            "(minutes), or pass settings explicitly")
    return dict(stored["settings"]) if stored["settings"] else None


def detect_and_rank(structure: Structure,
                    settings: Mapping[str, float] | None = None
                    ) -> list[DruggabilityScore]:
    """Detect at the benchmark-chosen settings and rank by score.

    ``settings`` overrides the chosen ones (and is what is recorded). With none
    given, the stored choice is read (``RuntimeError`` if it is absent or
    stale -- the scan is never run implicitly). If the scan found no
    recovering setting the registry defaults are used and ``settings_declared``
    is 0 on every score.
    """
    settings = dict(settings) if settings else (chosen_detection_settings() or {})
    pockets = find_pockets(structure, **{"max_pockets": int(_P.value(
        "calibration.max_pockets_reported")), **settings})
    return rank_pockets(pockets, structure, settings)


# --------------------------------------------------------------------------
# Known-answer cases
# --------------------------------------------------------------------------

def calibration() -> dict:
    """The analytic cases the scorer is held to, and what each returned.

    Cases are *constructed*, so their answers do not come from this scorer: a
    fully enclosed spherical cavity, a convex surface patch under the same
    spheres, and the degenerate pockets that must be refused. Imported lazily
    from the test builders is avoided; they live in :mod:`druggability_cases`.
    """
    from .druggability_cases import (CASE_RADIUS, analytic_cavity,
                                     analytic_surface_patch)

    out: dict[str, object] = {}
    for name, builder in (("cavity", analytic_cavity),
                          ("patch", analytic_surface_patch)):
        s = druggability_score(*builder(CASE_RADIUS))
        out[name] = {"score": s.score, "enclosure": s.enclosure,
                     "volume": s.volume, "components": dict(s.components)}
    refused = {}
    for name, pocket in (("no_spheres", Pocket(1, np.zeros((0, 3)), np.zeros(0))),
                         ("no_lining", Pocket(1, np.zeros((1, 3)), np.array([3.5])))):
        try:
            druggability_score(pocket, None)
            refused[name] = False
        except ValueError:
            refused[name] = True
    out["refused"] = refused
    return out
