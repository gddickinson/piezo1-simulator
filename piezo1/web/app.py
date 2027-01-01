"""FastAPI web app for the PIEZO1 simulator: serves the front end in static/ and a read-only JSON API under /api.

Run with `python run_web.py` (http://127.0.0.1:8116, local only). `scripts/build_static.py` exports every path in
STATIC_ENDPOINTS to JSON for the GitHub Pages site, so keep that list in step with the GET routes below.
The 3-D coordinates and the full-model normal modes are static files served at static/structures/, not API calls;
they come from the git-ignored structure export (piezo1.web.structure_cache), which run_web.py builds on first run.
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import data, structure_cache

STATIC = Path(__file__).resolve().parent / "static"

app = FastAPI(title="PIEZO1 Simulator")
# Mounted before /static so it wins; check_dir=False lets the app import before the export exists (tests, CI).
app.mount("/static/structures", StaticFiles(directory=structure_cache.export_dir(), check_dir=False),
          name="structures")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/info")
def info():
    """Project summary and real counts for the home page."""
    return data.info()


@app.get("/api/structures")
def structures():
    """The three entries the viewer ships (metadata), the full curated catalogue, and the 7WLT mode summary."""
    return data.structures()


@app.get("/api/variants")
def variants():
    """68 curated and 232 ClinVar variants with their provenance, and the standing caveats on prediction."""
    return data.variants()


@app.get("/api/claims")
def claims():
    """Every documented number with its tolerance; the fast ones recomputed now. Plus the pre-registered tests."""
    return data.claims()


@app.get("/api/tutorials")
def tutorials():
    """The 13 built-in tutorials as prose and the 3 worksheets, with each step's entry and what it needs."""
    return data.tutorials()


@app.get("/api/parameters")
def parameters():
    """The whole parameter registry with units, bounds, kinds and resolved citations."""
    return data.parameters()


@app.get("/api/engine_parameters")
def engine_parameters():
    """The registered parameters the in-browser engines use, keyed by name."""
    return data.engine_parameters()


# GET paths (without the /api prefix) written to the static site as api/<path>.json.
STATIC_ENDPOINTS = ["/info", "/structures", "/variants", "/claims", "/tutorials", "/parameters",
                    "/engine_parameters"]
