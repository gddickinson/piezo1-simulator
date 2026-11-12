"""Web interface: a FastAPI app plus a plain ES-module front end, exported as a static GitHub Pages site.

Contents:
    app.py              routes under /api (STATIC_ENDPOINTS are exported by scripts/build_static.py)
    data.py             the read-only payloads the routes return, built from the committed resources
    static/             index.html, theme, page modules, the WebGL viewer and the JS engines
    static/structures/  C-alpha traces of 8YEZ, 7WLT and 7WLU and the 7WLT modes, written by
                        scripts/make_web_data.py from the wwPDB entries (CC0)

Run: python run_web.py  (http://127.0.0.1:8116)
"""
