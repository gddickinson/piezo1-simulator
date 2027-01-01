"""**The one list of what the viewer can do**, and the single map of where it is.

Everything that presents a feature reads this file: the task rail, the six group
menus, *Find anything*, the help topics, and the markers instructional prose
uses to name a control. Before it existed each of those carried its own idea of
the interface, and a tutorial could tell a reader to "open the Sequence tab on
the right" for two rounds without one test noticing — there was no list to check
the sentence against.

Two rules keep it honest, both enforced in ``test_ui_feature_map.py``: every row
here resolves to a real control, and every control in the six group menus
appears in a row. The second direction is the one that matters, because a
registry that is merely *a* list would let prose be certified against a fiction.

**Families** are the entries built at runtime — the lab's own tutorial packs,
the shipped documents, the loaded structure's components. Their members cannot
be listed here without the list being wrong on somebody's machine: a lab with a
git-ignored pack of its own installed would fail a test that asserts a fixed set
of tutorial entries, while CI passed. A family names what its members are
drawn from instead, and the reverse check asks only that an entry belongs to
one.

Qt-free on purpose: the quick tier tests it without a display.
"""

from __future__ import annotations

from dataclasses import dataclass

from .feature_keywords import KEYWORDS

__all__ = ["Feature", "Family", "FEATURES", "FAMILIES", "GROUPS",
           "HOUSEKEEPING", "KEYWORDS", "SEPARATOR", "feature_by_path",
           "features_in", "feature_by_key", "paths"]

#: The six task groups, in the order the rail and the menu bar show them.
GROUPS = ("Structure", "Annotate", "Measure", "Compare", "Tags & ligands",
          "Learn")

#: Between a group and a label in a feature's path. A marker reads
#: ``[[Measure ▸ Pore profile]]``.
SEPARATOR = " ▸ "


@dataclass(frozen=True)
class Feature:
    """One thing the viewer can do, and where the user finds it."""

    key: str
    label: str
    group: str
    #: ``panel`` — a section of its group's panel; ``menu`` — an entry in its
    #: group's menu; ``submenu`` — a named submenu holding a set of related
    #: entries; ``window`` — opens a window of its own.
    where: str
    summary: str
    shortcut: str = ""
    #: The menu entry's text, when the feature is one. Carried without its
    #: ``&`` so prose and tests can match on what the user reads.
    menu_label: str = ""

    @property
    def path(self) -> str:
        return f"{self.group}{SEPARATOR}{self.label}"


@dataclass(frozen=True)
class Family:
    """A set of entries built at runtime, named by where its members come from."""

    key: str
    group: str
    source: str
    summary: str


def _f(key, label, group, where, summary, shortcut="", menu_label=""):
    return Feature(key=key, label=label, group=group, where=where,
                   summary=summary, shortcut=shortcut, menu_label=menu_label)


# --------------------------------------------------------------- Structure

