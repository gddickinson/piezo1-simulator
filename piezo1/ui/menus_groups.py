"""**The six task menus**, carrying the same names as the rail.

Split out of ``menus.py``, which was 519 lines and over the project's limit
before this round began, and split along the seam the redesign introduced: the
menu bar now teaches the same six-group map the rail does, so a user who learns
one has learned the other. There is exactly one "Measure" in the interface
rather than one under View and another under Analysis.

Every entry keeps the text, the tooltip and the shortcut it had in the
thirty-entry Analysis menu or the twenty-six-entry View menu; what changed is
which menu it hangs from. The tooltips are the long ones on purpose: each says
what its analysis computes and what the result must not be read as.

``View`` keeps what belongs to no group and is not remembered between sessions
— camera, layout, presentation mode, isolate, clear highlight — which preserves
this project's own rule that *Options holds what is remembered, View holds what
is shown right now*.
"""

from __future__ import annotations

from .feature_map import GROUPS

__all__ = ["build_group_menus"]


def build_group_menus(win, bar, _action) -> dict:
    """Create the six group menus in order and fill them."""
    menus = {}
    for group in GROUPS:
        menu = bar.addMenu(group.replace("&", "&&"))
        menu.setToolTipsVisible(True)
        menus[group] = menu

    _structure_menu(win, menus["Structure"], _action)
    _annotate_menu(win, menus["Annotate"], _action)
    _measure_menu(win, menus["Measure"], _action)
    _compare_menu(win, menus["Compare"], _action)
    _tags_menu(win, menus["Tags & ligands"], _action)
    _learn_menu(win, menus["Learn"], _action)
    return menus


