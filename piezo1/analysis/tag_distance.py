"""Dye-to-dye distances a tagged channel would show, against ones measured.

For two labelled sites this computes the distribution of distances between the
two dyes, in every deposited state, and holds it against a distribution the
reader loads from their own file.

**An expected distribution from a model is not a prediction of a measurement
it was tuned against.** Nothing here is fitted to any measurement — the linker
length, the tag geometry and the dye radius are registry parameters set before
any comparison — but a reader who changes one until the overlap improves has
stopped predicting, and the overlap statistic cannot tell the difference. The
comparison is reported with what agrees *and* what does not, in Angstrom, for
that reason.

**How the expected distribution is built.** Each dye is a sphere of
``tagplan.dye_radius`` on a tether from its residue's C-alpha, reaching
``fusion.linker_residues`` x ``fusion.residue_extension`` plus
``tagplan.tag_anchor_to_dye`` — the linker fully extended, then the tag fold's
own attachment-to-ligand distance. Positions where that sphere overlaps the
channel are rejected, by the same accessible-volume construction the HaloTag
fusion model uses (:func:`piezo1.structure.fusion.accessible_volume`). The
distance distribution is then every pair of positions from the two clouds,
weighted equally.

Equal weighting is a choice and a limitation: a flexible tether does not visit
its accessible positions with equal probability, and the real distribution is
narrower and centred differently. The envelope is an **upper bound on the
spread**, in the same direction as the fully-extended reach.

**The instrument is calibrated before it is believed** (``CLAUDE.md``'s rule,
and this is a measuring instrument like any other):

* With a zero-length tether — no linker, no tag offset — the expected
  distribution must collapse onto the two C-alphas' own separation, computed
  directly from the coordinates. :func:`calibration` names the test.
* The overlap statistic must return 1.0 for a distribution against itself and
  0.0 for two that do not meet, and something between for a partial shift. A
  statistic that cannot say "no" asserts nothing.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from ..structure.fusion import accessible_volume
from ..structure.protomers import well_resolved_chains
from .f1715_coverage import NumberingRefused, locate_residue
from .site_survey import STATE_LABELS
from .tag_sites import (PLACEMENT_IS_A_MODEL, TagBody, available_states,
                        framed_entry)

__all__ = ["DyeCloud", "ExpectedDistances", "DistanceComparison",
           "dye_body", "dye_cloud", "expected_distances", "shared_histogram",
           "histogram_overlap", "compare_with_measured",
           "distances_across_states", "calibration"]


def dye_body(radius: float | None = None, anchor_to_dye: float | None = None
             ) -> TagBody:
    """The dye as the clash test sees it: a radius and a reach beyond the linker.

    The same two-number shape a tag has, because the accessible-volume solver
    reads exactly those two off whatever it is given. ``anchor_to_dye = 0`` is
    a dye conjugated to the residue with no tag in between.
    """
    return TagBody(
        radius_of_gyration=float(_P.value("tagplan.dye_radius")
                                 if radius is None else radius),
        anchor_to_centre=float(_P.value("tagplan.tag_anchor_to_dye")
                               if anchor_to_dye is None else anchor_to_dye))


@dataclass
class DyeCloud:
    """Where one dye can sit, tethered to one residue of one protomer."""

    residue: int
    chain: str
    anchor: np.ndarray
    points: np.ndarray
    reach: float
    n_before_clash: int = 0
    thinned_from: int = 0

    def __len__(self) -> int:
        return len(self.points)

    @property
    def occluded_fraction(self) -> float:
        if not self.n_before_clash:
            return float("nan")
        return 1.0 - self.thinned_from / self.n_before_clash

    def summary(self) -> str:
        return (f"{self.chain}/{self.residue}: {self.thinned_from} clash-free "
                f"positions within {self.reach:.0f} A "
                f"({self.occluded_fraction:.0%} of the reach blocked), "
                f"{len(self)} kept")


def _anchor(structure: Structure, chain: str, residue: int) -> np.ndarray:
    mask = (structure.mask_ca() & ~structure.hetero
            & (structure.chain == chain) & (structure.res_seq == residue))
    if not mask.any():
        raise ValueError(f"{structure.name}: residue {residue} has no C-alpha "
                         f"in chain {chain} — it is not modelled there")
    return structure.xyz[mask][0].astype(np.float64)


def _thin(points: np.ndarray, cap: int) -> np.ndarray:
    """Every k-th position, so the pair count stays bounded and the answer
    stays deterministic. A random subset would change between runs."""
    if len(points) <= cap:
        return points
    return points[::int(np.ceil(len(points) / cap))][:cap]


def dye_cloud(structure: Structure, residue: int, chain: str,
              dye: TagBody | None = None, linker_residues: int | None = None,
              spacing: float | None = None, cap: int | None = None) -> DyeCloud:
    """Positions a tethered dye can occupy at one residue without clashing.

    A **zero reach** — no linker and no tag offset — is handled without a
    clash test: the dye is then at the attachment point, which is the residue
    itself, and testing it against its own atoms would reject the one position
    that is by definition available. That case is what calibrates the
    instrument, so it has to be right rather than merely guarded.
    """
    dye = dye or dye_body()
    cap = int(_P.value("tagdist.max_cloud_points") if cap is None else cap)
    linker = int(_P.value("fusion.linker_residues")
                 if linker_residues is None else linker_residues)
    anchor = _anchor(structure, chain, residue)
    reach = linker * _P.value("fusion.residue_extension") + dye.anchor_to_centre
    if reach <= 0.0:
        points = anchor[None, :].copy()
        return DyeCloud(residue=int(residue), chain=str(chain), anchor=anchor,
                        points=points, reach=0.0, n_before_clash=1,
                        thinned_from=1)
    volume = accessible_volume(structure, anchor, dye,
                               linker_residues=linker, spacing=spacing)
    return DyeCloud(residue=int(residue), chain=str(chain), anchor=anchor,
                    points=_thin(volume.points, cap), reach=float(volume.reach),
                    n_before_clash=int(volume.n_before_clash),
                    thinned_from=len(volume))


@dataclass
class ExpectedDistances:
    """The modelled dye-to-dye distribution for one pair in one entry."""

    entry: str
    state: str
    values: np.ndarray                       # A, one per position pair
    anchor_separation: float                 # A, C-alpha to C-alpha
    cloud_a: DyeCloud | None = None
    cloud_b: DyeCloud | None = None
    refusal: str = ""
    meta: dict = field(default_factory=dict)

    def __len__(self) -> int:
        return int(self.values.size)

    @property
    def median(self) -> float:
        return float(np.median(self.values)) if len(self) else float("nan")

    @property
    def interval(self) -> tuple[float, float]:
        """The 5th-95th percentile of the envelope, in Angstrom."""
        if not len(self):
            return (float("nan"), float("nan"))
        return tuple(float(v) for v in np.percentile(self.values, (5.0, 95.0)))

    def summary(self) -> str:
        if self.refusal:
            return f"{self.entry} ({self.state}): {self.refusal}"
        low, high = self.interval
        return (f"{self.entry} ({self.state}): expected "
                f"{self.median:.1f} A, 5-95% {low:.1f}-{high:.1f} A, from "
                f"{len(self):,} position pairs; the two C-alphas themselves "
                f"are {self.anchor_separation:.1f} A apart")


def expected_distances(structure: Structure, residue_a: int, chain_a: str,
                       residue_b: int, chain_b: str,
                       dye: TagBody | None = None,
                       linker_residues: int | None = None,
                       spacing: float | None = None,
                       cap: int | None = None) -> ExpectedDistances:
    """Every dye-position pair's distance for two labelled sites in one entry."""
    entry = str(structure.name)
    result = ExpectedDistances(entry=entry, state=STATE_LABELS.get(entry, entry),
                               values=np.zeros(0), anchor_separation=float("nan"))
    try:
        a = dye_cloud(structure, residue_a, chain_a, dye=dye,
                      linker_residues=linker_residues, spacing=spacing, cap=cap)
        b = dye_cloud(structure, residue_b, chain_b, dye=dye,
                      linker_residues=linker_residues, spacing=spacing, cap=cap)
    except ValueError as exc:
        result.refusal = str(exc)
        return result
    result.cloud_a, result.cloud_b = a, b
    result.anchor_separation = float(np.linalg.norm(a.anchor - b.anchor))
    if not len(a) or not len(b):
        result.refusal = ("the dye has no clash-free position at "
                          + ("both sites" if not len(a) and not len(b)
                             else f"residue {a.residue if not len(a) else b.residue}")
                          + "; no distance can be expected")
        return result
    # (n_a, n_b) distances, formed in row blocks so the product of two full
    # clouds never lands in one array.
    block = max(1, int(np.ceil(len(a) / 8)))
    parts = [np.linalg.norm(a.points[i:i + block, None, :] - b.points[None, :, :],
                            axis=2).ravel()
             for i in range(0, len(a), block)]
    result.values = np.concatenate(parts) if parts else np.zeros(0)
    result.meta = {"n_pairs": int(result.values.size),
                   "reach_A": a.reach,
                   "cloud_a": a.summary(), "cloud_b": b.summary(),
                   "note": PLACEMENT_IS_A_MODEL}
    return result


