"""Export the static site (default: site/) for GitHub Pages.

Every API response is produced by calling the real FastAPI app through its TestClient, so the static site shows exactly
what the server would. Paths come from STATIC_ENDPOINTS in the web app module; anything that needs Python at request
time is answered in the browser by static_api.js or shows a "needs the local app" notice.

The structure export (C-alpha traces of 8YEZ, 7WLT, 7WLU and the 7WLT modes) is not committed: main() downloads the
three entries from files.rcsb.org into the git-ignored cache when it is missing, runs piezo1.web.export, and then
validates it against the recorded claims (7WLT dome radius, gating overlap, curated variant placement). A bad
download or a failed check stops the build, so a broken export is never deployed.

Run: python scripts/build_static.py [--out site] [--refresh]   (--refresh downloads and re-exports even if cached)
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from piezo1.web import structure_cache  # noqa: E402
from piezo1.web.app import STATIC, STATIC_ENDPOINTS, app  # noqa: E402


def build(out: Path, structures: Path | None = None) -> int:
    """Write the site; ``structures`` (default: the cache's export) is copied to static/structures/."""
    structures = Path(structures or structure_cache.export_dir())
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(STATIC, out / "static", ignore=shutil.ignore_patterns("*.test.mjs", "test_util.mjs", "package.json"))
    shutil.copytree(structures, out / "static" / "structures", ignore=shutil.ignore_patterns("index.json"))
    client = TestClient(app)
    for path in STATIC_ENDPOINTS:
        r = client.get("/api" + path)
        r.raise_for_status()
        dest = out / "api" / (path.strip("/") + ".json")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(r.json(), ensure_ascii=False, separators=(",", ":")))
    index = (STATIC / "index.html").read_text()
    index = index.replace("<head>", "<head>\n<script>window.APP_STATIC = true;</script>", 1)
    (out / "index.html").write_text(index)
    (out / ".nojekyll").write_text("")
    return len(STATIC_ENDPOINTS)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "site"))
    ap.add_argument("--refresh", action="store_true", help="download the entries again and re-export")
    args = ap.parse_args()
    out = Path(args.out)
    try:
        structure_cache.ensure_export(force=args.refresh)
    except structure_cache.ExportError as exc:
        sys.exit(f"build_static: {exc}")
    n = build(out)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file()) / 1e6
    print(f"static site: {n} API files, {size:.1f} MB in {out}")


if __name__ == "__main__":
    main()
