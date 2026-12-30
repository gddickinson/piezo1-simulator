"""Every way to get a confident wrong number, driven until the guard fires.

The register in `piezo1.ui.hazards` is prose until something makes each guard
actually refuse. So each test here **constructs the dangerous situation** and
asserts the guard responds — a guard nobody has watched fail is not evidence
that it works.

Runs on the offscreen Qt platform with real widgets, following
`test_ui_analysis.py`, because the hazards Round 50 audits are hazards *of the
interface* and mocks would prove nothing about it.
"""

from __future__ import annotations

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from piezo1.parameters import PARAMETERS, reset, set_value  # noqa: E402
from piezo1.ui.hazards import HAZARDS, Hazard, by_status, unguarded  # noqa: E402

pytest.importorskip("PyQt6.QtWidgets")
from PyQt6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        try:
            app = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return app


@pytest.fixture(autouse=True)
def clean_registry():
    reset()
    yield
    reset()


# ------------------------------------------------------- the register

def test_every_hazard_is_completely_specified():
    assert HAZARDS, "the register must not be empty"
    for hazard in HAZARDS:
        assert isinstance(hazard, Hazard)
        assert hazard.status in {"guarded", "by-design", "accepted"}
        for field in ("scenario", "wrong", "guard"):
            assert len(getattr(hazard, field)) > 30, (
                f"{hazard.key}.{field} is too vague to check")
        assert hazard.where, f"{hazard.key} does not say where its guard lives"


def test_an_accepted_hazard_says_what_to_do_instead():
    """Recording a hazard is not enough if a user is left with no recourse."""
    for hazard in unguarded():
        assert "instead" in hazard.guard.lower() or "use " in hazard.guard.lower(), (
            f"{hazard.key} is accepted but offers no alternative")