# ------------------------------------------------------------- comparison


def histogram_overlap(expected, measured, bin_width: float | None = None
                      ) -> float:
    """Overlapping area of two distributions, on **one** set of bin edges.

    ``sum(min(p_i, q_i))`` over histograms normalised to unit total: 1.0 when
    the two are the same distribution, 0.0 when they share no bin. Both are
    binned on the same edges spanning both samples, because an overlap of two
    differently binned histograms is not an overlap of anything.
    """
    centres, p, q = shared_histogram(expected, measured, bin_width)
    if not centres.size:
        return float("nan")
    return float(np.minimum(p, q).sum())


def shared_histogram(expected, measured, bin_width: float | None = None):
    """Both samples binned on **one** set of edges, each summing to 1.

    Returns ``(centres, expected_fraction, measured_fraction)`` in Angstrom.
    Three empty arrays when either sample is empty: a histogram of nothing
    against something is not a comparison, and an array of zeros would be
    drawn as a measurement of nothing rather than as an absence.

    One set of edges, spanning both samples, is the whole point — the picture
    and :func:`histogram_overlap` then describe the same binning, and an
    overlap of two differently binned histograms is not an overlap of
    anything.
    """
    expected = np.asarray(expected, dtype=float).ravel()
    measured = np.asarray(measured, dtype=float).ravel()
    empty = np.zeros(0, dtype=float)
    if not expected.size or not measured.size:
        return empty, empty, empty
    width = float(_P.value("tagdist.bin_width") if bin_width is None
                  else bin_width)
    low = float(min(expected.min(), measured.min()))
    high = float(max(expected.max(), measured.max()))
    n_bins = max(1, int(np.ceil((high - low) / width)))
    edges = low + width * np.arange(n_bins + 1)
    p, _ = np.histogram(expected, bins=edges)
    q, _ = np.histogram(measured, bins=edges)
    if p.sum() == 0 or q.sum() == 0:
        return empty, empty, empty
    return (0.5 * (edges[:-1] + edges[1:]), p / p.sum(), q / q.sum())