def _structure_menu(win, menu, _action) -> None:
    """What is drawn, and what is drawn on top of it."""
    from .menus_flux import build_component_menu
    from .menus_styles import build_component_style_menu
    build_component_menu(win, menu, _action)
    build_component_style_menu(win, menu, _action)

    from .emphasis import EMPHASES
    emphasis = menu.addMenu("&Emphasise")
    emphasis.setToolTipsVisible(True)
    for item in EMPHASES:
        _action(emphasis, item.label,
                (lambda _checked=False, k=item.key: win._apply_emphasis(k)),
                "", tip=item.summary)
    menu.addSeparator()

    _action(menu, "&Ion flux animation", win.ion_flux.show, "",
            checkable=True, checked=False,
            tip="Animate ions crossing the pore at the rate the computed\n"
                "current sets. A channel passes ~10^7 ions/s, so the stream\n"
                "runs about a MILLIONFOLD slow and the HUD states the factor.\n"
                "A pore the wetting model calls shut shows no ions at all -\n"
                "which is 17 of the 19 deposited entries on the default\n"
                "AXIAL pathway, because PIEZO1's axis is closed at both ends.")
    from .menus_flux import build_flux_settings, build_pore_opacity_menu
    build_flux_settings(win, menu, _action)
    build_pore_opacity_menu(win, menu, _action)

    _action(menu, "&Contacts", win.contacts.show, "",
            checkable=True, checked=False,
            tip="Draw the contacts the interaction analysis finds, between the\n"
                "atoms it found them between — same cutoffs, same geometry, no\n"
                "second implementation. Colour by kind, because they are not\n"
                "the same evidence: a disulfide is a covalent bond the map\n"
                "resolved, a salt bridge is two charged groups inside a\n"
                "published cutoff, a hydrophobic contact is two carbons near\n"
                "each other. Hydrophobic contacts are OFF by default; they\n"
                "outnumber the rest several times over and would bury them.\n"
                "Criteria are heavy-atom based: no deposited entry has\n"
                "hydrogens, so a drawn hydrogen bond is geometry rather than\n"
                "an observed proton.")
    _action(menu, "&Name the residues at each contact",
            win.contacts.name_residues, "",
            checkable=True, checked=False,
            tip="Write each contacting residue beside itself, as E2537 or\n"
                "Y1412 — the form the literature's contact panels use, and\n"
                "one letter because three do not fit beside a stick.\n"
                "One label per residue, not per contact, so a residue in six\n"
                "contacts is named once rather than six times over. Chain is\n"
                "part of the identity: chain A's E2537 and chain B's are\n"
                "different atoms in different places.\n"
                "Separate from the lines because a close-up of one interface\n"
                "wants both and a whole-model overview wants the lines alone.\n"
                "They go in their own label set, so turning them off leaves\n"
                "your own labels alone.")
    _action(menu, "Open a density &map…", win.open_density_map, "",
            tip="Read a cryo-EM map (.mrc or EMDB's .map) so its density can\n"
                "be drawn beside the model. EMD-7042 is the map behind 6B3R.")
    _action(menu, "Show &density as wire mesh", win.density.show, "",
            checkable=True, checked=False,
            tip="Draw the map as chicken wire, the way structure papers do:\n"
                "Saotome 2018 Figure 3d's mesh below the pore, Figure 4a and\n"
                "d's around the putative lipid. Wire rather than a solid\n"
                "surface because the point is to see the model through it.\n"
                "Contoured in sigma, the map's own standard deviations, which\n"
                "is the unit the papers quote and the only one comparable\n"
                "between maps. A crop is contoured at the whole map's sigma,\n"
                "not its own, so the number means the same everywhere.\n"
                "Drawn in a box around your selection, or the view's centre\n"
                "when nothing is selected: a whole map at a low contour is an\n"
                "opaque shell that hides what it is evidence about.")
    _action(menu, "Show the whole map as a &solid surface", 
            lambda: win.density.show_solid(sigma=win.density.sigma), "",
            checkable=True, checked=False,
            tip="The whole map at the current contour as a solid surface,\n"
                "the way a cryo-EM paper's first figure shows it (Saotome\n"
                "2018 Figures 1a and 1b). Drawn at every second sample, an\n"
                "eighth of the triangles, which is the difference between a\n"
                "figure that turns and one that does not. The contour is the\n"
                "same sigma dial as the wire mesh.")
    _action(menu, "Show the detergent m&icelle shell", win.density.show_micelle,
            "", checkable=True, checked=False,
            tip="The map at 0.8 sigma, drawn see-through: at that contour the\n"
                "surface encloses the disordered material around the\n"
                "transmembrane region, which published panels label as the\n"
                "detergent micelle. Nothing here identifies detergent — it is\n"
                "a low contour of the same map, and the status line says\n"
                "which one drew the picture.")
    _action(menu, "Colour by evolutionary c&onstraint", win.constraint_colour.show, "",
            checkable=True, checked=False,
            tip="How much 174 PIEZO1 orthologues have refused to change each\n"
                "residue, from the piezo_genes census. NOT MEASURED HERE.\n"
                "Scale FIXED at 0-1 so two entries stay comparable; an\n"
                "auto-ranged map would repaint the same protein differently\n"
                "depending on how much blade the entry resolved.\n"
                "An UNSCORED residue is grey, not dark - the blade tips are\n"
                "where coverage is worst and where low constraint is exactly\n"
                "the claim being made, so the two must not share a colour.\n"
                "A mouse entry is read through the alignment map. A PIEZO2 or\n"
                "invertebrate entry is REFUSED rather than coloured by\n"
                "whatever sits at those numbers in PIEZO1.")
    _action(menu, "Colour by &electrostatics", win.electrostatics.show, "",
            checkable=True, checked=False,
            tip="Figure 4c's surface potential, on the SAME FIXED SCALE:\n"
                "red at -5 k_BT/e, white at zero, blue at +5. Fixed, not\n"
                "auto-ranged - an auto-ranged potential map paints an almost\n"
                "neutral protein in full red and blue and cannot be compared\n"
                "with a published surface.\n"
                "NOT APBS. Screened Coulomb from formal charges through a\n"
                "uniform dielectric: no dielectric boundary, no ion-exclusion\n"
                "layer, no partial charges. All three under-estimate the\n"
                "magnitude, and on 6B3R nothing reaches the saturation the\n"
                "published panel visibly reaches. Read the sign and the\n"
                "pattern, not the value.")
    _action(menu, "&Micelle density (modelled)", win.micelle.show, "",
            checkable=True, checked=False,
            tip="Figure 4b's detergent envelope, MODELLED rather than\n"
                "observed. The published panel is the unsharpened cryo-EM map\n"
                "at 6 sigma; this project holds no map, so what is drawn is\n"
                "the surface a fixed distance outside the hydrophobic\n"
                "transmembrane belt. The SHELL THICKNESS is a parameter and\n"
                "carries no information. The CURVATURE is a sphere fitted to\n"
                "the belt atoms themselves and is a measurement of the\n"
                "protein: 9.8 nm on 6B3R against the paper's 10.2 nm\n"
                "idealisation. The status line says which is which.")
    _action(menu, "Planar &membrane (one protomer)",
            win.planar_membrane.show, "", checkable=True, checked=False,
            tip="Figure 4a: a single subunit with the two planar membrane\n"
                "interfaces drawn across it. The paper's point is the\n"
                "CONTRAST — a protomer sits in a plane and the trimer does\n"
                "not — so the status line reports both residuals and the slab\n"
                "thickness each would need against a real 36 A bilayer.\n"
                "Every point set has a best-fit plane, so read the residual\n"
                "rather than the lines.")
    _action(menu, "&Dome surface", win.dome_surface.show, "",
            checkable=True, checked=False,
            tip="Draw the membrane dome that [[Measure ▸ Dome and modes]] measures.\n"
                "TWO surfaces, in two colours. The BLUE cap is a sphere fitted\n"
                "to the transmembrane helices on screen — a measurement, and\n"
                "the one thing that shows whether it was fitted to the right\n"
                "atoms. The PURPLE skirt outside it is the linearised Helfrich\n"
                "footprint: a solution to an equation with two registered\n"
                "parameters in it, which overestimates this footprint 3.65x at\n"
                "PIEZO1's contact slope. Nothing here resolves it.")
    _action(menu, "&Pore surface", win.pore_surface.show, "",
            checkable=True, checked=False,
            tip="Draw the pore as the probe spheres it was measured with: at\n"
                "each height, the largest sphere that fits without touching\n"
                "an atom. Same profile [[Measure ▸ Pore profile]] plots — read,\n"
                "recomputed, so the picture and the plot cannot be of\n"
                "different runs. Red is narrower than a bare ion, amber\n"
                "clears that but not the hydrated cut, blue clears both, and\n"
                "the residues lining the narrowest slice are marked.\n"
                "These are the spheres that FIT, not the pore wall — and a\n"
                "radius does not settle whether it conducts, because a wide\n"
                "hydrophobic lumen dewets.")
    _action(menu, "P&ockets", win.pocket_view.show, "",
            checkable=True, checked=False,
            tip="Draw the top-ranked cavities as the alpha spheres the\n"
                "detector found them with. The spheres OVERLAP heavily, so\n"
                "their count is the sampling and the reported volume is\n"
                "their union rather than their sum. Ligands are excluded\n"
                "before detection — a bound lipid fills the very pocket\n"
                "being looked for — so a drawn pocket may sit on top of one.\n"
                "A cavity is geometry, not a binding site: no deposited\n"
                "PIEZO entry holds a bound modulator.")
    _action(menu, "Candidate drug &sites", win.drug_sites.show_cavity, "",
            tip="Draw the SELECTED candidate row's cavity, re-detected at the\n"
                "stored benchmark-chosen settings — the same run the row came\n"
                "from. This is NOT the Pockets overlay: that one runs the\n"
                "detector at the registry default cluster_distance 2.0 — the\n"
                "setting that FAILED the detector benchmark — and shows the\n"
                "top 30 of the 560 it finds, so its pocket 3 is a different\n"
                "object from row 3.\n"
                "Pick a row in [[Tags & ligands ▸ Candidate drug sites]] first.\n"
                "GEOMETRIC EVIDENCE ONLY. No deposited PIEZO structure holds\n"
                "a bound small-molecule modulator, so no site here is\n"
                "observed; the shape score did not recover the one proposed\n"
                "site above chance (Yoda1: rank 86 of 566 against the\n"
                "detector's 3, corrected p about 0.31); and no row reaches\n"
                "the controlled null percentile a mechanical claim needs.")
    _action(menu, "&Allosteric path", win.path.show, "",
            checkable=True, checked=False,
            tip="Draw the cheapest route from the blade to the hydrophobic\n"
                "gate through a contact graph weighted by -log|DCC| — the\n"
                "picture of this project's central mechanical claim. Needs\n"
                "normal modes first. The tube is coloured by each step's own\n"
                "correlation, so the weakest link is visible rather than\n"
                "averaged away. A drawn line reads as unique and is not, so\n"
                "the search is re-run with this route's edges removed and\n"
                "the status line gives what the best alternative costs.")
    _action(menu, "&Calcium nanodomain", win.nanodomain.show, "",
            checkable=True, checked=False,
            tip="Draw the calcium field an open channel makes around its own\n"
                "pore exit, as the two surfaces that matter: where the sensor\n"
                "is 90% occupied and where it is half-occupied at its Kd.\n"
                "The Green's function is spherically symmetric, so these are\n"
                "exactly spheres — nothing is idealised for drawing. The\n"
                "model is a point source in free solution and does not know\n"
                "the protein is there. A shut structure draws NOTHING and\n"
                "says why: no current is borrowed from another entry.")
    _action(menu, "&Full-length model", win.hybrid.show, "",
            checkable=True, checked=False,
            tip="Graft the AlphaFold distal blade onto the experimental core.\n"
                "The experiment resolves ~570-2521; the other 569 residues are\n"
                "a PREDICTION and are coloured by pLDDT so they cannot be read\n"
                "as measured. The seam is marked, and the status line gives the\n"
                "75 A by which the two models disagree away from it.")

    _action(menu, "Remove e&xtra structures", win.clear_companions, "",
            tip="Drop everything except the primary structure. Whether "
                "loading keeps or replaces what is on screen is an option: "
                "Options → Show multiple structures at once.")

    menu.addSeparator()
    _action(menu, "Full-length model &numbers…", win.show_hybrid, "",
            "How much of the full-length model is predicted rather than\n"
            "measured: the grafted range, the fraction clearing pLDDT 70, and\n"
            "the 75 A by which the two models disagree away from the seam.\n"
            "Draw it with [[Structure ▸ Full-length model]].")


