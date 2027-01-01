"""Planning a tag at a residue the reader names, and the distances it implies.

Two windows, both in **Tags & ligands**, both answering about a site the reader
chooses rather than about the one C-terminal fusion the rest of the tag work
models:

* *Plan a tag at a residue…* measures one site in every deposited state at
  once — exposure, height above the membrane mid-plane, distance from the pore
  axis, and how much room a tag of the stated radius of gyration has. Every
  state, because the question a tag plan has to survive is gating.
* *Dye-to-dye distances…* takes two labelled sites and gives the expected
  distance distribution in each state, beside a measured distribution read
  from the reader's own file.

Both run in the shared :class:`~piezo1.ui.registry_worker.RegistryRunner`: four
entries are loaded, framed and solved per run, which is 9 s for the planner and
longer for the distances, and a window that stops repainting for that long
looks crashed.

Neither window measures anything about the entry on screen. The residue number
is typed in *human* numbering and located in each entry's own numbering, so the
results name four entries and the loaded one is not among them unless it is a
catalogue state. The result window says so.
"""

from __future__ import annotations

from PyQt6.QtWidgets import (QDialog, QDoubleSpinBox, QFileDialog, QFormLayout,
                             QHBoxLayout, QLabel, QPushButton, QSpinBox,
                             QVBoxLayout)

from ..parameters import PARAMETERS as _P

__all__ = ["TagToolsMixin", "TagSitePlannerWindow", "DyeDistanceWindow",
           "site_plan_table", "dye_distance_table"]


# ------------------------------------------------------------- the tables


def site_plan_table(residue: int, radius: float, linker: int) -> dict:
    """Run the planner and return what the result window shows.

    Built in the worker rather than in the window, so the GUI thread never
    touches coordinates.
    """
    from ..analysis.tag_sites import TagBody, plan_tag_site

    # The attachment offset comes from the registry, not from re-measuring
    # 6U32: a result that changed depending on which reference files happen
    # to be downloaded would not reproduce.
    body = TagBody(radius_of_gyration=float(radius))
    plan = plan_tag_site(int(residue), tag=body, linker_residues=int(linker))
    low, high = plan.volume_range()
    return {
        "residue (human numbering)": plan.residue,
        "verdict": plan.summary(),
        "room for the tag in every state measured": plan.survives_gating(),
        "tag envelope across states, nm^3": [low, high],
        "states measured": len(plan.measured),
        "states tried": len(plan.states),
        "tag": plan.tag.summary(),
        "linker residues": plan.linker_residues,
        "settings": plan.meta,
        "per state": [s.row() for s in plan.states],
        "what each state says": [s.summary() for s in plan.states],
    }


def dye_distance_table(residue_a: int, residue_b: int, measured=None,
                       measured_from: str = "") -> dict:
    """Run the distance comparison and return what the result window shows."""
    from ..analysis.tag_distance import distances_across_states

    result = distances_across_states(int(residue_a), int(residue_b),
                                     measured=measured)
    expected = []
    for row in result["expected"]:
        low, high = row.interval
        expected.append({
            "entry": row.entry, "state": row.state,
            "c_alpha_separation_A": row.anchor_separation,
            "expected_median_A": row.median,
            "expected_5_95_A": [low, high],
            "n_position_pairs": len(row),
            "refusal": row.refusal})
    out = {
        "site A (human numbering)": result["residue_a"],
        "site B (human numbering)": result["residue_b"],
        "pairing": ("the same residue on two protomers"
                    if result["residue_a"] == result["residue_b"]
                    else "two residues on one protomer"),
        "expected per state": expected,
        "what each state says": [r.summary() for r in result["expected"]],
        "note": result["note"],
    }
    if measured is not None:
        out["measured distribution"] = measured_from or "loaded by the reader"
        out["measured against expected"] = [
            {"entry": c.entry, "state": c.state,
             "overlap_of_histogram_area": c.overlap,
             "largest_cdf_gap": c.ks_statistic,
             "expected_median_A": c.expected_median,
             "measured_median_A": c.measured_median,
             "median_shift_A": c.median_shift,
             "spread_difference_A": c.spread_difference,
             "measured_inside_expected_5_95": c.measured_inside_expected,
             "n_measured": c.n_measured}
            for c in result["comparisons"]]
        out["what agrees and what does not"] = [
            c.summary() for c in result["comparisons"]]
        out["histogram, fraction per bin"] = _histogram_block(result, measured)
    return out