def test_the_guard_modules_named_in_the_register_exist():
    """A register pointing at a deleted module is worse than no register."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "piezo1"
    for hazard in HAZARDS:
        for path in (p.strip() for p in hazard.where.split(",")):
            assert (root / path).exists(), f"{hazard.key} names missing {path}"


# --------------------------------------- modified registry is never silent

def test_a_result_window_states_the_parameter_set_it_used():
    from piezo1.ui.result_dialog import provenance_line

    assert "documented defaults" in provenance_line("8YEZ", "human")
    set_value("pore.step", 0.5)
    warned = provenance_line("8YEZ", "human")
    assert "NON-DEFAULT" in warned
    assert "pore.step" in warned
    assert "docs/SCIENCE.md" in warned, (
        "the warning must say what the number cannot be compared with")


def test_the_stamp_records_the_state_at_compute_time_not_at_read_time(qapp):
    """The window is non-modal and can outlive the registry state.

    A stamp recomputed on read would quietly agree with whatever the registry
    says later, which is exactly the failure — the numbers in the window were
    computed under the old set.
    """
    from piezo1.ui.result_dialog import ResultDialog

    dialog = ResultDialog("t", {"conductance_pS": 27.4},
                          structure_name="8YEZ", species="human")
    assert "documented defaults" in dialog.provenance

    set_value("pore.step", 0.5)
    assert "documented defaults" in dialog.provenance, (
        "the stamp changed after the fact; it must describe the computation")


def test_a_number_shown_while_overridden_carries_the_warning(qapp):
    from piezo1.ui.result_dialog import ResultDialog

    set_value("pore.step", 0.5)
    dialog = ResultDialog("t", {"bottleneck_A": 0.76}, structure_name="8YEZ")
    assert "NON-DEFAULT" in dialog.provenance


def test_exported_reports_still_carry_their_own_banner():
    """The report path is independent of the dialog path; both must warn."""
    from piezo1.analysis.report import collect_provenance

    set_value("pore.step", 0.5)
    prov = collect_provenance()
    assert prov.parameter_overrides
    assert any("NOT comparable" in w for w in prov.warnings)


def test_verify_claims_refuses_against_a_modified_registry():
    """It refuses outright rather than returning results marked incomparable.

    The stronger behaviour: a caller who ignores a flag still cannot get a
    drift report computed under someone else's parameters, and the message
    names the way to do it on purpose.
    """
    from piezo1.analysis.claims import CLAIMS, verify_claims

    set_value("kinetics.t50_measured", 3.5)
    claim = [c for c in CLAIMS if c.key == "kinetics.t50"]
    with pytest.raises(RuntimeError, match="cannot verify documented numbers"):
        verify_claims(claims=claim, verbose=False)

    # And it can still be done deliberately, which is what makes the refusal a
    # guard rather than an obstruction.
    results = verify_claims(claims=claim, verbose=False, allow_overrides=True)
    assert results and not results[0].comparable


# ------------------------------- companion structures and the primary

def test_a_result_window_names_the_structure_it_used(qapp):
    """With several structures displayed, the number must say which one."""
    from piezo1.ui.result_dialog import ResultDialog

    dialog = ResultDialog("Ion permeation", {"g_pS": 27.4},
                          structure_name="11ZC", species="human")
    assert "11ZC" in dialog.provenance
    assert "human numbering" in dialog.provenance


def test_an_unnamed_structure_is_reported_as_unknown_not_omitted():
    from piezo1.ui.result_dialog import provenance_line

    assert "unknown structure" in provenance_line("", "")


def test_analyses_use_the_primary_structure_not_a_companion():
    """Read off the code path, which is the thing that must stay true."""
    import inspect

    from piezo1.ui import tabular_analyses

    source = inspect.getsource(tabular_analyses.TabularAnalysisMixin
                               ._run_registry_analysis)
    assert "self.structure" in source
    assert "companion" not in source.lower(), (
        "the analysis path must not consult the companion map")


# ----------------------------------------- cross-species numbering

def test_the_overlay_refuses_a_pair_that_shares_no_numbering():
    """Driven rather than grepped: the guard is watched refusing each case.

    Reading the source for a variable name asserted that a particular
    *implementation* was present, which is how it went stale — the guard was
    rewritten in Round 83 to identify the protein rather than trust the
    registry's species label, and the grep failed while the hazard was more
    strongly guarded than before. Three pairs must be refused and one must go
    through.
    """
    from piezo1.config import STRUCTURE_DIR
    from piezo1.core import Structure
    from piezo1.ui.overlay_controller import OverlayController

    def load(pdb):
        path = STRUCTURE_DIR / f"{pdb}.cif"
        if not path.exists():
            pytest.skip(f"{pdb} not downloaded — run python -m piezo1.io.fetch")
        return Structure.from_file(path)

    class _Window:
        def __init__(self, structure):
            self.structure, self.record = structure, None

        def _set_status(self, message):
            self.status = message

    reference = load("7WLT")
    controller = OverlayController(_Window(reference))

    for pdb, expected in (("8YEZ", "different species"),
                          ("6KG7", "different proteins"),
                          ("6LQI", "canonical numbering")):
        refusal = controller._numbering_refusal(pdb, load(pdb))
        assert refusal and expected in refusal, f"{pdb}: {refusal!r}"

    # ...and the pair the overlay exists for still goes through.
    assert controller._numbering_refusal("7WLU", load("7WLU")) == ""


def test_the_pair_the_numbering_refuses_can_still_be_compared_by_shape():
    """The refusal above costs a real comparison. This is what buys it back.

    7WLT (mouse PIEZO1) against 6KG7 (mouse PIEZO2) is refused by every mode
    that joins on residue number, and correctly so — matching by number gives
    a confident 47.9 Å. Fitted by shape alone, with no numbers used anywhere,
    it is a measurement: the two paralogues' chain-A traces superpose over
    hundreds of residues, and the TM-score says how much of each that was.
    """
    from piezo1.config import STRUCTURE_DIR
    from piezo1.core import Structure
    from piezo1.ui.overlay_controller import OverlayWorker

    paths = {pdb: STRUCTURE_DIR / f"{pdb}.cif" for pdb in ("7WLT", "6KG7")}
    missing = [pdb for pdb, path in paths.items() if not path.exists()]
    if missing:
        pytest.skip(f"{missing} not downloaded — run python -m piezo1.io.fetch")
    reference = Structure.from_file(paths["7WLT"])
    mobile = Structure.from_file(paths["6KG7"])

    result = OverlayWorker(reference, mobile, "structural")._superpose()
    assert result.meta["mode"] == "structural"
    assert result.n_common >= 100, (
        f"only {result.n_common} residues aligned between two PIEZO "
        f"paralogues; that is not a comparison")
    assert result.rmsd < 8.0, f"RMSD {result.rmsd:.1f} Å is not a fit"
    assert 0.0 < result.meta["tm_score"] <= 1.0
    assert result.meta["identity"] is None or 0.0 <= result.meta["identity"] <= 1.0
    assert result.per_residue, "nothing to colour the reference by"


def test_no_constant_offset_exists_between_the_two_numbering_systems():
    """The reason the overlay must refuse, measured rather than asserted."""
    from piezo1.core.sequence import human_to_mouse

    offsets = {human_to_mouse(r) - r for r in (600, 1200, 1800, 2400)
               if human_to_mouse(r) is not None}
    assert len(offsets) > 1, (
        "a single offset would make cross-species alignment safe; it is not")


# ------------------------------------------- caveats and the record

def test_no_tabular_analysis_is_shown_without_a_caveat():
    """`interactions` was an empty string until Round 50."""
    from piezo1.ui.tabular_analyses import CAVEATS

    for key, text in CAVEATS.items():
        assert text.strip(), f"{key} is displayed with no caveat"
        assert len(text) > 60, f"{key}'s caveat is too short to be a warning"


def test_the_prediction_caveat_still_refuses_to_soften():
    from piezo1.analysis.prediction_record import headline, what_it_means

    assert "not predict" in headline().lower()
    joined = " ".join(what_it_means()).lower()
    assert "five tests, five" in joined or "five nulls" in joined


def test_hidden_categories_cannot_change_what_is_measured():
    """Visibility is a render property; the entity map decides what is used."""
    import inspect

    from piezo1.ui import appearance

    source = inspect.getsource(appearance)
    for banned in ("ANALYSES[", "pore_profile(", "detect_interactions("):
        assert banned not in source, (
            f"appearance.py calls {banned} — visibility must not reach an analysis")


def test_sessions_record_what_was_viewed_and_never_a_result():
    import inspect

    from piezo1.io import session

    source = inspect.getsource(session)
    for banned in ("bottleneck", "conductance", "cliffs_delta", "wetting"):
        assert banned not in source, (
            f"session.py mentions {banned}; sessions must not carry results")


def test_a_stale_analysis_result_never_reaches_the_new_structure(qapp):
    """The positive control for `stale_analysis_lands_on_a_new_structure`.

    Constructed rather than waited for: a worker's result is delivered after the
    structure it was launched on has been replaced, and the guard has to drop
    it. Before Round 88 it was stored, plotted **and drawn** — the pore surface
    and the calcium field both refresh straight off it.
    """
    from piezo1.ui.analysis_controller import AnalysisController

    class _Panel:
        def __init__(self): self.plotted, self.messages = False, []
        def set_busy(self, *a, **k): pass
        def set_message(self, kind, text): self.messages.append(text)
        def set_pore(self, *a, **k): self.plotted = True
        def set_pockets(self, *a, **k): pass
        def set_top_residues(self, *a, **k): pass

    class _Drawn:
        def __init__(self): self.refreshed = 0
        def refresh(self): self.refreshed += 1

    class _Win:
        def __init__(self, st):
            self.structure = st
            self.analysis_panel = _Panel()
            self.pore_surface = _Drawn()
            self.nanodomain = _Drawn()
            self.status = "the load's own message"
        def _set_status(self, text): self.status = text

    launched_on, displayed = object(), object()
    win = _Win(displayed)
    ctl = AnalysisController(win)
    ctl._for_structure = launched_on

    ctl._on_finished("pore", {"profile": object(), "hydration": None,
                              "hydrophobicity": None})
    assert ctl.pore is None
    assert not win.analysis_panel.plotted
    assert win.pore_surface.refreshed == 0 and win.nanodomain.refreshed == 0
    assert win.status == "the load's own message"
    assert any("discarded" in m for m in win.analysis_panel.messages)


def test_the_register_covers_the_three_hazards_the_round_named():
    keys = {h.key for h in HAZARDS}
    assert {"cross_species_overlay", "companion_mistaken_for_primary",
            "modified_registry_unmarked"} <= keys
    assert not by_status("accepted"), (
        "an accepted hazard must be listed in ROADMAP.md as well")


# --------------------------------------------------- Round 93: imported results

def test_an_imported_result_cannot_be_shown_without_saying_whose_it_is():
    """The hazard: an external project's evolutionary numbers read as this
    project's physics. A coloured trimer looks the same either way."""
    from piezo1.analysis.report import ANALYSES
    from piezo1.core.family import load_family_findings
    from piezo1.ui.tabular_analyses import CAVEATS

    assert "AN EXTERNAL PROJECT'S RESULTS" in CAVEATS["family"]
    assert "THE PER-RESIDUE VALUES ARE THE CENSUS'S" in CAVEATS["constraint"]
    for key in ("family", "constraint", "disease", "coreperiphery", "piezo3"):
        assert key in ANALYSES and key in CAVEATS

    findings = load_family_findings()
    assert findings.provenance["source_project"] == "piezo_genes"
    assert findings.provenance["source_commit"]
    # And the result payload itself names the source, not only the caveat.
    payload = ANALYSES["family"](None, "human")
    assert findings.source in payload["source"]


