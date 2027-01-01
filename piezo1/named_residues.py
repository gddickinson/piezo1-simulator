"""**One rule for what a part's name means**, in residue numbers.

"the beam", "the gate", "THU" each name a set of residues, and three places in
the viewer have to turn such a name into numbers: a tutorial step that
highlights a group, the glossary's *show me*, and a check that asks the reader
to click a residue of that part. Written three times, those would disagree —
and a tutorial whose highlight covered 66 residues while the check it sets
accepted a different 66 would mark a correct answer wrong.

The rule: a name matches a curated **domain** or **residue group** when it
appears anywhere in that entry's own label, case ignored, and the match is the
union of every entry it hits. "Beam" therefore covers the beam (1305–1370) and
its coiled coil (1339–1370); "THU" covers all nine repeats, which is what a
reader means by "the blade".

Qt-free, and it reads the curated annotation rather than holding a copy of it.
"""

from __future__ import annotations

__all__ = ["residues_matching"]


def residues_matching(annotations, needle: str) -> list[int]:
    """Every residue number whose domain or group label contains ``needle``.

    Sorted and without repeats, in the numbering the annotation set was
    loaded in — the caller's structure decides that, not this function.
    """
    wanted = str(needle).lower().strip()
    if not wanted:
        return []
    found: list[int] = []
    for group in getattr(annotations, "residue_groups", ()):
        if wanted in group.label.lower():
            found.extend(int(r) for r in group.residues)
    for domain in getattr(annotations, "domains", ()):
        if wanted in domain.name.lower():
            found.extend(range(int(domain.start), int(domain.end) + 1))
    return sorted(set(found))
