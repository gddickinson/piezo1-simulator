"""Web interface: a FastAPI app plus a plain ES-module front end, exported as a static GitHub Pages site.

Contents:
    app.py              routes under /api (STATIC_ENDPOINTS are exported by scripts/build_static.py)
    data.py             the read-only payloads the routes return, built from the committed resources
    export.py           derives the C-alpha traces of 8YEZ, 7WLT, 7WLU and the 7WLT modes from the mmCIF files,
                        refusing to write unless they reproduce the recorded claims
    structure_cache.py  the git-ignored cache (web_cache/): RCSB downloads with retries, export on demand,
                        and the build-time checks (dome radius, gating overlap, variant placement)
    static/             index.html, theme, page modules, the WebGL viewer and the JS engines; the export is
                        served at static/structures/ from the cache (never committed)

Run: python run_web.py  (http://127.0.0.1:8116)
"""
