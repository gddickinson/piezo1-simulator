"""**Every term the viewer uses, in one plain sentence, with a way to see it.**

A reader meeting "the gate is dewetted at a 1.02 Å bottleneck" needs four words
explained before that sentence says anything, and a glossary they have to go
and find is a glossary they do not read. So each term here carries two things:
one plain sentence, and a ``show`` that takes the reader to the thing itself —
residues marked on the model, a surface drawn, a colouring applied, or the
control that measures it.

**Every sentence is traceable.** Where a term has a number, the number is one
this project measured or documented: the 9.7 nm dome radius against the
published 10.2 nm, the 1.02 Å bottleneck of 8YEZ, AlphaFold's 64.5 mean pLDDT
over the distal blade against 74.2 over the core, the 0.59-against-0.91 AUROC
that is the reason wetting is computed at all. Where this project has no
structure of a thing — a SNAP-tag fusion — the sentence says what the viewer
does hold instead, rather than reciting a textbook.

``show`` is one of four forms, each resolved elsewhere so this module stays
Qt-free (:mod:`piezo1.ui.glossary_show` does the resolving):

``match:<name>``    residues of a curated domain or group, by
                    :func:`piezo1.named_residues.residues_matching`.
``draw:<entry>``    a drawing toggle, by its menu label.
``colour:<mode>``   a colouring, by its ``ColorBy`` value.
``feature:<path>``  a registered control, by its ``Group ▸ Label`` path.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["Term", "TERMS", "SHOW_KINDS", "term_by_word", "term_at",
           "terms_in", "words"]

#: The four ways a term can be shown. Anything else is a typo, and
#: ``tests/test_glossary.py`` fails on it rather than silently showing nothing.
SHOW_KINDS = ("match", "draw", "colour", "feature")


@dataclass(frozen=True)
class Term:
    """One word, its one sentence, and how to show the reader the thing."""

    word: str
    plain: str
    show: str
    #: Where the sentence's facts come from: a document, a resource, or the
    #: measurement the viewer itself makes.
    source: str
    #: Other spellings a reader may hover over, beyond the plural.
    also: tuple[str, ...] = ()

    @property
    def kind(self) -> str:
        return self.show.partition(":")[0]

    @property
    def target(self) -> str:
        return self.show.partition(":")[2]

    def spellings(self) -> tuple[str, ...]:
        """Every form the hover should recognise, longest first."""
        forms = {self.word, *self.also}
        for form in tuple(forms):
            if not form.endswith("s"):
                forms.add(form + "s")
        return tuple(sorted(forms, key=len, reverse=True))


TERMS: tuple[Term, ...] = (
    Term("gate", "The part of the pore that has to move before ions can pass "
                 "— in PIEZO1 three curated residues per protomer (human "
                 "2447, 2450 and 2454) that both narrow the pore and repel "
                 "water.",
         "match:Transmembrane hydrophobic gate",
         "curated functional residues, piezo1/resources"),
    Term("pore", "The path ions cross, down the middle where the three copies "
                 "meet; on 8YEZ this viewer measures its narrowest radius at "
                 "1.02 Å, which is narrower than a water molecule.",
         "match:Pore-lining residues",
         "measured here: pore profile of 8YEZ"),
    Term("blade", "One protomer's curved arm in the membrane — nine "
                  "four-helix THU repeats carrying most of its 38 "
                  "transmembrane helices — which is the part that feels force "
                  "rather than the part that conducts.",
         "match:THU", "docs/SCIENCE.md; the guided tour's step 1",
         also=("THU", "THU repeat")),
    Term("beam", "The long helix under the membrane, human 1305–1370, that "
                 "carries blade movement towards the pore.",
         "match:Beam", "curated domains, piezo1/resources"),
    Term("anchor", "Where the blade meets the pore module, human 2077–2176: "
                   "both the best force-transmission route the "
                   "perturbation-response scan finds and the most conserved "
                   "domain across vertebrate orthologs.",
         "match:Anchor domain", "curated domains; docs/SCIENCE.md"),
    Term("dome", "The bowl the curved blades hold the membrane in; fitting a "
                 "sphere to the mid-membrane surface of 7WLT gives a radius "
                 "of curvature of about 9.7 nm, against a published "
                 "closed-state 10.2 nm.",
         "draw:Dome surface",
         "measured here (7WLT); Guo & MacKinnon 2017 for the 10.2 nm"),
    Term("footprint", "The bilayer around the protein that is bent too, over "
                      "a decay length of about 14 nm set by bending rigidity "
                      "against tension.",
         "feature:Measure ▸ Dome and modes",
         "Haselwandter & MacKinnon 2018, via the parameter registry"),
    Term("cap", "The extracellular domain sitting over the pore, human "
                "2198–2431, also called the C-terminal extracellular domain "
                "(CED).",
         "match:Cap /", "curated domains, piezo1/resources"),
    Term("CTD", "The C-terminal domain, human 2453–2521: the part inside the "
                "cell below the pore, and where a C-terminal tag is "
                "attached.",
         "match:C-terminal domain (CTD)",
         "curated domains, piezo1/resources",
         also=("C-terminal domain",)),
    Term("protomer", "One of the three identical copies the channel is built "
                     "from; selecting a residue by number selects it in all "
                     "three, while clicking an atom selects only the copy "
                     "under the cursor.",
         "colour:chain", "how this viewer's selection works"),
    Term("leaflet", "One of the membrane's two lipid layers; the inner, "
                    "cytosolic one is where R2456 and the polybasic "
                    "PIP2-binding cluster sit.",
         "draw:Planar membrane (one protomer)",
         "curated functional residues, piezo1/resources"),
    Term("tension", "Force per unit length in the plane of the membrane, in "
                    "mN/m; PIEZO1 reaches half its activation between 2.7 "
                    "and 4.7 mN/m.",
         "feature:Measure ▸ Dome and modes",
         "docs/SCIENCE.md, via the parameter registry"),
    Term("conductance", "How much current one open channel passes per volt, "
                        "in picosiemens; PIEZO1's unitary conductance is "
                        "about 25–30 pS.",
         "feature:Measure ▸ Ion permeation",
         "Shi 2020; Vaisey & MacKinnon 2026, via docs/SCIENCE.md"),
    Term("wetting", "Whether a pore's lining keeps liquid water in it: radius "
                    "alone separates conducting from non-conducting pores at "
                    "AUROC 0.59, radius with hydrophobicity at 0.91, so a "
                    "wide pore can still be shut.",
         "feature:Measure ▸ Pore profile",
         "Rao et al. 2019, via the feature guide",
         also=("dewet", "dewetted", "hydrophobic gating")),
    Term("bottleneck", "The narrowest point along the pore, reported with the "
                       "height it sits at; it is a radius, not a diameter.",
         "feature:Measure ▸ Pore profile", "measured here: the pore profile"),
    Term("cryo-EM", "Electron microscopy of a frozen sample, which is where "
                    "nearly every PIEZO1 coordinate here comes from; it "
                    "resolves roughly residues 570–2521 and leaves the outer "
                    "blade unseen.",
         "feature:Structure ▸ Model", "CLAUDE.md; docs/SCIENCE.md",
         also=("cryo-em", "cryoEM")),
    Term("B-factor", "A per-atom number in a deposited file that mixes "
                     "mobility with local resolution and refinement, which is "
                     "why uniform and grouped columns are refused before "
                     "anything is correlated against one.",
         "colour:bfactor", "docs/SCIENCE.md, the Round 82 B-factor check",
         also=("B factor", "temperature factor")),
    Term("RMSD", "The root-mean-square distance between two structures' "
                 "matched atoms after the best fit, in Å; 7WLT against "
                 "PIEZO2's 6KG7 gives 905 residues at 1.91 Å.",
         "feature:Compare ▸ Superpose a structure",
         "measured here, reported in the feature guide"),
    Term("normal mode", "A motion an elastic-network model says is cheap; "
                        "PIEZO1's lowest three-fold-symmetric mode overlaps "
                        "the measured curved-to-flat change at 0.70, while "
                        "the degenerate ones contribute almost nothing.",
         "feature:Measure ▸ Dome and modes",
         "measured here, reported in the guided tour",
         also=("mode", "elastic network")),
    Term("pLDDT", "AlphaFold's own per-residue confidence, 0–100, with 70 as "
                  "its threshold; the distal blade averages 64.5 against 74.2 "
                  "for the part an experiment also covers.",
         "colour:plddt", "docs/SCIENCE.md section 8m"),
    Term("HaloTag", "A self-labelling protein tag, deposited as 6U32 at "
                    "1.8 Å, that imaging constructs fuse to PIEZO1's "
                    "cytosolic C-terminus — one per protomer, so three per "
                    "channel.",
         "draw:Show modelled tags", "docs/SCIENCE.md section 8d"),
    Term("SNAP-tag", "Another self-labelling tag a construct can carry; there "
                     "is no SNAP-tag structure in this viewer, and the fusion "
                     "it draws is HaloTag from the deposited 6U32 "
                     "coordinates, so treat any SNAP-tag geometry here as "
                     "absent rather than modelled.",
         "feature:Tags & ligands ▸ HaloTag fusion",
         "what this repository holds; no fusion structure exists",
         also=("SNAP tag", "SNAPtag")),
    Term("Yoda1", "The small-molecule PIEZO1 agonist, EC50 26.6 µM on the "
                  "human channel, whose curated binding pocket sits between "
                  "the blade and the anchor.",
         "match:Yoda1 binding pocket",
         "Syeda 2015, via the parameter registry"),
    Term("residue numbering", "Which species' sequence a residue number is "
                              "counted in: human PIEZO1 is 2521 residues and "
                              "mouse Piezo1 2547, and the offset between them "
                              "runs from 0 to +26 across twelve blocks, so it "
                              "is never a constant to add.",
         "feature:Annotate ▸ Sequences", "CLAUDE.md; piezo1.core.sequence",
         also=("numbering",)),
)

_BY_WORD = {}
for _term in TERMS:
    for _form in _term.spellings():
        _BY_WORD.setdefault(_form.lower(), _term)

#: Longest first, so "residue numbering" is not found as "numbering" and
#: "normal mode" not as "mode".
_PATTERN = re.compile(
    r"(?<![\w-])(" + "|".join(
        re.escape(form) for form in sorted(_BY_WORD, key=len, reverse=True))
    + r")(?![\w-])", re.IGNORECASE)


def words() -> tuple[str, ...]:
    """Every spelling the glossary answers to, for the hover and the tests."""
    return tuple(_BY_WORD)


def term_by_word(word: str) -> Term | None:
    """The term a word names, plural and alternative spellings included."""
    return _BY_WORD.get(str(word).strip().strip(".,;:()[]\"'").lower())


def terms_in(text: str) -> tuple[tuple[Term, int, int], ...]:
    """Every glossary term in ``text``, with where it starts and ends.

    Used by the hover, which has a cursor position and needs the term whose
    span contains it — a word-by-word lookup would miss both halves of
    "residue numbering" and all of "B-factor", which Qt splits at the hyphen.
    """
    found = []
    for match in _PATTERN.finditer(text):
        term = term_by_word(match.group(1))
        if term is not None:
            found.append((term, match.start(1), match.end(1)))
    return tuple(found)


def term_at(text: str, position: int) -> Term | None:
    """The term the character at ``position`` belongs to, if any."""
    for term, start, end in terms_in(text):
        if start <= int(position) < end:
            return term
    return None
