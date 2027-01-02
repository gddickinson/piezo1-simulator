"""The Compare, Tags & ligands and Learn rows of the feature map.

Split out of :mod:`piezo1.ui.feature_map` when that file passed the project's
500-line limit: one list in two files, not two lists. Every rule about a row —
that it resolves to a real control, and that every control in the six group
menus has one — is stated and enforced there, over the whole list.
"""

from __future__ import annotations

from .feature_types import Feature, feature_row as _f

__all__ = ["_COMPARE", "_TAGS", "_LEARN"]


_COMPARE = (
    _f("compare.reference_image", "Reference image over the view", "Compare",
       "panel",
       "Lay your own copy of a published figure over the viewport at an "
       "opacity you choose, and move the camera until the two register. "
       "No figure is bundled with this application."),
    _f("compare.overlay", "Superpose a structure", "Compare", "panel",
       "Load a second entry and fit it onto this one: by residue number when "
       "both are in one numbering, on aligned residues when they are not "
       "(their reference sequences are aligned and one entry's numbers mapped "
       "onto the other's, which covers another species, PIEZO2 and the "
       "invertebrate piezos), on shape alone with no sequence used at all, or "
       "on the pore module with the blades measured rather than fitted."),
    _f("compare.side_by_side", "Two structures side by side", "Compare",
       "menu",
       "Two entries in two viewports that turn together, with the difference "
       "between them as a table: per residue, per curated domain, and the "
       "pore profile of each beside the other. The superposition is the one "
       "the Superpose a structure panel performs, run by the same code. Each "
       "pane names the numbering its entry is read in. Two entries that "
       "number differently are compared residue by residue through an "
       "alignment of their reference sequences, with the fraction of paired "
       "positions that are the same amino acid reported beside the fit; a "
       "numbering this project holds no reference sequence for is reported as "
       "not comparable residue by residue rather than converted by guesswork.",
       menu_label="Two structures side by side…"),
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
    _f("tags.site_planner", "Plan a tag at a residue", "Tags & ligands",
       "menu",
       "Name a residue and get, for every deposited state at once, how "
       "exposed it is, how far it sits from the membrane mid-plane and the "
       "pore axis, whether the entry resolves it or leaves it in a gap, and "
       "how much room a tag of the radius of gyration you enter has there. "
       "Placement is a model: no structure of any PIEZO1-tag fusion exists.",
       menu_label="Plan a tag at a residue\u2026"),
    _f("tags.dye_distance", "Dye-to-dye distances", "Tags & ligands", "menu",
       "The expected dye-to-dye distance distribution for two labelled sites "
       "in each state, from the modelled tag placement and the linker's "
       "reach, beside a measured distribution read from your own file. The "
       "overlap, the median shift and the spread difference are all reported.",
       menu_label="Dye-to-dye distances\u2026"),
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
    _f("learn.start_screen", "Where to start", "Learn", "window",
       "Four doors, shown the first time the viewer opens and reachable "
       "afterwards: new to PIEZO1, holding a structure, holding a list of "
       "residues, or reading a paper. Each one opens the thing that answers "
       "it rather than a page about it.",
       menu_label="Where to start\u2026"),
    _f("learn.investigations", "Guided investigations", "Learn", "window",
       "A question, the steps in this viewer that answer it, and a worksheet "
       "carrying your answer beside the one the application measured. Three "
       "investigations, each worked on named entries, each exporting with "
       "the entry, the numbering and the parameter state in its header.",
       menu_label="Guided investigations\u2026"),
    _f("learn.lesson", "Build a lesson", "Learn", "window",
       "A teacher's own order over the tutorials, their chapters, the "
       "guided investigations and the glossary, each part carrying their "
       "note and their estimate in minutes. Saves as one JSON file holding "
       "references rather than content, runs part by part in this window, "
       "and prints as a handout.",
       menu_label="Build a lesson\u2026"),
    _f("learn.glossary", "Glossary", "Learn", "window",
       "Every term the viewer uses, each in one plain sentence with the "
       "number it has, and a Show me that marks it on the model, draws it, "
       "or takes you to the control that measures it. The same sentence "
       "appears on hovering the word in a tutorial step or in the guide.",
       menu_label="Glossary\u2026"),
    _f("learn.tutorials", "Tutorials", "Learn", "panel",
       "The short tutorials and the full guided tour, every number computed "
       "as the step arrives rather than quoted."),
    _f("learn.storyboard", "Storyboard", "Learn", "panel",
       "Save the view you are looking at, with a caption, as one step of a "
       "sequence; reorder the steps; then export the lot as one captioned "
       "GIF or MP4. A step is a whole saved view rather than a picture, so "
       "the movie can be re-rendered at any size. Frames built by "
       "interpolating the camera between two views say so on the frame, and a "
       "change of structure is a cut rather than a move."),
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
