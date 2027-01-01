"""Reading a plain list of measured distances somebody else recorded.

:mod:`piezo1.io.residue_table` is the route for a table *about residues* — a
score per position, checked against the structure by residue letter. A
measured dye-to-dye distance distribution is not that: it is one number per
molecule, per burst or per frame, with no residue number to check anything
against. So it gets a reader of its own, **beside** that one and sharing its
file handling: the CSV/TSV/Excel sniffing, the delimiter guess and the numeric
parse are imported from it rather than written a second time.

What is read: the column of distances. Named by header when the header names
it (``distance``, ``r``, ``R_DA``, ``distance_nm``…), else the one numeric
column in the file, else a refusal naming the columns it found so the reader
can say which. A file that is a bare column of numbers with no header is read
as such, because that is what an exported histogram usually is.

**Units are read, never assumed.** A header saying ``nm`` converts to
Angstrom; a header saying nothing is taken as Angstrom and
:attr:`DistanceList.unit_was_stated` says so, because a nanometre distribution
read as Angstrom would sit ten times too close and still look like a
measurement.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# The file-format half of the reader next door. Imported rather than copied:
# a second CSV parser is a second set of rules about what a delimiter is.
from .residue_table import _number, _rows

__all__ = ["DistanceList", "read_distance_list", "DISTANCE_HEADERS",
           "NANOMETRE_MARKERS"]

#: Header names that mean "this column holds a distance". Lower-cased and
#: stripped of punctuation before matching, so ``R_DA (nm)`` lands here.
DISTANCE_HEADERS = ("distance", "distances", "dist", "r", "rda", "rde",
                    "distancea", "distanceangstrom", "distancenm", "rnm",
                    "ra", "separation", "fretdistance", "rmp")

#: Fragments in a column name that mean the numbers are in nanometres.
NANOMETRE_MARKERS = ("nm", "nanometre", "nanometer")


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


@dataclass
class DistanceList:
    """One reader's measured distance distribution, in Angstrom."""

    path: Path
    values: np.ndarray = field(default_factory=lambda: np.zeros(0))
    column: str = ""
    n_rows: int = 0
    #: Rows whose distance cell held no number, by line.
    unreadable_rows: tuple[int, ...] = ()
    #: True when the column name said which unit it was in.
    unit_was_stated: bool = False
    #: The unit the file was read as, after any conversion.
    unit: str = "A"
    #: True when the file had no header row and was read as bare numbers.
    headerless: bool = False

    def __len__(self) -> int:
        return int(self.values.size)

    def summary(self) -> str:
        if not len(self):
            return f"{self.path.name}: no distances read"
        units = ("the column named its unit" if self.unit_was_stated else
                 "THE COLUMN DID NOT NAME ITS UNIT, so the numbers are read "
                 "as Angstrom")
        return (f"{self.path.name}: {len(self)} distances from column "
                f"\u201c{self.column}\u201d, {self.values.min():.1f} to "
                f"{self.values.max():.1f} A, median "
                f"{float(np.median(self.values)):.1f} A \u2014 {units}"
                + (f", {len(self.unreadable_rows)} rows unreadable"
                   if self.unreadable_rows else ""))


def _pick_column(header: list[str], rows: list[list[str]]) -> int:
    """Which column holds the distances: by name, else by being the only one."""
    keys = [_key(h) for h in header]
    for wanted in DISTANCE_HEADERS:
        if wanted in keys:
            return keys.index(wanted)
    numeric = []
    for index in range(len(header)):
        cells = [r[index] for r in rows if index < len(r)]
        if cells and sum(_number(c) is not None for c in cells) >= 0.8 * len(cells):
            numeric.append(index)
    if len(numeric) == 1:
        return numeric[0]
    if not numeric:
        raise ValueError(
            "no column holds numbers: name one of them "
            + ", ".join(DISTANCE_HEADERS[:5]))
    raise ValueError(
        f"{len(numeric)} columns hold numbers ("
        + ", ".join(header[i] or f"column {i + 1}" for i in numeric)
        + "); name the distance column one of "
        + ", ".join(DISTANCE_HEADERS[:5]))


def read_distance_list(path, column: str | None = None) -> DistanceList:
    """Read a CSV, TSV or Excel file holding one column of distances.

    ``column`` names the column explicitly, which is the answer when the file
    holds several numeric ones. Values are returned in **Angstrom**; a column
    whose name says nanometres is converted and the conversion is recorded.
    """
    path = Path(path)
    header, rows = _rows(path)

    # A bare column of numbers has no header, and csv gives its first value as
    # one. Reading that as a column name would silently drop a measurement.
    headerless = all(_number(cell) is not None for cell in header) and bool(header)
    if headerless:
        rows = [list(header)] + rows
        header = [f"column {i + 1}" for i in range(len(header))]

    if not rows:
        raise ValueError(f"{path.name} has a header and no data rows")

    if column is not None:
        keys = [_key(h) for h in header]
        if _key(column) not in keys:
            raise ValueError(
                f"{path.name} has no column \u201c{column}\u201d; it has "
                + ", ".join(header))
        index = keys.index(_key(column))
    else:
        index = _pick_column(header, rows)

    values, unreadable = [], []
    for line, row in enumerate(rows, start=1 if headerless else 2):
        value = _number(row[index]) if index < len(row) else None
        if value is None:
            unreadable.append(line)
        else:
            values.append(value)
    if not values:
        raise ValueError(f"{path.name}: column \u201c{header[index]}\u201d "
                         f"holds no numbers")

    name = header[index] or f"column {index + 1}"
    key = _key(name)
    in_nm = any(marker in key for marker in NANOMETRE_MARKERS)
    stated = in_nm or "angstrom" in key or key.endswith("a")
    array = np.asarray(values, dtype=float)
    if in_nm:
        array = array * 10.0                       # nm to Angstrom
    return DistanceList(path=path, values=array, column=name, n_rows=len(rows),
                        unreadable_rows=tuple(unreadable),
                        unit_was_stated=bool(stated), unit="A",
                        headerless=headerless)
