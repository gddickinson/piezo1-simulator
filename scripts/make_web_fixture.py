"""Python reference values for the web interface's JS engines (anm_engine.js, dome_engine.js).

    python scripts/make_web_fixture.py          # writes tests/fixtures/web_engine_fixture.json
    python scripts/make_web_fixture.py --check  # exit 1 if the committed fixture is stale

Every value is computed by the project's own code (``physics.anm``, ``structure.geometry``,
``physics.dome_idealised``, ``physics.dome``) on the coordinates the web interface ships in
shipped by the web interface (the structure export in the git-ignored cache, built by
``python -m piezo1.web.structure_cache``), so the node tests compare like with like.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from piezo1.parameters import PARAMETERS as _P  # noqa: E402
from piezo1.physics.anm import ANM  # noqa: E402
from piezo1.physics.dome import DomeModel  # noqa: E402
from piezo1.physics.dome_idealised import flattening_series, guo2017_dome  # noqa: E402
from piezo1.structure.geometry import fit_sphere, measure_dome  # noqa: E402
from piezo1.structure.superpose import kabsch  # noqa: E402
from piezo1.web import structure_cache  # noqa: E402

DATA = structure_cache.export_dir()
FIXTURE = ROOT / "tests" / "fixtures" / "web_engine_fixture.json"
#: Reduced elastic networks the node test re-solves: (stride, cutoff A, spring).
ANM_CASES = [(12, 40.0, "inverse_square"), (16, 40.0, "inverse_square"), (16, 40.0, "uniform")]
TENSIONS = [0.0, 1.0, 2.5, 5.0, 7.5, 10.0]


def _xyz(flat) -> np.ndarray:
    return np.asarray(flat, dtype=float).reshape(-1, 3)


def dome_cases() -> list[dict]:
    out = []
    for pdb in ("7WLT", "7WLU", "8YEZ"):
        d = json.loads((DATA / f"{pdb}.json").read_text())
        blocks = [_xyz(b) for b in d["xyz"]]
        for keep in (None, list(range(25, 39))):
            pts = np.array([t["xyz"] for t in d["tm_points"] if keep is None or t["helix"] in keep])
            g = measure_dome(blocks, pts)
            out.append({"pdb": pdb, "keep": keep, "radius_A": g.radius_of_curvature, "depth_A": g.dome_depth,
                        "footprint_A": g.footprint_radius, "area_A2": g.dome_area,
                        "projected_A2": g.projected_area, "rmse_A": g.sphere.rmse,
                        "n_used": g.sphere.n_points, "axis_direction": g.axis.direction.tolist()})
        s = fit_sphere(np.array([t["xyz"] for t in d["tm_points"]]))
        out[-1]["plain_fit"] = {"radius_A": s.radius, "center": s.center.tolist(), "rmse_A": s.rmse}
    return out


def anm_cases() -> list[dict]:
    m = json.loads((DATA / "7WLT_modes.json").read_text())
    curved, flat = _xyz(m["curved_xyz"]), _xyz(m["flat_fitted_xyz"])
    per = len(curved) // 3
    out = []
    for stride, cutoff, spring in ANM_CASES:
        idx = np.arange(0, per, stride)
        cb = [curved[p * per:(p + 1) * per][idx] for p in range(3)]
        fb = np.vstack([flat[p * per:(p + 1) * per][idx] for p in range(3)])
        anm = ANM.from_trimer(cb, cutoff=cutoff, spring=spring).build()
        modes = anm.calc_modes(n_modes=20)
        anm.label_symmetry(modes)
        c = np.vstack(cb)
        rot, ct, cm = kabsch(fb, c)
        disp = ((fb - cm) @ rot.T + ct - c).ravel()
        ov = np.abs(modes.overlap(disp))
        sym = modes.symmetry == "A"
        out.append({"stride": stride, "cutoff": cutoff, "spring": spring, "n_sites": int(anm.n_sites),
                    "n_components": int(modes.meta["n_components"]),
                    "eigenvalues": modes.eigenvalues.tolist(), "character": modes.character.tolist(),
                    "symmetry": [str(s) for s in modes.symmetry], "overlap": ov.tolist(),
                    "cumulative_overlap": modes.cumulative_overlap(disp).tolist(),
                    "best_A": int(np.argmax(np.where(sym, ov, -1))) if sym.any() else -1,
                    "collectivity": [modes.collectivity(i) for i in range(modes.n_modes)]})
    return out


def idealised() -> dict:
    dome = guo2017_dome()
    series = flattening_series(dome)
    return {"dome": dome.as_dict(), "leaflet_radii": list(dome.leaflet_radii()),
            "series_n": len(series),
            "series": {str(i): vars(series[i]) for i in (0, 1, 30, len(series) - 1)}}


def two_state() -> dict:
    m = DomeModel()
    return {"delta_area": m.delta_area, "delta_g0": m.delta_g0, "tensions": TENSIONS,
            "p_open": [float(m.open_probability(t)) for t in TENSIONS],
            "gating_energy": [float(m.gating_energy(t)) for t in TENSIONS],
            "t50_mnm": m.half_activation_mnm}


def build() -> dict:
    return {"parameters": {k: _P.value(k) for k in ("anm.d0", "anm.symmetry_tolerance", "geometry.radial_bins",
                                                    "geometry.sphere_trim", "membrane.kappa",
                                                    "membrane.thickness")},
            "dome": dome_cases(), "anm": anm_cases(), "idealised": idealised(), "two_state": two_state()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    fresh = build()
    if ap.parse_args().check:
        from numpy.testing import assert_allclose
        old = json.loads(FIXTURE.read_text())
        assert_allclose(_numbers(_invariant(old)), _numbers(_invariant(fresh)), rtol=1e-6, atol=1e-9)
        print("fixture is current")
        return 0
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_text(json.dumps(fresh, indent=1))
    print(f"wrote {FIXTURE.relative_to(ROOT)}")
    return 0


def _invariant(fx: dict) -> dict:
    """The part of the fixture that does not depend on the eigensolver's choice of basis.

    Within a near-degenerate E pair ARPACK's random start picks any rotation of the pair, so per-mode overlaps,
    characters and collectivities of E modes legitimately differ between runs and platforms. Eigenvalues, the A/E
    labels, the A-mode overlaps and the total cumulative overlap do not.
    """
    anm = [{"eigenvalues": c["eigenvalues"], "symmetry_is_A": [s == "A" for s in c["symmetry"]],
            "a_overlap": [o for o, s in zip(c["overlap"], c["symmetry"]) if s == "A"],
            "total": c["cumulative_overlap"][-1], "n_components": c["n_components"]} for c in fx["anm"]]
    return {**{k: v for k, v in fx.items() if k != "anm"}, "anm": anm}


def _numbers(obj) -> list[float]:
    """Every number in a JSON tree, in order (labels compared separately by the node test)."""
    if isinstance(obj, bool):
        return [float(obj)]
    if isinstance(obj, (int, float)):
        return [float(obj)]
    if isinstance(obj, dict):
        return [x for k in sorted(obj) for x in _numbers(obj[k])]
    if isinstance(obj, list):
        return [x for v in obj for x in _numbers(v)]
    return []


if __name__ == "__main__":
    raise SystemExit(main())