_STRUCTURE = (
    _f("structure.contact_names", "Name the residues at each contact",
       "Structure", "menu",
       "Write each contacting residue beside itself as E2537 or Y1412, the "
       "form the literature's contact panels use. One label per residue "
       "rather than per contact, scoped to your selection: a whole model's "
       "contacts name hundreds of residues and bury the model.",
       menu_label="Name the residues at each contact"),
    _f("structure.density_open", "Open a density map…", "Structure", "menu",
       "Read a cryo-EM map, MRC or EMDB's .map, so its density can be drawn "
       "beside the model. No map ships with this application; EMD-7042 is "
       "the one behind 6B3R.",
       menu_label="Open a density map\u2026"),
    _f("structure.density", "Show density as wire mesh", "Structure", "menu",
       "Draw a cryo-EM map as chicken wire over the model, contoured in the "
       "map's own standard deviations and cropped to a box around your "
       "selection. Wire rather than a solid surface so the model stays "
       "visible through the evidence for it.",
       menu_label="Show density as wire mesh"),
    _f("structure.density_solid", "Show the whole map as a solid surface",
       "Structure", "menu",
       "The whole map at the current contour as a solid surface, the way a "
       "cryo-EM paper's first figure shows it. Drawn at every second sample "
       "— an eighth of the triangles — and refused with the count past "
       "1,200,000 rather than freezing the window.",
       menu_label="Show the whole map as a solid surface"),
    _f("structure.density_micelle", "Show the detergent micelle shell",
       "Structure", "menu",
       "The map at 0.8 sigma, drawn see-through: at that contour the surface "
       "encloses the disordered material around the transmembrane region, "
       "which published panels label as the detergent micelle. Nothing here "
       "identifies detergent; the status line says which contour drew it.",
       menu_label="Show the detergent micelle shell"),
    _f("structure.model", "Model", "Structure", "panel",
       "Which deposited entry is drawn, its completeness — gaps left empty or "
       "filled from the AlphaFold model — and the style and colouring it is "
       "drawn in."),
    _f("structure.rendering", "Rendering", "Structure", "panel",
       "How the shapes are drawn: a preset that matches another program's "
       "defaults — PyMOL, ChimeraX, Mol*, Molecular Nodes — or the paper "
       "convention of coiled helices and flat arrows, and under it every "
       "width, thickness and cross-section the preset set. Also which "
       "molecular surface is computed and whether it is solid, a mesh or "
       "dots."),
    _f("structure.emphasise", "Emphasise", "Structure", "submenu",
       "Five one-click recipes that set the shapes, the lighting and the "
       "selection together for one question: where the membrane is, what "
       "lines a pocket, what moved in a morph, how the model sits in its "
       "map, and the convention a journal figure prints. Each says on the "
       "status line what it changed; none changes a measured value.",
       menu_label="Emphasise"),
    _f("structure.components", "Show component", "Structure", "submenu",
       "Draw one named part of the channel on its own, its curated residues "
       "picked out in gold.", menu_label="Show component"),
    _f("structure.ion_flux", "Ion flux animation", "Structure", "menu",
       "Ions crossing the pore at the rate the computed current sets. A closed "
       "structure draws none, and says why.", menu_label="Ion flux animation"),
    _f("structure.contacts", "Contacts", "Structure", "menu",
       "One cylinder per contact the inventory found, coloured by kind.",
       menu_label="Contacts"),
    _f("structure.constraint_colour", "Colour by evolutionary constraint",
       "Structure", "menu",
       "Colours each residue by how strongly the alignment conserves it.",
       menu_label="Colour by evolutionary constraint"),
    _f("structure.own_table", "Open a table of residues and values",
       "Structure", "menu",
       "Read a CSV, TSV or Excel table of your own — residue numbers and any "
       "numeric columns — and hold it against the structure: how many of its "
       "residue numbers this entry models, and how many of its residue "
       "letters the coordinates agree with.",
       menu_label="Open a table of residues and values\u2026"),
    _f("structure.own_table_colour", "Colour by my own table", "Structure",
       "menu",
       "Paint a column of your table onto the model. Not measured here; the "
       "scale is fitted to your table; a residue the table does not mention "
       "is mid-grey rather than low.",
       menu_label="Colour by my own table"),
    _f("structure.own_simulation", "Play a simulation of your own", "Structure",
       "menu",
       "Read frames of your own simulation of the structure on screen — a "
       "multi-model PDB or mmCIF, or a .npy/.npz of coordinates — and play "
       "them as written: not superposed on each other and not interpolated.",
       menu_label="Play a simulation of your own\u2026"),
    _f("structure.own_simulation_play", "Play the simulation", "Structure",
       "menu",
       "Step through the loaded frames in order, looping, twelve a second. "
       "That rate is the viewer's: the file carries no time step, so the "
       "clock counts frames and not seconds.",
       menu_label="Play the simulation"),
    _f("structure.own_simulation_step", "Next frame", "Structure", "menu",
       "Show the next frame of the loaded simulation; Ctrl+Left steps back.",
       menu_label="Next frame"),
    _f("structure.own_simulation_back", "Previous frame", "Structure", "menu",
       "Show the previous frame of the loaded simulation.",
       menu_label="Previous frame"),
    _f("structure.own_simulation_measure", "Measure every frame", "Structure",
       "menu",
       "Each frame's pore bottleneck and membrane dome, measured through the "
       "same functions a deposited entry goes through, with a refusal in "
       "place of a number for any frame whose axis could not be found.",
       menu_label="Measure every frame\u2026"),
    _f("structure.electrostatics", "Colour by electrostatics", "Structure",
       "menu", "Colours the surface by its computed charge, which is a model "
       "of the field and not a measurement of it.",
       menu_label="Colour by electrostatics"),
    _f("structure.micelle", "Micelle density (modelled)", "Structure", "menu",
       "The detergent belt as modelled, drawn so it cannot be mistaken for "
       "resolved density.", menu_label="Micelle density (modelled)"),
    _f("structure.membrane", "Planar membrane", "Structure", "menu",
       "A flat bilayer through one protomer, for comparison with the curved "
       "dome the channel actually sits in.",
       menu_label="Planar membrane (one protomer)"),
    _f("structure.dome_surface", "Dome surface", "Structure", "menu",
       "The fitted sphere out to the footprint radius, beside its own flat "
       "projection — the gap between them is the excess area.",
       menu_label="Dome surface"),
    _f("structure.pore_surface", "Pore surface", "Structure", "menu",
       "The pore as the probe spheres it was measured with, so the bottleneck "
       "has a location and not just a plot coordinate.",
       menu_label="Pore surface"),
    _f("structure.pockets_overlay", "Pockets", "Structure", "menu",
       "The top-ranked cavities as the alpha spheres the detector found them "
       "with.", menu_label="Pockets"),
    _f("structure.sites_overlay", "Candidate drug sites", "Structure", "menu",
       "The ranked candidate sites drawn on the model, at the detector "
       "setting the benchmark passed.", menu_label="Candidate drug sites"),
    _f("structure.allosteric_path", "Allosteric path", "Structure", "menu",
       "The blade-to-gate route: the picture of this project's central "
       "mechanical claim.", menu_label="Allosteric path"),
    _f("structure.nanodomain_overlay", "Calcium nanodomain", "Structure",
       "menu", "Translucent shells at decade concentrations around the "
       "measured cytosolic mouth.", menu_label="Calcium nanodomain"),
    _f("structure.full_length", "Full-length model", "Structure", "menu",
       "The experimental core in grey with the 569 predicted residues in "
       "AlphaFold's confidence bands, the seam marked.",
       menu_label="Full-length model"),
    _f("structure.hybrid_numbers", "Full-length model numbers", "Structure",
       "menu", "What the full-length model is made of, residue by residue, "
       "and how much of it is prediction.",
       menu_label="Full-length model numbers…"),
    _f("structure.clear_drawn", "Remove everything drawn", "Structure",
       "menu", "Take every drawing off the structure at once, however it was "
       "put there. Labels, measurements and results are kept.",
       menu_label="Remove everything drawn"),
    _f("structure.companions", "Extra structures", "Structure", "menu",
       "Draw more than one entry in the shared frame. Analyses always run on "
       "the primary.", menu_label="Remove extra structures"),
)