def _annotate_menu(win, menu, _action) -> None:
    """Domains, sites, variants, the sequence and the topology."""
    _action(menu, "Variant &prediction record…", win.show_prediction_record, "",
            "What a variant score from this application is entitled to claim.\n"
            "The central claim - predicting gain- vs loss-of-function from\n"
            "structure - has FAILED three pre-registered tests. Shows all\n"
            "three, the power statement, and what the score may still be\n"
            "used for.")

    _action(menu, "R2456H vs wild &type…", win.show_paired_variant, "",
            "The only variant-versus-wild-type structural comparison this\n"
            "project can make: 8YFG is the one deposited entry that resolves\n"
            "its own mutation. Reported against how much wild-type entries\n"
            "differ among themselves, which is what makes a single pair\n"
            "interpretable. n = 1.")

    _action(menu, "&Variant structures…", win.show_variant_structures, "",
            "What the deposited variant structures can actually support.\n"
            "A null result: every deposited human PIEZO1 structure is closed,\n"
            "only one of four variant entries resolves its own mutation, and\n"
            "three of them share one set of coordinates.")

    _action(menu, "&Topology diagram…", win._show_topology, "Ctrl+Shift+T",
            "One protomer's membrane topology, after Guo & MacKinnon 2017\n"
            "Figure 3: 38 transmembrane helices in nine 4-TM units, the cap,\n"
            "the beam and the cuff. Helices this entry does not model are\n"
            "drawn dashed rather than dropped, so the numbering cannot shift.\n"
            "Tick a unit to box it as Figure 3b does and select it on the\n"
            "model; shift-click a helix to do the same in one step.")

    _action(menu, "&Sequences…", win._show_sequences, "Ctrl+Shift+S",
            "Browse the protein and coding sequences, select onto the model, "
            "and compare sequences with alignment options")
    menu.addSeparator()
    marks = menu.addMenu("Mark &census positions")
    marks.setToolTipsVisible(True)
    _action(marks, "&Pathogenic pore positions",
            lambda: win.mark_imported_positions("family:pathogenic_pore"), "",
            tip="The nine PIEZO1 positions the piezo_genes census records as\n"
                "pathogenic in the pore module (its other five are PIEZO2's),\n"
                "converted into this entry's own numbering through the\n"
                "alignment map rather than by an offset.\n"
                "NOT MEASURED HERE, and not a map of where disease can occur:\n"
                "variants are found where people look.")
    _action(marks, "Positions &equivalent to a PIEZO2 disease residue",
            lambda: win.mark_imported_positions("family:equivalent"), "",
            tip="PIEZO1 R2456 and R2488 — the two columns the census finds\n"
                "carrying a pathogenic variant in BOTH disease genes.\n"
                "Confirmed here by an independent alignment and by register\n"
                "after a pore-module fit; proximity alone is not the evidence,\n"
                "because after that fit the median core pair is 2.5 A apart.")



