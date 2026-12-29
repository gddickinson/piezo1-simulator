"""The druggability scorer, and whether it means anything.

The analytic cavity and surface patch separate on enclosure *whatever the
scorer is*, so passing them says little; they are here because they are the
only cases with an answer known without the scorer. What can say something is
the benchmark: the scorer run on the deposited complexes Task 3a calibrated the
detector against, asking where it ranks the pocket that holds the bound
ligand. That result is pinned honestly -- it ranks the site in the better half
on every entry and does **not** beat the detector's own order -- rather than
tuned until it looks good.
"""

import copy
from pathlib import Path

import numpy as np
import pytest

from piezo1.analysis import druggability as dg
from piezo1.analysis import druggability_benchmark as db
from piezo1.analysis import druggability_cases as cases
from piezo1.analysis import pocket_calibration as pc
from piezo1.analysis.pockets import Pocket
from piezo1.parameters import PARAMETERS as _P

PKG = Path(dg.__file__).resolve().parent.parent

#: Same small grid test_pocket_calibration uses: the full registered scan is
#: minutes, and the shape of the result is visible on three clustering distances.
SMALL = {"r_max": [5.5], "min_neighbours": [30.0],
         "cluster_distance": [1.5, 1.75, 2.0]}


def _cavity(radius=6.0, **kw):
    return cases.analytic_cavity(radius, **kw)


def _patch(radius=6.0, **kw):
    return cases.analytic_surface_patch(radius, **kw)


# ------------------------------------------------------ the analytic cases

def test_an_analytic_enclosed_cavity_scores_high_and_a_surface_patch_does_not():
    """Known answers without any code here: a cavity of constructed volume
    fully enclosed by a shell, and a convex patch with nothing over it. Both
    sides are asserted, so a scorer that returns one value for everything
    fails one of them."""
    assert dg.druggability_score(*_cavity()).score > 0.6
    assert dg.druggability_score(*_patch()).score < 0.3


def test_enclosure_is_the_term_that_separates_them():
    """The two share their alpha spheres exactly, so volume is matched; the
    components must show the separation is the walls."""
    c, p = dg.druggability_score(*_cavity()), dg.druggability_score(*_patch())
    assert abs(c.volume - p.volume) / c.volume < 0.25
    assert c.components["enclosure"] > 2 * p.components["enclosure"]
    # composition is matched too (both leucine), so it cannot be what separated
    assert c.hydrophobic_fraction == p.hydrophobic_fraction == 1.0
    assert c.components["contrib_enclosure"] > 5 * p.components["contrib_enclosure"]


def test_wall_coverage_lowers_enclosure_monotonically():
    """Remove the wall from the top, a quarter of the sphere at a time: the
    enclosure must fall at every step. A scorer insensitive to the wall, or
    sensitive in the wrong direction, fails here."""
    radius = 6.0
    n = 600
    i = np.arange(n) + 0.5
    phi, theta = np.arccos(1 - 2 * i / n), np.pi * (1 + 5 ** 0.5) * i
    shell = (radius + 3.0) * np.stack([np.cos(theta) * np.sin(phi),
                                       np.sin(theta) * np.sin(phi),
                                       np.cos(phi)], 1)
    seen = []
    for cut in (-2.0, 0.5, 0.0, -0.5):         # keep atoms with z/R below cut*R
        wall = shell[shell[:, 2] <= cut * (radius + 3.0)] if cut > -2.0 else shell
        seen.append(dg.druggability_score(
            cases.ball_pocket(radius, wall),
            cases.sphere_structure(wall)).enclosure)
    assert all(a > b for a, b in zip(seen, seen[1:])), seen   # strictly, every step
    assert seen[0] - seen[-1] > 0.3


