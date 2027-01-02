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
                           "ligand morph density figure journal highlight "
                           "colour blind colorblind accessible palette",
    "structure.rendering": "pymol chimerax molstar mol* blender molecular "
                           "nodes cartoon ribbon style representation surface "
                           "mesh dots wireframe lines sticks putty sausage "
                           "arrows coil rod preset shading illustrative",
    "annotate.labels": "label text caption name annotate drag move "
                       "position place offset reposition nudge leader "
                       "arrow boxed",
    "annotate.sites": "yoda yoda1 agonist gate latch pocket binding site",
    "annotate.variants": "mutation mutant r2456h disease clinvar gof lof "
                         "pathogenic patient my variants variant list "
                         "substitution",
    "annotate.sequences": "fasta residue numbering motif alignment blast",
    "annotate.topology": "membrane helices tm diagram cartoon schematic",
    "learn.panel_compare": "paper figure panel compare side by side "
                           "published reproduce match saotome extract pdf",
    "learn.save_image": "screenshot png picture export figure capture save "
                        "the view image for a slide",
    "learn.tutorials": "tour walkthrough teaching lesson demo snap snap-tag "
                       "learn the viewer how to use this tutorial training "
                       "guided show me course",
    "tags.fusion": "snap snap-tag halotag tag label dye construct",
    "tags.geometry": "snap snap-tag halotag linker reach distance tag",
    "tags.labelling": "halotag dye kinetics labelling jf549 snap-tag",
    "tags.site_planner": "plan a tag where to put a tag insertion site "
                         "insert tag site residue exposure solvent "
                         "accessibility buried radius of gyration room "
                         "clash snap snap-tag halotag gfp linker reach "
                         "gating survives which state",
    "tags.dye_distance": "fret dye distance distribution smfret donor "
                         "acceptor labelled pair expected measured overlap "
                         "my measurement compare histogram linker reach "
                         "dye to dye",
    "measure.dome_and_modes": "curvature morph flatten normal modes anm "
                              "animation movie tension force stretch "
                              "mechanics how it opens membrane",
    "measure.pore": "conductance bottleneck radius gate permeation wetting "
                    "how wide is the pore does it conduct open shut",
    "measure.prs": "allostery coupling path perturbation",
    "compare.overlay": "superpose align rmsd morph fit second structure "
                       "compare two structures side by side difference "
                       "open versus closed cross species mouse human "
                       "different numbering residue numbers do not match "
                       "align sequences aligned residues paralogue piezo2 "
                       "worm fly shape only",
    "compare.side_by_side": "side by side two panes two viewports linked "
                            "cameras turn together difference table per "
                            "residue per domain displacement pore profile "
                            "of each numbering human mouse which is which "
                            "cross species overlay will not overlay numbers "
                            "differ aligned residues sequence alignment "
                            "paralogue piezo2 different species",
    "learn.storyboard": "storyboard story board slides sequence of views "
                        "movie gif mp4 film animation caption captions title "
                        "card export a movie talk presentation reorder steps "
                        "save this view",
    "structure.model": "open load pdb cif entry completeness alphafold",
    "structure.companions": "two structures side by side multiple",
    "structure.density": "map cryo-em mrc emdb mesh",
    "learn.assistant": "claude ai chat ask question llm",
    "learn.start_screen": "start here first run where do i begin new to "
                          "piezo1 i have a structure i have a list of "
                          "residues i am reading a paper doors welcome "
                          "getting started home",
    "learn.investigations": "investigation worksheet exercise class "
                            "homework practical lab exercise guided question "
                            "teach a class worksheet to print student "
                            "exercise answer sheet",
    "learn.lesson": "lesson builder teach a class course plan handout "
                    "curriculum syllabus make a lesson teaching order "
                    "classroom practical prepare a class",
    "learn.glossary": "glossary term word jargon define definition what does "
                      "this mean vocabulary gate pore blade beam dome ctd cap "
                      "protomer leaflet tension conductance wetting cryo-em "
                      "b-factor rmsd normal mode plddt snap-tag halotag "
                      "residue numbering show me",
    "learn.paper_library": "pdf paper import read drop",
    "tags.sites_panel": "drug docking cavity druggable candidate",
    "structure.own_table": "my data my own data load a table csv tsv excel "
                           "xlsx spreadsheet import my measurements my values "
                           "my results conservation scores mutagenesis cohort "
                           "variant list my file open my numbers",
    "structure.own_table_colour": "colour by my data paint my values my table "
                                  "csv column my own numbers heat map",
    "structure.own_simulation": "my simulation my trajectory play my md "
                                "molecular dynamics frames multi-model "
                                "multimodel trajectory file load my frames "
                                "gromacs amber namd openmm xtc dcd movie of "
                                "my simulation animate my coordinates",
    "structure.own_simulation_play": "play the simulation animate frames "
                                     "playback run the movie start stop",
    "structure.own_simulation_step": "next frame step forward frame by frame "
                                     "advance one frame",
    "structure.own_simulation_back": "previous frame step back go back a frame",
    "structure.own_simulation_measure": "measure every frame pore over time "
                                        "dome over time per frame measurements "
                                        "trajectory analysis curve csv of "
                                        "frames radius against frame",
    "annotate.variant_report": "my variants mutation list paste variants "
                               "cohort variant report where is my mutation "
                               "r2456h distance to the gate which domain is "
                               "my variant in hgvs unplaceable deletion "
                               "place my list screen hits conservation of my "
                               "position",
    "measure.patch_clamp": "my recording patch clamp electrophysiology iv "
                           "curve i-v slope conductance boltzmann po "
                           "pressure mmhg p50 midpoint fit my data "
                           "standard error ephys my traces my currents "
                           "compare with published conductance",
    "learn.guide": "help manual documentation guide instructions what does "
                   "this do how does this work getting started where do i "
                   "start explain",
    "learn.hazards": "limits limitations caveats cannot trust wrong accuracy "
                     "honest blind test what is not measured reliability",
    "structure.contacts": "hydrophobic hydrogen bond salt bridge disulfide "
                          "interactions who touches what interface",
}
