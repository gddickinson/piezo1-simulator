"""Every headline number in the documentation, with the code that regenerates it.

The project records a lot of specific numbers — a dome radius, a mode overlap, a
half-activation tension, two null results. Those live in prose, and prose does
not fail a test suite. A parameter change, a solver rewrite or a re-fetched
structure can quietly leave the documentation asserting something the code no
longer produces, and nothing would notice.

This is the registry that notices. Each :class:`Claim` names a quantity, the
value the docs state, the tolerance, where it is written, and a callable that
recomputes it from scratch. ``python scripts/reproduce.py --verify`` runs them
and reports every drift.

**A claim is not a test.** Tests assert that the code behaves; these assert that
the *documentation is still true of the code*. The two fail for different
reasons and both are worth having.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

from .claims_structural import (  # noqa: F401  (the registry calls them)
    InputNotAvailable, _blocks, _dome_radius, _gating_overlap,
    _guo_beam_angle, _guo_blade_share, _guo_patch_interaction,
    _guo_pore_offset, _pore_bottleneck, _selectivity, _structure,
    _tm_surface, _wetting_score, _within_position_variance)

__all__ = ["Claim", "ClaimResult", "CLAIMS", "InputNotAvailable",
           "verify_claims", "claims_by_cost"]


@dataclass
class Claim:
    """One documented number and how to regenerate it."""

    key: str
    description: str
    expected: float
    tolerance: float
    unit: str
    document: str
    compute: Callable[[], float]
    #: Rough runtime: "fast" (< 2 s), "medium" (< 30 s), "slow" (minutes).
    cost: str = "fast"
    #: The published value this is compared against, where one exists.
    published: str = ""
    #: Set when the claim is a *recorded result* that must never be silently
    #: revised — a null result, or a superseded number kept for the record.
    frozen: bool = False

    def relative(self, value: float) -> float:
        scale = max(abs(self.expected), 1e-12)
        return abs(value - self.expected) / scale


@dataclass
class ClaimResult:
    claim: Claim
    value: float | None
    seconds: float
    error: str = ""
    #: Parameter overrides in force when this was computed. Non-empty means the
    #: number did not come from the documented parameter set and must not be
    #: compared with the documentation as though it had.
    parameters: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        if self.error or self.value is None:
            return False
        return abs(self.value - self.claim.expected) <= self.claim.tolerance

    @property
    def comparable(self) -> bool:
        """False when overrides mean this cannot be read as reproduction."""
        return not self.parameters

    def line(self) -> str:
        if self.error:
            return f"  SKIP {self.claim.key:28s} {self.error}"
        mark = "ok  " if self.ok else "DRIFT"
        return (f"  {mark} {self.claim.key:28s} {self.value:12.4f} "
                f"vs {self.claim.expected:10.4f} {self.claim.unit:8s} "
                f"({self.seconds:5.1f} s)")


# --------------------------------------------------------------------------
# The computations
# --------------------------------------------------------------------------

def _t50_kinetics() -> float:
    from ..physics.kinetics import GatingModel
    return float(GatingModel().half_activation())


def _membrane_tension() -> float:
    from ..physics.membrane import MembraneParameters, kt_per_nm2_to_mnm
    return kt_per_nm2_to_mnm(MembraneParameters(kappa=20.0,
                                                tension=20.0 / 14.0 ** 2).tension)


def _decay_length_recovered() -> float:
    from ..physics.membrane import MembraneParameters, solve_footprint
    params = MembraneParameters(kappa=20.0, tension=20.0 / 14.0 ** 2)
    return float(solve_footprint(10.0, 0.2, params).fitted_decay_length())


def _elastica_energy() -> float:
    from ..physics.elastica import solve_elastica
    from ..physics.membrane import MembraneParameters
    return float(solve_elastica(8.691, 1.992, MembraneParameters()).energy)


def _elastica_area() -> float:
    from ..physics.elastica import solve_elastica
    from ..physics.membrane import MembraneParameters
    return float(solve_elastica(8.691, 1.992, MembraneParameters()).excess_area)


def _linear_overestimate() -> float:
    from ..physics.elastica import compare_with_linear
    from ..physics.membrane import MembraneParameters
    return 1.0 / compare_with_linear(8.691, 1.992, MembraneParameters()).energy_ratio


def _footprint_area_change() -> float:
    """Footprint contribution to the gating area change, nonlinear, nm^2.

    The Round 28 quantity. The linear route gives 463 nm^2 for the same
    endpoints, so a change here that does not move the linear number too means
    the elastica solver has drifted rather than the geometry.
    """
    from ..physics.dome import DomeGeometrySummary, DomeModel
    closed = DomeGeometrySummary(radius_of_curvature=9.72, dome_area=493.2,
                                 projected_area=237.3)
    open_state = DomeGeometrySummary(radius_of_curvature=18.38,
                                     dome_area=816.8, projected_area=438.1)
    model = DomeModel(geometry=closed)
    return model.gating_area_change(open_state)["footprint_term_nonlinear_nm2"]


def _cds_identity() -> float:
    from ..core.sequences import compare_sequences, load_named_sequences
    seqs = {s.key: s for s in load_named_sequences()}
    if "cds_human" not in seqs:
        raise InputNotAvailable("human CDS not downloaded")
    return compare_sequences(seqs["uniprot_human"], seqs["cds_human"],
                             "positional").identity


def _recorded(path: str, *keys) -> float:
    import json

    from ..config import DERIVED_DIR
    file = DERIVED_DIR / path
    if not file.exists():
        raise InputNotAvailable(f"{path} not generated")
    node = json.loads(file.read_text())
    for key in keys:
        node = node[key]
    return float(node)


# --------------------------------------------------------------------------
# The registry
# --------------------------------------------------------------------------

def _feasibility_required_n() -> float:
    """Variants needed for 80% power at the substitution-aware predictor's effect.

    Guards docs/FEASIBILITY_ROUND47.md. Simulation-based but seeded, so the
    value is reproducible; what must not drift is the conclusion that the
    requirement is several times the reachable ceiling.
    """
    from .feasibility import assess

    return float(assess(n_simulations=200).required_n)


def _feasibility_ceiling() -> float:
    """The most directional variants this project could ever test."""
    from .feasibility import assess

    return float(assess(n_simulations=200).ceiling_n)


CLAIMS: list[Claim] = [
    Claim("feasibility.required_n",
          "Variants needed for 80% power at the recorded delta",
          134.0, 10.0, "variants", "docs/FEASIBILITY_ROUND47.md",
          _feasibility_required_n, "slow"),
    Claim("feasibility.ceiling",
          "Most directional variants that could ever be tested",
          59.0, 1.0, "variants", "docs/FEASIBILITY_ROUND47.md",
          _feasibility_ceiling, "slow"),
    Claim("dome.radius_7wlt", "Dome radius of curvature, 7WLT",
          9.72, 0.15, "nm", "docs/SCIENCE.md", _dome_radius, "medium",
          published="10.2 nm (Guo & MacKinnon 2017)"),
    Claim("anm.gating_overlap", "Lowest A-mode overlap with the transition",
          0.705, 0.05, "", "docs/SCIENCE.md", _gating_overlap, "slow"),
    Claim("kinetics.t50", "Emergent half-activation tension",
          2.71, 0.05, "mN/m", "docs/SCIENCE.md", _t50_kinetics, "fast",
          published="2.7 +- 0.1 mN/m (Lewis & Grandl 2015)"),
    Claim("membrane.tension", "Tension implied by kappa=20 kT, lambda=14 nm",
          0.420, 0.005, "mN/m", "docs/SCIENCE.md", _membrane_tension, "fast",
          published="0.42 mN/m"),
    Claim("membrane.lambda_recovered", "Decay length recovered from the solver",
          13.998, 0.05, "nm", "docs/SCIENCE.md", _decay_length_recovered,
          "fast", published="14.0 nm by construction"),
    Claim("elastica.energy", "Nonlinear footprint energy at the 7WLT geometry",
          25.27, 0.3, "kT", "docs/SCIENCE.md", _elastica_energy, "medium"),
    Claim("elastica.excess_area", "Nonlinear footprint excess area",
          178.9, 2.0, "nm^2", "docs/SCIENCE.md", _elastica_area, "medium"),
    Claim("elastica.linear_overestimate",
          "Factor by which linear theory overestimates the footprint",
          3.65, 0.06, "x", "docs/SCIENCE.md", _linear_overestimate, "medium"),
    Claim("pore.bottleneck_8yez", "Closed-state pore bottleneck",
          1.018, 0.02, "A", "docs/SCIENCE.md",
          lambda: _pore_bottleneck("8YEZ"), "medium"),
    Claim("pore.bottleneck_11zc", "Flat-state pore bottleneck",
          3.30, 0.10, "A", "docs/SCIENCE.md",
          lambda: _pore_bottleneck("11ZC"), "medium"),
    Claim("permeation.pcl_pna_neutral",
          "P_Cl/P_Na of the uncharged pore — the baseline, not a null",
          0.9169, 0.02, "", "docs/SCIENCE.md", lambda: _selectivity(None),
          "slow", published="0.14 (Coste et al. 2015, mPiezo1)"),
    Claim("permeation.pcl_pna_curated",
          "P_Cl/P_Na with the curated pore-lining charge",
          0.0231, 0.002, "", "docs/SCIENCE.md",
          lambda: _selectivity("curated"), "slow",
          published="0.14 (Coste et al. 2015, mPiezo1)"),
    Claim("hydration.score_8yez", "Rao 2019 wetting score, closed 8YEZ",
          0.620, 0.01, "", "docs/SCIENCE.md",
          lambda: _wetting_score("8YEZ"), "medium"),
    Claim("hydration.score_11zc", "Rao 2019 wetting score, flat 11ZC",
          0.00, 0.01, "", "docs/SCIENCE.md",
          lambda: _wetting_score("11ZC"), "medium"),
    Claim("dome.footprint_area_change",
          "Footprint contribution to the gating area change (nonlinear)",
          70.9, 3.0, "nm^2", "docs/SCIENCE.md", _footprint_area_change,
          "medium", published="linear route gives 463 nm^2 for the same pair"),
    Claim("substitution.within_position_variance",
          "Within-position share of the mechanical ddG variance",
          0.525, 0.03, "fraction", "docs/SCIENCE.md",
          _within_position_variance, "medium",
          published="Round 26 criterion: must exceed 0.20"),
    Claim("sequence.cds_identity",
          "Human CDS translation against UniProt Q92508",
          1.0, 1e-9, "fraction", "SESSION_LOG.md", _cds_identity, "fast"),

    # --- Guo & MacKinnon 2017, the paper the dome model comes from ---------
    Claim("guo2017.dome_area", "Idealised dome mid-plane area (Fig 7-S1)",
          397.35, 0.5, "nm^2", "docs/SCIENCE.md",
          lambda: __import__(
              "piezo1.physics.dome_idealised", fromlist=["guo2017_dome"]
          ).guo2017_dome().area,
          "fast", published="400 nm^2 (Guo & MacKinnon 2017)"),
    Claim("guo2017.projected_area", "Idealised dome projected area (Fig 7-S1)",
          276.59, 0.5, "nm^2", "docs/SCIENCE.md",
          lambda: __import__(
              "piezo1.physics.dome_idealised", fromlist=["guo2017_dome"]
          ).guo2017_dome().projected_area,
          "fast", published="280 nm^2 (Guo & MacKinnon 2017)"),
    Claim("guo2017.delta_area", "Area released on complete flattening",
          120.76, 0.5, "nm^2", "docs/SCIENCE.md",
          lambda: __import__(
              "piezo1.physics.dome_idealised", fromlist=["guo2017_dome"]
          ).guo2017_dome().excess_area,
          "fast", published="120 nm^2 (Guo & MacKinnon 2017)"),
    Claim("guo2017.bending_energy", "Helfrich bending energy of the cap",
          152.77, 1.0, "k_BT", "docs/SCIENCE.md",
          lambda: __import__(
              "piezo1.physics.dome_idealised", fromlist=["guo2017_dome"]
          ).guo2017_dome().bending_energy,
          "fast", published="~150 k_BT (Guo & MacKinnon 2017)"),
    Claim("guo2017.repeat_z", "4-TM repeat against its shuffled control",
          4.47, 0.30, "sigma", "docs/SCIENCE.md",
          lambda: __import__(
              "piezo1.analysis.hydropathy", fromlist=["repeat_periodicity"]
          ).repeat_periodicity().z,
          "fast", published="the paper infers nine 4-TM units from hydropathy"),
    Claim("guo2017.beam_angle", "Beam-to-pore-axis angle on 6B3R",
          55.79, 1.0, "degrees", "docs/SCIENCE.md", _guo_beam_angle, "medium",
          published="'about 60 degrees' (Guo & MacKinnon 2017)"),
    Claim("guo2017.blade_share",
          "Share of the trimer's non-planarity carried by the blade",
          0.737, 0.05, "fraction", "docs/SCIENCE.md", _guo_blade_share,
          "medium", published="measured here; the paper states it in words"),
    Claim("guo2017.pore_offset",
          "How much wider our pore radii are than the published HOLE ones",
          0.703, 0.06, "A", "docs/SCIENCE.md", _guo_pore_offset, "medium",
          published="0 would mean the profiler was fitted to the paper"),
    Claim("guo2017.patch_interaction",
          "Cap-to-loop charged patch interaction, screened Coulomb",
          -6.18, 0.50, "k_BT", "docs/SCIENCE.md", _guo_patch_interaction,
          "medium",
          published="Fig 4-S1 states the contacts are domain-swapped"),

    # --- recorded results, never to be silently revised --------------------
    Claim("round7.p_value", "Round 7 blind test p-value",
          0.234, 0.02, "", "docs/VALIDATION.md",
          lambda: _recorded("validation_round7.json", "primary",
                            "permutation", "p_value"),
          "fast", frozen=True),
    Claim("round7.auroc", "Round 7 AUROC",
          0.5417, 0.001, "", "docs/VALIDATION.md",
          lambda: _recorded("validation_round7.json", "primary", "auroc"),
          "fast", frozen=True),
    Claim("round22.cliffs_delta", "Round 22 primary effect size",
          -0.2105, 0.001, "", "docs/VALIDATION_ROUND22.md",
          lambda: _recorded("validation_round22.json", "primary",
                            "cliffs_delta"),
          "fast", frozen=True),
    Claim("round22.auroc", "Round 22 primary AUROC",
          0.3947, 0.001, "", "docs/VALIDATION_ROUND22.md",
          lambda: _recorded("validation_round22.json", "primary", "auroc"),
          "fast", frozen=True),
]


def claims_by_cost(max_cost: str = "slow") -> list[Claim]:
    """Claims no more expensive than ``max_cost``."""
    order = {"fast": 0, "medium": 1, "slow": 2}
    ceiling = order[max_cost]
    return [c for c in CLAIMS if order[c.cost] <= ceiling]


def verify_claims(claims: list[Claim] | None = None,
                  verbose: bool = True,
                  allow_overrides: bool = False) -> list[ClaimResult]:
    """Recompute each claim and compare with what the documentation says.

    **Refuses to run against overridden parameters.** Every documented number
    was produced with the registry at its defaults, so recomputing with a
    changed value would report drift that the user caused — and the obvious
    reading of that report would be that the code is broken. Pass
    ``allow_overrides=True`` to compare deliberately, in which case every
    result is annotated with the parameter set that produced it.
    """
    from ..parameters import PARAMETERS

    changed = PARAMETERS.overrides()
    if changed and not allow_overrides:
        raise RuntimeError(
            "cannot verify documented numbers against modified parameters — "
            + PARAMETERS.override_summary()
            + ". Reset them (piezo1.parameters.reset()) or pass "
              "allow_overrides=True to compare on purpose.")

    results = []
    for claim in (claims if claims is not None else CLAIMS):
        start = time.time()
        try:
            value = float(claim.compute())
            error = ""
        except Exception as exc:
            value, error = None, f"{type(exc).__name__}: {exc}"
        result = ClaimResult(claim, value, time.time() - start, error,
                             parameters=dict(changed))
        results.append(result)
        if verbose:
            print(result.line(), flush=True)
    return results
