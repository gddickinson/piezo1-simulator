"""Parameters for identifying and assessing candidate drug sites.

A real seam: every other table describes a channel, an alignment or a figure;
these describe **how a cavity detector is judged**. Round 3a exists because the
detector's defaults return grooves, not binding sites, on PIEZO1 -- so the
numbers here decide whether a later druggability score can mean anything.

The band and the scan axes are the dangerous ones. Each says in its
``source_note`` what it is *not* tuned to: none was chosen by looking at what
PIEZO1 returns.
"""

from __future__ import annotations

__all__ = ["SITE_PARAMETERS"]

_C = "Pocket calibration"

SITE_PARAMETERS = [
    dict(key="calibration.min_overlap", name="Minimum ligand overlap",
         value=0.5, unit="", minimum=0.0, maximum=1.0, kind="method",
         category=_C, citation="method_choice",
         source_note="majority rule: a pocket that holds fewer than half of a "
                     "bound ligand's heavy atoms is not that ligand's site. "
                     "Fixed before the scan; overlap is measured against atoms "
                     "the detector never saw.",
         description="Fraction of ligand heavy atoms inside a pocket's alpha "
                     "spheres for the site to count as recovered."),
    dict(key="calibration.max_rank", name="Maximum recovery rank", value=5,
         unit="", minimum=1, maximum=50, kind="method", category=_C,
         citation="method_choice",
         source_note="a user reads the top few cavities; a site ranked 20th "
                     "is not found in practice. Taken from the plan's own "
                     "acceptance test.",
         description="Worst rank at which a ligand-bearing pocket counts as "
                     "recovered."),
    dict(key="calibration.drug_volume_min", name="Drug-sized volume, lower",
         value=200.0, unit="A^3", minimum=50.0, maximum=1000.0,
         kind="convention", category=_C, citation="convention",
         source_note="the plan's acceptance band (200-3000 A^3), stated before "
                     "any measurement. Roughly a fragment-to-lead ligand's "
                     "van der Waals volume up to a cavity several times that; "
                     "NOT adjusted to what PIEZO1 returns.",
         description="Smallest cavity volume counted as drug-sized."),
    dict(key="calibration.drug_volume_max", name="Drug-sized volume, upper",
         value=3000.0, unit="A^3", minimum=500.0, maximum=20000.0,
         kind="convention", category=_C, citation="convention",
         source_note="the plan's acceptance band, stated before any "
                     "measurement; generous on purpose (a 700 A^3 ligand "
                     "sits in a cavity well under half this). NOT adjusted to "
                     "what PIEZO1 returns.",
         description="Largest cavity volume counted as drug-sized."),
    dict(key="calibration.scan_r_max_lo", name="Scan: r_max, low", value=4.5,
         unit="A", minimum=2.0, maximum=20.0, kind="method", category=_C,
         citation="method_choice",
         source_note="brackets the registered pockets.r_max (5.5) on both "
                     "sides; chosen before any benchmark was run",
         description="Lowest alpha-sphere maximum radius the scan tries."),
    dict(key="calibration.scan_r_max_hi", name="Scan: r_max, high", value=6.5,
         unit="A", minimum=2.0, maximum=20.0, kind="method", category=_C,
         citation="method_choice",
         source_note="as scan_r_max_lo; beyond this the radius filter stops "
                     "excluding the open surface",
         description="Highest alpha-sphere maximum radius the scan tries."),
    dict(key="calibration.scan_r_max_n", name="Scan: r_max, points", value=5,
         unit="", minimum=1, maximum=20, kind="method", category=_C,
         citation="method_choice",
         source_note="evenly spaced so the registered default is on the grid",
         description="Number of r_max values tried."),
    dict(key="calibration.scan_min_neighbours_lo",
         name="Scan: burial count, low", value=0, unit="", minimum=0,
         maximum=200, kind="method", category=_C, citation="method_choice",
         source_note="0 switches the burial filter off, so the scan includes "
                     "the unfiltered detector as a reference point",
         description="Lowest burial neighbour count the scan tries."),
    dict(key="calibration.scan_min_neighbours_hi",
         name="Scan: burial count, high", value=40, unit="", minimum=0,
         maximum=200, kind="method", category=_C, citation="method_choice",
         source_note="above the registered default (30); a membrane protein is "
                     "surrounded by lipid rather than water, so burial is "
                     "the setting most likely not to transfer",
         description="Highest burial neighbour count the scan tries."),
    dict(key="calibration.scan_min_neighbours_n",
         name="Scan: burial count, points", value=5, unit="", minimum=1,
         maximum=20, kind="method", category=_C, citation="method_choice",
         source_note="evenly spaced so the registered default is on the grid",
         description="Number of burial neighbour counts tried."),
    dict(key="calibration.scan_cluster_distance_lo",
         name="Scan: cluster distance, low", value=1.0, unit="A", minimum=0.5,
         maximum=10.0, kind="method", category=_C, citation="method_choice",
         source_note="below this single linkage stops joining spheres of one "
                     "cavity at all",
         description="Lowest clustering distance the scan tries."),
    dict(key="calibration.scan_cluster_distance_hi",
         name="Scan: cluster distance, high", value=2.0, unit="A", minimum=0.5,
         maximum=10.0, kind="method", category=_C, citation="method_choice",
         source_note="the registered pockets.cluster_distance; larger values "
                     "are what percolates a surface into one object",
         description="Highest clustering distance the scan tries."),
    dict(key="calibration.scan_cluster_distance_n",
         name="Scan: cluster distance, points", value=5, unit="", minimum=1,
         maximum=20, kind="method", category=_C, citation="method_choice",
         source_note="evenly spaced so the registered default is on the grid",
         description="Number of clustering distances tried."),
    dict(key="calibration.max_pockets_reported", name="Pockets kept per entry",
         value=1000, unit="", minimum=30, maximum=100000, kind="method",
         category=_C, citation="method_choice",
         source_note="effectively all of them. find_pockets keeps 30 by "
                     "default, ranked by volume x burial, which would hide "
                     "any drug-sized cavity ranked below the largest grooves "
                     "-- the very thing the size distribution is for",
         description="Cap on pockets returned when measuring a size "
                     "distribution."),
]