def test_volume_enters_no_term():
    """Task 3a measured the band to separate nothing, so volume is reported
    only. Perturbing the *reported* volume is not enough -- a scorer reading
    sphere radii or the sphere count as a size proxy would pass that -- so the
    spheres themselves are scaled and duplicated, and the score must move
    only through enclosure (and, for these, not at all)."""
    pocket, st = _cavity()
    base = dg.druggability_score(pocket, st)
    w_e, w_h = (_P.value("sites.weight_enclosure"),
                _P.value("sites.weight_hydrophobic"))

    def only_enclosure(s):
        # the score is exactly the weighted terms; nothing else is in it
        return s.score == pytest.approx(
            (w_e * s.enclosure + w_h * s.hydrophobic_fraction) / (w_e + w_h))

    assert only_enclosure(base)
    big = copy.deepcopy(pocket)
    big.meta["volume"] = pocket.volume * 10
    scaled = dg.druggability_score(big, st)
    assert scaled.volume == pytest.approx(10 * base.volume)
    assert scaled.score == base.score

    fat = copy.deepcopy(pocket)                 # every sphere twice the radius
    fat.radii = pocket.radii * 2.0
    s_fat = dg.druggability_score(fat, st)
    assert s_fat.score == base.score

    twin = copy.deepcopy(pocket)                # every sphere present twice
    twin.centers = np.repeat(pocket.centers, 2, axis=0)
    twin.radii = np.repeat(pocket.radii, 2)
    s_twin = dg.druggability_score(twin, st)
    assert only_enclosure(s_twin)
    assert s_twin.enclosure == pytest.approx(base.enclosure, abs=0.02)
    assert not [k for k in base.components if "volume" in k or "sphere_count" in k]


def test_depth_and_charge_are_reported_not_scored():
    s = dg.druggability_score(*_cavity())
    assert s.hull_depth > 0
    assert not hasattr(s, "depth")      # renamed: it is not burial depth
    assert not [k for k in s.components if "depth" in k or "charged" in k]


# ------------------------------------------------- composition and refusals

def test_the_lining_composition_is_exact_on_a_constructed_wall():
    """Half leucine, a quarter aspartate, a quarter serine: 0.5 / 0.25 / 0.25."""
    pocket, st = _cavity()
    k = np.arange(st.n_atoms) % 4
    st.res_name[:] = np.where(k < 2, "LEU", np.where(k == 2, "ASP", "SER"))
    s = dg.druggability_score(pocket, st)
    # the lining is every wall atom, so the fractions are the construction's
    assert s.hydrophobic_fraction == pytest.approx(0.5, abs=0.02)
    assert s.charged_fraction == pytest.approx(0.25, abs=0.02)
    assert s.polar_fraction == pytest.approx(0.25, abs=0.02)
    assert s.hydrophobic_fraction + s.charged_fraction + s.polar_fraction == \
        pytest.approx(1.0)


def test_hydrophobic_fraction_is_unavailable_without_side_chains():
    """A wall of backbone atoms only (the 11ZC situation): composition is
    nan and listed, not computed from backbone, and the score is enclosure."""
    s = dg.druggability_score(*_cavity(atom_name="CA"))
    assert "hydrophobic_fraction" in s.unavailable
    assert s.hydrophobic_fraction != s.hydrophobic_fraction      # nan, not 0.0
    assert s.components["weight_total_applied"] == _P.value("sites.weight_enclosure")
    assert s.score == pytest.approx(s.enclosure)
    full = dg.druggability_score(*_cavity())
    assert "hydrophobic_fraction" not in full.unavailable


def test_hydrophobic_fraction_is_unavailable_on_the_real_open_structure(structure_by_id):
    st = structure_by_id("11ZC")
    if st is None:
        pytest.skip("11ZC not downloaded; run python -m piezo1.io.fetch")
    assert set(np.unique(st.atom_name[st.mask_protein()])) <= {"N", "CA", "C", "O"}
    ranked = dg.detect_and_rank(st, {"r_max": 5.5, "min_neighbours": 30.0,
                                     "cluster_distance": 1.75})
    assert ranked
    for s in ranked[:5]:
        assert "hydrophobic_fraction" in s.unavailable
        assert np.isnan(s.hydrophobic_fraction)
        assert s.score == pytest.approx(s.enclosure)


