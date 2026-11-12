"""Export the coarse-grained structures and normal modes the web interface draws.

Not committed: ``piezo1.web.structure_cache`` downloads the three entries from the RCSB into the
git-ignored cache and calls :func:`export_all` at deploy time (``scripts/build_static.py``) and on the
first ``python run_web.py``. It writes, into the cache's ``structures/`` directory:

* ``<ID>.json`` for 8YEZ (human, closed), 7WLT (mouse, curved) and 7WLU (mouse,
  flattened): the C-alpha trace of the residues resolved in all three protomers,
  in this project's canonical frame (C3 axis on +z, cytosolic side at -z), with
  the domain of each residue and the transmembrane surface points the dome
  measurement uses. Coordinates are rounded to 0.01 A.
* ``7WLT_modes.json``: the elastic-network modes of 7WLT over the residues it
  shares with 7WLU, labelled A/E by C3 character, each mode's overlap with the
  observed curved-to-flat displacement, and the fitted 7WLU coordinates.
* ``index.json``: the per-entry metadata and mode summary the API serves (see :func:`index_of`).

Everything is computed by the project's own code (``core.structure``,
``structure.frame``, ``structure.protomers``, ``structure.geometry``,
``physics.anm``); this module only selects and serialises. The coordinates are
derived from wwPDB entries, which are CC0: cite the entry IDs.

Every number that has a recorded claim is re-derived and checked against it
before anything is written (dome radius 9.72 nm, gating overlap 0.705): a web
page drawing coordinates that no longer reproduce the record would be a quiet
fork of the science.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

import numpy as np

from ..config import RESOURCE_DIR
from ..core.annotations import load_annotations
from ..core.structure import AA3TO1, Structure
from ..physics.anm import ANM
from ..structure.frame import standardise
from ..structure.geometry import measure_dome, tm_surface_by_chain
from ..structure.protomers import protomer_blocks, well_resolved_chains
from ..structure.superpose import kabsch, match_protomers

ENTRIES = {"8YEZ": "human", "7WLT": "mouse", "7WLU": "mouse"}
#: Modes exported with their vectors (the table carries all of N_MODES).
N_MODES, N_VECTORS = 30, 16
#: Keys of an entry file left out of index.json (the bulky per-residue arrays).
BULK = ("xyz", "domain_index", "sequence", "tm_points", "residues")


class ExportError(RuntimeError):
    """The export does not reproduce the project's records (or its input is missing)."""


def _r(a, nd=2):
    return np.round(np.asarray(a, dtype=float), nd).tolist()


def _registry() -> dict:
    entries = json.loads((RESOURCE_DIR / "structures.json").read_text())["entries"]
    return {e["pdb"]: e for e in entries if e.get("pdb")}


def _load(pdb: str, cif_dir: Path) -> Structure:
    path = Path(cif_dir) / f"{pdb}.cif"
    if not path.exists():
        raise ExportError(f"{path} missing: download it first (piezo1.web.structure_cache)")
    st, _frame = standardise(Structure.from_file(path), mode="canonical")
    return st


def _residue_names(st: Structure, chain: str, residues: np.ndarray) -> str:
    mask = st.mask_ca() & (st.chain == chain)
    names = dict(zip(st.res_seq[mask].tolist(), st.res_name[mask].tolist()))
    return "".join(AA3TO1.get(str(names[int(r)]), "X") for r in residues)


def export_structure(pdb: str, species: str, reg: dict, cif_dir: Path) -> dict:
    st = _load(pdb, cif_dir)
    blocks, residues = protomer_blocks(st)
    chains = well_resolved_chains(st)[:3]
    ann = load_annotations(species)
    domains = [d for d in ann.domains if not d.sub_element]
    names = [d.name for d in domains]
    dom_index = [names.index(d.name) if (d := ann.domain_at(int(r))) else -1 for r in residues]

    by_chain, resolved = tm_surface_by_chain(st, species)
    tm = [{"chain": ch, "helix": h, "xyz": _r(p)} for ch, pts in by_chain.items()
          for h, p in sorted(pts.items())]
    surface = np.array([t["xyz"] for t in tm])
    dome = measure_dome(blocks, surface)

    rec = reg.get(pdb, {})
    return {
        "id": pdb, "numbering": species, "protein": rec.get("protein"),
        "title": rec.get("title"), "state": rec.get("state"), "gating": rec.get("gating"),
        "resolution": rec.get("resolution"), "year": rec.get("year"), "journal": rec.get("journal"),
        "pmid": rec.get("pmid"), "doi": rec.get("doi"), "emdb": rec.get("emdb"), "note": rec.get("note"),
        "source": f"wwPDB entry {pdb} (RCSB mmCIF, CC0); C-alpha atoms only",
        "frame": "canonical: C3 axis on +z through the origin, cytosolic side at -z (piezo1.structure.frame)",
        "chains": chains, "residues": [int(r) for r in residues],
        "sequence": _residue_names(st, chains[0], residues),
        "xyz": [[c for row in _r(b) for c in row] for b in blocks],
        "domains": [{"name": d.name, "category": d.category, "color": d.color,
                     "start": d.start, "end": d.end, "source": d.source} for d in domains],
        "domain_index": dom_index,
        "tm_points": tm, "tm_helices_all_three": sorted(resolved),
        "dome_python": {"radius_nm": dome.radius_of_curvature / 10, "depth_nm": dome.dome_depth / 10,
                        "footprint_radius_nm": dome.footprint_radius / 10,
                        "dome_area_nm2": dome.dome_area / 100, "projected_area_nm2": dome.projected_area / 100,
                        "sphere_rmse_A": dome.sphere.rmse, "n_points": dome.n_atoms_used},
    }


