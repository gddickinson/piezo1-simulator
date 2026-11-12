"""Start the PIEZO1 simulator web interface on http://127.0.0.1:8116 (local only).

    pip install -r requirements-web.txt
    python run_web.py

The structure export the viewer draws is not committed. On the first run it is built (the three entries are
downloaded from files.rcsb.org into web_cache/, then exported and checked against the recorded claims); later runs
reuse the cache and only re-check it.
"""
import sys

import uvicorn

from piezo1.web import structure_cache

if __name__ == "__main__":
    if not structure_cache.is_complete():
        print("First run: the structure export is not built yet.")
    try:
        structure_cache.ensure_export()
    except structure_cache.ExportError as exc:
        sys.exit(f"Cannot start the web interface: {exc}")
    uvicorn.run("piezo1.web.app:app", host="127.0.0.1", port=8116)
