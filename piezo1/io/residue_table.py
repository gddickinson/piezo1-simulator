"""Reading a table of residue numbers and values that somebody else measured.

This is the route for a reader's **own** data: a conservation score per residue,
a mutagenesis result, a per-residue energy, a count of variants from a patient
cohort. The viewer could already colour a model by six things it computes
itself and by nothing anybody brought to it.

A table is read by measurement, not by instruction. The residue column is found
by header name and, failing that, by being the only column of plausible residue
numbers; the value columns are the numeric ones that are not it. Whatever the
file says a residue *is* — a ``wt`` column, or ``R2456`` written into the
residue cell — is **checked against the structure and reported**, never
believed: a table in human numbering read onto a mouse entry is the exact
mistake this project already made once inside its own code, and a table is read
by residue number in precisely the same way.

No Qt here, and no structure either for the reading half: the reader is a file
format, and
:func:`check_against` is the only part that needs coordinates. That split is
what lets the command line and the tests use it.

.xlsx needs ``openpyxl``. It is not in this project's environment, so an .xlsx
is refused with the one-line instruction to save it as CSV rather than with an
ImportError, and the refusal says which package would lift the limitation.
"""

from __future__ import annotations

import csv
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

__all__ = ["ResidueTable", "TableCheck", "read_residue_table", "check_against",
           "parse_identifier", "RESIDUE_HEADERS", "LETTER_HEADERS"]

#: Header names that mean "this column holds a residue number". Lower-cased and
#: stripped of punctuation before matching, so ``Residue #`` and ``res_seq``
#: both land here.
RESIDUE_HEADERS = ("residue", "residuenumber", "resnumber", "resseq", "resid",
                   "res", "position", "pos", "site", "number", "aaposition",
                   "aapos", "codon", "variant", "mutation", "substitution")

#: Header names that mean "this column holds the residue's own letter".
LETTER_HEADERS = ("wt", "wildtype", "wtaa", "ref", "refaa", "aa", "aminoacid",
                  "residueletter", "letter", "from")

#: A residue identifier written as one string: ``2456``, ``R2456``, ``R2456H``,
#: ``p.Arg2456His`` is **not** matched — three-letter HGVS is a different
#: format and guessing at it would be guessing at the numbering too.
_ID = re.compile(r"^([A-Za-z])?(\d{1,5})([A-Za-z])?$")

#: One-letter codes, so a letter column can be told from a category column.
_LETTERS = set("ACDEFGHIKLMNPQRSTVWY")


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


@dataclass
class ResidueTable:
    """One reader's table: residue numbers, named value columns, what it claims."""

    path: Path
    #: Column name -> {residue number: value}. Every numeric column that is not
    #: the residue column, so the reader chooses which to paint without the
    #: file being read twice.
    columns: dict[str, dict[int, float]] = field(default_factory=dict)
    #: Residue number -> the one-letter code the file claims is there.
    claimed_letters: dict[int, str] = field(default_factory=dict)
    #: Residue number -> the substitution the file names, for a variant list.
    claimed_mutants: dict[int, str] = field(default_factory=dict)
    residue_column: str = ""
    n_rows: int = 0
    #: Rows that carried no readable residue number, with their line numbers.
    unreadable_rows: tuple[int, ...] = ()
    #: Residue numbers the file lists more than once, which a colouring has to
    #: resolve: the last value wins and the reader is told how many.
    repeated: tuple[int, ...] = ()

    @property
    def residues(self) -> tuple[int, ...]:
        first = next(iter(self.columns.values()), {})
        return tuple(sorted(first))

    @property
    def value_columns(self) -> tuple[str, ...]:
        return tuple(self.columns)

    def summary(self) -> str:
        return (f"{self.path.name}: {self.n_rows} rows, "
                f"{len(self.residues)} distinct residue numbers from column "
                f"“{self.residue_column}”, "
                f"{len(self.value_columns)} value column"
                f"{'s' if len(self.value_columns) != 1 else ''} "
                f"({', '.join(self.value_columns) or 'none'})"
                + (f", {len(self.unreadable_rows)} rows unreadable"
                   if self.unreadable_rows else "")
                + (f", {len(self.repeated)} residue numbers repeated"
                   if self.repeated else ""))