def test_a_pocket_with_no_lining_residues_is_refused_not_scored():
    """find_pockets can return a cluster whose lining is empty on a sparse
    entry; dividing by len(residues) would return a number from nothing."""
    empty = Pocket(index=1, centers=np.zeros((1, 3)), radii=np.array([3.5]))
    with pytest.raises(ValueError, match="no lining"):
        dg.druggability_score(empty, structure=None)


def test_a_pocket_with_no_spheres_or_too_few_lining_residues_is_refused():
    with pytest.raises(ValueError, match="no alpha spheres"):
        dg.druggability_score(Pocket(1, np.zeros((0, 3)), np.zeros(0)), None)
    few = Pocket(1, np.zeros((1, 3)), np.array([3.5]), residues=(1, 2),
                 buriedness=0.5)
    with pytest.raises(ValueError, match="fewer than"):
        dg.druggability_score(few, None)


def test_a_single_alpha_sphere_with_a_lining_scores_finitely():
    pocket, st = _cavity()
    one = copy.deepcopy(pocket)
    one.centers, one.radii = pocket.centers[:1], pocket.radii[:1]
    one.meta["volume"] = 4 / 3 * np.pi * float(one.radii[0]) ** 3
    s = dg.druggability_score(one, st)
    assert np.isfinite(s.score) and 0.0 <= s.score <= 1.0


def test_a_lining_spanning_two_chains_is_one_pocket_not_two_halves():
    """Real trimers *repeat residue numbers across chains*, so a lining keyed
    on ``res_seq`` alone silently merges protomers. The wall is built with the
    same res_seq on chains A and B; every (chain, res_seq) is a distinct
    residue, so n_lining must equal the number of lining atoms, not the number
    of distinct residue numbers. Fails against a res_seq-only key."""
    pocket, st = _cavity()
    n = st.n_atoms
    half = n // 2
    st2 = copy.deepcopy(st)
    st2.res_seq[:] = np.arange(n) % half
    st2.chain[:half], st2.chain[half:] = "A", "B"
    two = dg.druggability_score(pocket, st2)
    assert len(set(st2.res_seq.tolist())) <= half
    assert two.n_lining == len(pocket.atom_indices)
    assert two.n_lining > len(set(st2.res_seq[pocket.atom_indices].tolist()))
    assert two.components["n_chains"] == 2.0
    one = dg.druggability_score(pocket, st)     # same geometry, one chain
    assert one.components["n_chains"] == 1.0
    assert two.score == one.score               # not halved by a per-chain mean


def test_a_cross_chain_pocket_on_the_real_trimer_is_reported_as_such(structure_by_id):
    st = structure_by_id("7WLT")
    if st is None:
        pytest.skip("7WLT not downloaded; run python -m piezo1.io.fetch")
    ranked = dg.detect_and_rank(st, {"r_max": 5.5, "min_neighbours": 30.0,
                                     "cluster_distance": 1.75})
    assert max(s.components["n_chains"] for s in ranked) >= 2.0


# ---------------------------------------------------- ranking and settings

def test_rank_pockets_is_sorted_and_drops_what_it_cannot_score():
    a, st = _cavity()
    b = copy.deepcopy(a)                 # same lining, but 200 A from the protein
    b.centers = b.centers + 200.0
    b.index = 2
    bad = Pocket(index=3, centers=np.zeros((1, 3)), radii=np.array([3.5]))
    ranked = dg.rank_pockets([b, bad, a], st)
    assert len(ranked) == 2                         # the unscorable one is dropped
    assert {s.pocket_index for s in ranked} == {1, 2}
    assert ranked[0].pocket_index == 1              # the cavity outranks the patch
    assert ranked[0].score > ranked[1].score


def test_detection_settings_travel_with_every_score():
    st = cases.sphere_structure(np.random.default_rng(0).normal(size=(400, 3)) * 8)
    given = {"r_max": 5.0, "min_neighbours": 20.0, "cluster_distance": 1.5}
    scored = dg.detect_and_rank(st, given)
    assert scored, "the constructed blob must yield at least one pocket"
    for s in scored:
        assert s.components["settings_declared"] == 1.0
        assert [s.components[f"det_{k}"] for k in given] == list(given.values())
    undeclared = dg.druggability_score(*_cavity())
    assert undeclared.components["settings_declared"] == 0.0
    assert undeclared.components["det_cluster_distance"] == \
        _P.value("pockets.cluster_distance")


