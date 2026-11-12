"""The small committed stand-in for the structure export that the web tests use when it has not been built.

    python scripts/make_web_export_fixture.py   # writes tests/fixtures/web_export_index.json from the export

The export itself (piezo1.web.structure_cache) is downloaded and derived at deploy time and never committed, and the
tests must not touch the network. The API reads only the export's ``index.json`` — per-entry metadata, the 8YEZ
residue list (for placing variants) and the 7WLT mode summary, no coordinates — so that file, copied here with an
``_about`` note, is all the endpoint, static-build and variant-placement tests need. Tests that need the coordinates
skip with a reason when the export is absent; the deploy build runs the same checks on the real export.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from piezo1.web import structure_cache  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "web_export_index.json"
ABOUT = ("Copy of the structure export's index.json (scripts/make_web_export_fixture.py): metadata of 8YEZ, 7WLT, "
         "7WLU, the 8YEZ residue list and the 7WLT mode summary, derived from the wwPDB entries (CC0). No "
         "coordinates. Used by tests/test_web.py when the export (web_cache/) has not been built.")


def invariant(index: dict) -> dict:
    """The part of an index that does not depend on the eigensolver's choice of basis within an E pair."""
    m = index["modes"]
    is_a = [s == "A" for s in m["symmetry"]]
    modes = {"eigenvalues": m["eigenvalues"], "symmetry": m["symmetry"], "best_A_mode": m["best_A_mode"],
             "best_A_overlap": m["best_A_overlap"], "a_overlap": [o for o, a in zip(m["overlap"], is_a) if a],
             "total": m["cumulative_overlap"][-1], "n_sites": m["n_sites"], "rmsd_A": m["rmsd_A"]}
    return {"shipped": index["shipped"], "residues_8yez": index["residues_8yez"], "modes": modes}


def main() -> int:
    if not structure_cache.is_complete():
        sys.exit("structure export not built: python -m piezo1.web.structure_cache")
    index = json.loads((structure_cache.export_dir() / "index.json").read_text())
    FIXTURE.write_text(json.dumps({"_about": ABOUT, **index}, separators=(",", ":")))
    print(f"wrote {FIXTURE.relative_to(ROOT)} ({FIXTURE.stat().st_size / 1e3:.1f} kB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
