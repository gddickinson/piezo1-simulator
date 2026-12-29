"""Run the pre-registered F1715 test once, as written, and store the numbers.

    python scripts/run_f1715.py [--null] [--out PATH]

The residue numbers below are the document's (§2, §4 item 4), in HUMAN
numbering; ``tests/test_f1715_procedure.py`` pins them to the document text.
``--null`` runs 7WLT against itself, the true null whose answer is known
(no difference, so Not supported) -- an instrument check, not a result.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from piezo1.analysis.f1715_procedure import run_f1715
from piezo1.config import DATA_DIR

TARGET_HUMAN = 1715          # PREREGISTRATION_SITES.md §2
CONTROL_HUMAN = 2223         # §4 item 4 (mouse F2239)
CURVED, FLAT = "7WLT", "7WLU"


def summary_line(res: dict, out) -> str:
    """The one line a reader meets. The percolation state is on it because the
    verdict is never to be quoted without the failed control beside it."""
    return " ".join(str(x) for x in (
        res["verdict"], "| route:", res["route"], "| firm null:", res["firm_null"],
        "| control:", res["control_state"],
        "| percolation:", res["percolation"]["state"],
        "|", res["seconds"], "s ->", out))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--null", action="store_true")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    flat = CURVED if a.null else FLAT
    t0 = time.time()
    res = run_f1715(CURVED, flat, TARGET_HUMAN, CONTROL_HUMAN)
    res["seconds"] = round(time.time() - t0, 1)
    out = a.out or DATA_DIR / "derived" / f"f1715_{'null' if a.null else 'result'}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=str))
    print(summary_line(res, out))


if __name__ == "__main__":
    main()