def _histogram_block(result: dict, measured) -> dict:
    """The two distributions themselves, on one set of bin edges per state.

    The chart beside the table is drawn from this and recomputes nothing, so
    the picture and the overlap number in the rows above describe the same
    binning. Each state gets its own edges because each spans a different
    range; the measured sample is re-binned onto each, which is why it appears
    once per state rather than once.
    """
    from ..analysis.tag_distance import shared_histogram

    block: dict = {}
    for row in result["expected"]:
        if row.refusal or not len(row):
            continue
        centres, expected_fraction, measured_fraction = shared_histogram(
            row.values, measured)
        if not centres.size:
            continue
        block[f"{row.entry} bin centre, A"] = [round(float(v), 1)
                                               for v in centres]
        block[f"{row.entry} expected"] = [round(float(v), 4)
                                          for v in expected_fraction]
        block[f"{row.entry} measured"] = [round(float(v), 4)
                                          for v in measured_fraction]
    return block


# ------------------------------------------------------------ the windows


class _ToolWindow(QDialog):
    """Shared shell: a form, a note that says what the answer is not, a button."""

    def __init__(self, window, title: str, note: str) -> None:
        super().__init__(window)
        self.win = window
        self.setWindowTitle(title)
        self.setModal(False)
        layout = QVBoxLayout(self)
        self.form = QFormLayout()
        layout.addLayout(self.form)
        caption = QLabel(note)
        caption.setWordWrap(True)
        layout.addWidget(caption)
        self.buttons = QHBoxLayout()
        layout.addLayout(self.buttons)

    def _residue_box(self, default: int) -> QSpinBox:
        box = QSpinBox(self)
        # Human PIEZO1 is 2521 residues (UniProt Q92508); a number outside that
        # is not a residue and the box refuses it rather than the analysis.
        box.setRange(1, 2521)
        box.setValue(int(default))
        return box

    def _run(self, key: str, title: str, call) -> None:
        if getattr(self.win, "_runner", None) is None:     # pragma: no cover
            return
        self.win._runner().start(key, title, call, self.win._show_result)


class TagSitePlannerWindow(_ToolWindow):
    """One residue as a tag site, measured in every deposited state."""

    def __init__(self, window) -> None:
        super().__init__(
            window, "Plan a tag at a residue",
            "PLACEMENT IS A MODEL: no structure of a PIEZO1-tag fusion "
            "exists. What is measured is where a sphere of the stated radius "
            "of gyration fits without overlapping the channel, on a tether of "
            "the stated length \u2014 not where a tag is. The tether's own "
            "path is not clash-tested, so read the exposure column before the "
            "volume: a buried site can show a large envelope. Every deposited "
            "state is measured, because a site with room in the curved state "
            "and none in the flattened one is a site that fights gating.")
        self.residue = self._residue_box(self._selected_residue())
        self.radius = QDoubleSpinBox(self)
        self.radius.setRange(1.0, 60.0)
        self.radius.setDecimals(2)   # the registered Rg is 17.59 A: one decimal
                                     # would silently measure 17.6 instead
        self.radius.setSuffix(" \u00c5")
        self.radius.setValue(float(_P.value("tagplan.tag_radius_of_gyration")))
        self.linker = QSpinBox(self)
        self.linker.setRange(0, 40)
        self.linker.setValue(int(_P.value("fusion.linker_residues")))
        self.form.addRow("Residue (human numbering)", self.residue)
        self.form.addRow("Tag radius of gyration", self.radius)
        self.form.addRow("Linker length (residues)", self.linker)
        self.measure = QPushButton("Measure in every state", self)
        self.measure.clicked.connect(self.run)
        self.buttons.addWidget(self.measure)

    def _selected_residue(self) -> int:
        """The residue already highlighted, as a **human** number, else 2456.

        The selection is in the loaded entry's own numbering, so a mouse entry's
        2482 is carried to human 2456 through ``core.sequence`` and never by
        subtracting an offset — the shift is not constant and reaches 26. When
        the carry-across fails, or more than one residue is highlighted, the box
        starts at 2456: that is a starting value, not an answer.
        """
        found = sorted({int(n) for n in
                        (getattr(self.win, "selected_residues", None) or [])})
        if len(found) != 1:
            return 2456
        record = getattr(self.win, "record", None)
        numbering = getattr(record, "numbering_species", "human") or "human"
        if numbering == "human":
            return found[0]
        if numbering == "mouse":
            from ..core.sequence import mouse_to_human
            human = mouse_to_human(found[0])
            if human is not None:
                return int(human)
        return 2456

    def run(self) -> None:
        residue = int(self.residue.value())
        radius = float(self.radius.value())
        linker = int(self.linker.value())
        self._run("tag_site",
                  f"Tag at human residue {residue} \u2014 every state",
                  lambda: site_plan_table(residue, radius, linker))


