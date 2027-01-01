"""Web interface tests: every exported endpoint answers, the static build is complete, the shipped coordinates still
match the project's records, the JS-vs-Python fixture is current, and the node engine tests pass.

No test touches the network. The structure export is derived from RCSB downloads at deploy time and is not committed;
when it has not been built (python -m piezo1.web.structure_cache), the API reads the committed stand-in
tests/fixtures/web_export_index.json (see scripts/make_web_export_fixture.py) and the tests that need coordinates
skip with a reason. The deploy build (scripts/build_static.py) runs the same checks on the real export.

Run: python -m pytest -q tests/test_web.py   (needs requirements-web.txt; skipped where fastapi is not installed)
"""
import json
import os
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

from piezo1.web import data, structure_cache  # noqa: E402
from piezo1.web.app import STATIC, STATIC_ENDPOINTS, app  # noqa: E402

client = TestClient(app)
HAVE_EXPORT = structure_cache.is_complete()
STRUCT = structure_cache.export_dir()
INDEX_FIXTURE = ROOT / "tests" / "fixtures" / "web_export_index.json"
needs_export = pytest.mark.skipif(not HAVE_EXPORT, reason="structure export not built (it is downloaded from RCSB: "
                                  "python -m piezo1.web.structure_cache); the deploy build runs these checks")


@pytest.fixture(scope="module", autouse=True)
def _export_or_fixture(tmp_path_factory):
    """Without a built export, point the cache at a directory holding only the committed index fixture."""
    if HAVE_EXPORT:
        yield
        return
    cache = tmp_path_factory.mktemp("web_cache")
    (cache / "structures").mkdir()
    shutil.copy(INDEX_FIXTURE, cache / "structures" / "index.json")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("PIEZO1_WEB_CACHE", str(cache))
        yield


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
    shipped = tmp_path / "site" / "static" / "structures"
    assert not (shipped / "index.json").exists()
    if HAVE_EXPORT:
        assert (shipped / "7WLT_modes.json").exists()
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
    shipped = set(data._export_index()["residues_8yez"])
    for v in client.get("/api/variants").json()["curated"]:
        assert ("8YEZ" in v["modelled_in"]) == (v["residue"] in shipped), v["id"]


@needs_export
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


@needs_export
def test_shipped_structures_are_cited_and_c_alpha_only():
    for pdb in ("8YEZ", "7WLT", "7WLU"):
        d = json.loads((STRUCT / f"{pdb}.json").read_text())
        assert d["id"] == pdb and "CC0" in d["source"] and "C-alpha" in d["source"]
        assert all(len(b) == 3 * len(d["residues"]) for b in d["xyz"])


@needs_export
def test_js_fixture_is_current():
    sys.path.insert(0, str(ROOT / "scripts"))
    import make_web_fixture as fx
    from numpy.testing import assert_allclose
    old = json.loads(fx.FIXTURE.read_text())
    fresh = fx.build()
    assert_allclose(fx._numbers(fx._invariant(old)), fx._numbers(fx._invariant(fresh)), rtol=1e-6, atol=1e-9)


@needs_export
def test_build_check_passes_and_can_fail(tmp_path):
    """structure_cache.validate (the deploy gate) passes on the export and refuses a distorted copy of it."""
    assert structure_cache.validate()["curated_variants_checked"] > 0
    bad = tmp_path / "structures"
    shutil.copytree(STRUCT, bad)
    d = json.loads((bad / "7WLT.json").read_text())
    d["tm_points"] = [{**t, "xyz": [1.3 * x for x in t["xyz"]]} for t in d["tm_points"]]
    (bad / "7WLT.json").write_text(json.dumps(d))
    with pytest.raises(structure_cache.ExportError, match="dome radius"):
        structure_cache.validate(bad)


def test_build_check_refuses_an_incomplete_export(tmp_path):
    with pytest.raises(structure_cache.ExportError, match="incomplete"):
        structure_cache.validate(tmp_path)


def test_download_failure_is_retried_then_reported(monkeypatch, tmp_path):
    """A failed RCSB download is retried and then stops the build with the URL and the reason (no network used)."""
    from piezo1.io import fetch
    calls = []

    def fail(pdb, force=False, dest_dir=None):
        calls.append(pdb)
        return fetch.FetchResult(tmp_path / f"{pdb}.cif", False, 0, "URLError: offline")

    monkeypatch.setattr(fetch, "fetch_pdb", fail)
    with pytest.raises(structure_cache.ExportError, match=r"files\.rcsb\.org/download/7WLT\.cif.*offline"):
        structure_cache.download("7WLT", tmp_path, attempts=3, wait=0)
    assert calls == ["7WLT"] * 3


