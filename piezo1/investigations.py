"""**Guided investigations**: a question, the steps that answer it, a worksheet.

A tutorial teaches the viewer. An investigation uses it: one question a reader
could be set in a class or ask of their own data, broken into steps that each
end in a number the reader writes down, and a worksheet that carries those
numbers out of the application with their provenance.

The difference from a tutorial step is the worksheet line. Each task says what
to do, what to record and in what unit, and — crucially — the application can
answer it itself, so the reader's own figure and the application's sit side by
side in the same row. A reader who wrote 1.5 where the viewer measured 1.02
can see it; a teacher marking the sheet can see it too.

Qt-free on purpose: the investigations, their tasks and the worksheet are data
and text, so the whole thing is testable without a display. The window is
:mod:`piezo1.ui.investigation_controller`.

**No number here is typed.** A task's ``answer`` is a function of what the
application has computed, exactly as a tutorial step's ``measure`` is. Where a
task cannot be answered without something the reader has not done yet, the
answer says which control to press.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

__all__ = ["Task", "Investigation", "INVESTIGATIONS", "investigation_by_key",
           "worksheet_rows", "worksheet_markdown"]


@dataclass(frozen=True)
class Task:
    """One line of the worksheet: what to do, what to write, who can check it."""

    key: str
    #: What the reader does in the viewer, in plain words.
    prompt: str
    #: What goes in the box, named as a quantity with its unit.
    record: str
    #: The control that produces it, as a feature-map marker.
    control: str
    #: The application's own answer, given what it has computed. Returns the
    #: value and the unit, or ``None`` when the reader has not run it yet.
    answer: Callable[[dict], tuple[float, str] | None] | None = None
    #: Why this line is in the sheet — the reasoning the number serves.
    why: str = ""
    #: Which deposited entry this row is about, when it is about one. A row
    #: left blank here is answered from whatever is loaded; a row naming an
    #: entry is filled only when that entry is on screen, so a sheet
    #: comparing two structures cannot quietly hold one structure twice.
    entry: str = ""


@dataclass(frozen=True)
class Investigation:
    """A question, the entries it is asked of, and the tasks that answer it."""

    key: str
    question: str
    #: Who it is for and what they will be able to say afterwards.
    aim: str
    #: The deposited entries the tasks are run on, in order.
    entries: tuple[str, ...]
    tasks: tuple[Task, ...]
    #: What the finished sheet shows, written so a reader can check their own
    #: against it without being told the answer in advance.
    closing: str = ""
    sources: dict = field(default_factory=dict)

    def task(self, key: str) -> Task | None:
        return next((t for t in self.tasks if t.key == key), None)


# ------------------------------------------------------------ the answers
# Each reads what the application computed. None of them computes science of
# its own: an investigation that measured differently from the menu entry it
# sends the reader to would be teaching a number nobody else can reproduce.

def _bottleneck(results: dict):
    profile = results.get("pore")
    if profile is None:
        return None
    return float(profile.bottleneck_radius), "A"


def _bottleneck_z(results: dict):
    profile = results.get("pore")
    if profile is None:
        return None
    return float(profile.bottleneck_z), "A"


def _wetting(results: dict):
    wetting = results.get("wetting")
    if wetting is None:
        return None
    return float(wetting.score), ""


def _dome_depth(results: dict):
    dome = results.get("dome")
    if dome is None:
        return None
    return float(dome.dome_depth) / 10.0, "nm"


def _dome_excess(results: dict):
    dome = results.get("dome")
    if dome is None:
        return None
    return float(dome.excess_area) / 100.0, "nm^2"


def _radius_of_curvature(results: dict):
    dome = results.get("dome")
    if dome is None:
        return None
    return float(dome.radius_of_curvature) / 10.0, "nm"


def _resolved_residues(results: dict):
    structure = results.get("structure")
    if structure is None:
        return None
    import numpy as np

    chain = sorted(structure.chains)[0]
    mask = structure.mask_ca() & (structure.chain == chain)
    return float(int(np.count_nonzero(mask))), "residues"


def _gate_span(results: dict):
    """How far apart the three gate side chains sit, on this entry."""
    structure = results.get("structure")
    if structure is None:
        return None
    import numpy as np

    from .core.annotations import load_annotations
    group = next((g for g in load_annotations("human").residue_groups
                  if g.label == "Transmembrane hydrophobic gate"), None)
    if group is None:
        return None
    mask = structure.mask_ca() & np.isin(structure.res_seq,
                                         list(group.residues))
    if np.count_nonzero(mask) < 2:
        return None
    points = structure.xyz[mask]
    spread = np.linalg.norm(points - points.mean(axis=0), axis=1).max()
    return float(spread), "A"


INVESTIGATIONS: tuple[Investigation, ...] = (
    Investigation(
        key="is_it_open",
        question="Is this channel open, and how would I know?",
        aim="For somebody meeting a structure paper's claim for the first "
            "time. Afterwards you can say, with numbers, why a picture of an "
            "open-looking pore is not evidence that ions pass.",
        entries=("7WLT", "8IXO"),
        tasks=(
            Task("radius_closed",
                 "Load the curved entry and run the pore profile.",
                 "Narrowest radius, in Angstrom", "[[Measure ▸ Pore profile]]",
                 _bottleneck,
                 why="The pore's narrowest point is what an ion has to pass.",
                 entry="7WLT"),
            Task("where_closed",
                 "Read where along the axis that narrowest point sits.",
                 "Height of the narrowest point, in Angstrom",
                 "[[Measure ▸ Pore profile]]", _bottleneck_z,
                 why="A constriction at the gate and one at the cap are "
                     "different claims about the same channel.",
                 entry="7WLT"),
            Task("wetting_closed",
                 "Run the wetting score on the same entry.",
                 "Wetting score, 0 to 1", "[[Measure ▸ Pore profile]]", _wetting,
                 why="A pore wide enough for an ion can still be shut, "
                     "because a hydrophobic wall empties it of water.",
                 entry="7WLT"),
            Task("radius_open",
                 "Load the intermediate-open entry and run the pore profile "
                 "again.",
                 "Narrowest radius, in Angstrom", "[[Measure ▸ Pore profile]]",
                 _bottleneck,
                 why="The comparison, not either number alone, is the "
                     "evidence.",
                 entry="8IXO"),
            Task("verdict",
                 "Compare both radii with the radius of a hydrated sodium "
                 "ion and write down which entries could pass one.",
                 "Which entries pass, in words", "[[Measure ▸ Ion permeation]]",
                 None,
                 why="This is the line the whole sheet exists for, and it is "
                     "yours to write."),
        ),
        closing="A structure is called open by its authors on evidence that "
                "is not the radius alone. Your two radii and the wetting "
                "score are the start of the argument; the conduction verdict "
                "in this viewer adds the hydrophobic gate and the side "
                "entrance to it.",
    ),
    Investigation(
        key="what_flattening_costs",
        question="What does it cost the membrane to flatten this channel?",
        aim="For somebody who has read that PIEZO1 works by flattening a "
            "dome. Afterwards you can state the area that flattening has to "
            "pay for, measured on two real entries rather than asserted.",
        entries=("7WLT", "7WLU"),
        tasks=(
            Task("depth_curved",
                 "Load the curved entry and measure the dome.",
                 "Dome depth, in nanometres", "[[Measure ▸ Measure dome]]",
                 _dome_depth,
                 why="The depth is what a picture of the curvature shows; "
                     "the next line is what it costs.",
                 entry="7WLT"),
            Task("excess_curved",
                 "Read the excess membrane area from the same measurement.",
                 "Excess area, in square nanometres", "[[Measure ▸ Measure dome]]",
                 _dome_excess,
                 why="The curved surface holds more membrane than its own "
                     "shadow. That difference is the energy store.",
                 entry="7WLT"),
            Task("radius_curved",
                 "Read the radius of curvature.",
                 "Radius of curvature, in nanometres", "[[Measure ▸ Measure dome]]",
                 _radius_of_curvature,
                 why="It is the number the dome papers quote, so it is the "
                     "one to compare with them.",
                 entry="7WLT"),
            Task("depth_flat",
                 "Load the flattened entry and measure the dome again.",
                 "Dome depth, in nanometres", "[[Measure ▸ Measure dome]]",
                 _dome_depth,
                 why="If flattening is the gating motion, this is the other "
                     "end of it.",
                 entry="7WLU"),
            Task("excess_flat",
                 "Read its excess area.",
                 "Excess area, in square nanometres", "[[Measure ▸ Measure dome]]",
                 _dome_excess,
                 why="The difference between the two excess areas is what "
                     "membrane tension does work against.",
                 entry="7WLU"),
            Task("difference",
                 "Subtract one excess area from the other and write down "
                 "the difference with its sign.",
                 "The difference, in square nanometres",
                 "[[Measure \u25b8 Measure dome]]", None,
                 why="The difference, not either area, is the quantity "
                     "tension acts on — and the sign is the part worth "
                     "arguing about, which is why the viewer leaves it to "
                     "you."),
        ),
        closing="Tension times the difference in excess area is the work "
                "the membrane does on the channel, which is how a force no "
                "bigger than a cell can produce is enough to open it. Check "
                "the sign you measured before you believe the story: on "
                "these two entries the flattened one's curved surface holds "
                "the larger excess over its own footprint, because the two "
                "footprints differ too. Whether that is biology or a "
                "difference in how much of each entry was resolved is the "
                "question the sheet leaves you with, and the one the "
                "application cannot settle.",
    ),
    Investigation(
        key="what_is_missing",
        question="How much of this structure was actually seen?",
        aim="For anybody about to measure something on a deposited entry. "
            "Afterwards you can say what fraction of the protein the "
            "coordinates cover, and which of your measurements that touches.",
        entries=("7WLT",),
        tasks=(
            Task("resolved",
                 "Load the entry and read how many residues each copy "
                 "resolves.",
                 "Residues resolved per copy", "[[Structure ▸ Model]]",
                 _resolved_residues,
                 why="PIEZO1 is 2,521 residues long in human. The difference "
                     "is what no experiment has seen here.",
                 entry="7WLT"),
            Task("gate_spread",
                 "Mark the hydrophobic gate and measure how far its residues "
                 "spread from their own centre.",
                 "Largest distance from the gate's centre, in Angstrom",
                 "[[Annotate ▸ Functional sites]]", _gate_span,
                 why="A site you are about to quote should be one the entry "
                     "resolves in all three copies.",
                 entry="7WLT"),
            Task("filled",
                 "Switch Completeness to the AlphaFold-filled model and look "
                 "at the blades that appear.",
                 "What changed, in words", "[[Structure ▸ Model]]", None,
                 why="Everything that appears is prediction. Writing down "
                     "what it added is how you remember not to measure on "
                     "it."),
            Task("which_measurements",
                 "Name one measurement on your own list that the unresolved "
                 "part would change.",
                 "The measurement, in words", "[[Measure ▸ Pore profile]]",
                 None,
                 why="The point of the sheet: the gap is only a problem for "
                     "some questions, and you should know which."),
        ),
        closing="Filling with AlphaFold changes measurements, not just "
                "pictures — the flattened entry's bottleneck reads 3.30 A "
                "deposited and 1.95 A filled. A number measured on a filled "
                "model is a number about a prediction.",
    ),
)


def investigation_by_key(key: str) -> Investigation | None:
    return next((i for i in INVESTIGATIONS if i.key == key), None)


def worksheet_rows(investigation: Investigation,
                   answers: dict | None = None,
                   mine: dict | None = None) -> list[dict]:
    """One dictionary per task: the prompt, the reader's answer, the viewer's.

    ``answers`` maps a task key to what the application measured, as the
    ``(value, unit)`` its ``answer`` returned. ``mine`` maps a task key to
    what the reader typed. Both may be missing, which is what an empty
    worksheet is.
    """
    from .ui.markers import render_text

    answers = answers or {}
    mine = mine or {}
    rows = []
    for n, task in enumerate(investigation.tasks, 1):
        measured = answers.get(task.key)
        if isinstance(measured, tuple):
            value, unit = measured
            shown = f"{value:g} {unit}".strip()
        else:
            shown = "" if measured is None else str(measured)
        rows.append({
            "step": n,
            "do this": task.prompt,
            "record": task.record,
            "control": render_text(task.control),
            "your answer": str(mine.get(task.key, "")),
            "the viewer's answer": shown,
            "why it is asked": task.why,
        })
    return rows


def worksheet_markdown(investigation: Investigation,
                       answers: dict | None = None,
                       mine: dict | None = None,
                       structure_name: str = "") -> str:
    """The same sheet as text somebody can print and write on."""
    rows = worksheet_rows(investigation, answers, mine)
    out = [f"# {investigation.question}", "",
           investigation.aim, "",
           f"Entries: {', '.join(investigation.entries)}"
           + (f" · measured on {structure_name}" if structure_name else ""),
           ""]
    for row in rows:
        out.append("## {}. {}".format(row["step"], row["do this"]))
        out.append("")
        out.append("- Record: **{}**  (in {})".format(row["record"],
                                                      row["control"]))
        out.append("- Why: {}".format(row["why it is asked"]))
        out.append("- Your answer: {}".format(row["your answer"] or "_______"))
        measured = row["the viewer's answer"]
        if measured:
            out.append(f"- The viewer measured: {measured}")
        out.append("")
    if investigation.closing:
        out += ["## When the sheet is full", "", investigation.closing, ""]
    return "\n".join(out)