_D = "Druggability"
_S = "Site mechanics"

SITE_PARAMETERS += [
    dict(key="sites.weight_enclosure", name="Druggability weight: enclosure",
         value=0.85, unit="", minimum=0.0, maximum=1.0, kind="method",
         category=_D, citation="method_choice",
         source_note="set against the analytic cases, never the benchmark: "
                     "at 0.7/0.3 a fully apolar open patch scored 0.39, so "
                     "composition was rescuing a pocket with nothing over it; "
                     "0.85/0.15 puts it at 0.26. The benchmark ranking was "
                     "run after, and its sensitivity to this choice is in "
                     "the Task 3 report. Enclosure leads because it is the one term "
                     "that is a property of the cavity's geometry rather than "
                     "of the residues lining it, and it is what separates a "
                     "pocket from a groove on any protein; the weights are a "
                     "judgement, and the ablation in the Task 3 report shows "
                     "what each carries.",
         description="Relative weight of the ray-cast enclosure term in the "
                     "druggability score."),
    dict(key="sites.weight_hydrophobic", name="Druggability weight: hydrophobic",
         value=0.15, unit="", minimum=0.0, maximum=1.0, kind="method",
         category=_D, citation="method_choice",
         source_note="set with the enclosure weight (see there). Drug-binding "
                     "pockets are enriched in apolar lining. The weight is "
                     "kept below enclosure's as a prior: composition is a "
                     "property of the walls rather than of the cavity, and "
                     "is unavailable on a backbone-only entry, where the "
                     "score falls back to enclosure alone. No benchmark "
                     "result informed it.",
         description="Relative weight of the apolar lining fraction in the "
                     "druggability score."),
    dict(key="sites.min_lining_residues", name="Minimum lining residues",
         value=3, unit="", minimum=1, maximum=50, kind="method", category=_D,
         citation="method_choice",
         source_note="a guard against undefined fractions, nothing more: a "
                     "pocket with no lining has no composition to take, and "
                     "one with one or two residues gives a fraction that is "
                     "0, 0.5 or 1 by construction. Deliberately low; it is "
                     "not a size filter and must not be raised to remove "
                     "small pockets (that would reintroduce volume).",
         description="Fewest lining residues a pocket may have to be scored."),
    dict(key="sites.enclosure_max_spheres", name="Spheres sampled for enclosure",
         value=40, unit="", minimum=1, maximum=1000, kind="method",
         category=_D, citation="method_choice",
         source_note="a pocket has tens to hundreds of alpha spheres; the "
                     "ray cast is the expensive step and its mean converges "
                     "well before all of them are used. Evenly spaced in the "
                     "pocket's own order, so deterministic.",
         description="Most alpha spheres per pocket the enclosure ray cast "
                     "is run from."),
    dict(key="sites.min_side_chain_fraction",
         name="Side-chain coverage needed for composition", value=0.5,
         unit="", minimum=0.0, maximum=1.0, kind="method", category=_D,
         citation="method_choice",
         source_note="composition is a statement about side chains. If fewer "
                     "than half the lining residues (glycine excepted) have "
                     "any, it would be a statement about the backbone, so it "
                     "is reported unavailable. 11ZC has none at all.",
         description="Fraction of non-glycine lining residues that must have "
                     "side-chain atoms for the composition terms to exist."),
    dict(key="sites.null_min_pool", name="Smallest pool a null may draw from",
         value=20, unit="", minimum=5, maximum=500, kind="method",
         category=_D, citation="method_choice",
         source_note="a percentile against a null of m distinct pockets cannot "
                     "resolve finer than 1/m, and drawing n > m with "
                     "replacement only repeats the same pockets. Below this "
                     "the null refuses rather than quote a percentile whose "
                     "precision is invented. Chosen before any real pool was "
                     "counted.",
         description="Fewest distinct non-anchor pockets a random-pocket null "
                     "may be drawn from."),
    dict(key="sites.null_volume_tolerance", name="Null volume matching, relative",
         value=0.25, unit="", minimum=0.01, maximum=1.0, kind="method",
         category=_D, citation="method_choice",
         source_note="the drug-sized band (200-3000 A^3) holds 556 of 566 "
                     "pockets on 7WLT, so matching to it matches nothing; "
                     "matching to the anchor pocket's own volume is the "
                     "version that can. +/-25% is a round width, not tuned to "
                     "the pool it leaves.",
         description="Relative half-width around an anchor pocket's volume "
                     "inside which null pockets are drawn."),
    dict(key="sites.spring_scale_occupied", name="Spring scale among lining residues",
         value=2.0, unit="", minimum=1.0, maximum=10.0, kind="method",
         category=_S, citation="method_choice",
         source_note="the wedge model (a bound ligand stiffens the contacts it "
                     "sits between) fixes the FORM of the perturbation, after "
                     "Botello-Smith's wedge picture; it fixes no value, and no "
                     "measured ligand-induced stiffening exists for PIEZO1. 2 is "
                     "a round doubling. MEASURED: the pocket ranking is invariant "
                     "to it (30 pockets of 7WLT, scale 2 vs 1.5/4/10: Spearman "
                     "0.9987/0.9978/0.9884; the shift is ~linear in the scale), so "
                     "the arbitrary value does not change which pocket ranks "
                     "where, only the magnitude, which is not interpretable. The "
                     "statistic is a sensitivity to the lining, not a prediction "
                     "of a ligand's effect.",
         description="Factor applied to every spring between two lining "
                     "residues when computing the stiffening overlap shift."),
    dict(key="sites.null_draws", name="Size-matched null draws",
         value=100, unit="", minimum=10, maximum=5000, kind="method",
         category=_S, citation="method_choice",
         source_note="a percentile against n draws resolves 1/n; 100 gives 1%. "
                     "Measured cost on 7WLT: a table-statistic draw is "
                     "negligible, a draw of the Hessian-rebuilding wedge "
                     "statistic is 3.2 s (about 5 min for 100), so 100 is "
                     "the ceiling for the wedge null and only the cheap "
                     "statistics are drawn by default.",
         description="Random compact residue patches drawn per null."),
    dict(key="sites.null_size_tolerance", name="Null patch size tolerance, relative",
         value=0.1, unit="", minimum=0.0, maximum=0.5, kind="method",
         category=_S, citation="method_choice",
         source_note="a patch of exactly the pocket's lining count would make "
                     "every draw the same size and the null's spread an "
                     "undercount; +/-10% is a round width, not tuned to any "
                     "pocket.",
         description="Relative half-width around the pocket's scored lining "
                     "count inside which a null patch's size is drawn."),
    dict(key="sites.n_modes_mechanics", name="Modes in the perturbed network",
         value=20, unit="", minimum=6, maximum=100, kind="method",
         category=_S, citation="method_choice",
         source_note="enough low modes that the perturbed gating mode is among "
                     "them when it re-orders (the gating mode is 3rd of 20 on "
                     "7WLT). More only costs eigensolver time.",
         description="Lowest non-rigid modes computed after the springs are "
                     "scaled, among which the gating mode is searched for."),
    dict(key="sites.min_scored_fraction",
         name="Lining fraction a derived quantity must cover", value=0.5,
         unit="", minimum=0.0, maximum=1.0, kind="method", category=_S,
         citation="method_choice",
         source_note="the same majority rule as sites.min_side_chain_fraction: "
                     "a mean over fewer than half the lining is a statement "
                     "about the part that happens to be scored (the blade tips "
                     "are where coverage is worst), so it is reported as "
                     "None. Applied to constraint, PIEZO2 conservation and "
                     "the modelled-in-a-state check alike.",
         description="Fraction of a candidate's lining residues that must "
                     "carry a value (or be modelled) before a quantity "
                     "derived from them is reported."),
    dict(key="sites.state_match_min_overlap",
         name="Lining share that makes two states' cavities the same one",
         value=0.5, unit="", minimum=0.0, maximum=1.0, kind="method",
         category=_S, citation="method_choice",
         source_note="majority rule, as calibration.min_overlap: a cavity in "
                     "another state is the same candidate only if it contains "
                     "at least half of this candidate's lining residues. "
                     "Chosen before any state was compared.",
         description="Fraction of a candidate's lining residues a pocket in "
                     "another gating state must share to count as the same "
                     "cavity."),
    dict(key="sites.annotation_min_shared",
         name="Residues shared with an annotation to report overlap", value=1,
         unit="residues", minimum=1, maximum=10, kind="convention",
         category=_S, citation="convention",
         source_note="any shared residue is reported: this is a pointer to "
                     "what to read, not a statistic, and a threshold would "
                     "hide a one-residue overlap with a curated gate residue.",
         description="Lining residues a pocket must share with a curated "
                     "functional group or a resolved lipid's contacts for the "
                     "overlap to be listed."),
    dict(key="sites.null_inside_percentile",
         name="Null percentile above which mechanics is called outside it",
         value=97.5, unit="percentile", minimum=50.0, maximum=100.0,
         kind="convention", category=_S, citation="convention",
         source_note="the upper limit of a two-sided 95% band, the usual "
                     "convention. Used only to word the per-row caveat; no "
                     "row is re-ranked or filtered by it.",
         description="Controlled null percentile a pocket's PRS statistic "
                     "must reach for the row not to be flagged as inside the "
                     "size-matched null."),
    dict(key="sites.region_majority",
         name="Lining fraction that assigns a candidate to the core or blade",
         value=0.5, unit="", minimum=0.5, maximum=1.0, kind="method",
         category=_S, citation="method_choice",
         source_note="a plain majority: a candidate is called core when at "
                     "least this fraction of its lining lies in the pore "
                     "module (outer helix, cap, inner helix, CTD) and blade "
                     "when it lies in THU1-7, otherwise mixed. Used only to "
                     "label rows and to form the two groups of the "
                     "core-versus-blade comparison (a recorded null); chosen before any "
                     "identity was looked at and no row is filtered by it.",
         description="Fraction of a candidate's lining that must fall in the "
                     "pore module (or the blade) for the row to be labelled "
                     "with that region."),
]
