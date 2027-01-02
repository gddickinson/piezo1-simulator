"""The three fits that do not join two entries on their deposited numbers.

The default superposition pairs residue with residue by deposited number, which
is valid only inside one numbering system. These three are what the viewer
offers when that join is not available or not the question:

* ``aligned`` — pair the residues through a global alignment of the two
  reference sequences, so a mouse entry and a human one, or a PIEZO1 and a
  PIEZO2, are fitted residue against residue rather than by shape.
* ``structural`` — pair them by shape alone, told nothing about sequence.
* ``core`` — fit the pore modules and let the blades fall where they may.

They live beside :mod:`piezo1.ui.overlay_controller` rather than inside it to
keep both files inside the 500-line budget; the worker composes this mixin, and
every one of these fits is computed by an analysis or structure module rather
than implemented here.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..core.structure import Structure

__all__ = ["OverlayFitsMixin", "OverlayResult"]


@dataclass
class OverlayResult:
    """A superposed second structure and how well it fitted."""

    structure: Structure
    rotation: np.ndarray
    translation: np.ndarray
    centroid: np.ndarray
    rmsd: float
    rmsd_by_label: float
    n_common: int
    protomer_order: tuple[int, ...] = (0, 1, 2)
    per_residue: dict[int, float] = field(default_factory=dict)
    meta: dict = field(default_factory=dict)

    @property
    def reordered(self) -> bool:
        return tuple(self.protomer_order) != (0, 1, 2)

    @property
    def over(self) -> str:
        """What the RMSD was taken over, in the words every reader of it uses."""
        text = f"{self.n_common} common C-alphas"
        return (text + " in each of 3 protomers"
                if self.meta.get("copies") == 3 else text)

    def summary(self) -> str:
        # A fit reports in the words of the analysis that produced it, so the
        # status line and the result window cannot describe the same
        # superposition differently. The pore-module warning belongs to the
        # core fit alone — reading it off "is there a summary" would have put
        # it on the aligned fit too, which fits everything it pairs.
        if self.meta.get("summary"):
            if self.meta.get("mode") == "core":
                return (f"{self.meta['summary']} · fitted on the pore module "
                        f"ONLY — the blades are a MEASUREMENT, not part of "
                        f"the fit")
            return self.meta["summary"]
        text = f"{self.structure.name}: RMSD {self.rmsd:.2f} Å over {self.over}"
        if self.reordered:
            text += (f" · protomers rematched {self.protomer_order} "
                     f"(by chain label it would be {self.rmsd_by_label:.1f} Å)")
        return text


class OverlayFitsMixin:
    """The aligned, structural and core fits, for :class:`OverlayWorker`."""

    def _aligned(self) -> OverlayResult:
        """Join the two entries on an alignment of their reference sequences.

        The default mode joins them on the deposited residue numbers, which is
        only meaningful inside one numbering system; this one joins them on
        what the numbers *mean*, so a mouse entry and a human one — or a PIEZO1
        and a PIEZO2, or a worm piezo — can be fitted residue against residue
        rather than by shape alone. The pairing is
        :func:`piezo1.analysis.aligned_numbering.aligned_join`, Qt-free and
        testable without a window, and the map behind it is the one the core
        fit already uses.

        Two entries already in the same numbering are not refused here: the
        pairing is then the shared deposited numbers, which is the default
        mode's join, so switching to this mode on such a pair changes nothing
        rather than quietly fitting something else.
        """
        from ..analysis.aligned_numbering import (aligned_join,
                                                  paired_coordinates)
        from ..structure.superpose import kabsch

        join = aligned_join(
            self.reference, self.mobile,
            target_label=self.reference.name or "the reference",
            mobile_label=self.mobile.name or "the second entry")
        if not join:
            raise ValueError(join.reason)

        # All three copies, matched, as the default mode fits them. Where a
        # paired residue is missing from one copy, the first chain of each
        # alone, and the result says which it was.
        ref_blocks = self._shared_blocks(self.reference, join.target_residues())
        mob_blocks = self._shared_blocks(self.mobile, join.mobile_residues())
        if len(ref_blocks) == 3 and len(mob_blocks) == 3:
            fixed, moving, order, by_label = self._in_matched_order(
                ref_blocks, mob_blocks)
            copies = 3
        else:
            fixed, moving = paired_coordinates(self.reference, self.mobile,
                                               join)
            order, by_label, copies = (0, 1, 2), None, 1
        rotation, translation, centroid = kabsch(moving, fixed)
        fitted = (moving - centroid) @ rotation.T + translation
        value = float(np.sqrt(((fitted - fixed) ** 2).sum(axis=1).mean()))
        # Keyed by the REFERENCE's numbers, because the deviation colouring is
        # painted on the reference and the two entries number the same position
        # differently — which is the whole reason this mode exists.
        apart = np.linalg.norm(fitted - fixed, axis=1)
        deviation = {int(t): float(d) for (t, _m), d in zip(
            join.pairs, apart.reshape(copies, -1).mean(axis=0))}

        return OverlayResult(
            structure=self.mobile, rotation=rotation, translation=translation,
            centroid=centroid, rmsd=value,
            rmsd_by_label=value if by_label is None else by_label,
            n_common=join.n_pairs, protomer_order=order,
            per_residue=deviation,
            meta={"mode": "aligned", "copies": copies, "reference": self.reference.name,
                  "summary": (f"RMSD {value:.2f} Å in "
                              f"{'all 3 protomers' if copies == 3 else 'chain A'}"
                              f" · {join.summary()}"),
                  "target_numbering": join.target_numbering,
                  "mobile_numbering": join.mobile_numbering,
                  "cross_numbering": join.cross_numbering,
                  "same_residue": join.same_residue,
                  "agreement": join.agreement,
                  "map_identity": join.map_identity,
                  "renumbered": join.renumbered,
                  "offset_range": join.offset_range,
                  "max_deviation": (max(deviation.values())
                                    if deviation else 0.0)})

    def _structural(self) -> OverlayResult:
        """Fit by shape alone, with no residue numbers used anywhere.

        The other modes join the two entries on residue number, which is why
        a cross-species or cross-paralogue pair is refused before it reaches
        them, and the core mode joins them through a sequence alignment. This
        one is told nothing: combinatorial extension finds the correspondence
        from the C-alpha trace (Shindyalov & Bourne 1998), and it is reported
        with a TM-score (Zhang & Skolnick 2004) because an RMSD alone says
        nothing about how much of each chain was aligned.

        Chain A against chain A, deliberately: aligning a trimer against a
        trimer returns one correspondence spanning three copies, which reads
        as a protein-wide fit and is nothing of the kind.
        """
        from ..structure.align import align_structures

        alignment = align_structures(
            self.mobile, self.reference,
            mobile_chain=str(self.mobile.chains[0]),
            target_chain=str(self.reference.chains[0]))
        if alignment is None:
            raise ValueError(
                "no structural alignment: combinatorial extension found no "
                "path between these two C-alpha traces, or it aligned too "
                "few residues to report")
        fitted = ((self.mobile.xyz - alignment.centroid)
                  @ alignment.rotation.T + alignment.translation)
        reference_at = {}
        mask = self.reference.mask_ca() & (
            self.reference.chain == self.reference.chains[0])
        for res, xyz in zip(self.reference.res_seq[mask],
                            self.reference.xyz[mask], strict=True):
            reference_at[int(res)] = xyz
        mobile_at = {}
        mobile_mask = self.mobile.mask_ca() & (
            self.mobile.chain == self.mobile.chains[0])
        for res, xyz in zip(self.mobile.res_seq[mobile_mask],
                            fitted[mobile_mask], strict=True):
            mobile_at[int(res)] = xyz
        deviation = {}
        for mob, tgt in zip(alignment.mobile_residues,
                            alignment.target_residues, strict=True):
            if mob in mobile_at and tgt in reference_at:
                deviation[tgt] = float(
                    np.linalg.norm(mobile_at[mob] - reference_at[tgt]))
        return OverlayResult(
            structure=self.mobile, rotation=alignment.rotation,
            translation=alignment.translation, centroid=alignment.centroid,
            rmsd=alignment.fit_rmsd, rmsd_by_label=alignment.rmsd,
            n_common=alignment.aligned,
            per_residue=deviation,
            meta={"mode": "structural", "reference": self.reference.name,
                  "tm_score": alignment.tm_score,
                  "coverage": alignment.coverage,
                  "identity": alignment.identity,
                  "ce_rmsd": alignment.rmsd,
                  "mobile_length": alignment.mobile_length,
                  "target_length": alignment.target_length,
                  "max_deviation": (max(deviation.values())
                                    if deviation else 0.0)})

    def _core_only(self) -> OverlayResult:
        """Fit on the pore module alone, and let the blades fall where they may.

        The other two modes fit on everything shared, which answers "how
        different are these two". This answers a different question — *given
        that the pore modules are on top of each other, where do the blades
        land* — and it is the one the family work rests on: an AlphaFold
        monomer splays 7-9x from an experimental structure of its own protein,
        while experimental cross-paralogue pairs splay 0.8-2.5x.

        The fit is :func:`piezo1.analysis.core_periphery.core_fit`, not a
        second implementation of it, so what is drawn is the superposition the
        Core-and-periphery result window describes — down to the correspondence,
        which is a real global alignment when the two are different proteins.
        """
        from ..analysis.core_periphery import Refusal, core_fit

        fit = core_fit(self.mobile, self.reference,
                       self.mobile.name or "overlay",
                       self.reference.name or "reference")
        if isinstance(fit, Refusal):
            raise ValueError(fit.reason)
        comparison = fit.comparison
        return OverlayResult(
            structure=self.mobile, rotation=fit.rotation,
            translation=fit.translation, centroid=fit.centroid,
            rmsd=comparison.core_rmsd, rmsd_by_label=comparison.core_rmsd,
            n_common=comparison.n_core,
            # Keyed by the REFERENCE's residue numbers, because the deviation
            # colouring is painted on the reference — and across paralogues the
            # two entries number the same position differently.
            per_residue=fit.deviation_target,
            meta={"mode": "core", "reference": self.reference.name,
                  "summary": comparison.summary(),
                  "splay_ratio": comparison.splay_ratio,
                  "n_periphery": comparison.n_periphery,
                  "periphery_rmsd": comparison.periphery_rmsd,
                  "cross_paralogue": comparison.cross_paralogue,
                  "correspondence": comparison.note,
                  "max_deviation": (max(fit.deviation_target.values())
                                    if fit.deviation_target else 0.0)})
