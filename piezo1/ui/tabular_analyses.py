"""Analyses that produce a table rather than something drawn on the model.

Each of these already existed in the shared ``ANALYSES`` registry and was
reachable from the command line only. That is a real gap rather than a cosmetic
one: a GUI user could not get at the ion current, the interaction inventory or
the variant-structure survey at all.

They run on the **primary** structure, whatever else is displayed, and each
carries the caveat its result needs rather than leaving it in a docstring the
user will not read.

Each result window also carries an **Explore** button, opening the figures,
charts, drivable models and 3-D overlays registered for that analysis in
:mod:`piezo1.ui.exhibits`. The result is passed across rather than recomputed,
so the picture and the table are always of one run.
"""

from __future__ import annotations

from .exhibits import exhibits_for
from .registry_worker import RegistryRunner
from .markers import render_text
from .result_dialog import ResultDialog

__all__ = ["TabularAnalysisMixin"]

#: What each result must say about itself when shown. Kept beside the call
#: rather than inside the analysis, because the analysis returns data and this
#: is the sentence a reader needs in front of it.
CAVEATS = {
    "permeation": (
        "Continuum model of an atomic-scale pore. The in-pore diffusivity and "
        "the ion radius are UNMEASURED, and the computed conductance spans "
        "17-94 pS across their plausible ranges, so agreement with the "
        "published 25-30 pS would be tuning rather than prediction. The "
        "SELECTIVITY block reports two routes to the pore's fixed charge that "
        "bracket the measured P_Cl/P_Na tenfold apart rather than reproducing "
        "it, from an uncharged baseline that is already cation-selective from "
        "size alone; the curated route reaches an in-pore concentration no "
        "solution could hold, which is flagged on the result."),
    "fluctuations": (
        "A VALIDATION OF THE NETWORK, and mostly a verdict on the entry. An "
        "observed B-factor in a cryo-EM map absorbs local resolution, "
        "sharpening and the refinement's own restraints, so read the quality "
        "block first. Spearman is the number to use — the relationship is "
        "monotone but not linear. The contact-number CONTROL needs no network "
        "at all; if it wins, the agreement is burial rather than mechanism, "
        "and if it comes out NEGATIVE this entry's column rises with burial "
        "and is not reporting mobility."),
    "paralogue": (
        "THE ONLY GENERALITY CONTROL AVAILABLE. Read the two dome blocks "
        "together: measured naively the two proteins look very different, and "
        "that is because 6KG7 resolves all 38 transmembrane helices where a "
        "PIEZO1 entry resolves 22-26. Coverage-matched they are "
        "indistinguishable. n = 1 PIEZO2 structure, so this says the fold "
        "admits the mechanism, not that every PIEZO uses it."),
    "labelling": (
        "Kinetics imported unchanged from the halotag_binding_sim project and "
        "reproduced to machine precision. The linker length and the reactive "
        "fraction are UNVERIFIED assumptions."),
    "hybrid": (
        "TWO POPULATIONS, NOT ONE STRUCTURE. Roughly 570-2521 is experimental; "
        "the remaining 569 residues are an AlphaFold PREDICTION, only 48% of "
        "which clears pLDDT 70. The seam fits to 2.4 A but the two models "
        "differ by 75 A overall, so a good local fit says nothing about the "
        "rest. Never average across the join."),
    "tag_site": (
        "PLACEMENT IS A MODEL. No structure of any PIEZO1-tag fusion exists, "
        "and nothing here says where a tag is: it says where a sphere of the "
        "stated radius of gyration fits without overlapping the channel, on a "
        "fully extended tether of the stated length. Only the tag body is "
        "clash-tested and not the tether's path, so a BURIED site can show a "
        "large envelope no linker could reach through \u2014 read the exposure "
        "column before the volume. Every approximation here errs towards a "
        "LARGER envelope, so a site this calls roomy may not be. The "
        "linker length is UNVERIFIED. The numbers are measured on the four "
        "deposited gating states named in each row, NOT on the entry on "
        "screen; the residue number is typed in human numbering and located in "
        "each entry's own."),
    "dye_distance": (
        "AN EXPECTED DISTRIBUTION FROM A MODEL IS NOT A PREDICTION of a "
        "measurement it was tuned against. Nothing here is fitted to the "
        "loaded file, and the overlap statistic cannot tell you whether it "
        "was. Each dye is a sphere of an UNVERIFIED radius on a fully extended "
        "tether, and every accessible position is weighted equally, which a "
        "real flexible linker does not do: the expected spread is an upper "
        "bound. Read the median shift and the spread difference beside the "
        "overlap. The numbers are measured on the deposited states named in "
        "each row, not on the entry on screen."),
    "fusion": (
        "PLACEMENT IS A MODEL. There is no structure of the PIEZO1-HaloTag "
        "fusion; the tag body is a sphere of its radius of gyration and the "
        "linker length is unverified."),
    "interactions": (
        "Contacts are those of THIS structure in THIS state. A closed-state "
        "entry does not show the open-state salt bridges, and unresolved side "
        "chains cannot contribute a bond. Geometric criteria are heavy-atom "
        "based because deposited entries carry no hydrogens."),
    "nanodomain": (
        "The tag distance is MODELLED, not measured, and the calcium share of "
        "the current is unverified. Every deposited human structure is closed, "
        "so the current is borrowed from the possibly-open 11ZC and labelled as "
        "such."),
    "prediction_record": (
        "This is the project's central claim and it has FAILED three "
        "pre-registered tests. The record below is what a variant score from "
        "this application is entitled to claim, which is less than it looks."),
    "ligands": (
        "Every binding site here is INFERRED from mutagenesis, docking or "
        "geometry. No PIEZO structure with a bound small-molecule modulator "
        "has ever been deposited, so none of these pockets has been observed."),
    "paired_variant": (
        "n = 1. Only one deposited variant entry resolves its own mutation, so "
        "this is the single structural comparison available. It says what the "
        "structures show, not what R2456H does. The wetting verdict changes "
        "with where the slices fall, at 3 of 8 positions, so it is not settled."),
    "liu2025": (
        "A REPLICATION AUDIT of Liu et al. 2025, not a result about PIEZO1. "
        "Six panels reproduce from coordinates, seven have an ANALOGUE that "
        "is a different quantity, and eleven need patch clamp, a cryo-EM map "
        "or a molecular-dynamics trajectory this project does not hold. The "
        "curvature panel DISAGREES with the paper and says so: our sphere fit "
        "saturates on a nearly flat surface, giving 18 nm where they report "
        "117. Read the reason beside any panel not marked replicated."),
    "guo2017": (
        "A REPLICATION AUDIT, not a result about PIEZO1. It reports how much "
        "of the paper this project can reproduce from coordinates and, just "
        "as importantly, what it cannot: twelve panels need the cryo-EM map, "
        "the micrographs or two structures from other channel families, and "
        "three more have only an ANALOGUE that is a different quantity — a "
        "projection of a model is not a 2D class average, and a "
        "screened-Coulomb surface is not APBS. Read the reason beside any "
        "panel that is not marked replicated before putting it beside the "
        "original."),
    "homology": (
        "THE WIDEST GENERALITY CONTROL THERE IS, and the column to read is the "
        "OVERLAP, not the identity. Sequence identity to the invertebrate "
        "PIEZOs is ~0.30, inside Rost's twilight zone, where a percentage is "
        "barely distinguishable from what a shuffled sequence of the same "
        "composition gives — see docs/HOMOLOGY_SEARCH.md. The gating-mode "
        "overlap does not depend on it and carries a shuffled-correspondence "
        "control. Every partner here is a separate deposited structure with "
        "its own coverage, so the overlaps are not directly comparable with "
        "each other; and the family's two non-animal members (plant, amoeba) "
        "are ABSENT, because the only structural representation either has is "
        "an AlphaFold MONOMER and the elastic network needs three protomers."),
    "family": (
        "AN EXTERNAL PROJECT'S RESULTS, not this one's. Every statement here "
        "was produced by the piezo_genes census — a 194-genome sweep this "
        "application does not perform — and re-verified against its own source "
        "files when the resource was built. Nothing in this window was "
        "measured on the loaded structure. The four entries beside it "
        "(Constraint, Disease geography, Core and periphery, piezo3) are the "
        "ones that measure."),
    "constraint": (
        "THE PER-RESIDUE VALUES ARE THE CENSUS'S; the partition is ours. Two "
        "things follow. A mouse entry is read through the alignment map, so "
        "coverage below 1.0 is residues the map could not carry rather than "
        "residues nobody scored. And the blade gradient is BOUNDARY-DEPENDENT: "
        "the census's finding that the distal blade is more conserved than the "
        "proximal one holds on its chain-cut bands and REVERSES on the "
        "transmembrane units, because its proximal band is 77% inter-unit "
        "linker against the distal band's 29% and linker scores the same "
        "either side."),
    "disease": (
        "AN INDEPENDENT RE-TEST, not a reproduction, and it does not settle. "
        "PIEZO1 only where the census pooled two genes, and against gnomAD "
        "population missense rather than ClinVar benign labels. Until the "
        "census corrected its anchor (b8a738d) the enrichment reached "
        "significance on its boundaries and not on ours, the 120 residues in "
        "dispute (2057-2176) carrying six pathogenic positions; on the "
        "corrected boundaries the two partitions agree. Read both rows."),
    "coreperiphery": (
        "A CORE-ONLY FIT IS DIRECTIONAL and can fail. It asks where the blades "
        "land given that the pore modules are superposed. The control that "
        "makes the answer readable: an AlphaFold MONOMER splays 7.2-9.1x from "
        "an experimental structure OF THE SAME PROTEIN, while three "
        "experimental cross-paralogue pairs splay 0.8-2.5x. A large splay against a "
        "predicted model is therefore a statement about the model."),
    "piezo3": (
        "A PREDICTED MONOMER ASSEMBLED ON SOMEBODY ELSE'S TRIMER. 96% of the "
        "resulting departure from planarity is the template's arrangement, so "
        "the dome radius is not a measurement of piezo3. What the numbers can "
        "do is FAIL, and they did not: the protomer arranges into a closed "
        "trimer with an axis and a continuous lumen. That is a negative that "
        "survived, not a positive demonstrated — no current has ever been "
        "recorded from any piezo3, and human piezo3 has been a pseudogene "
        "since before the primate radiation."),
    "sites": (
        "CANDIDATE SITES, NOT BINDING SITES: there is no bound structure, so "
        "no row here has been observed, and nothing was docked. The table is "
        "in the detector's own order because the shape score lost to it on "
        "four benchmark entries and on the one known site (Yoda1: score rank "
        "86 of 566 against detector rank 3, corrected p about 0.31), so this "
        "order is the only one that has beaten anything, not a validated "
        "one. The mechanical column failed its distance control and no row "
        "reaches the limit. Rows are not independent: the detector splits "
        "one cavity into several pockets, so read the distinct-cavity count "
        "in the summary, not the row count."),
    "variant_report": (
        "YOUR LIST, PLACED — not assessed. Nothing here predicts what a "
        "variant does: this project's own variant score has FAILED three "
        "pre-registered tests — [[Annotate ▸ Variant prediction record]]. Every "
        "row states the numbering it was read in, because the same three "
        "digits name different residues in human and mouse PIEZO1 and the "
        "offset between them reaches 26. A distance to the gate exists only "
        "where these coordinates resolve both the position and a curated gate "
        "residue; the constraint is the piezo_genes census's, measured over "
        "174 orthologues and NOT MEASURED HERE. Read the unplaceable block: "
        "a list of 12 reporting 9 rows has said nothing about three of them "
        "unless you do."),
    "patch_clamp": (
        "YOUR FIT, WITH ITS STANDARD ERRORS AND ITS POINT COUNT. A slope "
        "conductance from five points and one from five hundred print the "
        "same, so read the error and n or neither. NO AGREEMENT IS CLAIMED "
        "WHERE ONLY ONE SIDE CARRIES AN ERROR: the model is one deterministic "
        "run, two of the three published conductances are quoted without one, "
        "and the model's half-activation is a TENSION in mN/m against your "
        "PRESSURE in mmHg — converting needs a patch radius this project does "
        "not hold, so none is made. The Boltzmann holds its maximum at 1; a "
        "series that has not saturated cannot tell a low maximum from a high "
        "midpoint."),
    "variant_structures": (
        "A null result, reported rather than worked around: every deposited "
        "human PIEZO1 structure is closed, so no difference in conductance can "
        "be measured between variants."),
}


