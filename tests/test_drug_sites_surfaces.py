"""The candidate-site registry's three surfaces: CLI, report entry, Explore.

A ranked table of "drug sites" is the most over-readable thing this project can
produce, so the tests are about what the surfaces are **not allowed to lose**:
the distinct-cavity count (a plain ``list`` slice drops it, silently), the
refusal (an entry whose numbering cannot be read is a result, not a crash), and
the caveat in the first sentence. The synthetic cases are built so the answer is
known without running the two-minute assessment; one real run checks that the
payload is what ``assess`` itself says.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

pytest.importorskip("PyQt6")

from piezo1.analysis import report_sites  # noqa: E402
from piezo1.analysis.drug_sites import (Candidate, CandidateList,  # noqa: E402
                                        Refusal)
from piezo1.analysis.druggability import DruggabilityScore  # noqa: E402
from piezo1.analysis.report import ANALYSES  # noqa: E402
from piezo1.analysis.site_mechanics import SiteMechanics  # noqa: E402
from piezo1.config import PROJECT_ROOT, STRUCTURE_DIR  # noqa: E402

DOCS = PROJECT_ROOT / "docs"


# ------------------------------------------------------------- synthetic rows

def _candidate(rank: int, same_as: int | None, *, score_rank: int,
               controlled: float = 40.0) -> Candidate:
    drug = DruggabilityScore(
        pocket_index=rank, volume=2500.0, enclosure=0.5,
        hydrophobic_fraction=0.5, charged_fraction=0.1, polar_fraction=0.4,
        hull_depth=3.0, n_lining=20, score=0.5)
    mech = SiteMechanics(
        pocket_index=rank, gating_amplitude=0.1, prs_gate_response=0.2,
        path_betweenness=0.3, stiffening_overlap_shift=0.4,
        null_percentile=60.0, n_lining=20, n_scored=20, n_protomers_lined=1,
        controlled_null_percentile=controlled)
    return Candidate(
        rank=rank, pocket_index=rank, entry="7WLT", residues=(100, 101, 102),
        numbering="mouse", druggability=drug, mechanics=mech,
        state_volumes={"7WLT": 2500.0, "8IXN": 0.0, "8IXO": 0.0, "7WLU": 0.0},
        constraint=0.7, piezo2_conserved=0.5, annotation_overlap=(),
        site_evidence="geometric", not_this="A candidate cavity, not a site.",
        score_rank=score_rank, same_cavity_as=same_as)


@pytest.fixture
def six_rows_three_cavities():
    rows = [_candidate(1, None, score_rank=40), _candidate(2, 1, score_rank=9),
            _candidate(3, None, score_rank=70), _candidate(4, 3, score_rank=5),
            _candidate(5, 3, score_rank=6), _candidate(6, None, score_rank=88)]
    return CandidateList(rows, n_skipped_unscored=2, n_detected=500)


class _Named:
    def __init__(self, name):
        self.name = name


def _patch_assess(monkeypatch, value):
    import piezo1.analysis.drug_sites as ds

    monkeypatch.setattr(ds, "assess", lambda entry, top=10: value)
    # selectivity maps real residues through the alignment; the synthetic
    # lining is not worth that, and its own tests are in test_drug_site_selectivity
    import piezo1.analysis.drug_site_selectivity as sel
    monkeypatch.setattr(sel, "selectivity_report", lambda c: [
        {"rank": x.rank, "region": "core", "identity": 0.5} for x in c])


# -------------------------------------------------------- the guards in brief

def test_every_analysis_in_the_registry_has_a_gui_entry_point(qapp):
    """The guard in test_ui_shell, which `sites` must satisfy."""
    from piezo1.ui.main_window import MainWindow

    assert "sites" in ANALYSES
    assert callable(getattr(MainWindow, "show_sites", None))


def test_the_sites_analysis_carries_its_caveat_in_the_first_sentence():
    """A ranked table of drug sites is the most over-readable thing this
    project can produce, so the sentence that blocks the reading comes first,
    not after the table."""
    from piezo1.ui.tabular_analyses import CAVEATS

    text = CAVEATS["sites"]
    first = re.split(r"(?<=[.:])\s", text, maxsplit=1)[0].lower()
    assert "candidate" in first and "not binding sites" in first
    assert "no bound structure" in text.lower()
    assert "distinct" in text.lower()          # rows are not independent


# ---------------------------------------------------------------- the payload

def test_the_distinct_cavity_count_survives_into_the_payload(
        monkeypatch, six_rows_three_cavities):
    """The hazard: 'six rows' read as six leads. The counts must be taken
    before anything slices the CandidateList, because a slice is a plain list
    and carries none of them."""
    assert six_rows_three_cavities.n_distinct_cavities == 3   # known by build
    assert not hasattr(six_rows_three_cavities[:3], "n_distinct_cavities"), (
        "calibration: a slice must lose the count, or this test guards nothing")
    _patch_assess(monkeypatch, six_rows_three_cavities)
    out = report_sites.analysis_sites(_Named("7WLT"), "mouse")
    assert out["n_rows"] == 6
    assert out["n_distinct_cavities"] == 3
    assert out["n_skipped_unscored"] == 2 and out["n_detected"] == 500
    assert "3 distinct cavities" in out["summary"]
    flags = [r["distinct_cavity"] for r in out["candidates"]]
    assert flags == [True, False, True, False, False, True]


def test_the_payload_states_the_ceiling_and_the_refusals_and_is_json(
        monkeypatch, six_rows_three_cavities):
    _patch_assess(monkeypatch, six_rows_three_cavities)
    out = report_sites.analysis_sites(_Named("7WLT"), "mouse")
    assert out["evidence_ceiling"] == "geometric"
    assert all(r["site_evidence"] == "geometric" for r in out["candidates"])
    joined = " ".join(out["refusals"]).lower()
    assert "no docking" in joined and "no piezo structure" in joined
    assert "gsmtx4" in joined and "jedi" in joined
    json.dumps(out, allow_nan=False)           # nan must have become None


def test_a_refusal_is_reported_with_its_reason_and_no_rows(monkeypatch):
    """6KG7, 9W7X and 6LQI come back as a Refusal, which is falsy and not a
    list; a surface that iterated it would crash or show nothing silently."""
    _patch_assess(monkeypatch, Refusal("6KG7", "numbering cannot be read"))
    out = report_sites.analysis_sites(_Named("6KG7"), "mouse")
    assert out["refused"] is True and "cannot be read" in out["error"]
    assert "candidates" not in out
    assert out["evidence_ceiling"] == "geometric"


@pytest.mark.parametrize("name, expected", [
    ("7WLT", "7WLT"), ("7wlt", "7WLT"), ("7WLT+graft", "7WLT"),
    ("7WLT_full", "7WLT"), ("", None), ("scratch", None),
    ("7WLTX", None)])
def test_the_deposited_entry_is_read_from_the_name_and_nothing_else(
        name, expected):
    """A spliced model's suffix is dropped; a name that is not an entry id is
    refused rather than guessed, and a fifth alphanumeric is not an entry."""
    assert report_sites.entry_of(_Named(name)) == expected


def test_an_unreadable_name_is_an_error_not_a_default_entry():
    out = report_sites.analysis_sites(_Named("scratch"), "mouse")
    assert "error" in out and "candidates" not in out


def test_a_missing_download_is_an_error_with_the_reason(monkeypatch):
    import piezo1.analysis.drug_sites as ds

    def boom(entry, top=10):
        raise FileNotFoundError("7WLT.cif")
    monkeypatch.setattr(ds, "assess", boom)
    out = report_sites.analysis_sites(_Named("7WLT"), "mouse")
    assert "not downloaded" in out["error"]


# ---------------------------------------------------------------------- charts

def test_the_charts_draw_from_the_result_and_say_why_when_they_cannot(
        monkeypatch, six_rows_three_cavities):
    from piezo1.ui.exhibit_plots import build_chart

    _patch_assess(monkeypatch, six_rows_three_cavities)
    out = report_sites.analysis_sites(_Named("7WLT"), "mouse")

    chart = build_chart("sites_shape_vs_detector", out)
    assert not chart.empty
    assert chart.series[0].y == [1, 2, 3, 4, 5, 6]            # the order shown
    assert chart.series[1].y == [40, 9, 70, 5, 6, 88]         # the score's own
    assert chart.categories[1] == "2*"                        # repeat marked

    for name in ("sites_shape_vs_detector", "sites_controlled_percentile"):
        refused = build_chart(name, {"error": "numbering cannot be read"})
        assert refused.empty and "numbering cannot be read" in refused.note
        assert build_chart(name, {}).empty


def test_the_percentile_line_is_the_registered_limit_and_follows_it(
        monkeypatch, six_rows_three_cavities):
    """No reference line is a literal typed in the chart module: overriding the
    registry value must move it, and reset must restore it exactly."""
    from piezo1.parameters import PARAMETERS
    from piezo1.ui.exhibit_plots import build_chart

    _patch_assess(monkeypatch, six_rows_three_cavities)
    out = report_sites.analysis_sites(_Named("7WLT"), "mouse")
    default = PARAMETERS.value("sites.null_inside_percentile")
    assert build_chart("sites_controlled_percentile",
                       out).references[0].value == default
    try:
        PARAMETERS.set_value("sites.null_inside_percentile", 90.0)
        assert build_chart("sites_controlled_percentile",
                           out).references[0].value == 90.0
    finally:
        PARAMETERS.reset("sites.null_inside_percentile")
    assert PARAMETERS.value("sites.null_inside_percentile") == default


def test_every_exhibit_for_sites_says_what_it_must_not_be_read_as():
    from piezo1.ui.exhibits import exhibits_for

    items = exhibits_for("sites")
    assert {i.kind for i in items} == {"chart", "model"}
    for item in items:
        assert "not" in item.not_this.lower()
    model = [i for i in items if i.kind == "model"]
    assert [m.action for m in model] == ["pockets"], (
        "the 3-D exhibit must press the existing pocket control, not add a "
        "second drawing path")


# ------------------------------------------------------------------------ CLI

def test_the_command_parses_the_same_shape_as_every_other_analysis():
    from piezo1.cli import build_parser

    args = build_parser().parse_args(["sites", "8YEZ", "--top", "5"])
    assert args.command == "sites" and args.top == 5


def test_the_command_says_the_cost_and_the_distinct_count_before_the_table(
        monkeypatch, capsys, six_rows_three_cavities):
    from piezo1 import cli

    monkeypatch.setattr(cli, "_load", lambda pdb: _Named(pdb))
    _patch_assess(monkeypatch, six_rows_three_cavities)
    assert cli.main(["sites", "7WLT"]) == 0
    out = capsys.readouterr().out
    assert out.index("about two minutes") < out.index("3 distinct cavities")
    assert "= row 3" in out                      # repeats are marked
    assert "docs/DRUG_SITES.md" in out
    assert "no docking" in out.lower()


def test_the_command_reports_a_refusal_and_exits_nonzero(monkeypatch, capsys):
    from piezo1 import cli

    monkeypatch.setattr(cli, "_load", lambda pdb: _Named(pdb))
    _patch_assess(monkeypatch, Refusal("6KG7", "numbering cannot be read"))
    assert cli.main(["sites", "6KG7"]) == 1
    assert "REFUSED" in capsys.readouterr().out


# ------------------------------------------------------------------ the real run

def test_the_real_payload_agrees_with_assess_itself():
    """One real 7WLT run (about two minutes cold, cached after). The counts in
    the payload must be the CandidateList's own, and a detector ordering that
    has not changed must still give 10 rows and 5 distinct cavities."""
    if not (STRUCTURE_DIR / "7WLT.cif").exists():
        pytest.skip("7WLT.cif not downloaded — run python -m piezo1.io.fetch")
    from piezo1.analysis.drug_sites import assess

    direct = assess("7WLT")
    out = report_sites.analysis_sites(_Named("7WLT"), "mouse")
    assert out["n_rows"] == len(direct) == 10
    assert out["n_distinct_cavities"] == direct.n_distinct_cavities == 5
    assert out["n_detected"] == direct.n_detected
    assert [r["pocket_index"] for r in out["candidates"]] == [
        c.pocket_index for c in direct]
    assert max(r["gate_response_controlled_null_percentile"] or 0
               for r in out["candidates"]) < 97.5, (
        "a row reaching the limit would change section 1.3 of the document")
    json.dumps(out, allow_nan=False)
