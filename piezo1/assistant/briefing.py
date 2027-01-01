"""What the viewer tells Claude about itself, and what it is on screen.

The panel shows this text under **What will be sent** before anything leaves
the machine, so it has to be the whole of it. Two rules follow from that:

- it is built from the live registries — the tutorial list, the paper
  catalogue, the structure record on screen — so it cannot describe a viewer
  that no longer exists;
- it carries no file contents and no user identity. The key route can see
  nothing but this text and the question. The command-line route runs in the
  repository and can read the code itself, which is the point of it and also
  the thing the panel warns about.

``ViewerState`` is plain data on purpose: the UI fills it in, and the briefing
can be built and tested with no Qt and no structure loaded.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from piezo1.ui.markers import render_text

__all__ = ["ViewerState", "SYSTEM_PROMPT", "STARTERS", "CLI_STARTERS",
           "build_briefing", "earlier_turns"]

SYSTEM_PROMPT = """\
You are answering from inside the PIEZO1 Dynamic Structural Simulator, a PyQt
desktop viewer for the PIEZO1 mechanosensitive ion channel. The person asking
is looking at a 3-D model of a structure right now; the briefing below says
which one and how it is drawn.

How to be useful here:

- Answer about PIEZO1 structure, function, variants, ligands and the published
  literature, and about this viewer's own panels, tutorials and measurements.
- When the viewer can already show the thing, say which menu entry, panel or
  tutorial shows it, by the name the briefing gives. Do not invent a feature.
- Numbers: give the source. This project's rule is that every load-bearing
  number carries its citation, and an unsourced number is worse than none.
  Say plainly when you do not know a value rather than estimating one.
- Residue numbering: human PIEZO1 is 2521 aa (UniProt Q92508), mouse 2547 aa
  (E2JF22), and the offset between them is not constant. Always say which
  numbering a residue number is in.
- Structure prediction is prediction. If a region is modelled rather than
  resolved, say so.
"""

#: Starter questions offered on every route.
STARTERS: tuple[str, ...] = (
    "What am I looking at? Explain this structure to someone who has never "
    "seen a protein model.",
    "Which residues line the pore here, and what would I look at to see the "
    "gate?",
    "I want a figure of the Yoda1 site for a talk. Which view, colouring and "
    "close-up should I set up in this viewer?",
    "I am reading a PIEZO1 structure paper. Which of its figures could this "
    "viewer rebuild, and which would need data it does not have?",
)

#: Starters that only make sense when Claude can see and edit the project.
CLI_STARTERS: tuple[str, ...] = (
    "Add a tutorial to this project for the paper I am reading. Start by "
    "reading INTERFACE.md and piezo1/papers/base.py, then tell me the plan "
    "before writing anything.",
    "Add a measurement I need: explain where it would go in this codebase and "
    "which test would hold it.",
)


@dataclass
class ViewerState:
    """What is on screen, as plain data the UI fills in."""

    structure: str = ""
    structure_title: str = ""
    resolution: str = ""
    numbering: str = ""
    style: str = ""
    color_by: str = ""
    fill_mode: str = ""
    selection: str = ""
    tutorial: str = ""
    tutorial_step: str = ""
    #: Tutorial keys the viewer offers, from the live registry.
    tutorials: tuple[str, ...] = ()
    #: Catalogued papers, as ``key — citation``.
    papers: tuple[str, ...] = ()
    #: Menu entries worth naming back to the user.
    features: tuple[str, ...] = field(default_factory=tuple)


#: How much of the conversation goes back with a follow-up question. Each call
#: starts from nothing, so what is not sent is not remembered.
MAX_TURNS = 6
MAX_TURN_CHARS = 6000


def earlier_turns(turns) -> str:
    """The last few questions and answers, for a follow-up to refer to."""
    if not turns:
        return ""
    lines = ["", "# Earlier in this conversation", ""]
    for question, answer in list(turns)[-MAX_TURNS:]:
        if len(answer) > MAX_TURN_CHARS:
            answer = answer[:MAX_TURN_CHARS] + " […shortened]"
        lines += [f"The user asked: {question}", "",
                  f"You answered: {answer}", ""]
    return "\n".join(lines)


def build_briefing(state: ViewerState) -> str:
    """The context block sent with every question, exactly as shown."""
    lines = ["# What the viewer has on screen", ""]
    if state.structure:
        entry = state.structure
        if state.structure_title:
            entry += f" — {state.structure_title}"
        lines.append(f"- Structure: {entry}")
        if state.resolution:
            lines.append(f"- Resolution: {state.resolution}")
        if state.numbering:
            lines.append(f"- Residue numbering of this entry: {state.numbering}")
    else:
        lines.append("- No structure is loaded.")
    for label, value in (("Representation", state.style),
                         ("Coloured by", state.color_by),
                         ("Missing-region fill", state.fill_mode),
                         ("Selection", state.selection),
                         ("Tutorial open", state.tutorial),
                         ("Step", state.tutorial_step)):
        if value:
            lines.append(f"- {label}: {value}")

    if state.tutorials:
        lines += ["", "# Tutorials this viewer offers (by key)", ""]
        lines += [f"- {key}" for key in state.tutorials]
    if state.papers:
        lines += ["", "# Papers catalogued in the paper interpreter", ""]
        lines += [f"- {entry}" for entry in state.papers]
    if state.features:
        lines += ["", "# Things the viewer can do, by menu entry", ""]
        # The viewer's own prose names controls with markers; what is sent to
        # Claude says the control's name, like every other surface.
        lines += [f"- {render_text(entry)}" for entry in state.features]
    return "\n".join(lines) + "\n"
