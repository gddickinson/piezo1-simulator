"""What a file opened from disk is, measured rather than inherited.

A catalogued entry carries its numbering in the registry. A file opened through
``File ▸ Open structure…`` carries nothing, and until this module existed the
window answered the question by taking **the previous entry's** numbering, or
"human" when there was none. Roughly twenty places across ``piezo1.ui`` ask
``record.numbering_species if record else "human"``, so one wrong answer
annotated a whole session: 7WLT opened over 8YEZ marked the pore gate at human
2447/2450/2454 instead of its own mouse 2473/2476/2480, with nothing on screen
saying so.

The file already states the answer. :func:`piezo1.core.numbering_check.
identify_numbering` scores the file's own residue names against every committed
reference, and across the catalogue the right reference scores 1.000 and every
other below 0.25. So an opened file is **measured** here, the measurement is
shown in the status line, and a file the measurement cannot place is put to the
reader rather than guessed at.

:class:`OpenedRecord` stands in for the registry record the file does not have.
It is not a :class:`~piezo1.io.registry.StructureRecord`: ``from_file`` marks it
so the three places that used ``record is None`` to mean "an opened file" — the
completeness reload, the tutorial's structure check and the session snapshot —
still know which they are looking at.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..core.annotations import ANNOTATED_NUMBERINGS
from ..core.numbering_check import NumberingIdentity, identify_numbering

__all__ = ["OpenedRecord", "describe_identity", "numbering_choices",
           "measure_opened_file"]


@dataclass(frozen=True)
class OpenedRecord:
    """Stand-in registry record for a structure opened from disk.

    Carries only what the rest of the window reads off a record: the name, the
    numbering its residue numbers belong to, and which protein it is. Anything
    that needs a catalogued entry checks ``from_file`` instead of guessing from
    a missing attribute.
    """

    pdb: str
    numbering_species: str
    protein: str = "unknown"
    species: str = "opened from file"
    state: str = "unclassified"
    gating: str = "unknown"
    resolution: float | None = None
    title: str = ""
    #: The measurement this record's numbering came from, when there was one.
    identity: NumberingIdentity | None = None
    #: True when the reader chose the numbering because the measurement could
    #: not place the file. Reported, because a chosen numbering is not a
    #: measured one.
    chosen_by_reader: bool = False
    from_file: bool = True

    @property
    def path(self) -> Path | None:
        return None

    @property
    def available(self) -> bool:
        """Never: an opened file is not a catalogue entry that can be reloaded."""
        return False

    @property
    def is_piezo2(self) -> bool:
        return self.protein.upper() == "PIEZO2"

    @property
    def annotated(self) -> bool:
        """Whether this project holds curated annotation in this numbering."""
        return self.numbering_species in ANNOTATED_NUMBERINGS

    def label(self) -> str:
        return f"{self.pdb}  (opened file, {self.numbering_species} numbering)"


def describe_identity(identity: NumberingIdentity) -> str:
    """One line saying what the file was measured to be, with the numbers."""
    return (f"read as {identity.protein} in {identity.reference} numbering: "
            f"its residue names agree with that reference at "
            f"{identity.identity:.3f} over {identity.n_scored} residues, "
            f"next best {identity.runner_up} at "
            f"{identity.runner_up_identity:.3f}")


def numbering_choices(identity: NumberingIdentity) -> tuple[str, ...]:
    """The numberings to offer a reader, best-scoring first.

    Only the two this project holds curated annotation in, plus the refusal —
    offering a numbering with no annotation behind it would be offering a
    choice that changes nothing.
    """
    ranked = sorted(ANNOTATED_NUMBERINGS,
                    key=lambda name: identity.scores.get(name, 0.0),
                    reverse=True)
    return tuple(ranked) + ("none",)


def measure_opened_file(structure) -> tuple[str, NumberingIdentity]:
    """Measure which numbering a structure's residue numbers belong to.

    Returns the numbering the file is in — any of the committed references, so
    a worm or a PIEZO2 file is read as itself and refused by the same guards a
    catalogued one is — or ``""`` when the measurement cannot place it, which
    is the caller's cue to ask rather than guess. A splice-numbered file
    (6LQI's isoform coordinates) is a ``""`` too: it is PIEZO1 and still cannot
    be read by residue number.
    """
    identity = identify_numbering(structure)
    if identity.splice is not None or not identity.confident:
        return "", identity
    return identity.reference, identity