def _ks(expected: np.ndarray, measured: np.ndarray) -> float:
    """Largest gap between the two empirical CDFs. No parameters, no bins."""
    pool = np.sort(np.concatenate([expected, measured]))
    cdf_e = np.searchsorted(np.sort(expected), pool, side="right") / expected.size
    cdf_m = np.searchsorted(np.sort(measured), pool, side="right") / measured.size
    return float(np.max(np.abs(cdf_e - cdf_m)))


@dataclass
class DistanceComparison:
    """What the expected and the measured distributions agree and disagree on."""

    entry: str
    state: str
    n_expected: int
    n_measured: int
    overlap: float
    ks_statistic: float
    expected_median: float
    measured_median: float
    expected_interval: tuple[float, float]
    measured_interval: tuple[float, float]
    measured_inside_expected: float          # fraction of measured in 5-95%

    @property
    def median_shift(self) -> float:
        """Measured minus expected median, in Angstrom. Positive = the
        measurement sits further apart than the model expects."""
        return self.measured_median - self.expected_median

    def what_agrees(self) -> str:
        return (f"{self.measured_inside_expected:.0%} of the "
                f"{self.n_measured} measured distances fall inside the "
                f"expected 5-95% interval "
                f"{self.expected_interval[0]:.1f}-"
                f"{self.expected_interval[1]:.1f} A; the histograms overlap "
                f"{self.overlap:.2f} of their area")

    @property
    def spread_difference(self) -> float:
        """Measured 5-95% width minus expected, in Angstrom. Negative means the
        model's envelope is the wider of the two, which is what an
        equally-weighted fully-extended tether is expected to give."""
        return ((self.measured_interval[1] - self.measured_interval[0])
                - (self.expected_interval[1] - self.expected_interval[0]))

    def what_does_not(self) -> str:
        difference = self.spread_difference
        width = "wider" if difference >= 0.0 else "narrower"
        return (f"the measured median is {self.measured_median:.1f} A against "
                f"{self.expected_median:.1f} A expected, a shift of "
                f"{self.median_shift:+.1f} A; the measured 5-95% spread is "
                f"{abs(difference):.1f} A {width} than the expected one "
                f"({self.measured_interval[1] - self.measured_interval[0]:.1f} A "
                f"against "
                f"{self.expected_interval[1] - self.expected_interval[0]:.1f} A), "
                f"and the largest gap between the two cumulative distributions "
                f"is {self.ks_statistic:.2f}")

    def summary(self) -> str:
        return (f"{self.entry} ({self.state}): {self.what_agrees()}. But "
                f"{self.what_does_not()}. An expected distribution from a "
                f"model is not a prediction of a measurement it was tuned "
                f"against: nothing here was fitted to these numbers, and the "
                f"overlap cannot tell you whether it was.")


