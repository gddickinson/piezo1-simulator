"""Parameters for the reader's own variant list and their own patch-clamp data.

Split out of ``parameter_table.py`` along the seam that file already uses: one
module per block of the project that brought its own numbers. Two kinds live
here and they are not the same kind of number.

**Method choices** — how few points a fit may be run on, how little spread a
Po series may have before its midpoint is extrapolation rather than
measurement, how close a curated variant has to sit to be called nearby. Each
decides whether an answer is given at all, so each has to be visible.

**Published measurements** — the unitary conductance and the half-activation
pressure this project compares a reader's fit against. Both are quoted with
the error the paper gives, because a fitted parameter with a standard error
compared against a published value with none is a comparison in one direction
only. Nothing here is a value this project measured.
"""

from __future__ import annotations

__all__ = ["PATCH_PARAMETERS"]

PATCH_PARAMETERS = [
    # ------------------------------------------- a reader's variant list ---
    dict(key="variant_report.neighbour_radius_A",
         name="Curated-variant neighbour radius", value=10.0, unit="A",
         minimum=3.0, maximum=30.0, kind="method",
         category="Variant report", citation="method_choice",
         source_note="the same 10 A the correlation network uses for a "
                     "contact (allostery.contact_cutoff), chosen so 'nearby' "
                     "means 'could touch the same side chains' rather than "
                     "'close on the page'",
         description="Closest heavy-atom approach within which a curated "
                     "variant is reported as sitting near a queried one."),

    # ------------------------------------------------- fitting the reader's
    dict(key="patch.min_points_line",
         name="Fewest points a line may be fitted through", value=3, unit="",
         minimum=3, maximum=100, kind="method", category="Patch-clamp fits",
         citation="method_choice",
         source_note="a line through two points has zero residual degrees of "
                     "freedom, so its slope has no standard error at all; "
                     "three is the fewest that can carry one",
         description="Below this many current-voltage pairs the slope "
                     "conductance is refused rather than reported."),
    dict(key="patch.min_points_boltzmann",
         name="Fewest points a Boltzmann may be fitted through", value=4,
         unit="", minimum=4, maximum=100, kind="method",
         category="Patch-clamp fits", citation="method_choice",
         source_note="two free parameters (midpoint and slope) need at least "
                     "two more points than parameters before the covariance "
                     "matrix means anything",
         description="Below this many pressure/open-probability pairs the "
                     "Boltzmann fit is refused rather than reported."),
    dict(key="patch.min_po_range",
         name="Smallest open-probability span a midpoint may be read from",
         value=0.2, unit="fraction", minimum=0.02, maximum=1.0, kind="method",
         category="Patch-clamp fits", citation="method_choice",
         source_note="a series that never crosses its own midpoint places "
                     "P50 by extrapolating the curve beyond the data, which "
                     "returns a plausible number and a standard error larger "
                     "than the value; refusing is the honest answer",
         description="Open-probability range below which the Boltzmann "
                     "midpoint is refused as extrapolation."),

    # --------------------------------------------- what is already published
    dict(key="patch.published_conductance_divalent_pS",
         name="Unitary conductance with divalents present", value=29.1,
         unit="pS", minimum=1.0, maximum=200.0, kind="empirical",
         category="Patch-clamp fits", citation="coste2015",
         source_note="29.1 +- 0.4 pS, the one published PIEZO1 unitary "
                     "conductance this project holds with its own error; "
                     "recorded in docs/SCIENCE.md section 5",
         description="Published single-channel conductance a reader's fitted "
                     "slope conductance is shown beside."),
    dict(key="patch.published_conductance_divalent_sem_pS",
         name="Error on the published unitary conductance", value=0.4,
         unit="pS", minimum=0.0, maximum=50.0, kind="empirical",
         category="Patch-clamp fits", citation="coste2015",
         source_note="the +- the paper quotes on 29.1 pS; carried so the "
                     "comparison has an error bar on both sides",
         description="Standard error quoted on the published unitary "
                     "conductance."),
    dict(key="patch.published_p50_mmHg",
         name="Half-activation pressure, cell-attached", value=36.4,
         unit="mmHg", minimum=1.0, maximum=300.0, kind="empirical",
         category="Patch-clamp fits", citation="ridone2020",
         source_note="36.4 +- 3 mmHg in untreated HEK293T cell-attached "
                     "patches; recorded in docs/SCIENCE.md section 5",
         description="Published pressure at which half the channels are "
                     "open, shown beside a reader's fitted midpoint."),
    dict(key="patch.published_p50_sd_mmHg",
         name="Error on the published half-activation pressure", value=3.0,
         unit="mmHg", minimum=0.0, maximum=100.0, kind="empirical",
         category="Patch-clamp fits", citation="ridone2020",
         source_note="the +- the paper quotes on 36.4 mmHg; carried so the "
                     "published midpoint is drawn as a band rather than a line",
         description="Error quoted on the published half-activation pressure."),
]
