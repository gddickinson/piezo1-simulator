"""Registry rows for the things the reader brings with them.

Split out of ``feature_map.py`` when that file reached the project's 500-line
limit, and along a real seam: every other row there describes something the
viewer computes from a deposited entry, and these two describe what it does
with a file the reader arrived holding.

**Data, not ``Feature`` objects.** ``feature_map`` reads this module, so this
module must not read it back — ``tests/test_imports.py`` imports every module
alone in a cleared ``sys.modules`` precisely because an import cycle is
invisible once the package is loaded, and it found one in ``exhibits.py`` that
way. Same rule as ``feature_keywords``: pure data, no Qt, no cycle.
"""

from __future__ import annotations

__all__ = ["OWN_ROWS"]

#: ``key, label, group, summary, menu_label`` per row, in registration order.
OWN_ROWS = (
    ("annotate.variant_report", "My variant list", "Annotate",
     "Paste or load your own mutation list and place every position on the "
     "entry on screen: its domain and named elements, its closest heavy-atom "
     "distance to the curated transmembrane gate, whether these coordinates "
     "resolve it or it falls in a gap, its constraint across 174 PIEZO1 "
     "orthologues, and the curated variants within 10 Å. Every row carries "
     "the numbering it was read in, and a variant that cannot be placed is "
     "reported with the reason rather than dropped.",
     "My variant list\u2026"),
    ("measure.patch_clamp", "My patch-clamp summary", "Measure",
     "Fit your own two-column summary — voltage and current for a slope "
     "conductance, pressure and open probability for a Boltzmann — and see it "
     "beside what this project's model computes for the entry on screen and "
     "beside the published values it holds. Every parameter comes with its "
     "standard error and the number of points; too few points or too flat a "
     "series is refused, and no agreement is claimed where only one side "
     "carries an error.",
     "My patch-clamp summary\u2026"),
)