def _measure_menu(win, menu, _action) -> None:
    """What this viewer measures on the structure on screen."""
    _action(menu, "Measure &dome", win.physics.measure_dome, "",
            "Fit a sphere to the transmembrane surface. Curved structures "
            "should give about 9.7 nm against the published 10.2 nm.")

    _action(menu, "&Pore profile", win.analysis.compute_pore, "",
            "Pore radius along the conduction axis, with the hydrophobicity "
            "trace and a wetting verdict")

    _action(menu, "Find poc&kets", lambda: win.analysis.compute_pockets(10), "",
            "Alpha-sphere cavity detection with a burial filter")

    _action(menu, "&Conservation", win.analysis.compute_conservation, "",
            "Per-residue conservation across vertebrate PIEZO1 orthologs")

    _action(menu, "Coupling to the &gate (PRS)", win.analysis.compute_allostery,
            "", "Perturbation response scanning. Needs normal modes first.")

    _action(menu, "&Ion permeation…", win.show_permeation, "",
            "1-D drift-diffusion through the measured pore, gated by the\n"
            "wetting verdict. Gives the unitary conductance and, when the pore\n"
            "is shut, EVERY mechanism shutting it. The in-pore diffusivity and\n"
            "ion radius are unmeasured, so the answer spans 16-92 pS across\n"
            "their plausible ranges against a published 25-30 pS.")

    _action(menu, "&Fluctuation vs B-factor…", win.show_fluctuations, "",
            "The standard validation of an elastic network: does the predicted\n"
            "mean-square fluctuation track the deposited B-factor? Reported\n"
            "with a contact-number control that uses no network at all, and\n"
            "with the quality of the column itself, because a grouped or\n"
            "predicted-model column cannot answer the question.")

    _action(menu, "Calcium &nanodomain…", win.show_nanodomain, "",
            "Free calcium where the tag sits when this channel opens, from the\n"
            "buffered-diffusion Green's function. Predicts ~114 uM at 4 nm\n"
            "against a 0.2 uM sensor Kd, so a BAPTA sensor is SATURATED\n"
            "whenever its own channel opens — meaning puncta brightness\n"
            "reports labelling and open probability, not calcium amplitude.")


def _compare_menu(win, menu, _action) -> None:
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


def _tags_menu(win, menu, _action) -> None:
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
    menu.addSeparator()
    from .menus_styles import build_halotag_menu
    build_halotag_menu(win, menu, _action)


def _learn_menu(win, menu, _action) -> None:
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
    from .menus_styles import build_tutorial_menu
    build_tutorial_menu(win, menu, _action)
