"""The candidate-site registry: what a bench group would read, and how far to trust it.

Joins the detector's cavities with the shape score (``druggability``), the
mechanics (``site_mechanics``), state-dependence across the four deposited
gating states (``site_survey``), evolutionary constraint
(``family_constraint``), PIEZO2 conservation (``alignment_windows``) and the
overlap with curated functional groups and resolved lipids.

**Rows are ordered by the detector's own rank, and nothing is combined.**
Task 3/5 measured that the shape scorer loses to the detector's own ordering on
all four benchmark entries and on the known Yoda1 pocket (score rank 86 of 566
against detector rank 3; best-of-nine corrected p about 0.31, consistent with
chance). Task 6 measured that three of four mechanical statistics fail a
distance control -- the gate patch falls from the 87.5th null percentile to the
65th, inside the null, and one statistic reverses sign -- while the fourth has
no controlled form and is itself distance-dependent at rho about -0.44. The
detector's own rank is therefore the only ordering in this project that has
beaten anything. The shape score and the mechanics are reported beside each row
as measured properties that did not discriminate. A weighted composite of two
statistics that each failed their control would manufacture exactly the
confident ranking this module exists to avoid, so there is none and no weight
to fit.

**Ceiling.** Every row is a *candidate site* from geometry; ``site_evidence`` is
hard-set to :data:`EVIDENCE_CEILING`. Rank 1 is not a site.

**Firewall.** This module never imports ``core.ligands`` or ``site_controls``:
the known Yoda1 pocket was recovered by a scorer that was never told where it
is, and that evidence stays uncircular. The curated overlap comes from
``core.annotations`` (functional groups) and ``pockets.ligand_contact_residues``
(lipids resolved in the coordinates).

**Absence is never zero.** A quantity that cannot be read is ``None`` (or nan
for a volume): constraint and PIEZO2 conservation are reported only when at
least ``sites.min_scored_fraction`` of the lining can be scored, and a cavity
in a state that does not model the lining is *unavailable* there, not closed.
A numbering :func:`~piezo1.core.numbering_check.piezo1_numbering` cannot read
is a :class:`Refusal`, never a default to human.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Mapping, Sequence

import numpy as np

from ..core.annotations import load_annotations
from ..core.numbering_check import piezo1_numbering
from ..core.sequence import human_to_mouse, mouse_to_human
from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from ..physics.anm import ANM
from ..structure.frame import standardise
from .drug_site_selectivity import map_lining
from .druggability import DruggabilityScore
from .f1715_coverage import NumberingRefused
from .f1715_procedure import load_entry
from .family_constraint import StructureRefusal, constraint_on_structure
from .features import _protomer_blocks
from .pockets import ligand_contact_residues
from .site_mechanics import SiteMechanics, site_mechanics
from .site_survey import STATES, StateSurvey, survey_states

__all__ = ["Candidate", "Refusal", "assess", "EVIDENCE_CEILING",
           "RANKING_BASIS", "CandidateList", "distinct_cavities", "walk_scored",
           "mean_over_scored", "paralogue_conservation",
           "state_volume", "not_this_for"]

EVIDENCE_CEILING = "geometric"

#: Stated on every row (via ``not_this``) and in the docstring above.
RANKING_BASIS = (
    "Rows are in the detector's own order, the only ordering in this project "
    "that has beaten anything. The shape score loses to it on all four "
    "benchmark entries and on the known Yoda1 pocket (rank 86 of 566 against "
    "detector rank 3, corrected p about 0.31), and three of four mechanical "
    "statistics fail a distance control (the gate patch falls from the 87.5th "
    "null percentile to the 65th) while the fourth has none and depends on "
    "distance at rho about -0.44; both are reported as properties that did "
    "not discriminate, and nothing is combined.")

_PARALOGUE = "human_piezo2"


@dataclass
class Candidate:
    rank: int                        # position in the detector's order
    pocket_index: int                # Pocket.index, 1-based
    entry: str
    residues: tuple[int, ...]        # lining, in the entry's own numbering
    numbering: str
    druggability: DruggabilityScore
    mechanics: SiteMechanics
    state_volumes: dict[str, float]  # A^3 per state; 0.0 absent, nan unavailable
    constraint: float | None
    piezo2_conserved: float | None
    #: curated functional groups and resolved-lipid contacts sharing any lining
    #: residue. A POINTER to what to read, not evidence: lipids contact much of
    #: the transmembrane region, so overlap there is generous and says nothing
    #: about a site.
    annotation_overlap: tuple[str, ...]
    site_evidence: str
    not_this: str
    score_rank: int | None = None    # the shape score's own order, for contrast
    #: rank of an earlier row holding most of this lining: the detector splits
    #: one cavity into several pockets, and they are kept (its order is the
    #: ranking) but not counted as independent candidates.
    same_cavity_as: int | None = None


class CandidateList(list):
    """The rows, plus the two counts a reader needs to interpret them.

    A plain list of ten rows reads as ten leads; ``n_distinct_cavities`` says
    how many are different cavities (the detector splits one into several
    pockets) and ``n_skipped_unscored`` how many detector pockets were passed
    over because the scorer refused them. Both are printed by :meth:`summary`.
    """

    def __init__(self, rows=(), n_skipped_unscored: int | None = None,
                 n_detected: int | None = None):
        super().__init__(rows)
        self.n_skipped_unscored = int(n_skipped_unscored or len(()))
        self.n_detected = int(n_detected or len(()))

    @property
    def n_distinct_cavities(self) -> int:
        return sum(1 for c in self if c.same_cavity_as is None)

    def summary(self) -> str:
        return (f"{len(self)} rows = {self.n_distinct_cavities} distinct "
                f"cavities (the detector splits one cavity into several "
                f"pockets); {self.n_skipped_unscored} detector pocket(s) "
                f"passed over because the scorer refused them, of "
                f"{self.n_detected} detected. Candidate sites, in the "
                "detector's order.")


@dataclass(frozen=True)
class Refusal:
    entry: str
    reason: str

    def __bool__(self) -> bool:
        return False


# --------------------------------------------------------------------------
# Quantities that may be unavailable
# --------------------------------------------------------------------------

def mean_over_scored(values: Mapping[int, float], residues: Sequence[int],
                     min_fraction: float | None = None) -> float | None:
    """Mean of the finite ``values`` over ``residues``; ``None`` when fewer than
    ``min_fraction`` of them are scored (default ``sites.min_scored_fraction``).
    A residue scored exactly 0.0 counts as scored; an absent or nan one never
    becomes a zero."""
    if min_fraction is None:
        min_fraction = _P.value("sites.min_scored_fraction")
    got = [float(values[r]) for r in residues
           if r in values and math.isfinite(float(values[r]))]
    if not residues or not got or len(got) / len(residues) < min_fraction:
        return None
    return float(np.mean(got))


def paralogue_conservation(human_residues: Sequence[int],
                           target: str = _PARALOGUE) -> float | None:
    """Fraction of ``human_residues`` carrying the same amino acid at the
    aligned position in ``target``, over the positions where the alignment is
    reliable. ``None`` when too few positions are readable: an unreliable
    window is *unread*, not *non-conserved*. The one implementation is
    :func:`drug_site_selectivity.map_lining`; this is its identity."""
    return map_lining(human_residues, target).identity


def distinct_cavities(linings: Sequence[Sequence[int]]) -> list[int | None]:
    """For each lining in order, the 1-based position of the earliest earlier
    lining holding at least ``sites.state_match_min_overlap`` of it, else None.
    Not a clustering: it only labels repeats, and removes nothing."""
    need, out = _P.value("sites.state_match_min_overlap"), []
    for i, lining in enumerate(linings):
        mine = set(lining)
        out.append(next((j + 1 for j in range(i) if mine and
                         len(mine & set(linings[j])) / len(mine) >= need), None))
    return out


def walk_scored(pockets: Sequence[Pocket], scored: set[int], top: int
                ) -> tuple[list[Pocket], int]:
    """The first ``top`` pockets (detector order) whose index is in ``scored``,
    and how many unscored ones were passed over on the way."""
    chosen, skipped = [], 0
    for p in pockets:
        if len(chosen) >= top:
            break
        if p.index in scored:
            chosen.append(p)
        else:
            skipped += 1
    return chosen, skipped


def state_volume(lining: Sequence[int], survey: StateSurvey,
                 modelled: set[int]) -> float:
    """Volume (A^3) of the cavity in ``survey`` that is this candidate, in the
    survey's numbering. ``nan`` when too little of the lining is modelled there
    to say anything; ``0.0`` when it is modelled and no pocket holds at least
    ``sites.state_match_min_overlap`` of it."""
    want = {int(r) for r in lining}
    if not want:
        return float("nan")
    if len(want & modelled) / len(want) < _P.value("sites.min_scored_fraction"):
        return float("nan")
    best, best_volume = 0, 0.0
    for p in survey.pockets:
        shared = len(want & set(p.residues))
        if shared > best:
            best, best_volume = shared, float(p.volume)
    if best / len(want) < _P.value("sites.state_match_min_overlap"):
        return 0.0
    return best_volume


# --------------------------------------------------------------------------
# The per-row caveat
# --------------------------------------------------------------------------

def not_this_for(*, unavailable: Sequence[str], n_protomers_lined: int,
                 controlled_percentile: float, constraint: float | None,
                 piezo2_conserved: float | None,
                 state_volumes: Mapping[str, float], n_lining: int,
                 same_cavity_as: int | None = None) -> str:
    """What this row must not be read as, naming what is weak about *it*.

    The first sentence is the same on every row; everything after it applies
    only where the condition holds, so two rows with different evidence read
    differently."""
    out = [f"A candidate site from geometry alone, ordered by the detector's "
           f"own rank (the only ordering here that has beaten anything); not a "
           f"binding site, and its shape score and mechanics are properties "
           f"that did not discriminate. Lining: {n_lining} residues."]
    if same_cavity_as is not None:
        out.append(f"Most of its lining is already held by the row ranked "
                   f"{same_cavity_as}: the detector split one cavity, so the two "
                   "are one candidate counted twice, not two sites.")
    if unavailable:
        out.append(f"{', '.join(unavailable)} could not be computed here "
                   "(no side chains), so its shape score rests on what remains.")
    if n_protomers_lined > 1:
        out.append(f"Its lining spans {n_protomers_lined} protomers, but the "
                   "mechanics is read from the protomer-averaged residue, so "
                   "it describes an average of identical copies, not the "
                   "interface.")
    if math.isnan(controlled_percentile):
        out.append("No distance-controlled mechanics percentile exists for it.")
    elif controlled_percentile < _P.value("sites.null_inside_percentile"):
        out.append(f"Its distance-controlled PRS leverage sits at the "
                   f"{controlled_percentile:.0f}th null percentile, inside the "
                   "size-matched null.")
    else:
        out.append(f"Its controlled PRS leverage reaches the "
                   f"{controlled_percentile:.0f}th null percentile, but that "
                   "control still leaves part of the distance-to-gate confound "
                   "and the wedge statistic has no controlled form.")
    if constraint is None:
        out.append("Evolutionary constraint could not be read over most of its "
                   "lining: a coverage hole, not a finding of low constraint.")
    if piezo2_conserved is None:
        out.append("The PIEZO2 alignment is not reliable over most of its "
                   "lining, so conservation there is unread, not low.")
    unknown = [k for k, v in state_volumes.items() if math.isnan(v)]
    absent = [k for k, v in state_volumes.items() if v == 0.0]
    if unknown:
        out.append(f"Its lining is not modelled in {', '.join(unknown)}, so "
                   "whether it exists there is unknown.")
    if absent:
        out.append(f"No matching cavity was detected in {', '.join(absent)}; "
                   "that is a statement about this detector at these settings, "
                   "not about the protein.")
    return " ".join(out)


# --------------------------------------------------------------------------
# Assembly
# --------------------------------------------------------------------------

_SURVEYS: dict[str, StateSurvey] = {}
_MODELLED: dict[str, set[int]] = {}
_MODES: dict[tuple, object] = {}
_RESULTS: dict[tuple, object] = {}


def _survey(entry: str) -> StateSurvey:
    missing = [e for e in dict.fromkeys((*STATES, entry)) if e not in _SURVEYS]
    if missing:
        for s in survey_states(missing):          # RuntimeError propagates
            _SURVEYS[s.entry] = s
    return _SURVEYS[entry]


def _modelled(entry: str) -> set[int]:
    if entry not in _MODELLED:
        s = load_entry(entry)
        keep = s.mask_protein() & ~s.hetero & s.mask_ca()
        _MODELLED[entry] = {int(r) for r in s.res_seq[keep]}
    return _MODELLED[entry]


def _modes(s: Structure):
    key = (s.name, len(s.xyz))
    if key not in _MODES:
        blocks, _ = _protomer_blocks(s)
        anm = ANM.from_trimer(blocks).build()
        modes = anm.calc_modes(n_modes=int(_P.value("sites.n_modes_mechanics")))
        anm.label_symmetry(modes)
        _MODES[key] = modes
    return _MODES[key]


def _in_state_numbering(residues: Sequence[int], numbering: str) -> list[int]:
    """The deposited states are all mouse; a human entry goes through the
    alignment map and never an offset."""
    if numbering == "mouse":
        return [int(r) for r in residues]
    out = (human_to_mouse(int(r)) for r in residues)
    return [int(m) for m in out if m is not None]


def _annotation_overlap(s: Structure, numbering: str,
                        lining: Sequence[int]) -> tuple[str, ...]:
    need, have = int(_P.value("sites.annotation_min_shared")), set(lining)
    found = [g.id for g in load_annotations(numbering).residue_groups
             if len(have & set(g.residues)) >= need]
    for name, rec in ligand_contact_residues(s).items():
        if len(have & set(rec["residues"])) >= need:
            found.append(f"lipid:{name}")
    return tuple(found)


def assess(entry: str = "7WLT", top: int = 10) -> CandidateList | Refusal:
    """The first ``top`` scored cavities of ``entry``, in the detector's order.

    A cavity the scorer refused (too few lining residues, no spheres) is
    skipped rather than shown with an invented score, and the count of those
    skipped and of distinct cavities is on the returned :class:`CandidateList`. Needs the stored
    detection settings (``RuntimeError`` otherwise, never a default). A
    numbering that cannot be read returns a :class:`Refusal`.
    """
    key = (entry, int(top), tuple(sorted(_P.overrides().items())))
    if key in _RESULTS:
        return _RESULTS[key]
    raw = load_entry(entry)
    numbering = piezo1_numbering(raw)
    if numbering is None:
        return _RESULTS.setdefault(key, Refusal(
            entry, "this entry's numbering cannot be read (a paralogue, a "
                   "non-vertebrate PIEZO or a splice numbering); scoring it "
                   "against PIEZO1's annotation would land on real, wrong "
                   "residues"))
    survey = _survey(entry)
    s, _ = standardise(raw)
    modes = _modes(s)
    track = constraint_on_structure(s)
    if isinstance(track, StructureRefusal):
        return _RESULTS.setdefault(key, Refusal(entry, track.reason))
    scores = {d.pocket_index: d for d in survey.scores}

    chosen, skipped = walk_scored(survey.pockets, set(scores), top)
    repeats = distinct_cavities([p.residues for p in chosen])
    rows: list[Candidate] = []
    for pocket, earlier in zip(chosen, repeats):
        try:
            mech = site_mechanics(s, pocket, modes)
        except NumberingRefused as exc:
            return _RESULTS.setdefault(key, Refusal(entry, str(exc)))
        lining = tuple(int(r) for r in pocket.residues)
        human = (lining if numbering == "human" else
                 tuple(h for h in (mouse_to_human(r) for r in lining)
                       if h is not None))
        state_lining = _in_state_numbering(lining, numbering)
        volumes = {st: state_volume(state_lining, _SURVEYS[st], _modelled(st))
                   for st in STATES}
        drug = scores[pocket.index]
        constraint = mean_over_scored(track.per_residue, lining)
        piezo2 = paralogue_conservation(human)
        rows.append(Candidate(
            rank=len(rows) + 1, pocket_index=pocket.index, entry=entry,
            residues=lining, numbering=numbering, druggability=drug,
            mechanics=mech, state_volumes=volumes, constraint=constraint,
            piezo2_conserved=piezo2,
            annotation_overlap=_annotation_overlap(s, numbering, lining),
            site_evidence=EVIDENCE_CEILING,
            not_this=not_this_for(
                unavailable=drug.unavailable,
                n_protomers_lined=mech.n_protomers_lined,
                controlled_percentile=mech.controlled_null_percentile,
                constraint=constraint, piezo2_conserved=piezo2,
                state_volumes=volumes, n_lining=len(lining),
                same_cavity_as=earlier),
            score_rank=survey.score_rank(pocket.index),
            same_cavity_as=earlier))
    return _RESULTS.setdefault(key, CandidateList(
        rows, n_skipped_unscored=skipped, n_detected=len(survey.pockets)))