# ---------------------------------------------------------------- Annotate

_ANNOTATE = (
    _f("annotate.domains", "Domains", "Annotate", "panel",
       "The named parts of the channel, and which residues each covers."),
    _f("annotate.sites", "Functional sites", "Annotate", "panel",
       "Curated sites — the gate, the latch, the lipid seats — with the paper "
       "each comes from."),
    _f("annotate.variants", "Variants", "Annotate", "panel",
       "Curated disease and laboratory variants, with their reported effect."),
    _f("annotate.labels", "Labels", "Annotate", "panel",
       "Text anchored to a residue, with a leader line, for tutorials and "
       "for images to put in a talk. A label follows its residue through a "
       "rotation and through a change of entry."),
    _f("annotate.figure", "Figure", "Annotate", "panel",
       "Build a published panel from the selection: colour it and ghost "
       "everything else pale grey, draw its side chains as sticks with "
       "oxygens red and nitrogens blue, name each one in the paper's "
       "format (F2494), and add the marks a figure carries — size bars "
       "with end caps, dashed membrane curves, boxes and dotted ellipses "
       "around a region, arrows, corner captions, a rotation mark and a "
       "colour bar with its numbers. Also the white page: figure mode "
       "sets the background, the shapes and the shading a journal prints."),
    _f("annotate.sequences", "Sequences", "Annotate", "window",
       "The amino-acid sequence of the entry, with the human and mouse "
       "numbering side by side and the offset between them.",
       shortcut="Ctrl+Shift+S", menu_label="Sequences…"),
    _f("annotate.topology", "Topology diagram", "Annotate", "window",
       "One protomer's membrane topology after Guo & MacKinnon 2017, as a flat "
       "diagram the 3-D view cannot show.",
       shortcut="Ctrl+Shift+T", menu_label="Topology diagram…"),
    _f("annotate.selections", "Selections", "Annotate", "panel",
       "Keep what you have selected as a named group, choose how it is drawn "
       "and in what colour, and fade the rest of the structure so a site "
       "inside the pore can be seen at all. Several groups stay on screen at "
       "once, each with its own look."),
    _f("annotate.census_marks", "Mark census positions", "Annotate", "submenu",
       "Puts the imported census's pathogenic positions on the model — "
       "somebody else's measurements, marked as theirs.",
       menu_label="Mark census positions"),
    _f("annotate.prediction_record", "Variant prediction record", "Annotate",
       "menu", "The frozen record of what was predicted for each variant "
       "before any of it was checked.",
       menu_label="Variant prediction record…"),
    _f("annotate.paired_variant", "R2456H vs wild type", "Annotate", "menu",
       "The gain-of-function variant against wild type, measured on the same "
       "structure pair.", menu_label="R2456H vs wild type…"),
    _f("annotate.variant_structures", "Variant structures", "Annotate", "menu",
       "Which variants have a deposited structure of their own, and what the "
       "rest are modelled from.", menu_label="Variant structures…"),
)

