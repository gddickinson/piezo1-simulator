"""The ``sites`` command -- candidate drug sites, with their controls.

Split from ``cli.py`` along the seam ``cli_homology.py`` uses. The cost is said
before it is paid: the first run on an entry detects pockets in four gating
states and builds the mechanics null, about **two minutes**; a second run in
the same process is cached.

The table is in the detector's order -- the only ordering in this project that
has beaten anything -- and the summary line states how many rows are distinct
cavities. Nothing printed is a binding site.
"""

from __future__ import annotations

__all__ = ["cmd_sites", "add_sites_parser"]


def cmd_sites(args) -> int:
    import json

    from .analysis.report import ANALYSES
    from .cli import _default, _load

    structure = _load(args.structure)
    if not args.json:
        print(f"Assessing candidate sites on {args.structure}: four gating "
              "states and a mechanics null, about two minutes on the first "
              "run. Candidate sites only; read docs/DRUG_SITES.md.\n")
    result = ANALYSES["sites"](structure, args.species or "human",
                               top=args.top or 10)
    if args.json:
        print(json.dumps(result, indent=1, default=_default))
        return 0 if "error" not in result else 1
    if "error" in result:
        print(("REFUSED: " if result.get("refused") else "") + result["error"])
        return 1
    print(result["summary"], "\n")
    print(f"{'rank':>4s} {'pocket':>6s} {'cavity':>10s} {'lining':>6s} "
          f"{'vol A3':>8s} {'shape rank':>10s} {'ctrl pct':>8s} {'PIEZO2':>6s}")
    for r in result["candidates"]:
        cavity = ("distinct" if r["distinct_cavity"]
                  else f"= row {r['same_cavity_as']}")
        ctrl = r["gate_response_controlled_null_percentile"]
        p2 = r["piezo2_conserved"]
        print(f"{r['rank']:4d} {r['pocket_index']:6d} {cavity:>10s} "
              f"{r['n_lining']:6d} {r['volume_A3'] or 0:8.0f} "
              f"{str(r['shape_score_rank']):>10s} "
              f"{'n/a' if ctrl is None else format(ctrl, '.1f'):>8s} "
              f"{'n/a' if p2 is None else format(p2, '.2f'):>6s}")
    print(f"\nEvidence ceiling: {result['evidence_ceiling']}.\n"
          f"{result['ranking_basis']}\n\nNot done: "
          + "; ".join(result["refusals"]) + ".")
    return 0


def add_sites_parser(sub, common) -> None:
    """Register the command. Called from ``cli.build_parser``."""
    p = sub.add_parser(
        "sites", parents=[common],
        help="candidate drug sites on a catalogued entry, in the detector's "
             "order, with the controls they failed (about two minutes)")
    p.add_argument("structure", nargs="?", default="7WLT")
    p.add_argument("--species", choices=["human", "mouse"])
    p.add_argument("--top", type=int, help="rows to assess (default 10)")
    p.set_defaults(func=cmd_sites)
