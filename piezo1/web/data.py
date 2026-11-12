"""Payloads for the web API, read from the committed resources and the project's own registries.

Nothing here computes structure: coordinates and modes are exported (not committed) by ``piezo1.web.export`` into the
cache ``piezo1.web.structure_cache`` manages; this module reads only that export's ``index.json``.
What *is* computed at request time is cheap and comes from the project's own code: the ``fast`` claims of
``analysis.claims`` (closed-form physics, no downloads), recomputed and shown beside their recorded values.
"""
from __future__ import annotations

import json
from functools import lru_cache
from ..config import RESOURCE_DIR
from . import structure_cache

SHIPPED = ("8YEZ", "7WLT", "7WLU")
#: Parameters the browser engines read, so every number on those pages has its registry entry beside it.
ENGINE_PARAMETERS = ("anm.cutoff", "anm.gamma", "anm.d0", "anm.symmetry_tolerance", "anm.n_modes",
                     "geometry.radial_bins", "geometry.sphere_trim", "dome.delta_area", "dome.delta_g0",
                     "membrane.kappa", "membrane.thickness", "dome.published_radius_closed",
                     "dome.idealised_center_height")


def _resource(name: str) -> dict:
    return json.loads((RESOURCE_DIR / name).read_text())


@lru_cache(maxsize=1)
def references() -> dict:
    refs = _resource("references.json")["references"]
    return {r["key"]: {k: r.get(k) for k in ("key", "title", "authors", "journal", "year", "pmid", "doi")}
            for r in refs}


def cite(key: str | None) -> dict | None:
    return references().get(key) if key else None


def parameters() -> list[dict]:
    from ..parameters import PARAMETERS
    rows = []
    for p in _resource("parameters.json")["parameters"]:
        row = {k: p.get(k) for k in ("key", "name", "value", "unit", "minimum", "maximum", "kind", "category",
                                     "citation", "source_note", "description")}
        row["value"] = PARAMETERS.value(p["key"])
        row["reference"] = cite(p.get("citation"))
        rows.append(row)
    return rows


def engine_parameters() -> dict:
    """Registry entries the browser engines read, and Guo & MacKinnon's Figure 7 numbers as the project records them."""
    from ..physics.dome_idealised import PUBLISHED_FIGURE7
    by_key = {p["key"]: p for p in parameters()}
    fig7 = {k: {"value": v, "tolerance": tol, "where": where} for k, (v, tol, where) in PUBLISHED_FIGURE7.items()}
    return {"parameters": {k: by_key[k] for k in ENGINE_PARAMETERS}, "published_figure7": fig7,
            "figure7_reference": cite("guo2017")}


def _export_index() -> dict:
    path = structure_cache.export_dir() / "index.json"
    if not path.exists():
        raise FileNotFoundError(f"{path} missing: the structure export has not been built "
                                "(python -m piezo1.web.structure_cache, or python run_web.py)")
    return json.loads(path.read_text())


def structures() -> dict:
    """Shipped entries (metadata only), the full catalogue from structures.json, and the 7WLT mode summary."""
    index = _export_index()
    catalogue = [{k: e.get(k) for k in ("pdb", "file", "title", "protein", "numbering", "species", "state",
                                       "gating", "resolution", "year", "journal", "pmid", "doi", "note")}
                 for e in _resource("structures.json")["entries"]]
    return {"shipped": index["shipped"], "catalogue": catalogue, "modes": index["modes"]}


def variants() -> dict:
    cur = _resource("variants.json")
    clin = _resource("variants_clinvar.json")
    on_8yez = set(_export_index()["residues_8yez"])
    curated = [{**v, "reference": cite(_pmid_key(v.get("pmid"))), "on_8yez": "8YEZ" in v.get("modelled_in", [])}
               for v in cur["variants"]]
    clinvar = [{**v, "on_8yez": v["residue"] in on_8yez, "mechanism_reference": cite(v.get("mechanism_citation"))}
               for v in clin["variants"]]
    from ..analysis.prediction_record import what_it_means
    return {"curated": curated, "clinvar": clinvar,
            "curated_note": cur["note"], "curated_numbering": cur["numbering"],
            "clinvar_note": clin["note"], "clinvar_source": clin["source"],
            "condition_map": clin["condition_map"], "structures_checked": cur["structures_checked"],
            "caveats": what_it_means()}


def _pmid_key(pmid) -> str | None:
    if not pmid:
        return None
    for key, r in references().items():
        if str(r.get("pmid")) == str(pmid):
            return key
    return None


def claims() -> dict:
    """The claims registry with the fast claims recomputed now, plus every pre-registered test."""
    from ..analysis.claims import CLAIMS
    from ..analysis.prediction_record import ALL_PREREGISTERED
    rows = []
    for c in CLAIMS:
        value, error = None, ""
        if c.cost == "fast" and not c.frozen:
            try:
                value = float(c.compute())
            except Exception as exc:  # a fast claim may still need a download (e.g. the CDS)
                error = str(exc)
        rows.append({"key": c.key, "description": c.description, "expected": c.expected, "tolerance": c.tolerance,
                     "unit": c.unit, "document": c.document, "cost": c.cost, "published": c.published,
                     "frozen": c.frozen, "value": value, "error": error,
                     "within": None if value is None else abs(value - c.expected) <= c.tolerance})
    record = [{"round": e.round, "predictor": e.predictor, "n_gof": e.n_gof, "n_lof": e.n_lof,
               "cliffs_delta": e.cliffs_delta, "p_value": e.p_value, "conclusion": e.conclusion,
               "document": e.document} for e in ALL_PREREGISTERED]
    return {"claims": rows, "preregistered": record}


def info() -> dict:
    s = _resource("structures.json")["entries"]
    v = _resource("variants.json")["variants"]
    c = _resource("variants_clinvar.json")["variants"]
    from ..analysis.claims import CLAIMS
    from ..analysis.prediction_record import ALL_PREREGISTERED
    return {"title": "PIEZO1 Simulator", "repo": "piezo1-simulator",
            "counts": {"catalogue_entries": len(s),
                       "deposited": sum(1 for e in s if e.get("state") != "predicted"),
                       "predicted": sum(1 for e in s if e.get("state") == "predicted"),
                       "curated_variants": len(v), "clinvar_variants": len(c),
                       "parameters": len(_resource("parameters.json")["parameters"]),
                       "claims": len(CLAIMS), "preregistered_tests": len(ALL_PREREGISTERED),
                       "domains": len(_resource("domains.json")["domains"]),
                       "references": len(references())},
            "shipped": list(SHIPPED)}
