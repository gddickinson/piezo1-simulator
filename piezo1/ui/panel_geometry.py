"""Which residues a panel is about, and where its words go on screen.

The arithmetic behind :class:`~piezo1.ui.panel_setup.PanelSetup`, kept
apart from it because none of it touches the window's state: a frame
specification turned into residue numbers, a domain grown to whole
helices without eating its neighbours, the field of view a crop really
has, and the screen direction a label is pushed out along.
"""

from __future__ import annotations

import numpy as np

from ..render.figure_style import SAOTOME_COLOURS, domain_label_colour
from .figure_annotations import TextNote

__all__ = ["residues_of", "extended_domains", "whole_helices",
           "screen_direction", "domain_text_notes"]


def residues_of(win, spec: str) -> list[int]:
    """The residues a `frame`/selection spec names, in the entry's numbering.

    ``all`` — everything modelled. ``domains:a,b`` — those curated domains.
    ``residues:2469-2537`` — a range in the paper's mouse numbering.
    ``chain:A`` — one protomer. An empty result means the entry does not
    model what the panel is about, which the caller reports rather than
    quietly framing on nothing.
    """
    structure = getattr(win, "structure", None)
    if structure is None:
        return []
    drawn = sorted({int(r) for r in structure.res_seq})
    spec = str(spec or "all").strip()
    if spec in ("", "all"):
        return drawn
    if spec == "sticks":
        # What the panel is actually about. A close-up framed on a residue
        # range framed on the range's bounding box, which for a contact
        # between two domains is mostly the protein between them.
        return [r for r in drawn if r in _stick_set(win)]
    kind, _, rest = spec.partition(":")
    if kind == "domains":
        out: set[int] = set()
        for name in rest.split(","):
            out.update(win.domain_residues(name.strip()))
        return sorted(out)
    if kind == "chain":
        keep = structure.chain == rest.strip()
        return sorted({int(r) for r in structure.res_seq[keep]})
    if kind == "residues":
        lo_text, _, hi_text = rest.partition("-")
        lo, hi = _convert(win, int(lo_text)), _convert(win, int(hi_text or
                                                                lo_text))
        if lo is None or hi is None:
            return []
        wanted = set(range(min(lo, hi), max(lo, hi) + 1))
        return [r for r in drawn if r in wanted]
    return drawn


def _stick_set(win) -> set:
    """The residues the panel being set up draws as sticks."""
    setup = getattr(win, "panel_setup", None)
    panel = getattr(setup, "current", None)
    recipe = getattr(panel, "recipe", None)
    if recipe is None:
        return set()
    return {r for r in (_convert(win, m) for m in recipe.sticks)
            if r is not None}


def _own_colour(recipe) -> bool:
    """True when the sticks take each atom's own colour, not one carbon."""
    return str(recipe.stick_carbon).lower() == "their own colour"


def _crop_frustum(viewport_aspect: float, fov: float,
                  panel_aspect: float) -> tuple[float, float]:
    """The aspect and vertical field the *cropped* picture really has.

    The comparison shows the middle of the viewport at the published
    panel's width-to-height ratio. Cropping never adds field of view: a
    panel wider than the window keeps the window's width and loses height,
    a narrower one keeps the height and loses width. Framing against the
    panel's ratio alone would therefore promise width the window does not
    have, and the model would be cut off at both sides — which is exactly
    what the first attempt did.
    """
    import math

    panel_aspect = max(float(panel_aspect), 1e-3)
    viewport_aspect = max(float(viewport_aspect), 1e-3)
    half_v = math.radians(float(fov)) / 2.0
    shrink = min(viewport_aspect, panel_aspect) / panel_aspect
    half_v = math.atan(math.tan(half_v) * shrink)
    return panel_aspect, math.degrees(half_v) * 2.0


def _convert(win, mouse_residue: int):
    """A mouse residue number in the loaded entry's numbering, or None."""
    record = getattr(win, "record", None)
    species = getattr(record, "numbering_species", "human")
    if str(species).startswith("mouse"):
        return int(mouse_residue)
    return win._to_species(int(mouse_residue), species)


def extended_domains(win, names) -> dict:
    """Each named domain grown to whole helices, without eating its
    neighbours.

    Growing them one at a time is wrong in a way that looks plausible: Piezo
    repeat C ends at 1299 and the beam starts at 1300 in one continuous
    helix, so an unconstrained walk paints the whole beam in repeat C's pink
    and the figure reads as a domain boundary that is not there. Every other
    named domain is therefore a wall.
    """
    base = {name: set(win.domain_residues(name)) for name in names}
    everything: set[int] = set()
    for residues in base.values():
        everything |= residues
    return {name: whole_helices(win, residues, blocked=everything - residues)
            for name, residues in base.items()}