class DyeDistanceWindow(_ToolWindow):
    """Two labelled sites, the expected dye-to-dye distances, and a measurement."""

    def __init__(self, window) -> None:
        super().__init__(
            window, "Dye-to-dye distances",
            "The expected distribution is a MODEL: each dye is a sphere on a "
            "fully extended tether, and every accessible position is weighted "
            "equally, so the envelope is an upper bound on the spread. An "
            "expected distribution from a model is not a prediction of a "
            "measurement it was tuned against \u2014 nothing here is fitted to "
            "your file, and the overlap statistic cannot tell you whether it "
            "was.")
        self.residue_a = self._residue_box(2456)
        self.residue_b = self._residue_box(2456)
        self.form.addRow("Site A (human numbering)", self.residue_a)
        self.form.addRow("Site B (human numbering)", self.residue_b)
        self.measured = None
        self.measured_from = ""
        self.load = QPushButton("Load measured distances\u2026", self)
        self.load.clicked.connect(self.load_measured)
        self.compare = QPushButton("Expect in every state", self)
        self.compare.clicked.connect(self.run)
        self.buttons.addWidget(self.load)
        self.buttons.addWidget(self.compare)

    def load_measured(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open a list of measured distances", "",
            "Tables (*.csv *.tsv *.txt *.xlsx)")
        if path:
            self.read_measured(path)

    def read_measured(self, path) -> bool:
        """Read ``path`` through the project's own reader. True when usable."""
        from ..io.distance_list import read_distance_list

        try:
            table = read_distance_list(path)
        except Exception as exc:
            self.win._set_status(f"the distance list was not read: {exc}")
            return False
        self.measured = table.values
        self.measured_from = table.summary()
        self.compare.setText("Compare with the measurement")
        self.win._set_status(table.summary())
        return True

    def run(self) -> None:
        a, b = int(self.residue_a.value()), int(self.residue_b.value())
        measured = self.measured
        origin = self.measured_from
        self._run("dye_distance",
                  f"Dye-to-dye distance, {a} to {b} \u2014 every state",
                  lambda: dye_distance_table(a, b, measured, origin))


class TagToolsMixin:
    """The two Tags & ligands entries that plan a tag at a chosen residue."""

    def show_tag_site_planner(self) -> None:
        if getattr(self, "_tag_planner_window", None) is None:
            self._tag_planner_window = TagSitePlannerWindow(self)
        self._tag_planner_window.show()
        self._tag_planner_window.raise_()

    def show_dye_distances(self) -> None:
        if getattr(self, "_dye_distance_window", None) is None:
            self._dye_distance_window = DyeDistanceWindow(self)
        self._dye_distance_window.show()
        self._dye_distance_window.raise_()
