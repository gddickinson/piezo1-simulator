"""**Check-yourself questions a real action answers**, and what marks them.

A tutorial that only narrates cannot tell a reader who followed it from one who
scrolled past, and the reader cannot tell either. So a step may carry a
:class:`Check`: a question the reader answers **by operating the viewer** — turn
the camera, click a residue of the beam, type the bottleneck radius the pore
profile just measured — and the viewer says whether that worked and why.

Three kinds, and no multiple choice among them. A question with four buttons
can be answered by elimination, and every question here is about something the
reader can actually do:

- ``do``   — the reader operates a control and the viewer reads the state it
             changed (the colouring is now by chain; a measurement exists).
- ``pick`` — the reader selects a residue and it has to be one of the part's
             own residues, by :func:`piezo1.named_residues.residues_matching`,
             which is the same rule that highlighted it.
- ``read`` — the reader types a number off a measurement on screen, and it is
             compared with the measurement the application actually holds.

**Nothing here knows what a window is.** A check is given a dict of what the
viewer is showing — ``piezo1.ui.learn_state.read_state`` builds it — so the
marking is testable without a display, and the same verdict is reached whether
the state came from the application or from a test.

**No number here is a physical quantity.** A ``read`` check's ``tolerance`` is
how near a typed answer has to be to count as read correctly; it is interface
slack, in the unit the reader is typing, and is exempt from the parameter
registry for the same reason a pixel margin is.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Check", "Verdict", "KINDS"]

#: The three kinds of question, each answered by an action in the viewer.
KINDS = ("do", "pick", "read")


@dataclass(frozen=True)
class Verdict:
    """Whether the reader's answer was right, and the sentence saying why."""

    ok: bool
    why: str


@dataclass(frozen=True)
class Check:
    """One question, what answers it, and how the answer is marked."""

    key: str
    #: The question, as the reader reads it. It names the action to take.
    ask: str
    kind: str
    #: Which entry of the state dict carries the answer.
    reads: str
    #: For ``do``: the value the state must take, or empty for "anything
    #: truthy". For ``pick``: the name of the part whose residues count.
    expect: str = ""
    #: For ``read``: the unit the reader is typing, and how far out a typed
    #: answer may be. Interface slack, not a measured quantity.
    unit: str = ""
    tolerance: float = 0.0
    #: One sentence explaining the answer, shown whether it was right or not:
    #: a reader who guessed right has learnt nothing until they are told why.
    because: str = ""
    #: The control that answers it, as a ``[[Group ▸ Label]]`` marker. Checked
    #: against the feature registry like any other direction in prose.
    where: str = ""
    #: Annotation set the ``pick`` residues are read from, when one is needed.
    numbering: str = "human"

    # ----------------------------------------------------------- marking

    def verdict(self, state: dict, given: str = "") -> Verdict:
        """Mark the answer against what the viewer is showing."""
        if self.kind == "do":
            return self._did_it(state)
        if self.kind == "pick":
            return self._picked(state)
        if self.kind == "read":
            return self._read(state, given)
        return Verdict(False, f"{self.kind!r} is not a kind of question.")

    def _did_it(self, state: dict) -> Verdict:
        value = state.get(self.reads)
        if self.expect:
            ok = str(value) == self.expect
            seen = "nothing yet" if value in (None, "") else f"{value}"
            return Verdict(ok, (f"Yes — the viewer reports {self.expect}. "
                                if ok else
                                f"Not yet: the viewer reports {seen}, not "
                                f"{self.expect}. ") + self.because)
        ok = bool(value)
        return Verdict(ok, ("Yes — the viewer has it. " if ok else
                            "Not yet — the viewer has nothing there. ")
                       + self.because)

    def _picked(self, state: dict) -> Verdict:
        chosen = [int(r) for r in state.get(self.reads) or ()]
        wanted = set(self._wanted())
        if not wanted:
            return Verdict(False, f"nothing here is called {self.expect!r}")
        hit = sorted(set(chosen) & wanted)
        if not chosen:
            return Verdict(False, f"Nothing is selected yet. {self.because}")
        if hit:
            return Verdict(True, (
                f"Yes — {len(hit)} of the {len(chosen)} residue(s) you "
                f"selected are in {self.expect} ({hit[0]} among them), which "
                f"covers {len(wanted)} residues. {self.because}"))
        return Verdict(False, (
            f"Not this one: residue {chosen[0]} is outside {self.expect}, "
            f"which covers {len(wanted)} residues "
            f"({min(wanted)}–{max(wanted)}). {self.because}"))

    def _wanted(self) -> list[int]:
        from .core.annotations import load_annotations
        from .named_residues import residues_matching

        return residues_matching(load_annotations(self.numbering), self.expect)

    def _read(self, state: dict, given: str) -> Verdict:
        truth = state.get(self.reads)
        if truth is None:
            return Verdict(False, (
                f"The viewer has not measured this yet, so there is nothing "
                f"to read off. {self.because}"))
        try:
            typed = float(str(given).strip().split()[0])
        except (ValueError, IndexError):
            return Verdict(False, (
                f"Type the number itself, in {self.unit} — "
                f"{str(given).strip()!r} is not one."))
        ok = abs(typed - float(truth)) <= self.tolerance
        return Verdict(ok, (
            f"Yes — {typed:g} {self.unit} against the "
            f"{float(truth):.2f} {self.unit} this run measured. "
            if ok else
            f"Not what is on screen: you typed {typed:g} {self.unit} and the "
            f"measurement says {float(truth):.2f} {self.unit}. ") + self.because)
