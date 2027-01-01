"""**Show me**: turning a glossary term into something on the screen.

A definition a reader cannot see is half an answer, so every term in
:mod:`piezo1.glossary` carries a ``show``, and this is the only place that
knows how to act on one. Four forms, in what they do to the viewer:

``match:<name>``    mark the part's residues on the model, through the same
                    :func:`piezo1.named_residues.residues_matching` rule that
                    a tutorial highlight and a pick question use.
``draw:<entry>``    tick the drawing toggle of that name, so the dome surface,
                    the planar membrane or the modelled tags appear.
``colour:<mode>``   recolour the model, for a term that *is* a colouring —
                    pLDDT, B-factor, chain.
``feature:<path>``  take the reader to the control that measures it, for a
                    term with no shape of its own: an RMSD, a conductance.

Each returns the sentence to put in the status bar, saying what it did and on
how many residues — a *show me* that silently did nothing would be worse than
none, and on an entry that does not resolve the residue it says so.
"""

from __future__ import annotations

from ..glossary import Term
from ..named_residues import residues_matching

__all__ = ["show_term"]


def show_term(window, term: Term) -> str:
    """Do the term's ``show`` on this window. Returns what happened."""
    kind, target = term.kind, term.target
    if kind == "match":
        return _mark(window, term, target)
    if kind == "draw":
        return _draw(window, target)
    if kind == "colour":
        return _colour(window, target)
    if kind == "feature":
        from .reveal import reveal_path
        return reveal_path(window, target)
    return f"{term.word}: {term.show!r} is not a way of showing anything"


def _mark(window, term: Term, needle: str) -> str:
    """Highlight the residues the name covers, in the loaded numbering."""
    annotations = getattr(window, "annotations", None)
    if annotations is None or window.structure is None:
        return f"{term.word}: load a structure to see it on the model"
    residues = residues_matching(annotations, needle)
    if not residues:
        species = getattr(getattr(window, "record", None),
                          "numbering_species", "this")
        return (f"{term.word}: nothing called {needle!r} is annotated in "
                f"{species} numbering")
    window._highlight(residues, f"glossary: {term.word}")
    return (f"{term.word}: {len(residues)} residues marked "
            f"({residues[0]}–{residues[-1]}), all three copies")


def _draw(window, label: str) -> str:
    """Tick a drawing toggle by its menu label, leaving it on for the reader."""
    action = window.actions_by_label.get(label)
    if action is None:
        return f"{label} is not in this build"
    if not action.isChecked():
        action.setChecked(True)
    return f"{label} is drawn; press it again to take it off"


def _colour(window, mode: str) -> str:
    """Recolour the model, which is what the term itself means."""
    panel = getattr(window, "structure_panel", None)
    if panel is None:
        return ""
    panel.set_state(color_by=mode)
    return (f"the model is coloured by {mode}; the key in the corner of the "
            f"3-D view says what the colours mean")
