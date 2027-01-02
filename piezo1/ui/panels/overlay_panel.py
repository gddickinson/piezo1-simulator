"""Controls for overlaying a second structure on the loaded one."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox,
                             QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from ...render.representations import Style
from ..theme import follow, ink

__all__ = ["OverlayPanel"]

#: Representations worth using for a second structure. Cartoon and backbone
#: read clearly against a reference; spheres would bury it.
OVERLAY_STYLES = [("Backbone trace", Style.BACKBONE),
                  ("Tube", Style.TUBE),
                  ("Cartoon", Style.CARTOON)]

SUPERPOSITION_MODES = [
    ("Match protomers, then fit", "protomer"),
    ("Fit on chain A only", "chain"),
    # Round 95. Not a better fit — a different question. The other two ask how
    # different two entries are; this one puts the pore modules on top of each
    # other and asks where the blades land, which is the comparison the family
    # results are made of and the only one that works across paralogues.
    ("Fit on the pore module only", "core"),
    # Round 93b. The first mode that is told nothing: no residue numbers, no
    # sequence alignment, just the two C-alpha traces. It is how two entries
    # that number differently — species, paralogue, isoform — can be compared
    # without either being made to agree with the other's numbering first.
    ("Fit by shape alone (no residue numbers)", "structural"),
    # Round 97. The answer to "these two will not overlay because their residue
    # numbers do not match": map one entry's numbers onto the other's through a
    # global alignment of their reference sequences, then fit residue against
    # residue on that pairing. Works for any two committed references — another
    # species, PIEZO2, an invertebrate piezo — and reports how many paired
    # positions are the same amino acid, which is the reader's check that the
    # pairing means anything.
    ("Fit on aligned residues (across species)", "aligned"),
]


class OverlayPanel(QWidget):
    """Choose a second structure, superpose it, and control how it is drawn."""

    overlay_requested = pyqtSignal(str, str)      # pdb, mode
    clear_requested = pyqtSignal()
    style_changed = pyqtSignal(object)
    visibility_changed = pyqtSignal(bool)
    deviation_colour_requested = pyqtSignal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        box = QVBoxLayout(self)

        chooser = QGroupBox("Second structure")
        form = QFormLayout(chooser)
        self.structure_combo = QComboBox()
        self.structure_combo.setToolTip(
            "Superposed onto the loaded structure by shared residue numbers.\n"
            "A cross-species or cross-paralogue pair is refused in that mode —\n"
            "human and mouse numbering do not correspond, so the fit would be\n"
            "confidently wrong — and is fitted by ALIGNED RESIDUES or by SHAPE\n"
            "ALONE instead.")
        form.addRow("Overlay", self.structure_combo)

        self.mode_combo = QComboBox()
        for label, key in SUPERPOSITION_MODES:
            self.mode_combo.addItem(label, key)
        self.mode_combo.setToolTip(
            "Deposited entries do not label protomers in a consistent\n"
            "rotational order. Matching them first puts 7WLU onto 7WLT at\n"
            "19.7 Å over all three, instead of 71.2 Å.\n\n"
            "PORE MODULE ONLY is a different question rather than a better\n"
            "fit: it superposes the outer helix, cap, inner helix and CTD and\n"
            "then MEASURES the blades, reporting the splay between them. It is\n"
            "also the only mode that works across paralogues, because it\n"
            "corresponds residues through a real alignment instead of by\n"
            "residue number — 7WLT on PIEZO2's 6KG7 gives a 3.7 Å core with\n"
            "4.7 Å blades, where matching by number gives a confident 47.9 Å.\n\n"
            "SHAPE ALONE uses no residue numbers and no sequence: combinatorial\n"
            "extension finds the correspondence from the C-alpha traces of\n"
            "chain A against chain A, and the fit is reported with a TM-score\n"
            "as well as an RMSD, because an RMSD alone does not say how much\n"
            "of each chain was aligned. The superposition is CE's rather than\n"
            "TM-align's, so the TM-score is a lower bound.\n\n"
            "ALIGNED RESIDUES is how two entries in different numbering are\n"
            "fitted residue against residue: their reference sequences are\n"
            "aligned, one entry's numbers are mapped onto the other's, and the\n"
            "fit runs on that pairing. Mouse 7WLT against human 8YEZ pairs\n"
            "1,162 C-alphas of which 1,067 (91.8 %) are the same amino acid and\n"
            "fits at 6.34 Å over all three protomers (4.14 Å over one), where\n"
            "the deposited numbers pair 1,109 of which only 189 (17.0 %) are\n"
            "the same amino acid and fit one protomer at 21.32 Å. The\n"
            "agreement percentage is reported with every such fit, because an\n"
            "alignment always returns an answer.")
        form.addRow("Superposition", self.mode_combo)
        box.addWidget(chooser)

        row = QHBoxLayout()
        self.load_button = QPushButton("Overlay")
        self.load_button.clicked.connect(
            lambda: self.overlay_requested.emit(
                self.structure_combo.currentData() or "",
                self.mode_combo.currentData()))
        row.addWidget(self.load_button)
        self.clear_button = QPushButton("Remove")
        self.clear_button.clicked.connect(self.clear_requested.emit)
        row.addWidget(self.clear_button)
        box.addLayout(row)

        display = QGroupBox("Display")
        inner = QVBoxLayout(display)
        self.style_combo = QComboBox()
        for label, style in OVERLAY_STYLES:
            self.style_combo.addItem(label, style)
        self.style_combo.currentIndexChanged.connect(
            lambda _: self.style_changed.emit(self.style_combo.currentData()))
        inner.addWidget(self.style_combo)

        self.visible_check = QCheckBox("Show overlay")
        self.visible_check.setChecked(True)
        self.visible_check.toggled.connect(self.visibility_changed.emit)
        inner.addWidget(self.visible_check)

        self.deviation_check = QCheckBox("Colour reference by deviation")
        self.deviation_check.setToolTip(
            "Colour the loaded structure by how far the overlay sits from it\n"
            "at each residue — where the two actually differ.")
        self.deviation_check.toggled.connect(
            self.deviation_colour_requested.emit)
        inner.addWidget(self.deviation_check)
        box.addWidget(display)

        self.result_label = QLabel("no overlay")
        self.result_label.setWordWrap(True)
        self.result_label.setTextFormat(Qt.TextFormat.RichText)
        follow(self.result_label)
        box.addWidget(self.result_label)
        box.addStretch(1)

    def set_choices(self, records, exclude: str = "") -> None:
        self.structure_combo.clear()
        for record in records:
            if record.pdb == exclude:
                continue
            self.structure_combo.addItem(
                f"{record.pdb} — {record.state}", record.pdb)

    def set_result(self, result, error: str = "") -> None:
        if error:
            self.result_label.setText(f"<span style='color:{ink('bad')}'>{error}</span>")
            return
        if result is None:
            self.result_label.setText("no overlay")
            return
        if result.meta.get("mode") == "core":
            # A core-only fit has two numbers and a ratio, and reporting the
            # first alone would read as "these two agree to 3.7 Å" — which is
            # true of the pore module and not of the protein.
            blades = result.meta.get("periphery_rmsd")
            splay = result.meta.get("splay_ratio")
            text = (f"<b>Core {result.rmsd:.2f} Å</b> over {result.n_common} "
                    f"C-alphas, fitted<br>"
                    + (f"blades <b>{blades:.2f} Å</b> over "
                       f"{result.meta.get('n_periphery', 0)}, measured"
                       if blades is not None else
                       "blades: too few shared to measure")
                    + (f"<br><b>splay {splay:.1f}×</b>" if splay else
                       f"<br><span style='color:{ink('warn')}'>no splay ratio — the "
                       "pore modules did not superpose</span>"))
            if result.meta.get("cross_paralogue"):
                text += (f"<br><span style='color:{ink('muted')}'>"
                         + str(result.meta.get("correspondence", "")) +
                         "</span>")
            self.result_label.setText(text)
            return
        if result.meta.get("mode") == "structural":
            # An RMSD over a correspondence the aligner chose says nothing on
            # its own: 3 Å over 40 of 400 residues is not a fit of anything.
            identity = result.meta.get("identity")
            self.result_label.setText(
                f"<b>RMSD {result.rmsd:.2f} Å</b> over {result.n_common} "
                f"aligned residues<br>"
                f"<b>TM {result.meta.get('tm_score', 0.0):.2f}</b> of "
                f"{result.meta.get('target_length', 0)} in this entry"
                + (f" · identity {identity:.0%}" if identity is not None
                   else "")
                + f"<br><span style='color:{ink('muted')}'>correspondence found by "
                  "shape; no residue numbers used</span>")
            return
        if result.meta.get("mode") == "aligned":
            # The agreement is reported beside the RMSD and not behind a
            # tooltip: an alignment always returns a pairing, and how many of
            # its pairs are the same amino acid is what says whether the RMSD
            # is a measurement or an artefact of the map.
            agreement = result.meta.get("agreement", 0.0)
            same = result.meta.get("same_residue", 0)
            low = agreement < 0.5
            text = (f"<b>RMSD {result.rmsd:.2f} Å</b> over {result.n_common} "
                    f"aligned C-alphas<br>"
                    f"<span style='color:{ink('warn' if low else 'muted')}'>"
                    f"{same} of {result.n_common} pairs "
                    f"({agreement:.1%}) are the same amino acid</span>")
            if result.meta.get("cross_numbering"):
                lo, hi = result.meta.get("offset_range", (0, 0))
                text += (f"<br><span style='color:{ink('muted')}'>"
                         f"{result.meta.get('mobile_numbering', '?')} numbers "
                         f"mapped onto {result.meta.get('target_numbering', '?')} "
                         f"ones · map identity "
                         f"{result.meta.get('map_identity', 0.0):.0%} · offsets "
                         f"{lo} to {hi}</span>")
            else:
                text += (f"<br><span style='color:{ink('muted')}'>both entries "
                         f"are {result.meta.get('target_numbering', '?')}: the "
                         f"deposited numbers are the pairing</span>")
            if result.reordered:
                text += (f"<br><span style='color:{ink('warn')}'>protomers "
                         f"rematched {result.protomer_order}</span>")
            self.result_label.setText(text)
            return
        text = (f"<b>RMSD {result.rmsd:.2f} Å</b> over "
                f"{result.over}<br>max deviation "
                f"{result.meta.get('max_deviation', 0.0):.1f} Å")
        if result.reordered:
            text += (f"<br><span style='color:{ink('warn')}'>protomers rematched "
                     f"{result.protomer_order}</span> — by chain label this "
                     f"would have been {result.rmsd_by_label:.1f} Å")
        self.result_label.setText(text)
