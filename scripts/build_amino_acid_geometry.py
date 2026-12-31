#!/usr/bin/env python3
"""Bake the twenty amino acids' idealised geometry into a resource file.

The coordinates are the PDB Chemical Component Dictionary's own *ideal*
Cartesian coordinates (`_chem_comp_atom.pdbx_model_Cartn_{x,y,z}_ideal`),
and the bonds are its `_chem_comp_bond` records with their orders and
aromatic flags. Nothing here is modelled or fitted by this project: the
CCD is the authority on what a free amino acid looks like, and a residue
sliced out of a 3.8 A cryo-EM entry is not — its side chain is placed by
refinement and carries no hydrogens.

Run it when the twenty need rebuilding; the viewer reads only the JSON:

    python3 scripts/build_amino_acid_geometry.py
"""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "piezo1" / "resources" / "amino_acid_geometry.json"
URL = "https://files.rcsb.org/ligands/download/{code}.cif"

CODES = ("ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS",
         "ILE", "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP",
         "TYR", "VAL")


def _loop(text: str, prefix: str) -> tuple[list[str], list[list[str]]]:
    """The named mmCIF loop as its column names and its rows.

    Written out rather than pulled from a CIF library because a component
    file is one flat block: no save frames, no multi-line values.
    """
    columns: list[str] = []
    rows: list[list[str]] = []
    in_loop = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(prefix + "."):
            columns.append(stripped.split(".", 1)[1].split()[0])
            in_loop = True
            continue
        if not in_loop:
            continue
        if not stripped or stripped.startswith(("#", "loop_", "_")):
            break
        rows.append(_split(stripped))
    return columns, rows


def _split(line: str) -> list[str]:
    """mmCIF row values, respecting quotes ("N1" or 'C alpha')."""
    out, token, quote = [], "", ""
    for char in line:
        if quote:
            if char == quote:
                quote = ""
            else:
                token += char
        elif char in "\"'":
            quote = char
        elif char.isspace():
            if token:
                out.append(token)
                token = ""
        else:
            token += char
    if token:
        out.append(token)
    return out


def _component(code: str) -> dict:
    with urllib.request.urlopen(URL.format(code=code), timeout=30) as handle:
        text = handle.read().decode("utf-8")

    cols, rows = _loop(text, "_chem_comp_atom")
    index = {name: i for i, name in enumerate(cols)}
    needed = ("atom_id", "type_symbol", "pdbx_model_Cartn_x_ideal",
              "pdbx_model_Cartn_y_ideal", "pdbx_model_Cartn_z_ideal")
    missing = [n for n in needed if n not in index]
    if missing:
        raise SystemExit(f"{code}: component file has no {missing}")

    atoms, names = [], []
    for row in rows:
        xyz = [row[index[k]] for k in needed[2:]]
        if any(v in ("?", ".") for v in xyz):
            raise SystemExit(f"{code}: an atom has no ideal coordinate")
        name = row[index["atom_id"]]
        names.append(name)
        atoms.append({
            "name": name,
            "element": row[index["type_symbol"]].capitalize(),
            "xyz": [round(float(v), 3) for v in xyz],
        })

    bcols, brows = _loop(text, "_chem_comp_bond")
    bindex = {name: i for i, name in enumerate(bcols)}
    bonds = []
    for row in brows:
        a = row[bindex["atom_id_1"]]
        b = row[bindex["atom_id_2"]]
        if a not in names or b not in names:
            raise SystemExit(f"{code}: bond names {a}-{b} not among its atoms")
        bonds.append({
            "a": names.index(a),
            "b": names.index(b),
            "order": row[bindex["value_order"]].lower(),
            "aromatic": row[bindex["pdbx_aromatic_flag"]].upper() == "Y",
        })
    if not bonds:
        raise SystemExit(f"{code}: no bonds in the component file")
    return {"atoms": atoms, "bonds": bonds}


def main() -> int:
    residues = {}
    for code in CODES:
        print(f"  {code} ...", end="", flush=True)
        residues[code] = _component(code)
        n = len(residues[code]["atoms"])
        heavy = sum(1 for a in residues[code]["atoms"]
                    if a["element"] != "H")
        print(f" {n} atoms ({heavy} heavy), "
              f"{len(residues[code]['bonds'])} bonds")

    payload = {
        "provenance": {
            "source_title": "PDB Chemical Component Dictionary",
            "source_url": URL.format(code="<code>"),
            "source_note": (
                "Idealised coordinates and bonding for the twenty standard "
                "amino acids, as free residues with their terminal hydrogens. "
                "These are the CCD's own ideal coordinates, not coordinates "
                "measured in any PIEZO1 entry."),
            "built_by": "scripts/build_amino_acid_geometry.py",
            "verified": (
                f"{len(residues)} components, "
                f"{sum(len(r['atoms']) for r in residues.values())} atoms and "
                f"{sum(len(r['bonds']) for r in residues.values())} bonds "
                f"read from the source on this build"),
        },
        "residues": residues,
    }
    OUT.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)} "
          f"({OUT.stat().st_size / 1024:.0f} kB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
