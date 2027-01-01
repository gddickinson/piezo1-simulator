"""The charts for what a reader brings: a variant list and a recording.

Split out of ``exhibit_plots.py`` when the two passed the project's 500-line
budget, and along the seam that module's own docstring draws: everything there
turns a result **this project computed** into a picture, and these turn a
result the reader brought into one. Registered back into ``BUILDERS`` rather
than into a registry of their own, so ``test_exhibits`` still checks every
builder in one place and no chart can be orphaned.

One builder, not one per protocol, because the exhibit registry is keyed by
analysis and cannot know which protocol the file held: two exhibits would both
be listed for every summary and the reader would open on whichever came first,
meeting an empty current-voltage chart after loading a pressure series.

Both rules of that module hold here. Nothing is recomputed: the fitted
parameters come from the ``drawable`` block
:func:`piezo1.analysis.patch_clamp.drawable` carried over with the table, which
is why the picture and the numbers beside it cannot be of two different fits.
And no reference line is a literal: the published midpoint and conductance come
from the parameter registry through that same block.
"""

from __future__ import annotations

from .exhibits import (PALETTE, ChartData, Reference, Series,
                       empty_chart)

__all__ = ["PATCH_BUILDERS", "patch_fit_chart", "variant_report_chart"]

# --------------------------------------------------------------------------

def patch_fit_chart(data: dict) -> ChartData:
    """Whichever fit the summary holds, or why there is nothing to draw."""
    block = (data or {}).get("drawable") or {}
    if block.get("x"):
        if block.get("kind") == "po_pressure":
            return _po_fit(block)
        if block.get("kind") == "iv":
            return _iv_fit(block)
    return empty_chart(
        "No patch-clamp summary with usable points is loaded. Open a "
        "two-column file from Measure ▸ My patch-clamp summary — voltage and "
        "current for a slope conductance, pressure and open probability for a "
        "midpoint — and this draws your points, the fit through them, and the "
        "published value that carries its own error.")


def _iv_fit(block: dict) -> ChartData:
    """The reader's points, their fitted line, and the published slopes."""
    fit = block.get("fit") or {}
    if "slope_conductance_pS" not in fit:
        return empty_chart(
            "The fit was refused, so there is no line to draw: "
            + str(block.get("refusal", "no reason given")))
    x = [min(block["x"]), max(block["x"])]
    series = [Series("your points", list(block["x"]), list(block["y"]),
                     kind="point", color=PALETTE[0]),
              Series(f"your fit, {fit['slope_conductance_pS']:.3g} pS", x,
                     [fit["slope_conductance_pS"] / 1000.0 * v
                      + fit.get("intercept_pA", 0.0) for v in x],
                     color=PALETTE[0])]
    # One published slope, the one with an error on it: three lines of almost
    # the same gradient are one thick line, and the rest are in the table.
    published = block.get("published") or []
    with_error = [e for e in published if e.get("error") is not None]
    for entry in (with_error or published)[:1]:
        series.append(Series(
            f"{entry['label']}, {entry['value']:.3g} pS", x,
            [entry["value"] / 1000.0 * v for v in x], color=PALETTE[1]))
    if block.get("model_pS"):
        series.append(Series(
            f"this project's model, {block['model_pS']:.3g} pS", x,
            [block["model_pS"] / 1000.0 * v for v in x], color=PALETTE[2]))
    error = (block.get("fit_error") or {}).get("slope_conductance_pS")
    return ChartData(
        title="Your I-V against the published conductance",
        x_label=block["x_label"], y_label=block["y_label"], series=series,
        note=("Published slopes are drawn through the origin, which your "
              "points need not pass through. "
              + (f"Your slope's standard error is {error:.3g} pS over "
                 f"{len(block['x'])} points" if error is not None else
                 "Your slope has no computable standard error")
              + " — read it from the table, not from how close two lines "
                "look. Only the published value that carries its own error "
                "is drawn; the others are rows in the comparison."))


