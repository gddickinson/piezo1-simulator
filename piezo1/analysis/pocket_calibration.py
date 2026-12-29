"""Does the cavity detector find a binding site where one is known to be?

``find_pockets`` was built to rank cavities on PIEZO1, and nobody had asked it
the prior question: given a protein whose drug-sized site is *known*, does it
return that site, at that size? On PIEZO1 at registry defaults it returns 30
objects of 3128-7168 A^3 with 19-58 lining residues, none drug-sized -- grooves,
not sites. A druggability score built over such objects would rank surface
topology, and would still pass its own calibration, because an enclosed cavity
and a shallow patch separate on enclosure whatever their size. So the
*detector* is calibrated here, against an answer this project cannot influence.

The benchmark is deposited protein-ligand complexes, **none of them a PIEZO**.
The ligand is HETATM, which ``find_pockets`` already excludes, so the detector
never sees the atoms it is judged against:

* **1HSG, MK1 (indinavir).** HIV-1 protease, the classic soluble drug target.
  The inhibitor fills the tunnel between the two flaps: an unambiguous,
  buried, drug-sized site (45 heavy atoms).
* **3PTB, BEN (benzamidine).** Trypsin's S1 specificity pocket: a small
  fragment in a deep, well-defined pocket, so it tests the low end of the
  size range that 1HSG does not.
* **4EIY, ZMA (ZM241385).** The human adenosine A2A receptor, a **membrane
  protein** with a bound drug-like antagonist. Chosen because PIEZO1 is
  embedded in lipid and a burial filter behaves differently where the protein
  is surrounded by lipid rather than water; a soluble-only calibration would
  not transfer.
* **2RH1, CAU (carazolol).** The beta-2 adrenergic receptor, a second membrane
  protein with a drug-like ligand, so one GPCR does not carry the claim.

Four, not the two or three asked for: a second membrane entry was cheap and
the first membrane result needed a replicate to be believed. ``find_pockets``
runs on the protein only, so the lipids, detergents and cholesterol that the
GPCR files also carry as HETATM are ignored along with the ligand -- the same
treatment PIEZO1's resolved lipids get.

What is measured is stated plainly: **overlap** is the fraction of the ligand's
heavy atoms inside any alpha sphere of a pocket, and a pocket only counts as
recovering the site when it also has the right rank and a volume inside the
drug-sized band. Overlap alone is not recovery: a 5000 A^3 blob swallows
indinavir trivially, and the scan shows the default settings do exactly that.

**Read the band conditionally.** The recovering settings are selected so the
true site lands inside the band, and the clustering that achieves that
(``cluster_distance`` 1.5-1.75) also puts nearly every *other* pocket inside
it, so at those settings the band does not separate a site from a patch -- and
the PIEZO1 median volume there is a property of that clustering distance, not an
independent cavity size. At the registry default the band does work, but only
against percolated blobs (:func:`band_discrimination` computes both).

Every threshold and every scan axis is a registered parameter
(``calibration.*``). The scan is a grid, not a search, and the settings used
for PIEZO1 are chosen by a rule fixed before the PIEZO1 numbers were looked at
(:func:`chosen_settings`): the recovering setting closest to the registry
defaults. Nothing here tunes the detector towards a PIEZO1 result.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Mapping, Sequence

import numpy as np
from scipy.spatial import cKDTree

from ..config import REF_DIR, STRUCTURE_DIR
from ..core.structure import ELEMENT_RADII, Structure
from ..io.fetch import fetch_pdb
from ..parameters import PARAMETERS as _P
from .pockets import Pocket, _monte_carlo_volume, find_pockets

__all__ = ["BENCHMARK", "SCAN_AXES", "DetectorCalibration", "ligand_overlap",
           "calibrate_detector", "settings_scan", "default_grid", "recovering_settings",
           "chosen_settings", "band_discrimination", "piezo1_pocket_sizes"]

#: (PDB id, ligand chem-comp id). See the module docstring for why each.
BENCHMARK: tuple[tuple[str, str], ...] = (
    ("1HSG", "MK1"),     # HIV-1 protease + indinavir, soluble
    ("3PTB", "BEN"),     # trypsin + benzamidine, soluble fragment
    ("4EIY", "ZMA"),     # adenosine A2A receptor + ZM241385, membrane
    ("2RH1", "CAU"),     # beta-2 adrenergic receptor + carazolol, membrane
)

#: Detector settings the scan varies; their grids are registered as
#: ``calibration.scan_<name>_{lo,hi,n}`` and read in :func:`default_grid`.
SCAN_AXES = ("r_max", "min_neighbours", "cluster_distance")

#: Hydrogen and deuterium are not heavy atoms.
_HYDROGEN = ("H", "D")


@dataclass
class DetectorCalibration:
    """One detector run judged against one bound ligand."""

    entry: str
    ligand: str
    recovered: bool
    rank: int | None              # of the best-overlapping pocket
    volume: float | None          # that pocket's union volume, A^3
    ligand_volume: float          # van der Waals union volume, A^3
    overlap: float                # best pocket's ligand-atom coverage
    settings: dict = field(default_factory=dict)
    n_pockets: int = 0
    reason: str = ""              # why not, when not

    @property
    def volume_ratio(self) -> float | None:
        """Pocket volume over ligand volume; a measure of how loose the site is."""
        if self.volume is None or self.ligand_volume <= 0:
            return None
        return self.volume / self.ligand_volume


def benchmark_dir():
    """Where benchmark complexes are cached, apart from the PIEZO catalogue.

    Kept out of ``STRUCTURE_DIR`` because tests and the registry glob that
    directory and a trypsin complex is not a catalogued PIEZO entry.
    """
    return REF_DIR / "benchmark"


def _load(entry: str) -> Structure:
    """A catalogued entry if present, else the benchmark cache, else fetched."""
    entry = entry.upper()
    for folder in (STRUCTURE_DIR, benchmark_dir()):
        path = folder / f"{entry}.cif"
        if path.exists():
            return Structure.from_file(path)
    benchmark_dir().mkdir(parents=True, exist_ok=True)
    got = fetch_pdb(entry, dest_dir=benchmark_dir())
    if got.error:
        raise RuntimeError(f"could not fetch {entry}: {got.error}")
    return Structure.from_file(got.path)


def _ligand_atoms(structure: Structure, ligand: str) -> tuple[np.ndarray, np.ndarray]:
    """Heavy-atom coordinates and vdW radii of the *first* copy of a ligand.

    One copy, because a file with several (dimers, crystal contacts) would
    otherwise be scored against sites in different places at once.
    """
    mask = (structure.hetero & (structure.res_name == ligand)
            & ~np.isin(structure.element, _HYDROGEN))
    if not mask.any():
        raise ValueError(f"{structure.name}: no heavy atoms for ligand {ligand!r}")
    idx = np.flatnonzero(mask)
    keys = list(zip(structure.chain[idx].tolist(), structure.res_seq[idx].tolist()))
    first = sorted(set(keys))[0]
    idx = np.array([i for i, k in zip(idx, keys) if k == first])
    radii = np.array([ELEMENT_RADII.get(str(e), ELEMENT_RADII["C"])
                      for e in structure.element[idx]])
    return structure.xyz[idx].astype(np.float64), radii


def ligand_overlap(pocket: Pocket, ligand_xyz: np.ndarray) -> float:
    """Fraction of ligand atoms inside any alpha sphere of ``pocket``.

    Pure geometry, so it can be checked against configurations whose answer is
    known by construction.
    """
    ligand_xyz = np.asarray(ligand_xyz, dtype=np.float64)
    if len(ligand_xyz) == 0 or pocket.n_spheres == 0:
        return 0.0
    dist, nearest = cKDTree(pocket.centers).query(ligand_xyz)
    return float((dist <= pocket.radii[nearest]).mean())


def default_grid() -> dict[str, list[float]]:
    """The registered scan axes, evenly spaced, each including its endpoints.

    The keys are written out in full (not assembled from a prefix) so that a
    parameter can be traced to the line that reads it.
    """
    def line(lo, hi, n):
        return [float(v) for v in np.linspace(lo, hi, int(n))]
    return {
        "r_max": line(_P.value("calibration.scan_r_max_lo"),
                      _P.value("calibration.scan_r_max_hi"),
                      _P.value("calibration.scan_r_max_n")),
        "min_neighbours": line(_P.value("calibration.scan_min_neighbours_lo"),
                               _P.value("calibration.scan_min_neighbours_hi"),
                               _P.value("calibration.scan_min_neighbours_n")),
        "cluster_distance": line(
            _P.value("calibration.scan_cluster_distance_lo"),
            _P.value("calibration.scan_cluster_distance_hi"),
            _P.value("calibration.scan_cluster_distance_n")),
    }


def calibrate_detector(entry: str, ligand: str, *,
                       structure: Structure | None = None,
                       **settings) -> DetectorCalibration:
    """Run the detector with the ligand excluded and judge it against the ligand.

    ``settings`` go straight to :func:`find_pockets` (``r_min``, ``r_max``,
    ``min_neighbours``, ``cluster_distance`` ...); anything unspecified takes
    the registry value. The pocket with the greatest overlap is the candidate;
    the site counts as **recovered** only if that overlap reaches
    ``calibration.min_overlap``, its rank is within ``calibration.max_rank``,
    and its volume lies in the drug-sized band -- so a blob cannot pass by
    being large. A run with no pockets, or with settings that cannot detect
    anything, is reported as not recovered, with the reason.
    """
    structure = structure if structure is not None else _load(entry)
    xyz, radii = _ligand_atoms(structure, ligand)
    ligand_volume = _monte_carlo_volume(xyz, radii)
    try:
        # one pocket set for recovery and for every size count: the same cap
        pockets = find_pockets(structure, **{"max_pockets": int(_P.value(
            "calibration.max_pockets_reported")), **settings})
    except ValueError as exc:          # e.g. no alpha spheres to cluster
        pockets, why = [], str(exc)
    else:
        why = "the detector returned no pockets" if not pockets else ""
    if not pockets:
        return DetectorCalibration(entry, ligand, False, None, None,
                                   ligand_volume, 0.0, dict(settings), 0, why)

    overlaps = [ligand_overlap(p, xyz) for p in pockets]
    best = int(np.argmax(overlaps))
    pocket, overlap = pockets[best], overlaps[best]
    problems = []
    if overlap < _P.value("calibration.min_overlap"):
        problems.append(f"overlap {overlap:.2f} below "
                        f"{_P.value('calibration.min_overlap'):.2f}")
    if pocket.index > int(_P.value("calibration.max_rank")):
        problems.append(f"rank {pocket.index} beyond "
                        f"{int(_P.value('calibration.max_rank'))}")
    lo, hi = (_P.value("calibration.drug_volume_min"),
              _P.value("calibration.drug_volume_max"))
    if not lo <= pocket.volume <= hi:
        problems.append(f"volume {pocket.volume:.0f} outside {lo:.0f}-{hi:.0f}")
    return DetectorCalibration(entry, ligand, not problems, pocket.index,
                               float(pocket.volume), ligand_volume, overlap,
                               dict(settings), len(pockets), "; ".join(problems))


def settings_scan(entry: str, ligand: str,
                  grid: Mapping[str, Sequence[float]] | None = None
                  ) -> list[DetectorCalibration]:
    """Calibrate over the full grid of settings (default: the registered axes).

    The structure is parsed once; every grid point is an independent run, so
    the result is a map of where the detector works rather than a search for
    one setting that does.
    """
    grid = dict(grid) if grid is not None else default_grid()
    structure = _load(entry)
    names = list(grid)
    out = []
    for values in itertools.product(*(grid[n] for n in names)):
        out.append(calibrate_detector(entry, ligand, structure=structure,
                                      **dict(zip(names, values))))
    return out


def _key(settings: Mapping[str, float]) -> tuple:
    return tuple(sorted(settings.items()))


def recovering_settings(benchmark: Sequence[tuple[str, str]] | None = None,
                        grid: Mapping[str, Sequence[float]] | None = None
                        ) -> list[dict]:
    """Settings at which **every** benchmark entry recovers its ligand site.

    The intersection, not the union: a setting that works on soluble enzymes
    and fails on a membrane protein has not been shown to work on PIEZO1.
    """
    benchmark = BENCHMARK if benchmark is None else benchmark
    per_entry = []
    for entry, ligand in benchmark:
        per_entry.append({_key(c.settings) for c in settings_scan(entry, ligand, grid)
                          if c.recovered})
    common = set.intersection(*per_entry) if per_entry else set()
    return [dict(k) for k in sorted(common)]


def chosen_settings(candidates: Sequence[Mapping[str, float]],
                    reference: Mapping[str, float] | None = None) -> dict | None:
    """The recovering setting nearest the registry defaults.

    A rule fixed in advance and independent of any PIEZO1 number: fewest and
    smallest departures from the detector as shipped, measured as the summed
    relative change per setting. Returns ``None`` when nothing recovers --
    which is itself the result, and must be reported rather than papered over.
    """
    if not candidates:
        return None
    reference = reference or {
        "r_max": _P.value("pockets.r_max"),
        "min_neighbours": _P.value("pockets.min_neighbours"),
        "cluster_distance": _P.value("pockets.cluster_distance")}

    def departure(s):
        return sum(abs(s[k] - reference[k]) / max(abs(reference[k]), 1.0)
                   for k in s)
    return dict(min(candidates, key=departure))


def band_discrimination(settings: Mapping[str, float] | None = None,
                        benchmark: Sequence[tuple[str, str]] | None = None
                        ) -> dict[str, dict]:
    """Does the drug-sized band separate a true site from the other pockets?

    Per benchmark entry, at ``settings`` (``None`` = the registry defaults):
    how many of **all** returned pockets fall inside the band, where the
    ligand-bearing pocket ranks, and its volume over the ligand's. Recovery and
    this count use the same pocket set (cap ``calibration.max_pockets_reported``).

    Read it conditionally. At settings *chosen so the true site falls inside the
    band*, fragmenting clustering also puts nearly every other pocket inside it,
    so the band cannot separate a site from a patch there. At the registry
    default it does work, but only against percolated blobs (it rejects
    indinavir's 4853 A^3 object); even then the other pockets are in-band too.
    """
    benchmark = BENCHMARK if benchmark is None else benchmark
    settings = dict(settings or {})
    lo, hi = (_P.value("calibration.drug_volume_min"),
              _P.value("calibration.drug_volume_max"))
    out = {}
    for entry, ligand in benchmark:
        structure = _load(entry)
        cal = calibrate_detector(entry, ligand, structure=structure, **settings)
        try:
            pockets = find_pockets(structure, **{"max_pockets": int(_P.value(
                "calibration.max_pockets_reported")), **settings})
        except ValueError:             # as calibrate_detector: nothing detectable
            pockets = []
        vols = np.array([p.volume for p in pockets], dtype=float)
        out[entry] = {"ligand": ligand, "n_pockets": len(pockets),
                      "n_in_band": int(((vols >= lo) & (vols <= hi)).sum()),
                      "site_rank": cal.rank, "site_volume": cal.volume,
                      "site_in_band": bool(cal.volume is not None
                                           and lo <= cal.volume <= hi),
                      "volume_ratio": cal.volume_ratio,
                      "recovered": cal.recovered, "settings": settings}
    return out


def piezo1_pocket_sizes(entries: Sequence[str],
                        settings: Mapping[str, float] | None = None
                        ) -> dict[str, dict]:
    """The cavity-volume distribution on PIEZO1 entries, at stated settings.

    ``settings=None`` means *the settings the benchmark demands*: the
    recovering settings are found first and the nearest to the defaults used.
    If none recover, the registry defaults are used and the result says so
    (``calibrated`` is False), so a number from an uncalibrated detector can
    never be mistaken for a calibrated one. The settings are recorded with the
    result either way.
    """
    calibrated = True
    note = ""
    if settings is None:
        candidates = recovering_settings()
        settings = chosen_settings(candidates)
        if settings is None:
            calibrated = False
            note = "no setting recovers every benchmark site; defaults used"
            settings = {}
        else:
            note = (f"{len(candidates)} grid settings recover every benchmark "
                    "site; the one nearest the defaults is used")
    lo, hi = (_P.value("calibration.drug_volume_min"),
              _P.value("calibration.drug_volume_max"))
    out = {}
    for entry in entries:
        structure = _load(entry)
        prot = structure.mask_protein() & ~structure.hetero
        n_res = len(set(zip(structure.chain[prot].tolist(),
                            structure.res_seq[prot].tolist())))
        pockets = find_pockets(
            structure, **{"max_pockets": int(_P.value(
                "calibration.max_pockets_reported")), **dict(settings)})
        vols = np.array([p.volume for p in pockets], dtype=float)
        lining = np.array([len(p.residues) for p in pockets], dtype=float)
        out[entry] = {
            "n_pockets": len(pockets),
            "n_residues": n_res,
            # a count means nothing without the protein it came from: a
            # detector that fragments surfaces returns many ligand-sized pieces
            "pockets_per_100_residues": 100.0 * len(pockets) / max(n_res, 1),
            "n_drug_sized": int(((vols >= lo) & (vols <= hi)).sum()),
            "drug_band": (lo, hi),
            "median_volume": float(np.median(vols)) if len(vols) else None,
            "min_volume": float(vols.min()) if len(vols) else None,
            "max_volume": float(vols.max()) if len(vols) else None,
            "volumes": [float(v) for v in vols],
            "lining_range": ((int(lining.min()), int(lining.max()))
                             if len(lining) else None),
            "settings": dict(settings),
            "calibrated": calibrated,
            "note": note,
        }
    return out
