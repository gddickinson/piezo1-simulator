"""Web interface tests: every exported endpoint answers, the static build is complete, the shipped coordinates still
match the project's records, the JS-vs-Python fixture is current, and the node engine tests pass.

Run: python -m pytest -q tests/test_web.py   (needs requirements-web.txt; skipped where fastapi is not installed)
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("fastapi", reason="web interface dependencies not installed (requirements-web.txt)")
pytest.importorskip("httpx", reason="web interface dependencies not installed (requirements-web.txt)")
from fastapi.testclient import TestClient  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from piezo1.web.app import STATIC, STATIC_ENDPOINTS, app  # noqa: E402

client = TestClient(app)
STRUCT = STATIC / "structures"


def test_index_served():
    r = client.get("/")
    assert r.status_code == 200 and "static/main.js" in r.text


@pytest.mark.parametrize("path", STATIC_ENDPOINTS)
def test_endpoint(path):
    r = client.get("/api" + path)
    assert r.status_code == 200, r.text
    assert r.json() is not None


def test_static_build(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_static
    build_static.build(tmp_path / "site")
    assert (tmp_path / "site" / "index.html").read_text().count("APP_STATIC") == 1
    for path in STATIC_ENDPOINTS:
        assert (tmp_path / "site" / "api" / (path.strip("/") + ".json")).exists()
    assert (tmp_path / "site" / "static" / "structures" / "7WLT_modes.json").exists()
    assert not list((tmp_path / "site").rglob("*.test.mjs")) and not list((tmp_path / "site").rglob("test_util.mjs"))


def test_static_assets_referenced_exist():
    html = (STATIC / "index.html").read_text()
    for name in ("style.css", "style_app.css", "main.js", "icon.svg"):
        assert f"static/{name}" in html and (STATIC / name).exists()


def test_every_page_module_registered_exists():
    main = (STATIC / "main.js").read_text()
    for name in ("home", "structure", "dome", "modes", "variants", "record", "about"):
        assert f"'{name}.js'" in main and (STATIC / f"{name}.js").exists()


def test_counts_come_from_the_resources():
    info = client.get("/api/info").json()["counts"]
    res = ROOT / "piezo1" / "resources"
    entries = json.loads((res / "structures.json").read_text())["entries"]
    assert info["curated_variants"] == len(json.loads((res / "variants.json").read_text())["variants"])
    assert info["clinvar_variants"] == len(json.loads((res / "variants_clinvar.json").read_text())["variants"])
    assert info["deposited"] + info["predicted"] == len(entries)


def test_variant_placement_agrees_with_the_committed_coverage():
    """A curated variant is drawn on 8YEZ exactly when variants.json says 8YEZ resolves it."""
    shipped = set(json.loads((STRUCT / "8YEZ.json").read_text())["residues"])
    for v in client.get("/api/variants").json()["curated"]:
        assert ("8YEZ" in v["modelled_in"]) == (v["residue"] in shipped), v["id"]


def test_shipped_coordinates_reproduce_the_recorded_claims():
    """The 7WLT dome radius and gating overlap recomputed from what the site ships stay inside the claims' tolerances."""
    import numpy as np
    from piezo1.analysis.claims import CLAIMS
    from piezo1.structure.geometry import measure_dome
    claims = {c.key: c for c in CLAIMS}
    d = json.loads((STRUCT / "7WLT.json").read_text())
    blocks = [np.asarray(b, float).reshape(-1, 3) for b in d["xyz"]]
    pts = np.array([t["xyz"] for t in d["tm_points"]])
    radius = measure_dome(blocks, pts).radius_of_curvature / 10
    c = claims["dome.radius_7wlt"]
    assert abs(radius - c.expected) <= c.tolerance
    m = json.loads((STRUCT / "7WLT_modes.json").read_text())
    c = claims["anm.gating_overlap"]
    assert abs(m["best_A_overlap"] - c.expected) <= c.tolerance and m["symmetry"][m["best_A_mode"]] == "A"


def test_shipped_structures_are_cited_and_c_alpha_only():
    for pdb in ("8YEZ", "7WLT", "7WLU"):
        d = json.loads((STRUCT / f"{pdb}.json").read_text())
        assert d["id"] == pdb and "CC0" in d["source"] and "C-alpha" in d["source"]
        assert all(len(b) == 3 * len(d["residues"]) for b in d["xyz"])


def test_js_fixture_is_current():
    sys.path.insert(0, str(ROOT / "scripts"))
    import make_web_fixture as fx
    from numpy.testing import assert_allclose
    old = json.loads(fx.FIXTURE.read_text())
    fresh = fx.build()
    assert_allclose(fx._numbers(fx._invariant(old)), fx._numbers(fx._invariant(fresh)), rtol=1e-6, atol=1e-9)


@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
@pytest.mark.parametrize("test", sorted(p.name for p in STATIC.glob("*.test.mjs")))
def test_js_engine(test):
    r = subprocess.run(["node", str(STATIC / test)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
