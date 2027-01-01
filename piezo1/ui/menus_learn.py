"""The Compare, Tags & ligands and Learn menus.

Split from ``menus_groups.py`` at the project's 500-line limit, along the
obvious seam: that file builds the six group menus and holds the two largest
of them, Structure and Annotate. These three are each short, and all three
are about *other* material brought alongside the model — another structure, a
tag, a paper — rather than about the model itself.

Every entry keeps the text, the tooltip and the shortcut it had; what changed
is which file builds it.
"""

from __future__ import annotations

__all__ = ["build_compare_menu", "build_tags_menu", "build_learn_menu"]


def build_compare_menu(win, menu, _action) -> None:
    """This entry against another, and PIEZO1 against its family."""
    _action(menu, "PIEZO&2 comparison…", win.show_paralogue, "",
            "The paralogue control. Dome and gating-mode symmetry,\n"
            "coverage-matched through a real alignment: 6KG7 resolves all\n"
            "38 TM helices where a PIEZO1 entry resolves 22-26.")

    _action(menu, "PIEZO &family comparison…", win.show_homology, "",
            "The same question across the catalogue — PIEZO2, PEZO-1, dPIEZO.\n"
            "Reports a RANGE: one entry pair gives 0.98 and another 0.19.")

    _action(menu, "The PIEZO family &census…", win.show_family, "",
            "Everything imported from the piezo_genes census: 13 findings,\n"
            "each with the number it rests on, the file it came from and\n"
            "what this project does with it. NOTHING here is measured on the\n"
            "loaded structure - the four entries below are the ones that\n"
            "measure.")

    _action(menu, "Evolutionary &constraint…", win.show_constraint, "",
            "Per-residue constraint over 174 PIEZO1 orthologues, summarised\n"
            "on THIS project's domain boundaries rather than the census's.\n"
            "The pore machinery comes out most constrained and the blades\n"
            "least - and one census finding, the distal-versus-proximal\n"
            "blade gradient, REVERSES on our boundaries because its bands\n"
            "differ in how much inter-unit linker they contain.")

    _action(menu, "Where &disease sits…", win.show_disease_geography, "",
            "Does pathogenic missense concentrate in the pore module?\n"
            "Re-tested on our own variants against gnomAD population\n"
            "variation. Reported under BOTH domain partitions, because the\n"
            "answer can follow the boundaries (it did, until the census\n"
            "corrected its anchor).")

    _action(menu, "Core and peri&phery…", win.show_core_periphery, "",
            "Superpose a partner on this entry by the pore module alone,\n"
            "then measure where the blades land. Experimental cross-paralogue\n"
            "pairs splay 0.8-2.5x; an AlphaFold monomer of the SAME protein\n"
            "splays 7.2-9.1x, which is what makes the control worth having.")

    _action(menu, "piezo&3 - the third PIEZO…", win.show_piezo3, "",
            "The paralogue vertebrates have and humans lost: transcribed,\n"
            "spliced and under selection at its pore, with the identical\n"
            "residue at all 9 pathogenic pore positions. Assembled into a\n"
            "trimer on a deposited template and run through the pipeline -\n"
            "with 96% of the resulting shape borrowed from that template.")


def build_tags_menu(win, menu, _action) -> None:
    """The modelled tag, the ligands, and the sites they might sit in."""
    _action(menu, "&Interactions…", win.show_interactions, "",
            "Hydrogen bonds, salt bridges, hydrophobic contacts, pi-stacking,\n"
            "cation-pi and disulfides, using published geometric criteria.")

    _action(menu, "&Modulators…", win.show_ligands, "",
            "Yoda1, Yoda2, Jedi1/2, Dooku1 and GsMTx4: chemistry, measured\n"
            "potency and what is known about where each binds.\n"
            "NO PIEZO structure with a bound modulator has been deposited, so\n"
            "every site is inferred from mutagenesis, docking or geometry.")

    _action(menu, "Candidate drug &sites…", win.show_sites, "",
            "Candidate small-molecule cavities, in the detector's order, with\n"
            "state-dependence across the four gating structures and every\n"
            "control they failed. CANDIDATES ONLY: no bound structure exists,\n"
            "nothing is docked, and the shape score did not recover Yoda1.\n"
            "Takes about two minutes the first time.")

    _action(menu, "HaloTag &labelling…", win.show_labelling, "",
            "Per-site and whole-channel labelling over time, and the\n"
            "1:2:3-dye mixture. Kinetics imported from halotag_binding_sim.")

    _action(menu, "HaloTag &geometry…", win.show_fusion_numbers, "",
            "Where a C-terminal HaloTag would sit: accessible volume, distance\n"
            "to the pore exit and clearance. Draw it with\n"
            "[[Tags & ligands ▸ HaloTag fusion]].")

    _action(menu, "&Plan a tag at a residue…", win.show_tag_site_planner, "",
            "Name a residue (human numbering) and get, for EVERY deposited\n"
            "state at once: how exposed it is, how far it sits from the\n"
            "membrane mid-plane and from the pore axis, whether the entry\n"
            "resolves it or leaves it in a gap, and how much room a tag of\n"
            "the radius of gyration you enter has there.\n"
            "Every state, because the question a tag plan has to survive is\n"
            "gating: room in the curved state and none in the flattened one\n"
            "is a site that fights the conformational change.\n"
            "PLACEMENT IS A MODEL — no structure of any PIEZO1-tag fusion\n"
            "exists, and what is measured is where a sphere fits.")

    _action(menu, "&Dye-to-dye distances…", win.show_dye_distances, "",
            "Two labelled sites, and the dye-to-dye distance distribution\n"
            "each deposited state implies — from the modelled tag placement\n"
            "and the linker's reach — beside a measured distribution you\n"
            "load from your own CSV or TSV.\n"
            "The overlap, the median shift and the spread difference are all\n"
            "reported, in Angstrom, so what does not agree is as visible as\n"
            "what does. An expected distribution from a model is NOT a\n"
            "prediction of a measurement it was tuned against.")
    menu.addSeparator()
    from .menus_styles import build_halotag_menu
    build_halotag_menu(win, menu, _action)