def whole_helices(win, residues, blocked=frozenset()) -> set[int]:
    """Grow a residue set to the ends of the helices it lands in.

    Figure 1d colours the inner and outer helices along their whole length
    through the membrane. This project's curated `inner_helix` is 21
    residues of 6B3R — the pore-lining stretch — so colouring it alone
    answers a 35-residue red helix with a short red stub. Extending to the
    helix the residues sit in is computed from the C-alpha geometry
    (`assign_secondary_structure`), not read from the paper, so it states
    what the coordinates say and not what the figure looks like.
    """
    from ..render.spline import SS_HELIX, assign_secondary_structure

    structure = win.structure
    wanted = {int(r) for r in residues}
    if structure is None or not wanted:
        return wanted
    out = set(wanted)
    for chain in sorted(set(structure.chain)):
        pick = (structure.chain == chain) & structure.mask_ca()
        order = np.argsort(structure.res_seq[pick])
        numbers = structure.res_seq[pick][order]
        ss = assign_secondary_structure(structure.xyz[pick][order])
        inside = np.isin(numbers, sorted(wanted))
        if not inside.any():
            continue
        # Walk out from every hit while the residue is still helical and
        # the chain is unbroken in numbering.
        for index in np.flatnonzero(inside):
            for step in (-1, 1):
                i = index
                while 0 <= i + step < len(numbers) and ss[i + step] == SS_HELIX:
                    if abs(int(numbers[i + step]) - int(numbers[i])) != 1:
                        break
                    if int(numbers[i + step]) in blocked:
                        break
                    i += step
                    out.add(int(numbers[i]))
    return out



def screen_direction(camera, xyz, centre) -> tuple[float, float]:
    """Which way `xyz` lies from `centre` in the picture, as a unit vector.

    Screen y grows downwards, which is why the sign is flipped here and not
    at the call site. Returns straight up for a point on the centre, so a
    label never ends up with a zero-length offset and lands on its anchor.
    """
    view, proj = camera.matrices()
    pm = proj @ view

    def ndc(point):
        clip = pm @ np.append(np.asarray(point, dtype=float), 1.0)
        if clip[3] <= 0:
            return None
        return clip[:2] / clip[3]

    here, there = ndc(xyz), ndc(centre)
    if here is None or there is None:
        return (0.0, -1.0)
    dx, dy = float(here[0] - there[0]), -float(here[1] - there[1])
    length = (dx * dx + dy * dy) ** 0.5
    if length < 1e-6:
        return (0.0, -1.0)
    return (dx / length, dy / length)


def domain_text_notes(win, domains, camera=None,
                      reach: float = 120.0) -> list[TextNote]:
    """A name on each domain, in that domain's colour, as Figure 1d has it.

    Placed the way the paper places them: outside the model, on the side the
    domain is on, with a leader line back to it. Written over the domain
    instead, eleven names land in the middle of one protein and overlap each
    other and the ribbons they name. The side is not decided here — each
    note carries its reach and the painter works out the direction from the
    camera of the frame it is drawing, so the names follow the model round.
    `camera` is accepted and unused, for callers written before that.
    """
    from ..render.figure_style import SAOTOME_NAMES

    out: list[TextNote] = []
    for domain_id in domains:
        if domain_id not in SAOTOME_COLOURS:
            continue
        name = SAOTOME_NAMES.get(domain_id)
        if name is None:
            continue                      # coloured, but the paper leaves
        residues = win.domain_residues(domain_id)            # it unnamed
        if not residues:
            continue
        mask = np.isin(win.structure.res_seq, np.asarray(sorted(residues)))
        if not mask.any():
            continue
        # One copy, not the mean of three. Averaging a C3 trimer's three
        # copies of a domain puts the label on the symmetry axis, which is
        # the one place that domain is not.
        mask &= win.structure.chain == win.structure.chain[mask][0]
        if not mask.any():
            continue
        xyz = tuple(float(v) for v in win.structure.xyz[mask].mean(axis=0))
        colour = domain_label_colour(domain_id)
        # Out from the middle of the named domains, worked out afresh for
        # every frame: a direction fixed here would be right for the view
        # the panel was set up in and wrong the moment the reader turns.
        out.append(TextNote(
            colour=tuple(int(round(255 * c)) for c in colour),
            xyz=xyz, text=name, size=20, offset=(0.0, -14.0),
            radial=float(reach), leader=True))
    return out


