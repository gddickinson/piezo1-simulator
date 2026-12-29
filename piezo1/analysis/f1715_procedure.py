"""Running ``docs/PREREGISTRATION_SITES.md`` once, as written.

The mechanism half of the pre-registered F1715 test: frame and pair the
protomers (§5.1), restrict both entries to the residues modelled in all six
protomers (§1.1 step 4), run ``find_pockets`` **at registry defaults** (§3),
read per-protomer volumes under the contact definition of §1.1 step 5, apply
the shell evaluability of §1.1 steps 2-3, judge the negative control (§4
item 4) and hand the numbers to ``f1715_rule``. The arithmetic of the verdict
is not here; the coordinate facts are in ``f1715_coverage``.

Nothing in this module chooses a threshold, a residue or a detector setting:
residues arrive as arguments (the script that runs it holds the document's
numbers, and a test pins them to the document), constants come from the RULE
block, and a registry carrying an override is **refused**, because the
document says registry defaults and the run records the parameter set.

Interpretations the document leaves open, taken in the direction that cannot
help H1 and stated here rather than left implicit:

* a shell residue must lie in the common set *S* and keep a side-chain atom in
  both entries, in the paired protomer (a residue outside *S* is absent from
  both detections, so matched coverage does not hold for it);
* F1715's own median d, against which the control is judged, is taken over the
  protomers evaluable for F1715;
* the percolation control reads the flattened pocket's volume against the
  registered drug-sized band.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Sequence

import numpy as np

from ..config import REF_DIR
from ..core.structure import Structure
from ..parameters import PARAMETERS as _P
from ..structure.frame import standardise
from ..structure.protomers import well_resolved_chains
from ..structure.superpose import match_protomers
from .f1715_coverage import (confound_tag, has_side_chain, locate_residue,
                             side_chain_centroid, BACKBONE)
from .f1715_rule import (ControlProtomer, ProtomerVolumes, decide,
                         load_rule, percolation_control, weakest)
from .pockets import Pocket, find_pockets

__all__ = ["load_entry", "common_residues", "restrict", "pairings",
           "pocket_contacts", "slot_volumes", "shell_evaluable", "run_f1715",
           "other_entry_report"]


def load_entry(entry: str) -> Structure:
    return Structure.from_file(REF_DIR / "structures" / f"{entry}.cif")


def _protein(s: Structure) -> np.ndarray:
    return s.mask_protein() & ~s.hetero


def _modelled(s: Structure, chains: Sequence[str]) -> set[int]:
    per = [set(s.res_seq[s.mask_ca() & (s.chain == c)].tolist()) for c in chains]
    return set.intersection(*per)


def common_residues(a: Structure, b: Structure) -> set[int]:
    """Residues with a C-alpha in all three protomers of **both** entries."""
    return (_modelled(a, well_resolved_chains(a))
            & _modelled(b, well_resolved_chains(b)))


def restrict(s: Structure, common: set[int]) -> Structure:
    """Protein atoms of residues in ``common``, protomer chains only. What
    ``find_pockets`` is given, so its ``atom_indices`` index *this* array and
    not ``Structure.xyz`` (§1.1 step 5, Indexing)."""
    keep = (_protein(s) & np.isin(s.res_seq, sorted(common))
            & np.isin(s.chain, well_resolved_chains(s)))
    sub = s.subset(keep, name=f"{s.name}|S")
    assert sub.mask_protein().all() and not sub.hetero.any()   # indices map 1:1
    return sub


def _blocks(s: Structure, chains: Sequence[str], common: set[int]):
    res = np.array(sorted(common))
    out = []
    for c in chains:
        m = s.mask_ca() & (s.chain == c)
        seq, xyz = s.res_seq[m], s.xyz[m]
        out.append(xyz[np.searchsorted(seq, res)].astype(np.float64))
    return out


def pairings(curved: Structure, flat: Structure, common: set[int],
             ratio: float) -> tuple[list[tuple[int, ...]], dict]:
    """Every correspondence within ``ratio`` x the best RMSD (§5.1), best first.

    ``perm[k]`` is the flattened chain *index* paired with curved slot ``k``.
    More than one entry means the pairing is ambiguous, which the caller
    reports and evaluates under all of them.
    """
    cc, fc = well_resolved_chains(curved), well_resolved_chains(flat)
    m = match_protomers(_blocks(flat, fc, common), _blocks(curved, cc, common))
    best = m.all_rmsd[m.order]
    near = sorted((k for k, v in m.all_rmsd.items() if v < ratio * best),
                  key=lambda k: m.all_rmsd[k])
    if m.order not in near:
        near.insert(0, m.order)
    near = [m.order] + [k for k in near if k != m.order]
    return near, {"best": m.order, "rmsd": dict(m.all_rmsd),
                  "ambiguous": len(near) > 1,
                  "flipped": bool(m.handedness_flipped)}


# ----------------------------------------------------------------- contacts

def pocket_contacts(pocket: Pocket, s: Structure, chain: str, residue: int,
                    side_chain_only: bool = False) -> int:
    """Number of the pocket's lining atoms that belong to ``residue`` of
    ``chain``. ``s`` is the **restricted** structure the pocket was found in.
    Permissive reading (§1.1 step 5): any heavy atom. Strict: side chain only."""
    idx = pocket.atom_indices
    m = (s.chain[idx] == chain) & (s.res_seq[idx] == residue)
    if side_chain_only:
        m &= ~np.isin(s.atom_name[idx], list(BACKBONE))
    return int(m.sum())


def slot_volumes(pockets: Sequence[Pocket], s: Structure,
                 chains: Sequence[str], residue: int
                 ) -> tuple[list[float], list[Pocket | None]]:
    """V(entry, slot): the largest pocket attributed to each slot (§1.1 step 5).

    A pocket touching the residue in several protomers is attributed to the
    one where it has the most lining atoms of that residue, ties to the first
    slot, and is not counted for the others.
    """
    vols = [0.0] * len(chains)
    best: list[Pocket | None] = [None] * len(chains)
    for p in pockets:
        counts = [pocket_contacts(p, s, c, residue) for c in chains]
        if not any(counts):
            continue
        k = int(np.argmax(counts))                  # first maximum
        if p.volume > vols[k]:
            vols[k], best[k] = p.volume, p
    return vols, best


def _shell(s: Structure, chain: str, centre: np.ndarray, radius: float) -> set[int]:
    m = _protein(s) & (s.chain == chain)
    d = np.linalg.norm(s.xyz[m].astype(np.float64) - centre, axis=1)
    return set(s.res_seq[m][d <= radius].tolist())


def shell_evaluable(curved: Structure, c_chain: str, flat: Structure,
                    f_chain: str, residue: int, common: set[int],
                    radius: float) -> tuple[bool, str]:
    """§1.1 steps 2-3 for one paired protomer and one target residue."""
    cc = side_chain_centroid(curved, c_chain, residue)
    cf = side_chain_centroid(flat, f_chain, residue)
    if cc is None or cf is None:
        return False, f"residue {residue} has no modelled side-chain atom"
    shell = _shell(curved, c_chain, cc, radius) | _shell(flat, f_chain, cf, radius)
    bad = sorted(r for r in shell if r not in common
                 or not has_side_chain(curved, c_chain, r)
                 or not has_side_chain(flat, f_chain, r))
    if bad:
        return False, f"{len(bad)} shell residues not modelled in both: {bad[:8]}"
    return True, ""


# -------------------------------------------------------------------- the run

def _detect(s: Structure) -> list[Pocket]:
    """Registry defaults, only the truncation lifted (§1.1 step 4). A pocket
    cannot outnumber the atoms, so that is the cap."""
    return find_pockets(s, max_pockets=s.n_atoms)


def _entry_rows(vols, pockets, chains):
    return [{"chain": c, "volume": v,
             "n_lining": (len(p.residues) if p is not None else 0)}
            for c, v, p in zip(chains, vols, pockets)]


def run_f1715(curved_id: str, flat_id: str, target_human: int,
              control_human: int, control_name: str = "PHE",
              target_name: str = "PHE") -> dict:
    """The whole pre-registered test, once. Returns plain data (JSON-able)."""
    if _P.overrides():
        raise RuntimeError("registry carries overrides; the pre-registration "
                           "is at registry defaults: " + str(_P.overrides()))
    rule = load_rule()
    c0, f0 = load_entry(curved_id), load_entry(flat_id)
    t_c, t_f = (locate_residue(s, target_human, target_name) for s in (c0, f0))
    k_c, k_f = (locate_residue(s, control_human, control_name) for s in (c0, f0))
    if (t_c, k_c) != (t_f, k_f):
        raise ValueError("the two entries number the target differently; the "
                         "protomer correspondence is by residue number")
    target, ctrl = t_c, k_c
    curved, _ = standardise(c0)
    flat, _ = standardise(f0)
    cc, fc = well_resolved_chains(curved), well_resolved_chains(flat)
    if len(cc) != 3 or len(fc) != 3:
        raise ValueError("both entries need exactly three protomers")
    common = common_residues(curved, flat)
    perms, pair_info = pairings(curved, flat, common,
                                rule["ambiguous_pairing_rmsd_ratio"])

    sub_c, sub_f = restrict(curved, common), restrict(flat, common)
    pk_c, pk_f = _detect(sub_c), _detect(sub_f)
    (un_c, up_c), (un_f, up_f) = _detect_unmatched(curved), _detect_unmatched(flat)
    limit = _P.value("calibration.drug_volume_max")

    per_pairing, verdicts = [], []
    for perm in perms:
        fch = [fc[i] for i in perm]                 # flat chain of each slot
        v_c, p_c = slot_volumes(pk_c, sub_c, cc, target)
        v_f, p_f = slot_volumes(pk_f, sub_f, fch, target)
        w_c, q_c = slot_volumes(pk_c, sub_c, cc, ctrl)
        w_f, q_f = slot_volumes(pk_f, sub_f, fch, ctrl)
        u_c, _ = slot_volumes(un_c, up_c, cc, target)
        u_f, _ = slot_volumes(un_f, up_f, fch, target)

        f_rows, c_rows, notes = [], [], []
        for k in range(3):
            ev, why = shell_evaluable(curved, cc[k], flat, fch[k], target,
                                      common, rule["coverage_shell_A"])
            cev, cwhy = shell_evaluable(curved, cc[k], flat, fch[k], ctrl,
                                        common, rule["coverage_shell_A"])
            f_rows.append(ProtomerVolumes(k, ev, v_c[k], v_f[k], why))
            both = lambda pk, sub, ch: any(           # noqa: E731
                pocket_contacts(p, sub, ch, target) and pocket_contacts(p, sub, ch, ctrl)
                for p in pk)
            invalid = both(pk_c, sub_c, cc[k]) or both(pk_f, sub_f, fch[k])
            anyc = lambda pk, sub, ch, sc: any(       # noqa: E731
                pocket_contacts(p, sub, ch, ctrl, sc) for p in pk)
            c_rows.append(ControlProtomer(
                k, not invalid, cev, w_c[k], w_f[k],
                anyc(pk_c, sub_c, cc[k], True), anyc(pk_f, sub_f, fch[k], True),
                anyc(pk_c, sub_c, cc[k], False), anyc(pk_f, sub_f, fch[k], False)))
            notes.append({"slot": k, "curved_chain": cc[k], "flat_chain": fch[k],
                          "evaluable": ev, "why": why,
                          "control_evaluable": cev, "control_why": cwhy,
                          "control_valid": not invalid,
                          "unmatched_V_curved": u_c[k], "unmatched_V_flat": u_f[k]})

        floor, ratio = rule["min_flattened_volume_A3"], rule["max_curved_to_flattened_ratio"]
        resting = [p.slot for p in f_rows if p.evaluable and p.v_flat >= floor
                   and p.v_curved <= ratio * p.v_flat]
        tag_chains = [fch[k] for k in (resting or range(3))]
        tag = confound_tag(flat, target_human, tag_chains, target_name)
        verdict = decide(f_rows, c_rows, tag, rule)
        verdicts.append(verdict)
        perc = percolation_control([(k, v_f[k]) for k in resting], limit)
        per_pairing.append({
            "perm": list(perm), "tag": tag, "tag_chains": tag_chains,
            "f1715": [asdict(p) for p in f_rows],
            "control": [asdict(c) for c in c_rows],
            "protomers": notes, "verdict": asdict(verdict),
            "percolation": perc,
            "f1715_pockets_curved": _entry_rows(v_c, p_c, cc),
            "f1715_pockets_flat": _entry_rows(v_f, p_f, fch),
            "control_pockets_curved": _entry_rows(w_c, q_c, cc),
            "control_pockets_flat": _entry_rows(w_f, q_f, fch),
            "unmatched_f1715": {"curved": u_c, "flat": u_f}})
    final = weakest(verdicts)
    chosen = per_pairing[verdicts.index(final)]
    return {"curved": curved_id, "flat": flat_id, "rule": rule,
            "target_residue_in_entry": target, "control_residue_in_entry": ctrl,
            "n_common_residues": len(common),
            "pairing": {**pair_info, "rmsd": {"-".join(map(str, k)): v for k, v in pair_info["rmsd"].items()},
                        "best": list(pair_info["best"])},
            "n_pockets": {"curved_S": len(pk_c), "flat_S": len(pk_f),
                          "curved_full": len(un_c), "flat_full": len(un_f)},
            "pocket_volume_range": {
                "curved_S": _range(pk_c), "flat_S": _range(pk_f)},
            "verdict": final.name, "firm_null": final.firm_null,
            "route": final.route, "percolation": chosen["percolation"],
            "control_state": final.control.state, "per_pairing": per_pairing}


def _range(pockets: Sequence[Pocket]):
    v = [p.volume for p in pockets]
    return (min(v), max(v)) if v else None


def _detect_unmatched(s: Structure) -> tuple[list[Pocket], Structure]:
    """Endpoint 1: the same comparison unmatched -- whole protein, same
    defaults. The returned pockets' ``atom_indices`` index the protein-only
    array, so the structure handed on is protein-only too."""
    prot = s.subset(_protein(s), name=f"{s.name}|protein")
    return _detect(prot), prot


def other_entry_report(entry: str, target_human: int,
                       target_name: str = "PHE") -> dict:
    """Endpoints 2 and 3 (§4): an entry that is *not* part of the rule -- 8IXO,
    11ZC -- reported unmatched, per chain in its own order, never paired and
    never fed to the verdict. Carries what it models at the residue, because a
    cavity beside a missing side chain is what §1 says it is."""
    s0 = load_entry(entry)
    number = locate_residue(s0, target_human, target_name)
    s, _ = standardise(s0)
    chains = well_resolved_chains(s)
    pockets, prot = _detect_unmatched(s)
    vols, best = slot_volumes(pockets, prot, chains, number)
    return {"entry": entry, "residue_in_entry": number, "chains": chains,
            "atoms_modelled": {c: int(((s.chain == c) & (s.res_seq == number)
                                       & ~s.hetero).sum()) for c in chains},
            "volumes": _entry_rows(vols, best, chains),
            "n_pockets": len(pockets), "paired": False,
            "decides_the_verdict": False}
