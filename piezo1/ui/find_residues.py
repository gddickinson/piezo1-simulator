"""Finding a residue by its number, which is how people talk about this protein.

The literature names positions, not features: R2456H, the 2475-2490 gate, E2537.
Typing ``2456`` into Find anything used to return "Nothing here is called
'2456'", because the box searched feature names and a residue number is not
one — so the one identifier a PIEZO1 reader is most likely to hold was the one
the viewer could not take.

A query is read as a residue when it is a bare number, or a number with a
one-letter residue code in front of it or on either side of it: ``2456``,
``R2456``, ``R2456H``, ``2456H``. The letters are *reported*, not trusted — the
structure says which residue is at that number, and a mismatch between what the
reader typed and what the file holds is exactly what they need to be told.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["ResidueQuery", "residue_query"]

#: A residue number, optionally with the wild-type code before it and the
#: substitution after it. Bounded at four digits: human PIEZO1 is 2,521
#: residues and PEZO-1 2,442, so five digits is not a position in anything
#: this project holds.
_PATTERN = re.compile(r"^([A-Za-z])?(\d{1,4})([A-Za-z])?$")


@dataclass(frozen=True)
class ResidueQuery:
    """A residue the reader named, and what they said about it."""

    number: int
    wild_type: str = ""       # the letter typed before the number, if any
    mutant: str = ""          # the letter typed after it, if any

    @property
    def is_variant(self) -> bool:
        return bool(self.wild_type and self.mutant)

    def typed(self) -> str:
        return f"{self.wild_type}{self.number}{self.mutant}"

    def row_text(self) -> str:
        if self.is_variant:
            return (f"Residue {self.number} ▸ select it and report the "
                    f"variant {self.typed()}")
        return f"Residue {self.number} ▸ select it in the loaded structure"

    def summary(self) -> str:
        return ("Highlights this residue number in every protomer, in the "
                "numbering the loaded entry is read in, and says which "
                "residue the file holds there."
                + (f" {self.typed()} is read as a substitution: the letters "
                   f"are checked against the file, not assumed."
                   if self.is_variant else ""))


def residue_query(text: str) -> ResidueQuery | None:
    """Read ``text`` as a residue, or ``None`` if it is not one."""
    match = _PATTERN.match(text.strip())
    if match is None:
        return None
    before, digits, after = match.groups()
    number = int(digits)
    if number <= 0:
        return None
    return ResidueQuery(number=number,
                        wild_type=(before or "").upper(),
                        mutant=(after or "").upper())
