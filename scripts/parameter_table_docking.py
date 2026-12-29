"""Parameters for docking, and for deciding whether a docking score may count.

A real seam, and a sharper one than the sites table's: every number here is
about **whether the instrument is allowed to speak**, not about PIEZO1. The
redocking limit and the flexibility ceiling are admissibility thresholds fixed
in advance, because a docking score is the easiest number in structural
biology to produce and one of the hardest to earn.

Each says in its ``source_note`` where it comes from. None was chosen by
looking at what PIEZO1 returns -- two of them were fixed before the redocking
case was run at all, and the flexibility ceiling is Vina's own documented
limit rather than anything measured here.
"""

from __future__ import annotations

__all__ = ["DOCKING_PARAMETERS"]

_C = "Docking"

DOCKING_PARAMETERS = [
    dict(key="docking.exhaustiveness", name="Vina exhaustiveness", value=16,
         unit="", minimum=1, maximum=128, kind="method", category=_C,
         citation="method_choice",
         source_note="twice Vina's default of 8. Raised because a search that "
                     "has not converged produces a score that moves between "
                     "runs, and a null comparing cavities would then be "
                     "measuring the sampling. Not tuned on PIEZO1: fixed "
                     "before the redocking case was run.",
         description="Number of independent Monte-Carlo runs Vina performs "
                     "per ligand."),
    dict(key="docking.seed", name="Vina random seed", value=42, unit="",
         minimum=0, maximum=2147483647, kind="method", category=_C,
         citation="method_choice",
         source_note="fixed so a reported score is reproducible. Any value "
                     "would do; what matters is that it is recorded, because "
                     "an unseeded docking score cannot be checked by anyone.",
         description="Seed for Vina's search, so every reported score can be "
                     "reproduced exactly."),
    dict(key="docking.box_padding", name="Search box padding", value=6.0,
         unit="A", minimum=0.0, maximum=20.0, kind="method", category=_C,
         citation="method_choice",
         source_note="added to the extent of a cavity's alpha spheres on each "
                     "axis. A box tight to the spheres cannot hold a ligand "
                     "larger than the cavity the detector drew, which would "
                     "make every score a statement about the detector's "
                     "radius rather than about the ligand.",
         description="Margin added around a cavity's alpha-sphere extent to "
                     "give the docking search box."),
    dict(key="docking.redock_rmsd_limit", name="Redocking success limit",
         value=2.0, unit="A", minimum=0.5, maximum=5.0, kind="convention",
         category=_C, citation="convention",
         source_note="the community's conventional threshold for a redocked "
                     "pose counting as reproduced. Stated before the case was "
                     "run; it is an admissibility test the setup must pass, "
                     "not a result. Our trypsin/benzamidine case returns "
                     "0.37 A, well inside it.",
         description="Worst RMSD to the crystal pose at which a redocking "
                     "calibration counts as having reproduced it."),
    dict(key="docking.max_rotatable_bonds", name="Flexibility ceiling",
         value=12, unit="", minimum=1, maximum=40, kind="method", category=_C,
         citation="method_choice",
         source_note="AutoDock Vina's accuracy falls away as torsions grow, "
                     "and its own documentation treats highly flexible "
                     "ligands as outside reliable use. Twelve is the "
                     "conservative line this project applies when deciding "
                     "whether a resolved ligand is redockable at all: every "
                     "lipid in the PIEZO catalogue is far beyond it.",
         description="Rotatable-bond count above which a ligand is treated as "
                     "too flexible for a docking result to be believed."),
    dict(key="docking.n_random_cavities", name="Random cavities in the null",
         value=30, unit="", minimum=5, maximum=200, kind="method",
         category=_C, citation="method_choice",
         source_note="the size-matched comparison set for asking whether "
                     "docking ranks the registry's cavities above arbitrary "
                     "ones. Thirty keeps the null's own spread small enough "
                     "to see a real separation while staying affordable: each "
                     "cavity is a full Vina run.",
         description="How many size-matched cavities drawn from the detector's "
                     "full output form the null a candidate is read against."),
]