# ----------------------------------------------------------------- Measure

_MEASURE = (
    _f("measure.picks", "Distances and angles", "Measure", "panel",
       "Click atoms to measure between them — distance, angle, dihedral — "
       "with the picked atoms named."),
    _f("measure.dome_and_modes", "Dome and modes", "Measure", "panel",
       "The dome's radius, height and footprint with the excess membrane area "
       "they imply, the elastic network's low-frequency modes, and the morph "
       "between two states."),
    _f("measure.dome_action", "Measure dome", "Measure", "menu",
       "Fits a sphere to the transmembrane surface and reports its radius.",
       menu_label="Measure dome"),
    _f("measure.pore", "Pore profile", "Measure", "panel",
       "The radius along the conduction pathway, and where its narrowest "
       "point sits.", menu_label="Pore profile"),
    _f("measure.pockets", "Pockets", "Measure", "panel",
       "Cavities ranked by volume, each with the residues that line it.",
       menu_label="Find pockets"),
    _f("measure.residue_maps", "Residue maps", "Measure", "panel",
       "Per-residue quantities — conservation, coupling to the gate — as a "
       "map over the sequence."),
    _f("measure.conservation", "Conservation", "Measure", "menu",
       "How strongly each position is conserved across the alignment.",
       menu_label="Conservation"),
    _f("measure.prs", "Coupling to the gate", "Measure", "menu",
       "Perturbation-response scanning: which residues move the gate when "
       "they are pushed.", menu_label="Coupling to the gate (PRS)"),
    _f("measure.permeation", "Ion permeation", "Measure", "menu",
       "The current the measured pore geometry would pass, and whether the "
       "pathway is wet enough to pass anything.",
       menu_label="Ion permeation…"),
    _f("measure.fluctuations", "Fluctuation vs B-factor", "Measure", "menu",
       "The model's predicted fluctuations against the deposited B-factors — "
       "the validation that says whether to trust the modes.",
       menu_label="Fluctuation vs B-factor…"),
    _f("measure.nanodomain", "Calcium nanodomain", "Measure", "menu",
       "The calcium concentration an open channel puts around its own pore "
       "exit, by distance.", menu_label="Calcium nanodomain…"),
)

# ----------------------------------------------------------------- Compare