class TabularAnalysisMixin:
    """Menu-driven analyses whose output is a table."""

    def _show_result(self, key: str, title: str, data) -> None:
        """Put one result up, and say in the status bar that it is up."""
        # Name the structure the numbers came from. With companions displayed
        # there is otherwise nothing on the window saying which one it is, and
        # analyses always use the primary whatever else is drawn.
        name = getattr(self.structure, "name", "") if self.structure else ""
        species = self.record.numbering_species if self.record else ""
        # A result computed on a spliced model must say so *before* its own
        # caveat, because the reader's first question is what the numbers were
        # measured on. The structure name already carries the suffix, but a
        # name is a label and this is a sentence.
        caveat = CAVEATS.get(key, "")
        model = getattr(self, "full_length", None)
        if model is not None:
            caveat = (f"COMPUTED ON A PART-PREDICTED MODEL. "
                      f"{model.n_predicted_residues} residues here are "
                      f"AlphaFold, not experiment "
                      f"({model.confident_fraction:.0%} above pLDDT 70). "
                      f"Switch Completeness to 'Deposited only' in "
                      f"[[Structure ▸ Model]] for experiment alone.\n\n") + caveat
        # The dialog shows it as plain text, so the marker renders to the
        # control's name without markup.
        caveat = render_text(caveat)
        exhibits = exhibits_for(key)
        dialog = ResultDialog(
            title, data, caveat, self, structure_name=name, species=species,
            explore=lambda: self._explore(key, title, data, dialog.provenance),
            n_exhibits=len(exhibits))
        # Held on the window so it is not garbage-collected while open.
        if not hasattr(self, "_result_dialogs"):
            self._result_dialogs = []
        self._result_dialogs = [d for d in self._result_dialogs if d.isVisible()]
        self._result_dialogs.append(dialog)
        dialog.show()
        problems = _problems(data)
        self._set_status(
            f"{key}: {problems[0]}" if problems
            else f"{key}: done — the table is in its own window")

    def _explore(self, key: str, title: str, data, provenance: str) -> None:
        """Open the exploration window for a result already on screen.

        The result is **handed over**, not recomputed: a chart built from a
        second run of the same analysis would be a second answer, and the two
        windows would sit side by side disagreeing about which one the numbers
        belong to. The provenance stamp travels with it for the same reason it
        is recorded at construction in the result window — both are non-modal,
        and the registry can move underneath either.
        """
        from .explore_window import ExploreWindow

        window = ExploreWindow(
            key, title, data, window=self, provenance=provenance,
            structure=self.structure,
            species=(self.record.numbering_species if self.record else "human"))
        if not hasattr(self, "_explore_windows"):
            self._explore_windows = []
        self._explore_windows = [w for w in self._explore_windows
                                 if w.isVisible()]
        self._explore_windows.append(window)
        window.show()
        window.raise_()

    def _run_registry_analysis(self, key: str, title: str) -> None:
        """Run one registry analysis in a worker and show its table.

        In a worker because these are slow: the family comparison takes 51 s
        and Liu 2025 32 s on a 2021 laptop, and run inline the window stopped
        repainting for that long.
        """
        from ..analysis.report import ANALYSES

        if self.structure is None:
            self._set_status("load a structure first")
            return
        structure = self.structure
        species = self.record.numbering_species if self.record else "human"
        self._runner().start(key, title,
                             lambda: ANALYSES[key](structure, species),
                             self._show_result)

    def _runner(self) -> RegistryRunner:
        if getattr(self, "_registry_runner", None) is None:
            self._registry_runner = RegistryRunner(self)
        return self._registry_runner

    # --------------------------------------------------------------- entries

    def show_permeation(self) -> None:
        self._run_registry_analysis(
            "permeation", "Ion permeation through the pore")

    def show_paralogue(self) -> None:
        self._run_registry_analysis(
            "paralogue", "PIEZO1 against PIEZO2 — is this the fold?")

    def show_homology(self) -> None:
        self._run_registry_analysis(
            "homology", "Against every PIEZO in the catalogue")

    def show_fluctuations(self) -> None:
        self._run_registry_analysis(
            "fluctuations", "Predicted fluctuation against the B-factors")

    def show_interactions(self) -> None:
        self._run_registry_analysis(
            "interactions", "Hydrogen bonds, salt bridges and disulfides")

    def show_labelling(self) -> None:
        self._run_registry_analysis("labelling", "HaloTag labelling kinetics")

    def show_fusion_numbers(self) -> None:
        self._run_registry_analysis("fusion", "HaloTag fusion geometry")

    def show_hybrid(self) -> None:
        """The numbers behind View -> Full-length model.

        Drawn *and* tabulated: the picture shows where the graft is, and only
        the table gives the confident fraction and the 75 A disagreement that
        say how far to trust it.
        """
        self._run_registry_analysis(
            "hybrid", "Full-length model — experimental core plus prediction")

    def show_nanodomain(self) -> None:
        self._run_registry_analysis(
            "nanodomain", "Calcium nanodomain at the HaloTag")

    def show_ligands(self) -> None:
        self._run_registry_analysis(
            "ligands", "Modulators — and how much is known about their sites")

    def show_prediction_record(self) -> None:
        self._run_registry_analysis(
            "prediction_record",
            "Can this predict gain- vs loss-of-function? — the record")

    def show_family(self) -> None:
        """The imported census. Runs on no structure, and says so."""
        self._run_registry_analysis(
            "family", "The PIEZO family census — what was imported")

    def show_constraint(self) -> None:
        self._run_registry_analysis(
            "constraint", "Evolutionary constraint, on our own domains")

    def show_disease_geography(self) -> None:
        self._run_registry_analysis(
            "disease", "Where human disease sits — re-tested here")

    def show_core_periphery(self) -> None:
        self._run_registry_analysis(
            "coreperiphery", "Core and periphery — fitted on the pore module")

    def show_piezo3(self) -> None:
        self._run_registry_analysis(
            "piezo3", "piezo3 — the third vertebrate PIEZO")

    def show_sites(self) -> None:
        """Candidate drug sites on the loaded entry (about two minutes once)."""
        self._run_registry_analysis(
            "sites", "Candidate drug sites — and the controls they failed")

    def show_paired_variant(self) -> None:
        self._run_registry_analysis(
            "paired_variant", "R2456H against wild type — the one pair")

    def show_liu2025(self) -> None:
        """Every panel of the paper the intermediate-open structure comes from."""
        self._run_registry_analysis(
            "liu2025", "Liu et al. 2025 — what reproduces, and what cannot")

    def show_guo2017(self) -> None:
        """Every panel of the paper the dome model comes from."""
        self._run_registry_analysis(
            "guo2017", "Guo & MacKinnon 2017 — what reproduces, and what cannot")

    def show_variant_structures(self) -> None:
        """What the deposited variant structures can actually support."""
        from ..analysis.variant_structures import survey_variant_structures

        self._runner().start(
            "variant_structures",
            "Deposited variant structures — what they support",
            lambda: _variant_table(survey_variant_structures()),
            self._show_result)


