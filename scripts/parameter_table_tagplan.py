"""Parameters for the tag site planner and the dye-to-dye distance tool.

Its own module, like ``parameter_table_tags.py``, because both files would
otherwise pass the project's 500-line limit and because these numbers answer a
different question from the ones there: those describe *the* HaloTag fusion
this project already models, these describe **a tag of a stated size at a
residue the reader names**.

Three of the eight are measured here from PDB 6U32, the HaloTag fold with a
TMR-HaloTag ligand covalently bound at 1.8 A. They are registry defaults, so
the planner answers without 6U32 downloaded; when it *is* downloaded,
``structure.fusion.load_halotag`` measures the same three from the coordinates
and the planner uses those instead. They stand for a tag of HaloTag's size and
for nothing else: a reader planning a different tag has to enter its own
radius of gyration.

``tagplan.dye_radius`` is the one number here with no source at all. It decides
which tethered positions are rejected as clashing, so every expected distance
depends on it.
"""

from __future__ import annotations

__all__ = ["TAG_PLANNER_PARAMETERS"]

TAG_PLANNER_PARAMETERS = [
    # ------------------------------------------------- the tag's own size --
    dict(key="tagplan.tag_radius_of_gyration",
         name="Planned tag radius of gyration", value=17.59, unit="A",
         minimum=1.0, maximum=60.0, kind="empirical",
         category="Tag site planner", citation="measured_here",
         source_note="17.59 A, the radius of gyration of the protein atoms of "
                     "PDB 6U32 measured by structure.fusion.load_halotag. It "
                     "is the sphere the clash test places at a candidate tag "
                     "position, so it sets every 'room for the tag' number the "
                     "planner reports. A sphere of the radius of gyration is "
                     "smaller than the fold's 30.0 A greatest extent, so the "
                     "envelope errs generous: a position this calls clash-free "
                     "can still clash for a real tag in an unfavourable "
                     "orientation. The default is HaloTag-sized; another tag "
                     "needs its own value.",
         description="Radius of the sphere standing for the tag body."),
    dict(key="tagplan.tag_anchor_to_centre",
         name="Planned tag attachment-to-centre distance", value=19.93,
         unit="A", minimum=0.0, maximum=60.0, kind="empirical",
         category="Tag site planner", citation="measured_here",
         source_note="19.93 A from the N-terminal C-alpha of PDB 6U32 to the "
                     "centroid of its protein atoms, measured by "
                     "structure.fusion.load_halotag. The fusion joins the "
                     "host's residue to the tag's N-terminus, so this is how "
                     "far beyond the linker the tag's centre sits and it adds "
                     "to the tether's reach.",
         description="Attachment point to tag centre, added to the linker reach."),
    dict(key="tagplan.tag_anchor_to_dye",
         name="Planned tag attachment-to-dye distance", value=21.81, unit="A",
         minimum=0.0, maximum=60.0, kind="empirical",
         category="Tag site planner", citation="measured_here",
         source_note="21.81 A from the N-terminal C-alpha of PDB 6U32 to the "
                     "centroid of its covalently bound TMR-HaloTag ligand, "
                     "measured by structure.fusion.load_halotag. It is how far "
                     "beyond the linker a dye carried by the tag can sit, and "
                     "it is what the dye-to-dye distances are computed from. "
                     "Set it to zero for a dye conjugated to the residue "
                     "itself with no tag in between.",
         description="Attachment point to bound dye, added to the linker reach."),

    # ------------------------------------------------------------ the dye --
    dict(key="tagplan.dye_radius", name="Fluorophore excluded-volume radius",
         value=4.5, unit="A", minimum=0.0, maximum=15.0, kind="method",
         category="Tag site planner", citation="unverified",
         source_note="UNVERIFIED, and filed as a method choice rather than a "
                     "physical quantity for the reason permeation."
                     "diffusion_scale is: it is a physical length that nobody "
                     "has measured for this purpose, and it enters only a "
                     "rejection criterion. No source was confirmed for the "
                     "excluded-volume radius of a generic organic fluorophore; "
                     "4.5 A is about half the longest dimension of a rhodamine "
                     "or cyanine dye treated as a sphere. It enters only the "
                     "clash test that rejects tethered dye positions, so every "
                     "expected dye-to-dye distance this project reports "
                     "depends on it and every claim that rests on one is "
                     "marked. Vary it; do not trust it.",
         description="Radius of the sphere standing for one dye molecule."),

    # ------------------------------------------------------ how it is read --
    dict(key="tagplan.exposed_relative_sasa",
         name="Exposed/buried relative accessibility", value=0.25,
         unit="fraction", minimum=0.0, maximum=1.0, kind="convention",
         category="Tag site planner", citation="convention",
         source_note="The customary quarter-of-maximum cut between a buried "
                     "and an exposed residue, applied to solvent accessibility "
                     "as a fraction of the Gly-X-Gly maximum. It only puts a "
                     "word beside the measured fraction, which is reported as "
                     "a number in the same row; no calculation reads it.",
         description="Relative SASA above which a site is called exposed."),

    # --------------------------------------------- the distance instrument --
    dict(key="tagdist.bin_width", name="Distance histogram bin width",
         value=2.0, unit="A", minimum=0.1, maximum=20.0, kind="method",
         category="Dye distance comparison", citation="method_choice",
         source_note="Both the expected and the measured distribution are "
                     "binned on the SAME edges at this width, because an "
                     "overlap computed from two different binnings is not an "
                     "overlap. 2 A is finer than the spread either "
                     "distribution has and coarser than the 2 A accessible-"
                     "volume grid the expected one is sampled on, so the "
                     "histogram is not a picture of the grid.",
         description="Bin width shared by the expected and measured histograms."),
    dict(key="tagdist.max_cloud_points",
         name="Accessible positions kept per site", value=2000, unit="count",
         minimum=100, maximum=100000, kind="method",
         category="Dye distance comparison", citation="method_choice",
         source_note="A solved dye envelope holds tens of thousands of grid "
                     "positions and the pair count is the product of two of "
                     "them, so the full product would be 10^9 distances. The "
                     "envelope is thinned to this many evenly spaced "
                     "positions, which bounds the product at 4x10^6. Thinning "
                     "takes every k-th point of the solved grid rather than a "
                     "random subset, so the result is deterministic and the "
                     "distribution is unchanged beyond sampling.",
         description="Positions retained per site before pairing."),
]
