"""The two entries that take the reader's own records rather than a structure.

Its own module for the reason ``menus_own_data.py`` has one: ``menus_groups.py``
sits at the project's length limit. The two entries hang from different menus
on purpose — a variant list is an annotation of the chain, a patch-clamp
summary is a measurement to compare against — and both end in an ellipsis,
which is how this project marks an entry that opens a chooser.
"""

from __future__ import annotations

__all__ = ["build_variant_report_entry", "build_patch_clamp_entry"]


def build_variant_report_entry(win, menu, _action) -> None:
    """Annotate ▸ place a pasted or loaded mutation list on this entry."""
    _action(menu, "&My variant list…", win.variant_report.ask, "",
            "Paste or load your own mutation list and get each position\n"
            "placed on the entry on screen: which domain or named element it\n"
            "sits in, its closest heavy-atom distance to the curated\n"
            "transmembrane gate, whether these coordinates resolve it or it\n"
            "falls in a gap, how constrained it is across 174 PIEZO1\n"
            "orthologues, and which of this project's own curated variants\n"
            "sit within 10 A of it.\n"
            "EVERY ROW CARRIES ITS NUMBERING. The same three digits name\n"
            "different residues in human and mouse PIEZO1 and the offset is\n"
            "not constant, so a list read in the wrong one lands on real,\n"
            "wrong residues rather than on nothing.\n"
            "NOTHING IS DROPPED. A deletion, a three-letter HGVS name or a\n"
            "number past the end of the chain comes back as unplaceable WITH\n"
            "ITS REASON - 9 of 12 placed and silence about the other three\n"
            "is the failure this report exists to avoid.\n"
            "Save as CSV from the result window writes the structure, the\n"
            "numbering and the parameter state into the file's header.")


def build_patch_clamp_entry(win, menu, _action) -> None:
    """Measure ▸ fit the reader's own I-V or pressure response."""
    _action(menu, "M&y patch-clamp summary…", win.patch_clamp.load_file, "",
            "Load two columns of your own - voltage and current for a slope\n"
            "conductance, or pressure and open probability for a Boltzmann -\n"
            "and get the fit beside what this project's model computes for\n"
            "the entry on screen and beside the published values it holds.\n"
            "EVERY FITTED PARAMETER COMES WITH ITS STANDARD ERROR AND THE\n"
            "NUMBER OF POINTS. A line through two points has no standard\n"
            "error at all and is REFUSED; so is a Po series spanning less\n"
            "than 0.2, whose midpoint would be extrapolation.\n"
            "NO AGREEMENT IS CLAIMED WITHOUT BOTH NUMBERS. Where only one\n"
            "side carries an error the row says NOT COMPARED and why: the\n"
            "model is one deterministic run, two of the three published\n"
            "conductances are quoted without one, and the model's\n"
            "half-activation is a TENSION in mN/m against your PRESSURE in\n"
            "mmHg - converting needs a patch radius this project does not\n"
            "hold, so no conversion is made.")
