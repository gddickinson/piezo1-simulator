"""The web interface's structure export, generated on demand and never committed.

The viewer, dome and modes pages draw C-alpha traces of 8YEZ, 7WLT and 7WLU derived from the wwPDB
entries. They are rebuilt from the RCSB at deploy time (``scripts/build_static.py``) and on the first
``python run_web.py``, into a git-ignored cache:

    <cache>/pdb/<ID>.cif           the downloaded mmCIF files (piezo1.io.fetch.fetch_pdb)
    <cache>/structures/*.json      the export (piezo1.web.export.export_all)

``<cache>`` is ``web_cache/`` at the repository root, or ``$PIEZO1_WEB_CACHE``.

:func:`validate` re-checks an export against the project's records every time it is used for a build
or a server start: the 7WLT dome radius recomputed from the shipped coordinates, the gating overlap,
and the placement of every curated variant on 8YEZ. A bad download therefore fails the deploy.

Run: python -m piezo1.web.structure_cache [--force]
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

import numpy as np

from ..config import PROJECT_ROOT, RESOURCE_DIR
from .export import ENTRIES, ExportError, export_all

__all__ = ["ExportError", "cache_dir", "export_dir", "is_complete", "download", "validate", "ensure_export"]

#: Files a complete export holds; index.json is written last.
EXPORT_FILES = tuple(f"{pdb}.json" for pdb in ENTRIES) + ("7WLT_modes.json", "index.json")
RCSB = "https://files.rcsb.org/download/{}.cif"


def cache_dir() -> Path:
    return Path(os.environ.get("PIEZO1_WEB_CACHE", PROJECT_ROOT / "web_cache"))


def export_dir() -> Path:
    return cache_dir() / "structures"


def is_complete(directory: Path | None = None) -> bool:
    d = Path(directory or export_dir())
    return all((d / f).is_file() and (d / f).stat().st_size > 0 for f in EXPORT_FILES)


def download(pdb: str, dest_dir: Path, attempts: int = 4, wait: float = 5.0) -> Path:
    """Fetch one entry from the RCSB, retrying with back-off; raise ExportError with the reason if it never arrives."""
    from ..io.fetch import fetch_pdb
    error = ""
    for i in range(attempts):
        res = fetch_pdb(pdb, dest_dir=dest_dir)
        if res.ok:
            return res.path
        error = res.error or "unknown error"
        if i + 1 < attempts:
            time.sleep(wait * 2 ** i)
    raise ExportError(f"could not download {pdb} from {RCSB.format(pdb)} after {attempts} attempts: {error}. "
                      "The web interface's structures are built from it; check the network or retry later.")


def validate(directory: Path | None = None) -> dict:
    """Check an export against the project's records; raise ExportError listing every problem."""
    from ..analysis.claims import CLAIMS
    from ..structure.geometry import measure_dome
    d = Path(directory or export_dir())
    if not is_complete(d):
        missing = [f for f in EXPORT_FILES if not (d / f).is_file()]
        raise ExportError(f"structure export in {d} is incomplete (missing {', '.join(missing)})")
    claims = {c.key: c for c in CLAIMS}
    entries = {pdb: json.loads((d / f"{pdb}.json").read_text()) for pdb in ENTRIES}
    modes = json.loads((d / "7WLT_modes.json").read_text())
    index = json.loads((d / "index.json").read_text())
    problems = []
    for pdb, e in entries.items():
        if e.get("id") != pdb or "CC0" not in e.get("source", "") or "C-alpha" not in e.get("source", ""):
            problems.append(f"{pdb}: id/source does not name the CC0 C-alpha export")
        if len(e["xyz"]) != 3 or any(len(b) != 3 * len(e["residues"]) for b in e["xyz"]):
            problems.append(f"{pdb}: coordinates are not three protomers over the listed residues")

    w = entries["7WLT"]
    blocks = [np.asarray(b, float).reshape(-1, 3) for b in w["xyz"]]
    radius = measure_dome(blocks, np.array([t["xyz"] for t in w["tm_points"]])).radius_of_curvature / 10
    c = claims["dome.radius_7wlt"]
    if abs(radius - c.expected) > c.tolerance:
        problems.append(f"7WLT dome radius {radius:.3f} nm from the shipped coordinates is outside the claim "
                        f"{c.expected} +/- {c.tolerance}")
    c = claims["anm.gating_overlap"]
    overlap = modes["best_A_overlap"]
    if abs(overlap - c.expected) > c.tolerance or modes["symmetry"][modes["best_A_mode"]] != "A":
        problems.append(f"gating overlap {overlap:.4f} (mode {modes['best_A_mode']}) is outside the claim "
                        f"{c.expected} +/- {c.tolerance}")

    on_8yez = set(entries["8YEZ"]["residues"])
    curated = json.loads((RESOURCE_DIR / "variants.json").read_text())["variants"]
    wrong = [v["id"] for v in curated if ("8YEZ" in v.get("modelled_in", [])) != (v["residue"] in on_8yez)]
    if wrong:
        problems.append(f"curated variants placed on 8YEZ disagree with variants.json modelled_in: {wrong}")
    if index["residues_8yez"] != entries["8YEZ"]["residues"]:
        problems.append("index.json does not match 8YEZ.json")
    if problems:
        raise ExportError("structure export failed its checks:\n  " + "\n  ".join(problems))
    return {"radius_7wlt_nm": radius, "best_A_overlap": overlap, "best_A_mode": modes["best_A_mode"],
            "curated_variants_checked": len(curated)}


def ensure_export(force: bool = False, log=print) -> Path:
    """Download and export if the cache lacks a complete export (or ``force``), then validate. Returns the directory."""
    out = export_dir()
    if force or not is_complete(out):
        log(f"Building the structure export in {out}: downloading {', '.join(ENTRIES)} from files.rcsb.org "
            "and running piezo1.web.export (one-off, about a minute) ...")
        cif = cache_dir() / "pdb"
        if force:
            for pdb in ENTRIES:
                (cif / f"{pdb}.cif").unlink(missing_ok=True)
        for pdb in ENTRIES:
            download(pdb, cif)
        if (out / "index.json").exists():
            (out / "index.json").unlink()
        export_all(cif, out)
    s = validate(out)
    log(f"structure export OK: 7WLT dome radius {s['radius_7wlt_nm']:.3f} nm, best A-mode overlap "
        f"{s['best_A_overlap']:.4f} (mode {s['best_A_mode']}), {s['curated_variants_checked']} curated variant "
        "placements agree")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="download again and re-export")
    args = ap.parse_args()
    out = ensure_export(force=args.force)
    for f in EXPORT_FILES:
        print(f"{f:18s} {(out / f).stat().st_size / 1e3:7.1f} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
