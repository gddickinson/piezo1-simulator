"""Writing a result window's numbers out as CSV, with what produced them.

Every tabular analysis could be read on screen and copied by hand. A reader who
wanted the ion-permeation numbers in a spreadsheet, a plot or a paper had to
retype them, and a retyped number carries no provenance — which structure, which
numbering, whether the parameters were the documented defaults.

So the file leads with that. Six comment lines — analysis, structure,
numbering, parameters, version, date — then the rows. They are comment lines
(``#``) rather than a second table, because every spreadsheet and every
``pandas.read_csv(comment="#")`` skips them and the numbers stay machine
readable.

A nested result becomes a flat path: ``selectivity.curated.p_cl_p_na`` in one
column and its value in the next. A list of dicts — the rows of a survey —
becomes a real table, one row per item, because that is what it is.
"""

from __future__ import annotations

import csv
import datetime as _dt
from pathlib import Path

__all__ = ["flatten", "rows_for", "write_csv", "provenance_lines"]


def flatten(data, prefix: str = "") -> list[tuple[str, object]]:
    """A nested result as ``(path, value)`` pairs, in the order it is shown."""
    out: list[tuple[str, object]] = []
    if isinstance(data, dict):
        for key, value in data.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            out += flatten(value, name)
    elif isinstance(data, (list, tuple)):
        if data and all(isinstance(item, dict) for item in data):
            for index, item in enumerate(data, start=1):
                out += flatten(item, f"{prefix}[{index}]" if prefix
                               else f"[{index}]")
        else:
            out.append((prefix, ", ".join(str(v) for v in data)))
    else:
        out.append((prefix, data))
    return out


def _table_of_dicts(data):
    """A list of dicts as (header, rows), or ``None`` when it is not one."""
    if isinstance(data, dict):
        for value in data.values():
            found = _table_of_dicts(value)
            if found is not None:
                return found
        return None
    if (isinstance(data, (list, tuple)) and len(data) > 1
            and all(isinstance(item, dict) for item in data)):
        keys: list[str] = []
        for item in data:
            for key in item:
                if key not in keys:
                    keys.append(str(key))
        rows = [[item.get(key, "") for key in keys] for item in data]
        if all(not isinstance(cell, (dict, list, tuple)) for row in rows
               for cell in row):
            return keys, rows
    return None


def rows_for(data) -> tuple[list[str], list[list[object]]]:
    """Header and rows for one result.

    A survey whose body is a list of records is written as that table, one row
    per record; anything else as a two-column path/value list, which is lossless
    for a nested result and is what a spreadsheet can filter.
    """
    table = _table_of_dicts(data)
    if table is not None:
        return list(table[0]), [list(r) for r in table[1]]
    return ["quantity", "value"], [[path, value]
                                   for path, value in flatten(data)]


def provenance_lines(title: str, structure_name: str = "",
                     species: str = "") -> list[str]:
    """What produced these numbers: six lines, each its own sentence."""
    from .. import __version__ as version
    from ..parameters import PARAMETERS

    parameters = ("DOCUMENTED DEFAULTS" if not PARAMETERS.modified
                  else f"NON-DEFAULT: {PARAMETERS.override_summary()} — not "
                       f"comparable with docs/SCIENCE.md")
    return [
        f"analysis: {title}",
        f"structure: {structure_name or 'unknown structure'}",
        f"numbering: {species or 'unstated'}",
        f"parameters: {parameters}",
        f"produced by: PIEZO1 Dynamic Structural Simulator {version}",
        f"written: {_dt.date.today().isoformat()}",
    ]


def write_csv(path, title: str, data, structure_name: str = "",
              species: str = "") -> int:
    """Write one result to ``path``. Returns how many data rows it holds."""
    header, rows = rows_for(data)
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        for line in provenance_lines(title, structure_name, species):
            handle.write(f"# {line}\n")
        writer.writerow(header)
        writer.writerows(rows)
    return len(rows)