def test_the_importer_refuses_a_source_it_cannot_verify_against(tmp_path):
    """The other half of the guard: a rebuild with no census must write
    nothing rather than re-stamping the resource with a fresh date."""
    import subprocess
    import sys
    from pathlib import Path

    from piezo1.config import PROJECT_ROOT, RESOURCE_DIR

    before = (RESOURCE_DIR / "family_findings.json").read_bytes()
    result = subprocess.run(
        [sys.executable,
         str(Path(PROJECT_ROOT) / "scripts" / "build_family_findings.py"),
         "--source", str(tmp_path)],
        capture_output=True, text=True, timeout=300)
    assert result.returncode != 0 and "REFUSED" in result.stderr
    assert (RESOURCE_DIR / "family_findings.json").read_bytes() == before


def test_a_partition_dependent_result_is_reported_under_both_partitions():
    """The hazard: a boundary choice reported as a finding."""
    from piezo1.analysis.disease_geography import PARTITIONS, both_partitions

    result = both_partitions()
    assert set(result["results"]) == set(PARTITIONS)
    significance = {r.significant for r in result["results"].values()}
    if len(significance) > 1:
        assert "boundary" in result["verdict"], (
            "the two partitions disagree and the verdict does not say so")
    disputed = result["disputed"]
    assert "n_residues" in disputed and isinstance(disputed["pathogenic"], list), (
        "the disputed band's own pathogenic residues must be named, or "
        "'boundary-dependent' is an excuse rather than something checkable")
    if len(significance) > 1:
        assert disputed["pathogenic"], "a boundary-dependent verdict with no residue in the disputed band"


def test_a_prediction_versus_experiment_splay_is_not_paralogue_divergence(
        structure_by_id):
    """The hazard: a property of the predictor read as evolutionary divergence.

    The guard is that the control exists and is measurable, so the caveat is
    backed by a number rather than a claim.
    """
    from piezo1.analysis.core_periphery import compare
    from piezo1.ui.tabular_analyses import CAVEATS

    assert "SAME PROTEIN" in CAVEATS["coreperiphery"]

    prediction = structure_by_id("AF-E2JF22-F1-model_v6")
    experiment = structure_by_id("6B3R")
    paralogue_a, paralogue_b = structure_by_id("7WLT"), structure_by_id("9VEE")
    if any(s is None for s in (prediction, experiment, paralogue_a, paralogue_b)):
        pytest.skip("the entries this control needs are not all downloaded")

    same_protein = compare(prediction, experiment, "AF mouse", "6B3R")
    cross = compare(paralogue_a, paralogue_b, "7WLT", "9VEE")
    assert same_protein.splay_ratio > 4 * cross.splay_ratio
    assert cross.cross_paralogue and not same_protein.cross_paralogue