@pytest.fixture
def stored(tmp_path, monkeypatch):
    path = tmp_path / "chosen.json"
    monkeypatch.setattr(dg, "_settings_path", lambda: path)
    return path


def test_chosen_settings_are_read_from_a_store_never_scanned_implicitly(stored,
                                                                      monkeypatch):
    """The scan is minutes; chosen_detection_settings must be a file read.
    With nothing stored it raises (and must not call the scan)."""
    monkeypatch.setattr(dg, "recovering_settings", lambda: pytest.fail("scan ran"))
    with pytest.raises(RuntimeError, match="precompute"):
        dg.chosen_detection_settings()


def test_chosen_detection_settings_applies_the_calibration_rule(stored, monkeypatch):
    """precompute consumes pocket_calibration.chosen_settings rather than a
    rule of its own: of two recovering settings the one nearer the registry
    defaults is stored and returned; none recovering gives None."""
    reg = {k: _P.value(f"pockets.{k}")
           for k in ("r_max", "min_neighbours", "cluster_distance")}
    near = {**reg, "cluster_distance": 1.75}
    far = {**reg, "cluster_distance": 1.0, "r_max": 4.5}
    monkeypatch.setattr(dg, "recovering_settings", lambda: [far, near])
    assert dg.precompute_chosen_settings() == near
    assert dg.chosen_detection_settings() == near
    monkeypatch.setattr(dg, "recovering_settings", lambda: [])
    assert dg.precompute_chosen_settings() is None
    assert dg.chosen_detection_settings() is None


def test_a_stale_stored_choice_is_refused_not_used(stored, monkeypatch):
    """The key covers the benchmark list and every calibration.* / pockets.*
    parameter: change any and the stored choice must stop being served."""
    monkeypatch.setattr(dg, "recovering_settings",
                        lambda: [{"r_max": 5.5, "min_neighbours": 30.0,
                                  "cluster_distance": 1.75}])
    dg.precompute_chosen_settings()
    assert dg.chosen_detection_settings()["cluster_distance"] == 1.75
    key = "calibration.min_overlap"
    old = _P.value(key)
    try:
        _P.set_value(key, old * 0.9)
        with pytest.raises(RuntimeError, match="precompute"):
            dg.chosen_detection_settings()
    finally:
        _P.reset(key)
    assert dg.chosen_detection_settings()["cluster_distance"] == 1.75
    monkeypatch.setattr(dg, "BENCHMARK", dg.BENCHMARK[:2])   # a different benchmark
    with pytest.raises(RuntimeError, match="precompute"):
        dg.chosen_detection_settings()


def test_the_context_cache_follows_an_in_place_change_and_is_bounded():
    """A morph moves structure.xyz in place; a hull built on the old
    coordinates would score the new ones against the old walls."""
    pocket, st = _cavity()
    before = dg.druggability_score(pocket, st)
    st.xyz[:] = st.xyz * 4.0            # walls pulled far away, in place
    after = dg.druggability_score(pocket, st)
    assert after.enclosure < before.enclosure - 0.5
    for _ in range(dg._CACHE_SIZE + 3):
        dg.druggability_score(*_cavity())
    assert len(dg._CACHE) <= dg._CACHE_SIZE


def test_the_limitations_are_on_the_module_surface():
    text = " ".join(dg.KNOWN_LIMITATIONS)
    assert "does not beat the detector" in text and "max_rank" in text
    assert "fragments" in text and "not burial depth" in text
    assert "Rank 1 on PIEZO1 is not a site" in dg.__doc__
    assert "miss the registered ``calibration.max_rank`` of 5" in dg.__doc__


