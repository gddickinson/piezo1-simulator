"""Reading a reader's own patch-clamp summary: two columns and what they are.

A summary of a recording is two columns of numbers — voltage and current, or
pressure and open probability — and which two they are decides what can be
fitted. The viewer cannot be told; it has to **measure the file**, the same
way :mod:`piezo1.io.residue_table` finds a residue column rather than being
handed one.

Columns are matched by header name first. Failing that the kind is refused
rather than guessed: a two-column file of unlabelled numbers could be either
protocol, and fitting the wrong one produces a midpoint in millivolts or a
conductance in mmHg — a plausible number in the wrong unit, which is the
failure this project keeps finding in its own code.

A percentage column (0-100, header containing ``%``) is divided by 100 and the
result says so. Nothing else is rescaled: a current in nA read as pA is the
reader's unit to state, and guessing at it would move a conductance by a
thousandfold without saying so.

The file formats, the delimiter sniffing and the .xlsx refusal are
:mod:`piezo1.io.residue_table`'s, reached through :func:`read_table_rows`, so
there is one file reader in this project rather than two.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

__all__ = ["PatchSeries", "read_patch_table", "read_table_rows",
           "VOLTAGE_HEADERS", "CURRENT_HEADERS", "PRESSURE_HEADERS",
           "OPEN_PROBABILITY_HEADERS"]

VOLTAGE_HEADERS = ("voltage", "v", "vm", "vhold", "holdingpotential", "mv",
                   "voltagemv", "potential", "em", "vcmd", "command")
CURRENT_HEADERS = ("current", "i", "ipa", "currentpa", "amplitude", "pa",
                   "unitarycurrent", "singlechannelcurrent", "imean", "ipeak")
PRESSURE_HEADERS = ("pressure", "p", "mmhg", "pressuremmhg", "suction",
                    "negativepressure", "stimulus", "pmmhg")
OPEN_PROBABILITY_HEADERS = ("po", "popen", "openprobability", "npo", "nopo",
                            "probability", "activation", "inormalised",
                            "inormalized", "normalisedcurrent", "fraction",
                            "fractionactivated", "iimax")


@dataclass(frozen=True)
class PatchSeries:
    """One summary: an x column, a y column, and what they are."""

    path: Path
    kind: str                       # "iv" or "po_pressure"
    x: tuple[float, ...]
    y: tuple[float, ...]
    x_name: str = ""
    y_name: str = ""
    x_unit: str = ""
    y_unit: str = ""
    n_rows: int = 0
    rescaled: str = ""

    @property
    def n_points(self) -> int:
        return len(self.x)

    def summary(self) -> str:
        what = ("current against voltage" if self.kind == "iv"
                else "open probability against pressure")
        return (f"{self.path.name}: {self.n_points} of {self.n_rows} rows read "
                f"as {what}, from columns “{self.x_name}” ({self.x_unit}) and "
                f"“{self.y_name}” ({self.y_unit})"
                + (f" · {self.rescaled}" if self.rescaled else ""))


def read_table_rows(path) -> tuple[list[str], list[list[str]]]:
    """Header and rows of a CSV, TSV or Excel file.

    One line, and it is the point of the module: the format handling belongs
    to :mod:`piezo1.io.residue_table` and is reached rather than repeated.
    """
    from .residue_table import _rows

    return _rows(Path(path))


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def _pick(header: list[str], names: tuple[str, ...]) -> int | None:
    keys = [_key(h) for h in header]
    for wanted in names:
        if wanted in keys:
            return keys.index(wanted)
    return None


def _column(rows: list[list[str]], index: int) -> list[float | None]:
    out: list[float | None] = []
    for row in rows:
        cell = row[index] if index < len(row) else ""
        try:
            value = float(str(cell).strip().replace("%", "").replace(",", ""))
        except (TypeError, ValueError):
            out.append(None)
            continue
        out.append(None if math.isnan(value) else value)
    return out


def read_patch_table(path) -> PatchSeries:
    """Read a two-column patch-clamp summary, or raise saying what is missing."""
    path = Path(path)
    header, rows = read_table_rows(path)
    if not rows:
        raise ValueError(f"{path.name} has a header and no data rows")

    voltage = _pick(header, VOLTAGE_HEADERS)
    current = _pick(header, CURRENT_HEADERS)
    pressure = _pick(header, PRESSURE_HEADERS)
    popen = _pick(header, OPEN_PROBABILITY_HEADERS)

    if pressure is not None and popen is not None and pressure != popen:
        kind, xi, yi = "po_pressure", pressure, popen
        x_unit, y_unit = "mmHg as the file states it", "probability"
    elif voltage is not None and current is not None and voltage != current:
        kind, xi, yi = "iv", voltage, current
        x_unit, y_unit = "mV as the file states it", "pA as the file states it"
    else:
        raise ValueError(
            f"{path.name}: no pair of columns names a protocol. Name them "
            f"voltage/current (for a slope conductance) or pressure/Po (for a "
            f"Boltzmann) — two unlabelled columns could be either, and fitting "
            f"the wrong one gives a midpoint in millivolts or a conductance "
            f"in mmHg. Headers found: "
            + ", ".join(str(h) for h in header))

    xs, ys = _column(rows, xi), _column(rows, yi)
    pairs = [(a, b) for a, b in zip(xs, ys) if a is not None and b is not None]
    if not pairs:
        raise ValueError(
            f"{path.name}: columns “{header[xi]}” and “{header[yi]}” share no "
            f"row where both cells are numbers")

    rescaled = ""
    y_values = [b for _a, b in pairs]
    if kind == "po_pressure" and max(y_values) > 1.0:
        percent = "%" in str(header[yi]) or "percent" in _key(header[yi])
        if percent or max(y_values) <= 100.0:
            pairs = [(a, b / 100.0) for a, b in pairs]
            rescaled = (f"“{header[yi]}” ran to {max(y_values):.4g}, so it was "
                        f"read as a percentage and divided by 100")

    return PatchSeries(
        path=path, kind=kind, x=tuple(a for a, _b in pairs),
        y=tuple(b for _a, b in pairs),
        x_name=str(header[xi]) or f"column {xi + 1}",
        y_name=str(header[yi]) or f"column {yi + 1}",
        x_unit=x_unit, y_unit=y_unit, n_rows=len(rows), rescaled=rescaled)
