"""The structural-alignment parameters, split off at the same seam as the
family table: these describe a **comparison**, not a channel.

Two conventions are inherited whole and must therefore be stated rather than
left to a library default that may move between versions: the combinatorial
extension window and gap, which decide what counts as an aligned fragment
pair, and the TM-score length scale, which is the only reason a similarity
score from a 90-residue repeat is comparable with one from a 2,500-residue
chain at all.

The correspondence cutoff is ours. CE returns a superposition and its own RMSD
but not the residue pairs behind it, so the pairs are recovered as mutual
nearest neighbours within this distance — which makes the TM-score computed
here a **lower bound** on TM-align's, since TM-align optimises the
superposition against the score and this does not.
"""

from __future__ import annotations

__all__ = ["ALIGN_PARAMETERS"]

ALIGN_PARAMETERS = [
    dict(key="align.ce_window", name="CE fragment window", value=8.0,
         unit="residues", minimum=4.0, maximum=16.0, kind="convention",
         category="Structural alignment", citation="shindyalov1998",
         source_note="the window length of the original CE algorithm and of "
                     "Biopython's implementation of it; stated here because "
                     "the alignment it returns depends on it",
         description="Length of the aligned fragment pairs combinatorial "
                     "extension builds its path from."),
    dict(key="align.ce_max_gap", name="CE maximum gap", value=30.0,
         unit="residues", minimum=0.0, maximum=100.0, kind="convention",
         category="Structural alignment", citation="shindyalov1998",
         source_note="CE's own limit on how far a path may jump between "
                     "fragment pairs; the default of the implementation called",
         description="Largest gap combinatorial extension may insert between "
                     "two aligned fragment pairs."),
    dict(key="align.pair_cutoff", name="Correspondence cutoff", value=5.0,
         unit="A", minimum=2.0, maximum=10.0, kind="method",
         category="Structural alignment", citation="method_choice",
         source_note="CE gives a superposition and an RMSD but not the residue "
                     "pairs; they are recovered as mutual nearest neighbours "
                     "within this distance, which is about one C-alpha spacing "
                     "beyond a well-superposed pair (3.8 A)",
         description="Largest C-alpha separation at which two residues are "
                     "taken to correspond after superposition."),
    dict(key="align.min_pairs", name="Minimum aligned pairs", value=20.0,
         unit="residues", minimum=5.0, maximum=100.0, kind="method",
         category="Structural alignment", citation="method_choice",
         source_note="below about twenty pairs an RMSD and a TM-score are "
                     "reporting a fragment fit rather than a fold comparison, "
                     "so the aligner refuses instead of returning a number",
         description="Fewest corresponding residues an alignment may be "
                     "reported from."),
    dict(key="align.tm_d0_scale", name="TM-score d0 scale", value=1.24,
         unit="", minimum=0.5, maximum=3.0, kind="convention",
         category="Structural alignment", citation="zhang2004",
         source_note="d0 = 1.24 (L - 15)^(1/3) - 1.8, equation 5 of Zhang & "
                     "Skolnick 2004; the whole point of the score is that this "
                     "scale removes its length dependence, so it is quoted "
                     "exactly",
         description="Multiplier of the TM-score length scale d0."),
    dict(key="align.tm_d0_length_offset", name="TM-score d0 length offset",
         value=15.0, unit="residues", minimum=0.0, maximum=50.0,
         kind="convention", category="Structural alignment",
         citation="zhang2004",
         source_note="the 15 subtracted from the chain length inside the cube "
                     "root in equation 5",
         description="Residues subtracted from the length before the cube "
                     "root in d0."),
    dict(key="align.tm_d0_offset", name="TM-score d0 offset", value=1.8,
         unit="A", minimum=0.0, maximum=5.0, kind="convention",
         category="Structural alignment", citation="zhang2004",
         source_note="the 1.8 A subtracted at the end of equation 5",
         description="Angstroms subtracted from the TM-score length scale d0."),
    dict(key="align.tm_d0_floor", name="TM-score d0 floor", value=0.5,
         unit="A", minimum=0.1, maximum=2.0, kind="convention",
         category="Structural alignment", citation="zhang2004",
         source_note="equation 5 goes negative below about 20 residues; the "
                     "reference implementation floors d0 at 0.5 A, and "
                     "without the floor a short repeat would score above 1",
         description="Smallest value the TM-score length scale may take."),
]