_COMPARE = (
    _f("compare.reference_image", "Reference image over the view", "Compare",
       "panel",
       "Lay your own copy of a published figure over the viewport at an "
       "opacity you choose, and move the camera until the two register. "
       "No figure is bundled with this application."),
    _f("compare.overlay", "Superpose a structure", "Compare", "panel",
       "Load a second entry and fit it onto this one — by residue number, or "
       "by shape alone when the numbering does not correspond."),
    _f("compare.paralogue", "PIEZO2 comparison", "Compare", "menu",
       "PIEZO1 against PIEZO2 at the sites this project measures.",
       menu_label="PIEZO2 comparison…"),
    _f("compare.homology", "PIEZO family comparison", "Compare", "menu",
       "The family's sequences and structures compared, with the nulls that "
       "say what an identity figure is worth.",
       menu_label="PIEZO family comparison…"),
    _f("compare.family", "The PIEZO family census", "Compare", "menu",
       "The imported census: somebody else's measurements, marked as theirs.",
       menu_label="The PIEZO family census…"),
    _f("compare.constraint", "Evolutionary constraint", "Compare", "menu",
       "Where the family is constrained and where it is free to vary.",
       menu_label="Evolutionary constraint…"),
    _f("compare.disease", "Where disease sits", "Compare", "menu",
       "Whether pathogenic positions fall anywhere in particular on the fold.",
       menu_label="Where disease sits…"),
    _f("compare.coreperiphery", "Core and periphery", "Compare", "menu",
       "What distinguishes the conserved core from the blades that vary.",
       menu_label="Core and periphery…"),
    _f("compare.piezo3", "piezo3", "Compare", "menu",
       "The third PIEZO, which exists in fish and not in us, and what that "
       "does to the family tree.", menu_label="piezo3 - the third PIEZO…"),
)

# ---------------------------------------------------------- Tags & ligands

_TAGS = (
    _f("tags.sites_panel", "Candidate drug sites", "Tags & ligands", "panel",
       "Ranked candidate sites with every control the detector takes, and the "
       "benchmark setting it was calibrated at.", menu_label="Candidate drug sites…"),
    _f("tags.fusion", "HaloTag fusion", "Tags & ligands", "submenu",
       "The modelled tag drawn on the channel — as a radius sphere or its "
       "real 6U32 fold, with linker seams, accessible volume and bound dyes.",
       menu_label="HaloTag fusion"),
    _f("tags.geometry", "HaloTag geometry", "Tags & ligands", "menu",
       "Where the modelled tag sits relative to the pore exit and the "
       "membrane, and how much of it is buried.",
       menu_label="HaloTag geometry…"),
    _f("tags.labelling", "HaloTag labelling", "Tags & ligands", "menu",
       "How much of the tag population is labelled over time, for the "
       "confinement parameters this project could not measure.",
       menu_label="HaloTag labelling…"),
    _f("tags.modulators", "Modulators", "Tags & ligands", "menu",
       "The known PIEZO1 modulators, their potencies, and how many of them "
       "have a site from a bound structure rather than a guess.",
       menu_label="Modulators…"),
    _f("tags.interactions", "Interactions", "Tags & ligands", "menu",
       "The contact inventory between chains and with bound ligands, by kind "
       "of contact.", menu_label="Interactions…"),
)

# ------------------------------------------------------------------- Learn

_LEARN = (
    _f("learn.tutorials", "Tutorials", "Learn", "panel",
       "The short tutorials and the full guided tour, every number computed "
       "as the step arrives rather than quoted."),
    _f("learn.start_tour", "Start the chosen tutorial", "Learn", "menu",
       "Begins at the first step of whichever tutorial is selected.",
       shortcut="F2", menu_label="Start the chosen tutorial"),
    _f("learn.paper", "Read a paper in 3-D", "Learn", "window",
       "A published paper's figures rebuilt in the viewer, each marked with "
       "whether it is a reproduction, an analogue, or something this project "
       "cannot do. Its **Compare with the printed panel…** button sets the "
       "reader's own crop of that panel beside the viewer's picture of it.",
       shortcut="Ctrl+Shift+P", menu_label="Read a paper in 3-D…"),
    _f("learn.liu2025", "Liu 2025 figures", "Learn", "menu",
       "That paper's panels as this viewer can rebuild them.",
       menu_label="Liu 2025 figures…"),
    _f("learn.guo2017", "Guo & MacKinnon 2017 figures", "Learn", "menu",
       "The 2017 structure paper's panels, with the measurements recomputed "
       "here rather than quoted.",
       menu_label="Guo & MacKinnon 2017 figures…"),
    _f("learn.assistant", "Ask Claude", "Learn", "window",
       "A Claude session inside the viewer, by whichever route you have — the "
       "local CLI, or the API with your own key.",
       shortcut="Ctrl+Shift+K", menu_label="Ask Claude…"),
    _f("learn.guide", "Feature guide", "Learn", "window",
       "The shipped guide: what each part of the viewer is for, and what its "
       "results must not be read as.", shortcut="F1",
       menu_label="Feature guide…"),
    _f("learn.paper_library", "Read a paper of your own", "Learn", "window",
       "Drop in a PDF and have Claude list its structural figures: which "
       "PDB entry each uses and which residues it names. You see the text "
       "before it is sent and agree to each paper. Every entry is "
       "machine-read — anything this application cannot check is dropped "
       "rather than guessed at — and the list is a catalogue, not yet a "
       "walk-through.",
       menu_label="Read a paper of your own\u2026"),
    _f("learn.paper_view", "Read a figure in 3-D", "Learn", "window",
       "Set the viewer up for one published panel — its structure, style, "
       "colours, labels and camera — then turn, zoom and recolour it. Each "
       "figure says how close the recreation is.",
       menu_label="Read a figure in 3-D\u2026"),
    _f("learn.panel_compare", "Compare with the published panel", "Learn",
       "window",
       "The paper's own panel beside this viewer's picture of the same "
       "coordinates. The camera goes down the panel's view, the framing is "
       "the residues it is about, and its colours, sticks and labels are "
       "added. Panel images are cut from your own copy of the PDF and stay "
       "on this machine.",
       menu_label="Compare with the published panel\u2026"),
    _f("learn.save_image", "Save the view as an image", "Learn", "menu",
       "Write the viewport to a PNG, labels and scale bar included, at up "
       "to four times screen resolution for a slide.",
       menu_label="Save the view as an image\u2026"),
    _f("learn.hazards", "What this will not do", "Learn", "menu",
       "The ways this application could hand you a confident wrong number, "
       "and what stops each.",
       menu_label="What this application will not do…"),
)

