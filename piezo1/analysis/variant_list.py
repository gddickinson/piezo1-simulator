"""A pasted or loaded mutation list, read into positions or refused by name.

A reader arrives holding a list — from a cohort, a paper's supplement, a
screen — and wants to know where those residues are on the channel. The list
is never clean. It mixes ``R2456H`` with ``p.Arg2456His``, carries deletions
that have no single position, and carries numbers past the end of the protein
because somebody pasted a nucleotide coordinate into a protein column.

**Nothing is dropped silently.** Every token comes back either as a
:class:`VariantQuery` with a residue number and the numbering it was read in,
or as an :class:`Unplaceable` carrying the reason in the words a reader can
act on. A list of 12 that reports 9 placements and says nothing about the
other 3 is the failure this module exists to prevent: the reader cannot tell
a variant that is absent from one that was thrown away.

The one-letter form is parsed by :func:`piezo1.io.residue_table.parse_identifier`,
the same function that reads a variant out of a spreadsheet cell, so a list
typed into the box and the same list saved as CSV are read by identical rules.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..io.residue_table import parse_identifier, read_residue_table

__all__ = ["VariantQuery", "Unplaceable", "parse_variants",
           "variants_from_table", "read_variant_file", "reference_length",
           "THREE_LETTER"]

#: Three-letter amino-acid codes, so ``Arg2456His`` can be told from a word.
THREE_LETTER = ("ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS",
                "ILE", "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP",
                "TYR", "VAL", "SEC", "PYL", "TER", "XAA")

#: Separators a pasted list uses. Newlines, commas, semicolons, tabs and
#: spaces all appear in real lists, often in the same one.
_SPLIT = re.compile(r"[\s,;]+")

#: ``p.Arg2456His``, ``Arg2456Ter``, ``Arg2456=`` — HGVS in three-letter form.
_HGVS3 = re.compile(r"^(?:p\.)?([A-Za-z]{3})(\d{1,6})([A-Za-z]{3}|=)?$")

#: What makes a token something other than one residue changing to another.
_NOT_A_SUBSTITUTION = (
    ("del", "a deletion removes residues rather than replacing one, so it has "
            "no single position to place on the structure"),
    ("dup", "a duplication adds residues rather than replacing one, so it has "
            "no single position to place on the structure"),
    ("ins", "an insertion adds residues between two positions rather than "
            "replacing one"),
    ("fs", "a frameshift changes every residue downstream, so no one position "
           "carries it"),
    ("ext", "a stop-loss extension adds residues past the end of the chain"),
    ("_", "a range (two positions joined by an underscore) is not one residue"),
    ("*", "a stop codon removes the rest of the chain rather than replacing "
          "one residue"),
)


@dataclass(frozen=True)
class VariantQuery:
    """One residue the list names, and the numbering it was read in."""

    text: str
    residue: int
    wild_type: str = ""
    mutant: str = ""
    numbering: str = "human"


@dataclass(frozen=True)
class Unplaceable:
    """One token the list names that has no position, and why."""

    text: str
    reason: str
    numbering: str = "human"


def reference_length(numbering: str) -> int | None:
    """How long the reference chain for ``numbering`` is, or ``None``.

    Human PIEZO1 is 2521 residues and mouse Piezo1 is 2547; the lengths come
    from the UniProt resources rather than from a number written here, because
    the offset between the two is not constant and this project has a standing
    rule against any code that pretends it is.
    """
    from ..core.sequence import human_sequence, mouse_sequence

    if numbering == "human":
        return len(human_sequence())
    if numbering == "mouse":
        return len(mouse_sequence())
    return None


def _classify(token: str, numbering: str, length: int | None):
    """One token as a query or an unplaceable. Never None."""
    bare = token.strip().strip("()[]")
    if bare.lower().startswith("p."):
        bare = bare[2:]

    hgvs = _HGVS3.match(bare)
    if hgvs is not None and hgvs.group(1).upper() in THREE_LETTER:
        from ..core.structure import AA3TO1
        one = AA3TO1.get(hgvs.group(1).upper(), "")
        new = AA3TO1.get((hgvs.group(3) or "").upper(), "") or "<new residue>"
        return Unplaceable(
            token, f"written in three-letter HGVS; this viewer reads the "
                   f"one-letter form, so write it as "
                   f"{one or hgvs.group(1).upper()}{hgvs.group(2)}{new} and "
                   f"the position will be placed", numbering)

    lowered = bare.lower()
    for marker, reason in _NOT_A_SUBSTITUTION:
        if marker in lowered:
            return Unplaceable(token, reason, numbering)

    read = parse_identifier(bare)
    if read is None:
        return Unplaceable(
            token, "not a residue number (2456) and not a one-letter "
                   "substitution (R2456H), so there is no position to read "
                   "out of it", numbering)

    number, wild_type, mutant = read
    leading = bare[:1].isalpha()
    trailing = bare[-1:].isalpha()
    if leading and not wild_type:
        return Unplaceable(
            token, f"“{bare[:1]}” is not a one-letter amino-acid code, so what "
                   f"the list says is at {number} cannot be checked against "
                   f"the coordinates", numbering)
    if trailing and not mutant:
        return Unplaceable(
            token, f"“{bare[-1:]}” is not a one-letter amino-acid code, so "
                   f"this is not a substitution of one residue for another",
            numbering)
    if length is not None and number > length:
        return Unplaceable(
            token, f"residue {number} is past the end of the chain — "
                   f"{numbering} PIEZO1 is {length} residues long, so this is "
                   f"a different numbering or a nucleotide coordinate",
            numbering)
    return VariantQuery(text=token, residue=number, wild_type=wild_type,
                        mutant=mutant, numbering=numbering)


def parse_variants(text: str, numbering: str = "human"
                   ) -> tuple[list[VariantQuery], list[Unplaceable]]:
    """Read a pasted list. Returns the placeable queries and the rest."""
    length = reference_length(numbering)
    queries: list[VariantQuery] = []
    refused: list[Unplaceable] = []
    for token in _SPLIT.split(str(text).strip()):
        if not token:
            continue
        outcome = _classify(token, numbering, length)
        (queries if isinstance(outcome, VariantQuery) else refused).append(
            outcome)
    return queries, refused


def variants_from_table(table, numbering: str = "human"
                        ) -> tuple[list[VariantQuery], list[Unplaceable]]:
    """The same, from a :class:`~piezo1.io.residue_table.ResidueTable`.

    The table reader has already turned each residue cell into a number and
    the letters beside it, and has already counted the rows it could not read.
    Those rows come back here as unplaceables naming their line, because a
    file whose 40th row is blank should say so rather than report 39 of 40
    without comment.
    """
    length = reference_length(numbering)
    queries: list[VariantQuery] = []
    for residue in table.residues:
        wild_type = table.claimed_letters.get(residue, "")
        mutant = table.claimed_mutants.get(residue, "")
        if length is not None and residue > length:
            continue
        queries.append(VariantQuery(
            text=f"{wild_type}{residue}{mutant}",
            residue=residue, wild_type=wild_type, mutant=mutant,
            numbering=numbering))

    refused = [
        Unplaceable(f"{table.path.name} line {line}",
                    "the residue column held nothing that reads as a residue "
                    "number or a one-letter substitution", numbering)
        for line in table.unreadable_rows]
    refused += [
        Unplaceable(f"{wt}{residue}",
                    f"residue {residue} is past the end of the chain — "
                    f"{numbering} PIEZO1 is {length} residues long",
                    numbering)
        for residue in table.residues
        if length is not None and residue > length
        for wt in (table.claimed_letters.get(residue, ""),)]
    return queries, refused


def read_variant_file(path, numbering: str = "human"
                      ) -> tuple[list[VariantQuery], list[Unplaceable]]:
    """Read a CSV, TSV or Excel variant list through the shared table reader."""
    return variants_from_table(read_residue_table(path), numbering)