@dataclass(frozen=True)
class TableCheck:
    """What the table and the structure on screen agree and disagree about."""

    numbering: str
    n_in_table: int
    matched: tuple[int, ...]
    not_modelled: tuple[int, ...]
    #: (residue, what the file claims, what the structure holds)
    letter_mismatches: tuple[tuple[int, str, str], ...]
    n_letters_checked: int

    @property
    def agreement(self) -> float:
        """Share of checked letters that agree. 1.0 when none were checkable."""
        if not self.n_letters_checked:
            return 1.0
        return 1.0 - len(self.letter_mismatches) / self.n_letters_checked

    @property
    def looks_like_another_numbering(self) -> bool:
        """True when enough letters disagree that the table is not this entry's.

        A handful of disagreements is a table about mutants or a typo. A third
        of them is a table in a different numbering, and colouring by it would
        put every value at the wrong position.
        """
        return self.n_letters_checked >= 10 and self.agreement < 0.67

    def summary(self) -> str:
        checked = self.n_letters_checked
        letters = (f"{checked - len(self.letter_mismatches)} of {checked} "
                   f"residue letters agree with the file"
                   if checked else
                   "the table names no residue letters, so nothing pins it to "
                   "this numbering")
        verdict = ("" if not self.looks_like_another_numbering else
                   f" — at {self.agreement:.0%} agreement this table is "
                   f"probably NOT in {self.numbering} numbering, and colouring "
                   f"by it would put every value at the wrong residue")
        return (f"{len(self.matched)} of {self.n_in_table} residue numbers are "
                f"modelled in this entry ({self.numbering} numbering), "
                f"{len(self.not_modelled)} are not; {letters}{verdict}")


# ------------------------------------------------------------------ reading


def _rows(path: Path) -> tuple[list[str], list[list[str]]]:
    """Header and rows of a CSV, TSV or Excel file."""
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xlsm", ".xls"):
        try:                                   # pragma: no cover - not installed
            import pandas as pd
        except ImportError as exc:             # pragma: no cover
            raise ValueError(
                f"cannot read {path.name}: pandas is needed for Excel files"
            ) from exc
        try:                                   # pragma: no cover
            frame = pd.read_excel(path)
        except ImportError as exc:             # pragma: no cover
            raise ValueError(
                f"cannot read {path.name}: reading .xlsx needs the openpyxl "
                f"package, which this environment does not have. Save the "
                f"sheet as CSV (File ▸ Save As ▸ CSV) and open that."
            ) from exc
        return ([str(c) for c in frame.columns],
                [[("" if v is None or (isinstance(v, float) and math.isnan(v))
                   else str(v)) for v in row]
                 for row in frame.itertuples(index=False, name=None)])

    text = path.read_text(encoding="utf-8-sig", errors="replace")
    sample = "\n".join(text.splitlines()[:20])
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = "\t" if "\t" in sample else ","
    reader = list(csv.reader(text.splitlines(), delimiter=delimiter))
    reader = [row for row in reader if any(str(c).strip() for c in row)]
    if not reader:
        raise ValueError(f"{path.name} holds no rows")
    return [str(c).strip() for c in reader[0]], [list(r) for r in reader[1:]]


def _number(text: str) -> float | None:
    try:
        value = float(str(text).strip().replace("%", ""))
    except (TypeError, ValueError):
        return None
    return None if math.isnan(value) else value


def parse_identifier(text: str) -> tuple[int, str, str] | None:
    """``R2456H`` -> (2456, "R", "H"); a bare number -> (n, "", "").

    Public because it is the project's only parser of that form, and a pasted
    variant list is the same strings without the file around them. A second
    implementation of it elsewhere would be a second set of rules about what
    ``2456a`` means.
    """
    match = _ID.match(str(text).strip())
    if match is None:
        return None
    before, digits, after = match.groups()
    number = int(digits)
    if number <= 0:
        return None
    before, after = (before or "").upper(), (after or "").upper()
    # A trailing letter that is not a residue code is a unit or a footnote
    # marker, not a substitution.
    return (number,
            before if before in _LETTERS else "",
            after if after in _LETTERS else "")


#: The name the rest of this module has always used.
_identifier = parse_identifier