FEATURES: tuple[Feature, ...] = (_STRUCTURE + _ANNOTATE + _MEASURE + _COMPARE
                                 + _TAGS + _LEARN)

#: Entries built at runtime. Their members cannot be listed without the list
#: being wrong on somebody's machine.
FAMILIES: tuple[Family, ...] = (
    Family("family.tutorials", "Learn", "local_tutorials.all_tutorials",
           "One entry per tutorial, including the lab's own packs, which are "
           "git-ignored and differ per machine."),
    Family("family.documents", "Learn", "help_content.DOC_LINKS",
           "One entry per shipped document the guide links to."),
    Family("family.components", "Structure", "structure.components",
           "One entry per named component of whichever structure is loaded."),
    Family("family.component_styles", "Structure", "structure.components",
           "How each drawn component is styled."),
    Family("family.emphasis", "Structure", "emphasis.EMPHASES",
           "One entry per emphasis recipe: the shapes, lighting and "
           "selection that answer one question about the model."),
    Family("family.census_marks", "Annotate", "census.marks",
           "One entry per set of census positions that can be marked."),
    Family("family.tag_display", "Tags & ligands", "fusion_controller.displays",
           "The parts of the modelled fusion that can be drawn separately."),
    Family("family.styles", "Structure", "controller.STYLES",
           "How a drawn component, tag or extra structure is rendered — one "
           "entry per style the renderer offers."),
    Family("family.flux_pathway", "Structure", "conduction_path.PATHWAYS",
           "Which route the ion animation is a picture of. The choice changes "
           "the answer, so it is stated rather than assumed."),
    Family("family.flux_voltage", "Structure", "menus_flux.voltage_choices",
           "The transmembrane voltage the animated current is computed at."),
    Family("family.pore_opacity", "Structure", "menus_flux.OPACITIES",
           "How transparent the drawn pore surface is."),
)

#: Menu labels inside the six group menus that are not features: true
#: housekeeping. Kept short on purpose — a long list hides mistakes.
HOUSEKEEPING = frozenset({
    "Remove extra structures",
    "Reset camera",
    "Isolate the selection",
    "Clear highlight",
})

_BY_PATH = {f.path: f for f in FEATURES}
_BY_KEY = {f.key: f for f in FEATURES}


def feature_by_path(path: str) -> Feature | None:
    """The feature a marker names, or ``None`` if nothing answers to it."""
    return _BY_PATH.get(path)


def feature_by_key(key: str) -> Feature | None:
    return _BY_KEY.get(key)


def features_in(group: str) -> tuple[Feature, ...]:
    """Every feature of one group, in registration order."""
    return tuple(f for f in FEATURES if f.group == group)


def paths() -> tuple[str, ...]:
    """Every feature path, for the find box and the prose guard."""
    return tuple(_BY_PATH)