def build_learn_menu(win, menu, _action) -> None:
    """Tutorials, papers rebuilt here, and Claude."""
    _action(menu, "&Liu 2025 figures…", win.show_liu2025, "",
            tip="Every panel of the paper the intermediate-open structure\n"
                "(8IXO) comes from, and what this project can do with each.\n"
                "6 reproduce, 7 have an ANALOGUE that is a different\n"
                "quantity, 11 need patch clamp, a cryo-EM map or a\n"
                "molecular-dynamics trajectory we do not hold.\n"
                "The curvature panel DISAGREES and says so.")

    _action(menu, "&Guo && MacKinnon 2017 figures…", win.show_guo2017, "",
            "Replicate the paper the dome model comes from, panel by panel.\n"
            "Sixteen of its thirty-one panels reproduce from coordinates,\n"
            "including every number in Figure 7 and its supplement. Three\n"
            "have only an analogue that is a different quantity, and twelve\n"
            "need the cryo-EM map or the micrographs; each says which.")

    _action(menu, "As&k Claude…", win._show_assistant, "Ctrl+Shift+K",
            "Ask Claude about PIEZO1, about what is on screen, or about this\n"
            "viewer — through Claude Code on this machine, which can also add\n"
            "features to the project, or through the Anthropic API with your\n"
            "own key. You choose which, and see what is sent.")

    menu.addSeparator()
    _action(menu, "Read a &paper of your own\u2026",
            win._show_paper_library, "",
            "Drop in a PDF and have Claude catalogue its structural\n"
            "figures. You see the text before it is sent.")

    _action(menu, "&Read a figure in 3-D\u2026", win._show_paper_view, "",
            "Set the viewer up for one published panel, then explore it with\n"
            "every normal control. Each figure says how close it is.")

    _action(menu, "&Compare with the published panel\u2026",
            win._show_panel_compare, "",
            "The paper's own panel beside this viewer's picture of the same\n"
            "coordinates, at the same height. Setting a panel up points the\n"
            "camera down its view, frames it on the residues it is about,\n"
            "and adds its colours, sticks and labels. Panel images are cut\n"
            "from your own PDF and stay on this machine.")

    _action(menu, "&Save the view as an image\u2026", win._save_view_image, "",
            "Write the viewport to a PNG — labels, scale bar and colour key\n"
            "included — at up to four times screen resolution, for a slide.")

    menu.addSeparator()
    # The same honesty note the Help menu carries. It is listed here because
    # the registry files it under Learn and this is the teaching menu: a
    # reader who has worked through a tutorial should meet what the
    # application cannot do in the same place they learned what it can.
    _action(menu, "What this application will &not do…",
            lambda: win._show_help("Limits"), "",
            "The blind test that failed, what it rules out, and the numbers "
            "behind both")

    _action(menu, "&Read a paper in 3-D…", win._show_papers, "Ctrl+Shift+P",
            "Every figure of a catalogued paper, with what this project can "
            "rebuild from the coordinates and what it cannot.")
    menu.addSeparator()
    _action(menu, "&Where to start\u2026", win._show_start_screen, "",
            "The four doors the viewer opens with: new to PIEZO1, holding a\n"
            "structure, holding a list of residues, reading a paper. Each\n"
            "one opens the thing that answers it — a tutorial at the right\n"
            "step, the file-opening chapter, the box where a residue number\n"
            "selects that residue, or a paper's figures rebuilt here.")
    _action(menu, "Guided &investigations\u2026",
            win.investigation.choose, "",
            "A question, the steps in this viewer that answer it, and a\n"
            "worksheet with your answer beside the viewer's. Three of them:\n"
            "whether a structure is open, what flattening costs the\n"
            "membrane, and how much of an entry was actually seen. The\n"
            "sheet prints, or exports as CSV with its provenance.")
    _action(menu, "&Build a lesson\u2026", win.lesson.build, "",
            "Put the tutorials, their chapters, the guided investigations\n"
            "and the glossary terms in your own teaching order, with your\n"
            "own note on each part, and save it as one small file a\n"
            "colleague can open. The file holds references, not content, so\n"
            "a lesson taught next year teaches next year's numbers.")
    _action(menu, "&Glossary\u2026", lambda: win._show_glossary(), "",
            "Every term this viewer uses, each in one plain sentence with\n"
            "the number it has, and a Show me that marks it on the model,\n"
            "draws it, recolours by it, or takes you to the control that\n"
            "measures it. Hovering a term in a tutorial step gives the same\n"
            "sentence without opening this.")
    menu.addSeparator()
    from .menus_styles import build_tutorial_menu
    build_tutorial_menu(win, menu, _action)