def _b64_int8(v: np.ndarray) -> tuple[str, float]:
    """A mode as int8 (peak displacement = 127), base64. Returns (data, peak norm)."""
    peak = float(np.linalg.norm(v, axis=1).max())
    q = np.clip(np.round(v.reshape(-1) / peak * 127), -127, 127).astype(np.int8)
    return base64.b64encode(q.tobytes()).decode(), peak


def export_modes(curved: dict, flat: dict) -> dict:
    """The 7WLT modes over residues shared with 7WLU (the `anm.gating_overlap` claim).

    Follows ``analysis.claims_structural._gating_overlap``: common residues,
    protomer correspondence recovered, 7WLU superposed onto 7WLT, ANM at 15 A
    with inverse-square springs, overlap per mode.
    """
    def blocks(d, residues):
        index = {r: i for i, r in enumerate(d["residues"])}
        out = []
        for flatxyz in d["xyz"]:
            arr = np.asarray(flatxyz, dtype=float).reshape(-1, 3)
            out.append(arr[[index[r] for r in residues]])
        return out

    common = sorted(set(curved["residues"]) & set(flat["residues"]))
    cb, fb = blocks(curved, common), blocks(flat, common)
    match = match_protomers(cb, fb)
    fb = [fb[i] for i in match.order]
    anm = ANM.from_trimer(cb, cutoff=15.0, spring="inverse_square").build()
    modes = anm.calc_modes(n_modes=N_MODES)
    anm.label_symmetry(modes)
    rotation, translation, centroid = kabsch(np.vstack(fb), np.vstack(cb))
    fitted = (np.vstack(fb) - centroid) @ rotation.T + translation
    disp = (fitted - np.vstack(cb)).ravel()
    overlaps = np.abs(modes.overlap(disp))
    sym = np.array([s == "A" for s in modes.symmetry])
    best = int(np.argmax(np.where(sym, overlaps, -1)))
    vectors = []
    for m in sorted(set(range(N_VECTORS)) | {best}):
        data, peak = _b64_int8(modes.vectors[m])
        vectors.append({"mode": m, "int8_b64": data})
    return {
        "structure": "7WLT", "against": "7WLU", "residues": common,
        "n_sites": int(anm.n_sites), "cutoff_A": 15.0, "spring": "inverse_square",
        "n_components": int(modes.meta["n_components"]),
        "protomer_order_7WLU": list(match.order),
        "eigenvalues": _r(modes.eigenvalues, 6), "symmetry": [str(s) for s in modes.symmetry],
        "character": _r(modes.character, 4), "overlap": _r(overlaps, 4),
        "cumulative_overlap": _r(modes.cumulative_overlap(disp), 4),
        "best_A_mode": best, "best_A_overlap": float(overlaps[best]),
        "collectivity": [round(modes.collectivity(i), 4) for i in range(modes.n_modes)],
        "vectors": vectors, "vector_encoding": "int8 per coordinate, peak site displacement = 127, base64",
        "curved_xyz": [c for row in _r(np.vstack(cb)) for c in row],
        "flat_fitted_xyz": [c for row in _r(fitted) for c in row],
        "rmsd_A": float(np.sqrt(((fitted - np.vstack(cb)) ** 2).sum(1).mean())),
        "source": "physics.anm.ANM over the 7WLT C-alphas shared with 7WLU; 7WLU superposed by Kabsch",
    }


def index_of(entries: dict, modes: dict) -> dict:
    """What the API needs without the coordinates: entry metadata, 8YEZ's residues, the mode summary."""
    shipped = []
    for d in entries.values():
        meta = {k: v for k, v in d.items() if k not in BULK}
        meta.update(n_residues=len(d["residues"]), first=min(d["residues"]), last=max(d["residues"]),
                    n_tm_points=len(d["tm_points"]))
        shipped.append(meta)
    summary = {k: v for k, v in modes.items() if k not in ("vectors", "curved_xyz", "flat_fitted_xyz", "residues")}
    return {"shipped": shipped, "residues_8yez": entries["8YEZ"]["residues"], "modes": summary}


def export_all(cif_dir: Path, out_dir: Path) -> dict:
    """Export the three entries and the 7WLT modes; raise ExportError unless the claims still reproduce.

    Returns the summary numbers (dome radius, best A-mode overlap and its mode).
    """
    from ..analysis.claims import CLAIMS
    expected = {c.key: (c.expected, c.tolerance) for c in CLAIMS}
    reg = _registry()
    out = {pdb: export_structure(pdb, sp, reg, cif_dir) for pdb, sp in ENTRIES.items()}

    r, (want, tol) = out["7WLT"]["dome_python"]["radius_nm"], expected["dome.radius_7wlt"]
    if abs(r - want) > tol:
        raise ExportError(f"7WLT dome radius {r:.3f} nm does not reproduce the claim {want} +/- {tol}")
    modes = export_modes(out["7WLT"], out["7WLU"])
    o, (want, tol) = modes["best_A_overlap"], expected["anm.gating_overlap"]
    if abs(o - want) > tol:
        raise ExportError(f"gating overlap {o:.3f} does not reproduce the claim {want} +/- {tol}")

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for pdb, d in out.items():
        (out_dir / f"{pdb}.json").write_text(json.dumps(d, separators=(",", ":")))
    (out_dir / "7WLT_modes.json").write_text(json.dumps(modes, separators=(",", ":")))
    # Written last: its presence marks a complete export.
    (out_dir / "index.json").write_text(json.dumps(index_of(out, modes), separators=(",", ":")))
    return {"radius_7wlt_nm": r, "best_A_overlap": o, "best_A_mode": modes["best_A_mode"]}