@needs_export
@pytest.mark.skipif(bool(os.environ.get("CI")), reason="mode labels come from float maths; compared locally only")
def test_export_index_fixture_is_current():
    """The committed index fixture still matches the export (numbers to rtol 1e-6, labels and residues exactly)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import make_web_export_fixture as fx
    import make_web_fixture
    from numpy.testing import assert_allclose
    old = fx.invariant(json.loads(INDEX_FIXTURE.read_text()))
    new = fx.invariant(json.loads((STRUCT / "index.json").read_text()))
    assert old["residues_8yez"] == new["residues_8yez"] and old["modes"]["symmetry"] == new["modes"]["symmetry"]
    assert [m["id"] for m in old["shipped"]] == [m["id"] for m in new["shipped"]]
    assert_allclose(make_web_fixture._numbers(old), make_web_fixture._numbers(new), rtol=1e-6, atol=1e-9)


@needs_export
@pytest.mark.skipif(not shutil.which("node"), reason="node not installed")
@pytest.mark.parametrize("test", sorted(p.name for p in STATIC.glob("*.test.mjs")))
def test_js_engine(test, tmp_path):
    # The Learn page is rendered against the payload the API serves right now,
    # written here, rather than a committed fixture that could fall behind the
    # tutorials it is meant to check.
    payload = tmp_path / "tutorials.json"
    payload.write_text(json.dumps(client.get("/api/tutorials").json()))
    env = dict(os.environ, PIEZO1_TUTORIALS_JSON=str(payload))
    r = subprocess.run(["node", str(STATIC / test)], capture_output=True,
                       text=True, env=env)
    assert r.returncode == 0, r.stdout + r.stderr


# ---------------------------------------------------------------- the tutorials
# The site carries the desktop application's teaching text. The failure worth
# guarding is a number: a step whose measured sentence was filled in here
# would be a figure nothing on this site computed.

def test_every_tutorial_and_worksheet_reaches_the_browser():
    payload = client.get("/api/tutorials").json()
    from piezo1.investigations import INVESTIGATIONS
    from piezo1.tutorials import TUTORIALS

    assert len(payload["tutorials"]) == len(TUTORIALS)
    assert len(payload["investigations"]) == len(INVESTIGATIONS)
    keys = [t["key"] for t in payload["tutorials"]]
    assert keys == [t.key for t in TUTORIALS]
    for served, built in zip(payload["tutorials"], TUTORIALS):
        assert len(served["steps"]) == len(built.steps)


def test_no_step_arrives_with_a_measured_number_in_it():
    """The browser shows prose; the measured sentence is marked, not filled."""
    payload = client.get("/api/tutorials").json()
    for tutorial in payload["tutorials"]:
        for step in tutorial["steps"]:
            assert "measurement" not in step
            assert set(step) == {"key", "title", "body", "try_this",
                                 "structure", "shipped", "measures", "runs"}


def test_each_step_says_whether_this_site_has_its_entry():
    payload = client.get("/api/tutorials").json()
    shipped = set(payload["shipped"])
    assert shipped == {"8YEZ", "7WLT", "7WLU"}
    for tutorial in payload["tutorials"]:
        for step in tutorial["steps"]:
            assert step["shipped"] == (step["structure"] in shipped)


def test_no_marker_reaches_the_browser_unrendered():
    """[[Measure ▸ Dome]] means nothing on a page with no menu bar."""
    payload = client.get("/api/tutorials").json()
    blob = json.dumps(payload)
    assert "[[" not in blob and "]]" not in blob


def test_the_worksheets_arrive_blank_and_keep_their_reader_only_rows():
    payload = client.get("/api/tutorials").json()
    for sheet in payload["investigations"]:
        assert sheet["rows"], sheet["key"]
        for row in sheet["rows"]:
            assert row["your answer"] == ""
            assert row["the viewer's answer"] == ""


def test_the_learn_page_is_registered_and_reachable():
    html = (STATIC / "index.html").read_text()
    assert 'data-nav="learn"' in html
    assert "'learn.js': ['learn']" in (STATIC / "main.js").read_text()
    assert (STATIC / "learn.js").exists()
