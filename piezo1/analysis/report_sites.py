"""Report entry for the candidate drug-site registry.

Split out of ``report.py`` along the seam ``report_tags`` uses: this one runs
an analysis that needs no structure object (``drug_sites.assess`` reads the
deposited entry itself, in four gating states) and carries the most
over-readable table the project can produce -- a ranked list of "sites".

Three things the presentation layer must not lose, each a way a ranked table
misleads:

* **The counts.** ``assess`` returns a ``CandidateList`` whose
  ``n_distinct_cavities`` is the difference between "ten leads" and "five
  cavities, one of them split by the detector". Slicing or re-sorting that
  list returns a plain ``list`` and drops the counts, so they are read once,
  *before* any slice, and stored as named fields.
* **A refusal is a result.** An entry whose numbering cannot be read returns a
  ``Refusal``, reported with its reason and no rows.
* **The ceiling.** Every row says ``site_evidence = "geometric"``. Nothing here
  states that a pocket *is* a binding site.
"""

from __future__ import annotations

import math
import re

from ..core.structure import Structure

__all__ = ["analysis_sites", "entry_of"]


def entry_of(st: Structure | None) -> str | None:
    """The deposited id behind a structure's name, or ``None``.

    A spliced model is named ``7WLT+graft`` or similar; the registry is of the
    *deposited* entry, so the suffix is dropped rather than read as an entry.
    """
    match = re.match(r"([0-9][A-Za-z0-9]{3})(?![A-Za-z0-9])",
                     getattr(st, "name", "") or "")
    return match.group(1).upper() if match else None


def _num(value):
    """A float, or ``None`` for nan -- so the payload is valid JSON."""
    if value is None:
        return None
    value = float(value)
    return None if math.isnan(value) else value


def _row(c, sel: dict | None) -> dict:
    return {
        "rank": c.rank, "pocket_index": c.pocket_index,
        "same_cavity_as": c.same_cavity_as,
        "distinct_cavity": c.same_cavity_as is None,
        "n_lining": len(c.residues), "numbering": c.numbering,
        # The numbers themselves, so a viewer can mark the lining
        # without re-running the detector. In the entry's own
        # numbering, which `numbering` names -- a consumer that mixes
        # the two lands on a real, wrong residue.
        "residues": [int(r) for r in c.residues],
        "protomers_lined": c.mechanics.n_protomers_lined,
        "volume_A3": _num(c.druggability.volume),
        "shape_score": _num(c.druggability.score),
        "shape_score_rank": c.score_rank,
        "shape_unavailable": list(c.druggability.unavailable),
        "gate_response_null_percentile": _num(c.mechanics.null_percentile),
        "gate_response_controlled_null_percentile":
            _num(c.mechanics.controlled_null_percentile),
        "state_volumes_A3": {k: _num(v) for k, v in c.state_volumes.items()},
        "constraint": _num(c.constraint),
        "piezo2_conserved": _num(c.piezo2_conserved),
        "piezo2_region": sel["region"] if sel else None,
        "annotation_overlap": list(c.annotation_overlap),
        "site_evidence": c.site_evidence,
        "not_this": c.not_this,
    }


def analysis_sites(st: Structure | None, species: str, top: int = 10,
                   **kw) -> dict:
    """Ranked candidate cavities of the loaded entry, with their controls.

    Takes about two minutes the first time (four gating states and the
    mechanics null) and is cached afterwards. Runs on the *deposited* entry
    named by the structure, never on a spliced model.
    """
    from .drug_site_selectivity import selectivity_report
    from .drug_sites import (EVIDENCE_CEILING, RANKING_BASIS, Refusal,
                             assess)

    entry = entry_of(st)
    if entry is None:
        return {"error": "no deposited entry id could be read from this "
                         "structure's name, so there is nothing to assess"}
    try:
        found = assess(entry, top=int(top))
    except FileNotFoundError as exc:
        return {"error": f"{entry} is not downloaded: {exc}"}
    except RuntimeError as exc:         # detection settings not stored
        return {"error": str(exc)}
    if isinstance(found, Refusal):
        return {"entry": entry, "refused": True, "error": found.reason,
                "evidence_ceiling": EVIDENCE_CEILING}

    # Counts are taken from the CandidateList itself, before anything slices it.
    counts = {"n_rows": len(found),
              "n_distinct_cavities": found.n_distinct_cavities,
              "n_skipped_unscored": found.n_skipped_unscored,
              "n_detected": found.n_detected}
    summary = found.summary()
    selectivity = selectivity_report(found)
    by_rank = {s["rank"]: s for s in selectivity}
    return {"entry": entry, "summary": summary, **counts,
            "evidence_ceiling": EVIDENCE_CEILING,
            "ranking_basis": RANKING_BASIS,
            "candidates": [_row(c, by_rank.get(c.rank)) for c in found],
            "selectivity": [{k: (_num(v) if isinstance(v, float) else v)
                             for k, v in s.items()} for s in selectivity],
            "refusals": ["no docking and no pose",
                         "no PIEZO structure with a bound small-molecule "
                         "modulator exists, so no site is observed",
                         "GsMTx4 is not a pocket (a membrane-partitioning "
                         "peptide)",
                         "Jedi has a shared node, not a binding site"],
            "document": "docs/DRUG_SITES.md"}