def _problems(data, depth: int = 0) -> list[str]:
    """Every "error" an analysis reported inside its own result.

    Several analyses answer with a table that holds an error string instead
    of numbers — piezo3 when its model has not been downloaded, hydration
    without the CHAP grid. Shown as a table and announced as "done", that
    reads as a measurement; it is a refusal, and it is said as one.
    """
    found: list[str] = []
    if isinstance(data, dict):
        for key, value in data.items():
            if key == "error" and isinstance(value, str):
                found.append(f"could not be computed — {value}")
            elif depth < 2:
                found += _problems(value, depth + 1)
    elif isinstance(data, (list, tuple)) and depth < 2:
        for item in data:
            found += _problems(item, depth + 1)
    return found


def _variant_table(survey) -> dict:
    """The survey as the window shows it — built in the worker, not the GUI."""
    return {
        "summary": survey.summary(),
        "coverage": survey.coverage(),
        "identical coordinate groups": survey.duplicate_groups(),
        "entries": [
            {"pdb": e.pdb, "variant": e.variant or "wild type",
             "resolves its mutation": e.mutation_resolved,
             "shows the mutant residue": e.shows_mutation,
             "informative": e.informative,
             "bottleneck_A": e.bottleneck_A,
             "wetting_score": e.wetting_score,
             "conductance_pS": e.conductance_pS,
             "duplicates": list(e.duplicates)}
            for e in survey.entries],
    }