def compare_with_measured(expected: ExpectedDistances, measured,
                          bin_width: float | None = None
                          ) -> DistanceComparison | None:
    """Hold one expected distribution against the reader's own distances.

    ``None`` when either side is empty — a comparison of nothing against
    something is not a zero, it is an absence, and returning 0.0 would read as
    total disagreement.
    """
    values = np.asarray(measured, dtype=float).ravel()
    values = values[np.isfinite(values)]
    if expected.refusal or not len(expected) or not values.size:
        return None
    low, high = expected.interval
    inside = float(np.mean((values >= low) & (values <= high)))
    return DistanceComparison(
        entry=expected.entry, state=expected.state, n_expected=len(expected),
        n_measured=int(values.size),
        overlap=histogram_overlap(expected.values, values, bin_width),
        ks_statistic=_ks(expected.values, values),
        expected_median=expected.median,
        measured_median=float(np.median(values)),
        expected_interval=(low, high),
        measured_interval=tuple(
            float(v) for v in np.percentile(values, (5.0, 95.0))),
        measured_inside_expected=inside)


# --------------------------------------------------------- across states


def distances_across_states(human_a: int, human_b: int, entries=None,
                            measured=None, dye: TagBody | None = None,
                            linker_residues: int | None = None,
                            spacing: float | None = None,
                            cap: int | None = None) -> dict:
    """The expected distribution in every downloaded state, and the comparison.

    The two sites are placed on **different protomers when the residue numbers
    are the same**, because a homotrimer labelled at one position carries three
    copies of it and the distance measured is between protomers. With two
    different residues both sit on the first protomer, which is the
    intra-protomer pairing; a reader wanting the cross-protomer pairing of two
    different residues has :func:`expected_distances` and the chain names.
    """
    rows, comparisons = [], []
    for entry in available_states(entries):
        try:
            structure = framed_entry(entry)
        except (FileNotFoundError, OSError) as exc:
            rows.append(ExpectedDistances(entry=entry,
                                          state=STATE_LABELS.get(entry, entry),
                                          values=np.zeros(0),
                                          anchor_separation=float("nan"),
                                          refusal=f"not downloaded ({exc})"))
            continue
        chains = well_resolved_chains(structure)
        try:
            number_a = locate_residue(structure, int(human_a))
            number_b = locate_residue(structure, int(human_b))
        except NumberingRefused as exc:
            rows.append(ExpectedDistances(entry=entry,
                                          state=STATE_LABELS.get(entry, entry),
                                          values=np.zeros(0),
                                          anchor_separation=float("nan"),
                                          refusal=str(exc)))
            continue
        if len(chains) < (2 if number_a == number_b else 1):
            rows.append(ExpectedDistances(entry=entry,
                                          state=STATE_LABELS.get(entry, entry),
                                          values=np.zeros(0),
                                          anchor_separation=float("nan"),
                                          refusal="needs two protomer chains"))
            continue
        chain_a = chains[0]
        chain_b = chains[1] if number_a == number_b else chains[0]
        result = expected_distances(structure, number_a, chain_a, number_b,
                                    chain_b, dye=dye,
                                    linker_residues=linker_residues,
                                    spacing=spacing, cap=cap)
        rows.append(result)
        if measured is not None:
            comparison = compare_with_measured(result, measured)
            if comparison is not None:
                comparisons.append(comparison)
    return {"residue_a": int(human_a), "residue_b": int(human_b),
            "expected": rows, "comparisons": comparisons,
            "note": PLACEMENT_IS_A_MODEL}


def calibration() -> dict:
    """What this instrument is checked against, for the register."""
    return {
        "zero_length_tether": "the expected distribution collapses onto the "
                              "C-alpha to C-alpha distance computed directly "
                              "from the coordinates",
        "overlap": "1.0 against itself, 0.0 against a disjoint distribution, "
                   "0.5 against one shifted by half its own width",
        "tests": "tests/test_tag_distance.py",
    }