def _po_fit(block: dict) -> ChartData:
    """The reader's pressure response, their Boltzmann, and the published P50."""
    fit = block.get("fit") or {}
    if "midpoint" not in fit:
        return empty_chart(
            "The fit was refused, so there is no curve to draw: "
            + str(block.get("refusal", "no reason given")))
    from ..analysis.patch_fit import boltzmann

    lo, hi = min(block["x"]), max(block["x"])
    grid = [lo + (hi - lo) * i / 60.0 for i in range(61)]
    curve = [float(v) for v in boltzmann(grid, fit["midpoint"],
                                        fit["slope_factor"])]
    # Three lines, not a shaded band: the chart widget shades only horizontal
    # ranges (`_band` returns early when `vertical`), so a Reference given
    # `value - error` with `high=value + error` would draw one line at the
    # low edge carrying the midpoint's label — a marker 3 mmHg from where its
    # own text says it is.
    references = []
    for entry in block.get("published", []):
        value, error = float(entry["value"]), entry["error"]
        references.append(Reference(
            value,
            f"{entry['label']}, {value:.4g}"
            + (f" +- {float(error):.3g} mmHg" if error is not None
               else " mmHg, no error published"),
            vertical=True, color=PALETTE[1]))
        if error is not None:
            references += [Reference(value - float(error), "", vertical=True,
                                     color=PALETTE[1]),
                           Reference(value + float(error), "", vertical=True,
                                     color=PALETTE[1])]
    return ChartData(
        title="Your pressure response against the published midpoint",
        x_label=block["x_label"], y_label=block["y_label"],
        series=[Series("your points", list(block["x"]), list(block["y"]),
                       kind="point", color=PALETTE[0]),
                Series(f"your Boltzmann, P50 = {fit['midpoint']:.3g} mmHg",
                       grid, curve, color=PALETTE[0])],
        references=references,
        note=("The model's half-activation is a TENSION in mN/m and cannot be "
              "placed on a pressure axis without a patch radius this project "
              "does not hold, so it is not drawn. The three dashed lines are "
              "the published midpoint and the error the paper quotes either "
              "side of it; your own midpoint's standard error is in the "
              "table, not in how close the curve passes to them."))


def variant_report_chart(data: dict) -> ChartData:
    """Where the reader's cohort sits: distance to the gate against constraint.

    Two axes the report already measured, drawn against each other so a
    cohort can be seen at once instead of read row by row. The rows hold real
    numbers, not formatted ones, so nothing here is a sentence parsed back.

    A variant the entry cannot resolve has no distance and is not a point;
    the note counts them, because a chart of 9 points from a list of 12 that
    says nothing about the other 3 is the failure this whole feature exists
    to avoid.
    """
    rows = (data or {}).get("variants") or []
    points = [(row["distance to gate (A)"], row["constraint (deep JSD)"], row)
              for row in rows
              if isinstance(row.get("distance to gate (A)"), (int, float))
              and isinstance(row.get("constraint (deep JSD)"), (int, float))]
    if not points:
        placed, refused = len(rows), len((data or {}).get(
            "could not be placed") or [])
        return empty_chart(
            f"Nothing to plot: of {placed} placed and {refused} unplaceable "
            f"entries, none has both a distance to the gate and a "
            f"conservation score. A position this entry does not resolve has "
            f"no distance — read the coverage column, which says for each one "
            f"whether it falls in a gap or outside the modelled range.")

    gate = ((data or {}).get("gate") or {}).get("curated residues") or []
    missing = len(rows) - len(points)
    return ChartData(
        title="Your cohort by distance to the gate and by conservation",
        x_label="closest heavy-atom distance to the gate (A)",
        y_label="constraint, deep JSD over PIEZO1 orthologues",
        series=[Series("your variants", [p[0] for p in points],
                       [p[1] for p in points], kind="point",
                       color=PALETTE[0])],
        references=[Reference(0.0, f"the gate itself ({', '.join(str(r) for r in gate)})",
                              vertical=True, color=PALETTE[1])] if gate else [],
        note=(f"{len(points)} of {len(rows)} placed variants are drawn"
              + (f"; {missing} could not be, having no distance, no "
                 f"conservation score, or neither" if missing else "")
              + ". Both axes are read from the table unchanged. Neither axis "
                "is a prediction: the distance is geometry on these "
                "coordinates and the constraint is the census's, measured "
                "over orthologues and not here."))


PATCH_BUILDERS = {
    "patch_fit_chart": patch_fit_chart,
    "variant_report_chart": variant_report_chart,
}
