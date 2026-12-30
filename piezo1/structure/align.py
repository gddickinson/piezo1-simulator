"""Sequence-independent structural alignment, and the honest reading of it.

Until now this project could superpose two residue sets it was *told* were
corresponding (``superpose.kabsch``) and could align two sequences
(``analysis.homology.align_pair``), but it could not answer "is this the same
fold" without being handed the answer. That gap is why the Saotome 2018 Figure
2d walk-through reported sequence identity between the Piezo repeats rather
than the paper's structural superposition: superposing 90, 145 and 149-residue
repeats by residue index returns 15-18 Å, a number about an alignment that
does not exist.

What this adds is combinatorial extension (Shindyalov & Bourne 1998), called
through Biopython — already a declared dependency, so no new one — plus the
TM-score of Zhang & Skolnick 2004 computed over the correspondence it implies.

Three things it is not, said here because each is a way to misread the number:

- **CE's superposition, not TM-align's.** TM-align optimises the superposition
  against the score itself. This does not, so the TM-score reported is a lower
  bound on what TM-align would give for the same pair.
- **A correspondence CE stated.** The implementation returns a transform and
  its own RMSD, not the residue pairs; the pairs are recovered as mutual
  nearest neighbours within ``align.pair_cutoff``.
- **Not a homology test.** A TM-score near 0.5 is the conventional fold
  boundary, not evidence of common ancestry, and this project's own family work
  shows what percent identity does and does not say on the same pairs.

Both routes into it are honest about length: an alignment over fewer than
``align.min_pairs`` residues is refused rather than reported, because an RMSD
over twelve atoms is a fragment fit wearing a fold comparison's clothes.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..core.structure import AA3TO1, Structure
from ..parameters import PARAMETERS as _P
from .superpose import kabsch

__all__ = ["Alignment", "align_structures", "ca_frame", "tm_score"]


@dataclass(frozen=True, eq=False)
class Alignment:
    """One structural alignment, with the length it was computed over."""

    #: RMSD over the pairs CE aligned, Å — the aligner's own number.
    rmsd: float
    #: RMSD over the correspondence recovered here, Å. Reported beside CE's
    #: because the two count different pairs, and a reader comparing one with
    #: the other would otherwise be comparing two definitions.
    fit_rmsd: float
    #: Corresponding residues recovered after superposition.
    aligned: int
    #: ``aligned`` over the shorter of the two residue counts.
    coverage: float
    #: TM-score over that correspondence, normalised by the target's length.
    tm_score: float
    #: Identity over the corresponding residues, 0-1, or ``None`` when either
    #: side carries a residue name this project cannot letter.
    identity: float | None
    #: Residue numbers of the pairs, mobile and target, in order.
    mobile_residues: tuple[int, ...]
    target_residues: tuple[int, ...]
    #: Residues offered on each side, before alignment.
    mobile_length: int
    target_length: int
    #: The transform that puts the mobile structure on the target, in the
    #: form `superpose.kabsch` returns: fitted = (x - centroid) @ R.T + t.
    #: Fitted on the recovered pairs, so a caller can move a whole structure
    #: with the superposition the numbers above describe.
    rotation: np.ndarray = None  # type: ignore[assignment]
    translation: np.ndarray = None  # type: ignore[assignment]
    centroid: np.ndarray = None  # type: ignore[assignment]

    @property
    def same_fold(self) -> bool:
        """TM-score at or above the conventional 0.5 fold boundary.

        A convention from Zhang & Skolnick's own length scale, not a claim of
        homology: two folds can score above it without being related.
        """
        return self.tm_score >= 0.5

    def summary(self) -> str:
        return (f"{self.aligned} of {min(self.mobile_length, self.target_length)} "
                f"residues aligned, RMSD {self.fit_rmsd:.2f} Å, "
                f"TM-score {self.tm_score:.2f}")


def ca_frame(structure: Structure, chain: str | None = None,
             first: int | None = None, last: int | None = None
             ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """C-alpha coordinates, residue numbers and residue names for a span.

    One chain and one residue range, because a structural alignment of a
    trimer against a trimer is three overlaid answers rather than one.
    """
    mask = structure.mask_ca()
    if chain is not None:
        mask = mask & (structure.chain == chain)
    if first is not None:
        mask = mask & (structure.res_seq >= first)
    if last is not None:
        mask = mask & (structure.res_seq <= last)
    order = np.argsort(structure.res_seq[mask], kind="stable")
    return (structure.xyz[mask][order],
            structure.res_seq[mask][order],
            structure.res_name[mask][order])


def tm_score(distances: np.ndarray, length: int) -> float:
    """TM-score of a correspondence, normalised by ``length``.

    ``distances`` are the separations of the corresponding C-alphas after
    superposition; residues of the target with no partner contribute nothing,
    which is what normalising by the target's full length accomplishes.
    """
    scale = float(_P.value("align.tm_d0_scale"))
    offset = float(_P.value("align.tm_d0_offset"))
    length_offset = float(_P.value("align.tm_d0_length_offset"))
    floor = float(_P.value("align.tm_d0_floor"))
    if length <= 0:
        return 0.0
    d0 = max(scale * max(length - length_offset, 0.0) ** (1.0 / 3.0) - offset,
             floor)
    terms = 1.0 / (1.0 + (np.asarray(distances, dtype=float) / d0) ** 2)
    return float(terms.sum() / length)


def align_structures(mobile: Structure, target: Structure,
                     mobile_chain: str | None = None,
                     target_chain: str | None = None,
                     mobile_span: tuple[int, int] | None = None,
                     target_span: tuple[int, int] | None = None
                     ) -> Alignment | None:
    """Align two C-alpha traces without being told what corresponds.

    Returns ``None`` when either side is shorter than ``align.min_pairs``,
    when Biopython's CE implementation is not available, or when the alignment
    it finds falls below that floor — a refusal rather than a small number,
    because the small number would be read as a comparison.
    """
    mob_xyz, mob_seq, mob_name = ca_frame(
        mobile, mobile_chain, *(mobile_span or (None, None)))
    tgt_xyz, tgt_seq, tgt_name = ca_frame(
        target, target_chain, *(target_span or (None, None)))
    minimum = int(_P.value("align.min_pairs"))
    if len(mob_xyz) < minimum or len(tgt_xyz) < minimum:
        return None

    fitted = _superpose_ce(mob_xyz, tgt_xyz)
    if fitted is None:
        return None
    moved, rmsd = fitted

    cutoff = float(_P.value("align.pair_cutoff"))
    pairs, distances = _correspondence(moved, tgt_xyz, cutoff)
    if len(pairs) < minimum:
        return None

    identity = _identity(mob_name, tgt_name, pairs)
    rotation, translation, centroid = kabsch(
        np.array([mob_xyz[i] for i, _ in pairs], dtype=float),
        np.array([tgt_xyz[j] for _, j in pairs], dtype=float))
    refitted = (np.array([mob_xyz[i] for i, _ in pairs], dtype=float)
                - centroid) @ rotation.T + translation
    fit_rmsd = float(np.sqrt(((refitted - np.array(
        [tgt_xyz[j] for _, j in pairs], dtype=float)) ** 2
        ).sum(axis=1).mean()))
    return Alignment(
        rmsd=rmsd,
        fit_rmsd=fit_rmsd,
        aligned=len(pairs),
        coverage=len(pairs) / min(len(mob_xyz), len(tgt_xyz)),
        tm_score=tm_score(distances, len(tgt_xyz)),
        identity=identity,
        mobile_residues=tuple(int(mob_seq[i]) for i, _ in pairs),
        target_residues=tuple(int(tgt_seq[j]) for _, j in pairs),
        mobile_length=len(mob_xyz),
        target_length=len(tgt_xyz),
        rotation=rotation, translation=translation, centroid=centroid,
    )


# --------------------------------------------------------------- internals

def _superpose_ce(mobile: np.ndarray, target: np.ndarray
                  ) -> tuple[np.ndarray, float] | None:
    """CE superposition of two C-alpha traces, as (moved coordinates, RMSD).

    Biopython's ``CEAligner`` works on its entity objects, so the two traces
    are wrapped as minimal single-chain structures of C-alphas. That is also
    the whole adapter: nothing else about either structure reaches the
    aligner, and the alignment therefore depends on the backbone trace alone.
    """
    try:
        from Bio.PDB.cealign import CEAligner
    except ImportError:                                  # pragma: no cover
        return None
    aligner = CEAligner(window_size=int(_P.value("align.ce_window")),
                        max_gap=int(_P.value("align.ce_max_gap")))
    aligner.set_reference(_as_entity(target))
    moving = _as_entity(mobile)
    try:
        aligner.align(moving, transform=True)
    except Exception:                                    # pragma: no cover
        # CE refuses some pairs outright (no extendable path). A refusal is
        # the correct answer for them, not an exception out of the viewer.
        return None
    moved = np.array([atom.coord for atom in moving.get_atoms()],
                     dtype=np.float64)
    return moved, float(aligner.rms)


def _as_entity(xyz: np.ndarray):
    """A one-chain, C-alpha-only Biopython structure over ``xyz``."""
    from Bio.PDB.Atom import Atom
    from Bio.PDB.Chain import Chain
    from Bio.PDB.Model import Model
    from Bio.PDB.Residue import Residue
    from Bio.PDB.Structure import Structure as BioStructure

    structure = BioStructure("ca")
    model = Model(0)
    chain = Chain("A")
    structure.add(model)
    model.add(chain)
    for index, point in enumerate(np.asarray(xyz, dtype=np.float64), start=1):
        residue = Residue((" ", index, " "), "GLY", "")
        residue.add(Atom("CA", point, 0.0, 1.0, " ", "CA", index, "C"))
        chain.add(residue)
    return structure


def _correspondence(moved: np.ndarray, target: np.ndarray, cutoff: float
                    ) -> tuple[list[tuple[int, int]], np.ndarray]:
    """Mutual nearest C-alpha pairs within ``cutoff``, in target order.

    Mutual rather than one-directional: taking each target's nearest mobile
    residue alone lets one mobile residue stand in for several targets, which
    inflates both the count and the score.
    """
    if len(moved) == 0 or len(target) == 0:
        return [], np.zeros(0)
    separation = np.linalg.norm(moved[:, None, :] - target[None, :, :], axis=2)
    nearest_for_mobile = separation.argmin(axis=1)
    nearest_for_target = separation.argmin(axis=0)
    pairs, distances = [], []
    for j in range(len(target)):
        i = int(nearest_for_target[j])
        if int(nearest_for_mobile[i]) != j:
            continue
        if separation[i, j] > cutoff:
            continue
        pairs.append((i, j))
        distances.append(float(separation[i, j]))
    return pairs, np.asarray(distances)


def _identity(mobile_names: np.ndarray, target_names: np.ndarray,
              pairs: list[tuple[int, int]]) -> float | None:
    """Sequence identity over the corresponding residues, or ``None``.

    ``None`` rather than a guess when a residue name is not one of the twenty:
    a modified residue scored as a mismatch would quietly lower every identity
    in a structure that carries them.
    """
    letters = []
    for i, j in pairs:
        a = AA3TO1.get(str(mobile_names[i]).upper())
        b = AA3TO1.get(str(target_names[j]).upper())
        if a is None or b is None:
            return None
        letters.append(a == b)
    if not letters:
        return None
    return float(np.mean(letters))