def test_the_top_piezo1_pockets_are_small_saturated_fragments(structure_by_id):
    """Pins the limitation so it cannot silently disappear: on 7WLT at the
    chosen settings the five top-ranked pockets are small enclosed fragments,
    not drug-sized cavities. If this stops holding, the docstring's warning is
    out of date and so is anything built on it -- update both."""
    st = structure_by_id("7WLT")
    if st is None:
        pytest.skip("7WLT not downloaded; run python -m piezo1.io.fetch")
    ranked = dg.detect_and_rank(st, {"r_max": 5.5, "min_neighbours": 30.0,
                                     "cluster_distance": 1.75})
    top = ranked[:5]
    assert all(s.n_lining < 15 for s in top), [s.n_lining for s in top]
    assert all(s.enclosure > 0.95 for s in top), [s.enclosure for s in top]
    # and they are not special: no more residues than the median pocket here
    # (11), which is the fragmentation the docstring describes
    assert max(s.n_lining for s in top) <= np.median([s.n_lining for s in ranked])


def test_calibration_reports_the_known_cases_and_the_refusals():
    out = dg.calibration()
    assert out["cavity"]["score"] > 0.6 > 0.3 > out["patch"]["score"]
    assert out["refused"] == {"no_spheres": True, "no_lining": True}


# --------------------------------------------------------------- the firewall

def test_the_geometric_scorer_cannot_read_the_curated_ligand_sites():
    """Recovering the Yoda1 pocket is only evidence if the scorer was never
    told where it is. Enforced in the source, as test_martini does."""
    for name in ("druggability.py", "druggability_cases.py"):
        src = (PKG / "analysis" / name).read_text()
        assert "ligands" not in src
        assert "yoda" not in src.lower()
        assert "1718" not in src


# ------------------------------------------------- the benchmark, on real data

@pytest.fixture(scope="module")
def chosen():
    try:
        for entry, _ in pc.BENCHMARK:
            pc._load(entry)
    except Exception as exc:                       # offline, no cache
        pytest.skip(f"benchmark unavailable: {exc}")
    found = pc.chosen_settings(pc.recovering_settings(grid=SMALL))
    assert found, "no setting in the small grid recovers every benchmark site"
    return found


@pytest.fixture(scope="module")
def ranking(chosen):
    return db.benchmark_ranking(chosen)


def test_the_true_site_ranks_better_than_chance_on_every_benchmark_entry(ranking):
    """The check that can say something. Four deposited complexes, none a
    PIEZO; the pocket holding the ligand must rank in the better half of that
    entry's pockets by *score*. Chance is the middle, so a scorer that is
    constant, random or inverted fails it. This is the criterion; what the
    scorer actually achieved (top third everywhere, 4-10 where the detector's
    own order says 1-2) is pinned in the next test, not hidden."""
    for entry, r in ranking.items():
        assert r["site_overlap"] >= _P.value("calibration.min_overlap"), entry
        assert r["rank"] < r["expected_random_rank"], (entry, r["rank"], r["n_scored"])


def test_the_score_does_not_beat_the_detectors_own_order(ranking):
    """Recorded as a finding and pinned so it cannot be forgotten: the
    detector's volume-times-burial order already puts the site at rank 1-2,
    and this score never does better. If it ever does, promote it."""
    for entry, r in ranking.items():
        assert r["rank"] >= r["detector_rank"], (entry, r)
    assert sum(r["rank"] > r["detector_rank"] for r in ranking.values()) >= 3


def test_site_rank_responds_to_the_order_it_is_given(chosen, monkeypatch):
    """Calibrates the bookkeeping: feed the ranking back reversed and the
    site's rank must become exactly n + 1 - rank. A site_rank that ignored the
    order would not move."""
    entry, lig = pc.BENCHMARK[1]                    # 3PTB, the smallest
    real = db.site_rank(entry, lig, chosen)
    orig = db.rank_pockets
    monkeypatch.setattr(db, "rank_pockets",
                        lambda *a, **k: list(reversed(orig(*a, **k))))
    flipped = db.site_rank(entry, lig, chosen)
    assert flipped["rank"] == real["n_scored"] + 1 - real["rank"]
    assert flipped["rank"] != real["rank"]


def test_every_score_on_the_benchmark_carries_its_settings(ranking, chosen):
    for r in ranking.values():
        assert r["settings"] == dict(chosen)
