"""The frozen decision rule of ``docs/PREREGISTRATION_SITES.md`` §4-§5, as code.

Pure arithmetic on per-protomer volumes and contact flags -- no structure, no
detector -- so the rule can be driven on constructed inputs whose verdict is
known, and so nothing about a detection result can reach it except the numbers
it is handed. Every constant is **read from the document's RULE block** at call
time, which is why it is not in the parameter registry: a second copy of a
frozen number is a way to edit the rule without editing the document.

Order matters in two places, both stated in the document:

* the control is judged ``fail`` first (permissive contact), then
  ``uninformative`` (strict side-chain contact), and only then ``pass``;
* a verdict is supported only if every pairing within the ambiguity ratio
  supports it, taking the weakest.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

import numpy as np

from ..config import PROJECT_ROOT
from .f1715_coverage import CONFOUNDED

__all__ = ["RULE_KEYS", "DOCUMENT", "VERDICT_SUPPORTED", "VERDICT_UNTESTED",
           "VERDICT_NOT", "ProtomerVolumes", "ControlProtomer",
           "ControlOutcome", "Verdict", "load_rule", "control_outcome",
           "decide", "weakest", "verdict_name", "percolation_control"]

DOCUMENT = PROJECT_ROOT / "docs" / "PREREGISTRATION_SITES.md"
RULE_KEYS = ("min_flattened_volume_A3", "max_curved_to_flattened_ratio",
             "min_protomers", "coverage_shell_A",
             "control_max_fraction_of_f1715_change",
             "control_min_separation_A", "ambiguous_pairing_rmsd_ratio")

VERDICT_SUPPORTED = "Supported, confounded (ring unmodelled in 7WLU)"
VERDICT_UNTESTED = "Supported, confounded, specificity untested"
VERDICT_NOT = "Not supported"
_STRENGTH = {VERDICT_NOT: 0, VERDICT_UNTESTED: 1, VERDICT_SUPPORTED: 2}


def load_rule(path: Path | None = None) -> dict[str, float]:
    """The RULE block of the pre-registration. Raises if a key is missing or
    unexpected: a rule that parsed partially would be a different rule."""
    text = Path(path or DOCUMENT).read_text()
    m = re.search(r"```\nRULE\n(.*?)```", text, re.S)
    if not m:
        raise ValueError("no machine-readable RULE block")
    rule = {k: float(v) for k, v in
            re.findall(r"^(\w+) = ([\d.]+)$", m.group(1), re.M)}
    if set(rule) != set(RULE_KEYS):
        raise ValueError(f"RULE keys {sorted(rule)} != {sorted(RULE_KEYS)}")
    return rule


@dataclass
class ProtomerVolumes:
    """V(entry, protomer) for the paired protomer ``slot`` (Å^3)."""
    slot: int
    evaluable: bool
    v_curved: float
    v_flat: float
    why: str = ""                     # for a protomer that is not evaluable

    @property
    def d(self) -> float:
        return self.v_flat - self.v_curved


@dataclass
class ControlProtomer:
    """The control residue in one paired protomer, under both readings."""
    slot: int
    valid: bool                       # no pocket contacts both residues (§4 item 4)
    evaluable: bool                   # control's own shell complete in both
    v_curved: float                   # permissive reading (§1.1 step 5)
    v_flat: float
    strict_curved: bool               # a pocket has a side-chain atom of the control
    strict_flat: bool
    permissive_curved: bool           # a pocket has any heavy atom of the control
    permissive_flat: bool

    @property
    def d(self) -> float:
        return self.v_flat - self.v_curved


@dataclass
class ControlOutcome:
    state: str                        # "fail" | "uninformative" | "pass"
    median_abs_d_control: float | None
    median_d_f1715: float | None
    n_valid_evaluable: int
    strict_contact_seen: bool
    reason: str
    degenerate: bool = False          # F1715's own median d <= 0 (see control_outcome)


@dataclass
class Verdict:
    name: str
    clause1: bool
    clause2: bool
    n_evaluable: int
    n_satisfying: int
    route: str                        # why Not supported, or "supported"
    firm_null: bool                   # §6: Not supported *because no flattened cavity*
    control: ControlOutcome
    confounded: bool
    detail: dict = field(default_factory=dict)


def control_outcome(f1715: Sequence[ProtomerVolumes],
                    control: Sequence[ControlProtomer],
                    rule: dict[str, float]) -> ControlOutcome:
    """The control's three states, **in their stated order** (§4 item 4).

    ``fail`` is asked first and on the permissive reading, ``uninformative``
    second and on the strict reading, ``pass`` is what remains. Computing the
    first two independently can contradict -- a large permissive |d| with no
    strict contact -- which is exactly the case the order resolves, in favour
    of ``fail``.
    """
    usable = [c for c in control if c.valid and c.evaluable]
    n = len(usable)
    evaluable_f = [p for p in f1715 if p.evaluable]
    med_f = float(np.median([p.d for p in evaluable_f])) if evaluable_f else None
    med_c = float(np.median([abs(c.d) for c in usable])) if usable else None
    strict = any(c.strict_curved or c.strict_flat for c in usable)
    degenerate = med_f is not None and med_f <= 0

    if (med_c is not None and med_f is not None
            and med_c >= rule["control_max_fraction_of_f1715_change"] * med_f):
        return ControlOutcome("fail", med_c, med_f, n, strict,
                              "median |d_control| reaches the allowed fraction "
                              "of F1715's own median d (permissive reading)"
                              + ("; DEGENERATE: that median d is not positive, "
                                 "so the threshold is met trivially and clause 1 "
                                 "fails regardless" if degenerate else ""),
                              degenerate)
    if n < int(rule["min_protomers"]):
        return ControlOutcome("uninformative", med_c, med_f, n, strict,
                              "fewer than min_protomers valid-and-evaluable",
                              degenerate)
    if not strict:
        return ControlOutcome("uninformative", med_c, med_f, n, strict,
                              "no pocket has a side-chain atom of the control "
                              "in either entry (strict reading)", degenerate)
    return ControlOutcome("pass", med_c, med_f, n, strict,
                          "did not fail, bordered a cavity by the strict "
                          "reading, enough protomers", degenerate)


def verdict_name(clause12: bool, control_state: str, confounded: bool) -> str:
    """The §5.3 name. A supported verdict with no ``confounded`` tag has **no
    name** in the frozen document, so asking for one raises."""
    if not clause12 or control_state == "fail":
        return VERDICT_NOT
    if not confounded:
        raise ValueError("an untagged 'Supported' is unavailable (§5.3): the "
                         "flattened entry must be shown to model residue 1715's "
                         "complete side chain for it to exist, and no name for "
                         "that case is registered")
    return VERDICT_SUPPORTED if control_state == "pass" else VERDICT_UNTESTED


def decide(f1715: Sequence[ProtomerVolumes], control: Sequence[ControlProtomer],
           tag: str | None, rule: dict[str, float]) -> Verdict:
    """§5.2 applied once, for one pairing.

    ``tag`` is the output of ``f1715_coverage.confound_tag`` computed from the
    flattened entry's coordinates for the protomers the verdict rests on; it
    is an argument and not derived here, so the rule cannot be handed a tag
    that was decided from a detection result.
    """
    floor = rule["min_flattened_volume_A3"]
    ratio = rule["max_curved_to_flattened_ratio"]
    need = int(rule["min_protomers"])
    ev = [p for p in f1715 if p.evaluable]
    sat = [p for p in ev if p.v_flat >= floor and p.v_curved <= ratio * p.v_flat]
    flat_cavities = [p for p in ev if p.v_flat >= floor]
    clause1 = len(sat) >= need
    clause2 = clause1                 # matched runs are the only runs that decide
    ctrl = control_outcome(f1715, control, rule)

    if clause1:
        route = "supported" if ctrl.state != "fail" else "control_failed"
    elif len(ev) < need:
        route = "too_few_evaluable_protomers"
    elif len(flat_cavities) < need:
        route = "no_flattened_cavity"
    else:
        route = "curved_state_has_it_too"
    firm_null = (not clause1) and len(ev) >= need and len(flat_cavities) < need
    confounded = tag == CONFOUNDED
    name = verdict_name(clause1 and clause2, ctrl.state, confounded)
    return Verdict(name, clause1, clause2, len(ev), len(sat), route,
                   firm_null, ctrl, confounded,
                   {"rule": dict(rule)})


def weakest(verdicts: Sequence[Verdict]) -> Verdict:
    """§5.1: supported only if supported under every pairing within the
    ambiguity ratio; otherwise the weakest. The first of equals is returned so
    the best-RMSD pairing is reported when they agree."""
    if not verdicts:
        raise ValueError("no pairing was evaluated")
    return min(verdicts, key=lambda v: _STRENGTH[v.name])


def percolation_control(resting_on: Sequence[tuple[int, float]],
                        max_volume: float) -> dict:
    """Is the cavity a cavity, or a groove the detector percolated along?

    ``resting_on`` is ``(slot, V_flat)`` for the protomers the verdict rests on
    (clause 1 satisfied); ``max_volume`` is the **registered** upper edge of the
    drug-sized band (``calibration.drug_volume_max``), passed in so the control
    carries the number it used. At registry defaults every PIEZO1 pocket on
    7WLT is 3128-7168 A^3 with 19-58 lining residues, so a volume beyond that
    edge is read as a percolating object and **not** a site-sized cavity.

    This control is not in the frozen document: it was added by the plan's
    amendment (item 4) and can only *weaken* a result, never promote one. It
    returns ``not_applicable`` when nothing is resting on a cavity, because
    there is then nothing for it to qualify.
    """
    if not resting_on:
        return {"state": "not_applicable", "slots": [],
                "reason": "no protomer satisfies clause 1: no cavity is claimed"}
    over = [(s, v) for s, v in resting_on if v > max_volume]
    return {"state": "fail" if over else "pass",
            "slots": [s for s, _ in resting_on],
            "over_limit": over, "limit_A3": max_volume,
            "reason": ("the pocket the claim rests on exceeds the drug-sized "
                       "band: a percolating groove, not a site-sized cavity"
                       if over else "every pocket the claim rests on is within "
                       "the drug-sized band")}
