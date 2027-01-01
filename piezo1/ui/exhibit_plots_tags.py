"""Charts for the tag planner and the dye-to-dye distance tool.

Split from :mod:`piezo1.ui.exhibit_plots` for the project's 500-line limit,
and registered the way ``exhibit_plots_family`` is. The rule of that module
holds here unchanged: **nothing recomputes anything**. Every value drawn is
read out of the dict the analysis already returned, so the picture and the
table beside it are of one run — including the histograms, which the worker
put in the result precisely so the chart would not have to re-bin them.

Reference lines come from the parameter registry, never from a literal typed
here: the exposure line is ``tagplan.exposed_relative_sasa``.

Every chart here draws a **model**. No structure of any PIEZO1-tag fusion
exists, and a picture is more persuasive than the number it came from, so each
exhibit's ``not_this`` line in the catalogue says what the picture is not.
"""

from __future__ import annotations

from .exhibits import ChartData, Reference, Series, empty_chart
from .exhibit_plots import PALETTE, bar_series

__all__ = ["TAG_BUILDERS", "tag_site_volume", "tag_site_exposure",
           "dye_distance_histograms", "dye_distance_intervals"]


def _measured_states(data: dict) -> list[dict]:
    return [row for row in data.get("per state", [])
            if row.get("resolved") and row.get("accessible_volume_nm3") ==
            row.get("accessible_volume_nm3")]


def _label(row: dict) -> str:
    return f"{row.get('entry', '?')}\n{row.get('state', '')}"


# --------------------------------------------------------------- tag sites

def tag_site_volume(data: dict) -> ChartData:
    """Envelope volume per state, with the positions it was counted over."""
    rows = _measured_states(data)
    if not rows:
        return empty_chart(
            "No state could be measured for this residue, so there is no "
            "envelope to draw. The table says why for each entry: a residue "
            "in an unmodelled gap has no coordinates to place a tag against.")
    return ChartData(
        title=f"Room for the tag at human {data.get('residue (human numbering)', '?')}",
        x_label="deposited state", y_label="clash-free envelope, nm^3",
        categories=[_label(r) for r in rows],
        series=[bar_series([_label(r) for r in rows],
                           [r["accessible_volume_nm3"] for r in rows],
                           "envelope volume", PALETTE[0])],
        note=("A sphere of the stated radius of gyration on a fully extended "
              "tether, clash-tested against the protein. The tether's own "
              "path is not tested, so a buried site can show a large bar: "
              "read it beside the exposure chart."))


def tag_site_exposure(data: dict) -> ChartData:
    """Relative accessibility per state, against the registered cut."""
    rows = [r for r in data.get("per state", [])
            if r.get("relative_sasa") == r.get("relative_sasa")
            and r.get("resolved")]
    if not rows:
        return empty_chart(
            "No state resolves this residue, so it has no solvent "
            "accessibility to draw.")
    from ..parameters import PARAMETERS

    cut = float(PARAMETERS.value("tagplan.exposed_relative_sasa"))
    return ChartData(
        title="How exposed the site is in each state",
        x_label="deposited state", y_label="relative solvent accessibility",
        categories=[_label(r) for r in rows],
        series=[bar_series([_label(r) for r in rows],
                           [r["relative_sasa"] for r in rows],
                           "relative SASA", PALETTE[1])],
        references=[Reference(value=cut,
                              label=f"exposed above {cut:g}")],
        note=("Shrake-Rupley on the assembled trimer, divided by the "
              "Gly-X-Gly maximum for that residue type. The line is the "
              "registry's buried/exposed convention, not a threshold any "
              "measurement fixes."))


# --------------------------------------------------------- dye distances

def dye_distance_histograms(data: dict) -> ChartData:
    """Expected against measured, on the bin edges the overlap used."""
    block = data.get("histogram, fraction per bin") or {}
    entries = [key.split(" ")[0] for key in block if key.endswith("centre, A")]
    if not entries:
        return empty_chart(
            "Nothing is loaded to compare against. Load a list of measured "
            "distances and run the comparison; the expected distribution on "
            "its own is in the table, as a median and a 5-95% interval.",
            title="Expected against measured")
    series: list[Series] = []
    for i, entry in enumerate(entries):
        centres = block[f"{entry} bin centre, A"]
        series.append(Series(name=f"{entry} expected", x=list(centres),
                             y=list(block[f"{entry} expected"]),
                             kind="line", color=PALETTE[i % len(PALETTE)]))
    first = entries[0]
    series.append(Series(name="measured", x=list(block[f"{first} bin centre, A"]),
                         y=list(block[f"{first} measured"]), kind="line",
                         color="#e06c75"))
    return ChartData(
        title=(f"Dye-to-dye distance, human "
               f"{data.get('site A (human numbering)', '?')} to "
               f"{data.get('site B (human numbering)', '?')}"),
        x_label="distance, A", y_label="fraction of the sample per bin",
        series=series,
        note=("Each expected curve is every pair of clash-free dye positions, "
              "weighted equally, which a real flexible tether does not do: "
              "the expected spread is an upper bound. The measured curve is "
              "drawn on the first state's bin edges; the overlap in the table "
              "is computed per state on that state's own edges. An expected "
              "distribution from a model is not a prediction of a measurement "
              "it was tuned against."))


def dye_distance_intervals(data: dict) -> ChartData:
    """Expected median and 5-95% interval per state, with the measurement."""
    rows = [r for r in data.get("expected per state", [])
            if not r.get("refusal") and r.get("n_position_pairs")]
    if not rows:
        return empty_chart("No state could be measured for this pair.")
    names = [f"{r['entry']}\n{r['state']}" for r in rows]
    series = [
        bar_series(names, [r["expected_5_95_A"][0] for r in rows],
                   "expected 5%", PALETTE[5]),
        bar_series(names, [r["expected_median_A"] for r in rows],
                   "expected median", PALETTE[0]),
        bar_series(names, [r["expected_5_95_A"][1] for r in rows],
                   "expected 95%", PALETTE[2]),
        bar_series(names, [r["c_alpha_separation_A"] for r in rows],
                   "the two C-alphas themselves", PALETTE[3]),
    ]
    references = []
    compared = data.get("measured against expected") or []
    if compared:
        median = compared[0].get("measured_median_A")
        if median == median:
            references.append(Reference(value=float(median),
                                        label="measured median"))
    return ChartData(
        title="Expected distance in every state, against the measurement",
        x_label="deposited state", y_label="distance, A",
        categories=names, series=series, references=references,
        note=("Every state is reported because the question a label pair has "
              "to survive is gating. The C-alpha bar is the residue-residue "
              "distance with no tag on it, which is what a zero-length "
              "tether would give."))


#: Chart key -> builder, read by :func:`piezo1.ui.exhibit_plots.build_chart`.
TAG_BUILDERS = {
    "tag_site_volume": tag_site_volume,
    "tag_site_exposure": tag_site_exposure,
    "dye_distance_histograms": dye_distance_histograms,
    "dye_distance_intervals": dye_distance_intervals,
}
