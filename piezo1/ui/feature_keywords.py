"""Search words for features, kept out of :mod:`piezo1.ui.feature_map`.

The table grows with every feature while the registry itself has a fixed
shape, and together they passed the project's 500-line budget. Splitting on
that line keeps the registry readable and gives the synonyms a file of their
own, which is where a reader looks when a search finds nothing.
"""

from __future__ import annotations

__all__ = ["KEYWORDS"]

#: Words a reader might type that are not in a feature's own name or summary:
#: what the thing is called in the literature, in the lab, or on the button
#: inside it. Searching for "yoda", "snap" or "screenshot" used to find
#: nothing while all three features existed.
KEYWORDS = {
    "structure.density_solid": "density map surface solid isosurface whole "
                               "map cryo-em figure contour sigma",
    "structure.density_micelle": "micelle detergent shell translucent "
                                 "density low contour nanodisc membrane",
    "annotate.figure": "figure panel publication paper pymol chimera label "
                       "residue name sticks side chain ghost white "
                       "background scale bar box ellipse arrow caption "
                       "colour bar legend annotate saotome",
    "structure.emphasise": "emphasise emphasize transmembrane tm pocket "
                           "ligand morph density figure journal highlight",
    "structure.rendering": "pymol chimerax molstar mol* blender molecular "
                           "nodes cartoon ribbon style representation surface "
                           "mesh dots wireframe lines sticks putty sausage "
                           "arrows coil rod preset shading illustrative",
    "annotate.sites": "yoda yoda1 agonist gate latch pocket binding site",
    "annotate.variants": "mutation mutant r2456h disease clinvar gof lof "
                         "pathogenic",
    "annotate.sequences": "fasta residue numbering motif alignment blast",
    "annotate.topology": "membrane helices tm diagram cartoon schematic",
    "learn.panel_compare": "paper figure panel compare side by side "
                           "published reproduce match saotome extract pdf",
    "learn.save_image": "screenshot png picture export figure capture",
    "learn.tutorials": "tour walkthrough teaching lesson demo snap snap-tag",
    "tags.fusion": "snap snap-tag halotag tag label dye construct",
    "tags.geometry": "snap snap-tag halotag linker reach distance tag",
    "tags.labelling": "halotag dye kinetics labelling jf549 snap-tag",
    "measure.dome_and_modes": "curvature morph flatten normal modes anm "
                              "animation movie",
    "measure.pore": "conductance bottleneck radius gate permeation wetting",
    "measure.prs": "allostery coupling path perturbation",
    "compare.overlay": "superpose align rmsd morph fit second structure",
    "structure.model": "open load pdb cif entry completeness alphafold",
    "structure.companions": "two structures side by side multiple",
    "structure.density": "map cryo-em mrc emdb mesh",
    "learn.assistant": "claude ai chat ask question llm",
    "learn.paper_library": "pdf paper import read drop",
    "tags.sites_panel": "drug docking cavity druggable candidate",
}