def _pick_residue_column(header: list[str], rows: list[list[str]]) -> int:
    """Which column holds the residue numbers: by name, else by content."""
    keys = [_key(h) for h in header]
    for wanted in RESIDUE_HEADERS:
        if wanted in keys:
            return keys.index(wanted)
    # By content: the column where most cells read as a residue identifier,
    # and whose values are not all identical.
    best, best_score = -1, 0.0
    for index in range(len(header)):
        cells = [r[index] for r in rows if index < len(r)]
        if not cells:
            continue
        read = [_identifier(c) for c in cells]
        score = sum(1 for r in read if r is not None) / len(cells)
        distinct = len({r[0] for r in read if r is not None})
        if score > best_score and distinct > 1:
            best, best_score = index, score
    if best_score < 0.8:
        raise ValueError(
            "no column holds residue numbers: name one of them "
            + ", ".join(RESIDUE_HEADERS[:6])
            + ", or give a column where at least 80% of cells read as a "
              "residue number (2456) or a variant (R2456H)")
    return best


def read_residue_table(path) -> ResidueTable:
    """Read a CSV, TSV or Excel table of residue numbers and values."""
    path = Path(path)
    header, rows = _rows(path)
    if not rows:
        raise ValueError(f"{path.name} has a header and no data rows")
    index = _pick_residue_column(header, rows)
    letter_index = next((i for i, h in enumerate(header)
                         if _key(h) in LETTER_HEADERS and i != index), None)
    mutant_index = next((i for i, h in enumerate(header)
                         if _key(h) in ("mut", "mutant", "alt", "altaa", "to",
                                        "mutaa", "variantaa")
                         and i != index), None)

    table = ResidueTable(path=path, residue_column=header[index] or
                         f"column {index + 1}", n_rows=len(rows))
    numeric = {i: {} for i in range(len(header)) if i != index}
    seen: dict[int, int] = {}
    unreadable: list[int] = []

    for line, row in enumerate(rows, start=2):
        cell = row[index] if index < len(row) else ""
        read = _identifier(cell)
        if read is None:
            unreadable.append(line)
            continue
        number, letter, mutant = read
        seen[number] = seen.get(number, 0) + 1
        if letter_index is not None and letter_index < len(row):
            claimed = str(row[letter_index]).strip().upper()[:1]
            if claimed in _LETTERS:
                letter = claimed
        if mutant_index is not None and mutant_index < len(row):
            claimed = str(row[mutant_index]).strip().upper()[:1]
            if claimed in _LETTERS:
                mutant = claimed
        if letter:
            table.claimed_letters[number] = letter
        if mutant:
            table.claimed_mutants[number] = mutant
        for i in list(numeric):
            value = _number(row[i]) if i < len(row) else None
            if value is not None:
                numeric[i][number] = value

    # A column is a value column when most of the rows gave it a number; a
    # name or a category column gives none.
    kept = {header[i] or f"column {i + 1}": values
            for i, values in numeric.items()
            if len(values) >= max(1, len(rows) // 2)}
    table.columns = kept or {"(no numeric column)": {n: 1.0 for n in seen}}
    table.unreadable_rows = tuple(unreadable)
    table.repeated = tuple(sorted(n for n, count in seen.items() if count > 1))
    return table


# ----------------------------------------------------------------- checking


def check_against(table: ResidueTable, structure, numbering: str) -> TableCheck:
    """Hold the table against the structure on screen and report the disagreement."""
    from ..core.structure import AA3TO1

    present: dict[int, str] = {}
    for number, name in zip(structure.res_seq, structure.res_name):
        present.setdefault(int(number), AA3TO1.get(str(name), "X"))

    residues = table.residues
    matched = tuple(n for n in residues if n in present)
    missing = tuple(n for n in residues if n not in present)

    mismatches, checked = [], 0
    for number, claimed in sorted(table.claimed_letters.items()):
        held = present.get(number)
        if held is None or held == "X":
            continue
        checked += 1
        if held != claimed:
            mismatches.append((number, claimed, held))
    return TableCheck(numbering=numbering, n_in_table=len(residues),
                      matched=matched, not_modelled=missing,
                      letter_mismatches=tuple(mismatches),
                      n_letters_checked=checked)
