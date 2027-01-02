"""Named groups of residues, each drawn the way the user chose.

Before this, a selection was one at a time and always gold spheres. The case
that asked for it is a binding site: show those residues as red sticks while
the gate stays blue spheres and the rest of the model is ghosted behind them.

Two decisions carried over from the single selection it replaces:

* **A new group is gold spheres.** The old code made every highlight gold
  deliberately — the colour is what said "annotation, not structure" — so that
  signal survives for anyone who does not change it, and is overridden per
  group by anyone who does.
* **Bonds stay within a residue** (see `residue_paint`).

The groups are the model; `SelectionGroupsController` draws them. Keeping the
two apart is what lets the model be tested without a GL context.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace

import numpy as np

from .residue_paint import STYLES, paint_residues

__all__ = ["SelectionGroup", "SelectionGroups", "SelectionGroupsController",
           "GROUP_PREFIX"]

#: Scene batches are named `selgroup:<n>:atoms`. Indexed rather than named
#: after the group, because a group can be renamed and a batch cannot.
GROUP_PREFIX = "selgroup"


@dataclass(frozen=True)
class SelectionGroup:
    """One named set of residue numbers and how it is drawn."""

    #: Gold, as every highlight was before groups existed.
    DEFAULT_COLOUR = (1.0, 0.83, 0.2)

    name: str
    residues: frozenset[int]
    style: str = "spheres"
    colour: tuple[float, float, float] = DEFAULT_COLOUR
    visible: bool = True
    #: Which protomers, or None for every copy of the residue number. A click
    #: means one copy; an annotation means all three.
    chains: tuple[str, ...] | None = None

    def mask(self, structure) -> np.ndarray:
        """Which atoms of `structure` this group covers."""
        if not self.residues:
            return np.zeros(structure.n_atoms, dtype=bool)
        mask = np.isin(structure.res_seq,
                       np.asarray(sorted(self.residues), dtype=np.int32))
        if self.chains is not None:
            mask &= np.isin(structure.chain, list(self.chains))
        return mask


class SelectionGroups:
    """The groups, in the order they were made."""

    def __init__(self) -> None:
        self._groups: dict[str, SelectionGroup] = {}

    # ------------------------------------------------------------ container

    def __iter__(self) -> Iterator[SelectionGroup]:
        return iter(self._groups.values())

    def __len__(self) -> int:
        return len(self._groups)

    def __contains__(self, name: object) -> bool:
        return name in self._groups

    def __getitem__(self, name: str) -> SelectionGroup:
        return self._groups[name]

    def names(self) -> tuple[str, ...]:
        return tuple(self._groups)

    # -------------------------------------------------------------- editing

    def add(self, name: str, residues, *, style: str = "spheres",
            colour=None, chains=None) -> SelectionGroup:
        """Keep a selection under this name, replacing one of the same name."""
        if style not in STYLES:
            raise ValueError(f"unknown residue style: {style!r}")
        group = SelectionGroup(
            name=name, residues=frozenset(int(r) for r in residues),
            style=style,
            colour=tuple(colour) if colour is not None
            else SelectionGroup.DEFAULT_COLOUR,
            chains=tuple(chains) if chains else None)
        self._groups[name] = group
        return group

    def remove(self, name: str) -> None:
        self._groups.pop(name, None)

    def clear(self) -> None:
        self._groups.clear()

    def rename(self, name: str, new_name: str) -> None:
        """Rename in place, keeping the group's position in the order."""
        if name not in self._groups or not new_name or new_name == name:
            return
        self._groups = {
            (new_name if key == name else key):
            (replace(value, name=new_name) if key == name else value)
            for key, value in self._groups.items()}

    def restyle(self, name: str, style: str) -> None:
        if style not in STYLES:
            raise ValueError(f"unknown residue style: {style!r}")
        if name in self._groups:
            self._groups[name] = replace(self._groups[name], style=style)

    def recolour(self, name: str, colour) -> None:
        if name in self._groups:
            self._groups[name] = replace(self._groups[name],
                                         colour=tuple(colour))

    def set_chains_of(self, name: str, chains) -> None:
        """Which protomers a group covers; None means every one of them.

        A click lands on one chain and the group keeps that chain, but the
        trimer is C3 symmetric and the same residue exists three times, so
        a reader marking "the gate" usually wants all three.
        """
        if name in self._groups:
            self._groups[name] = replace(
                self._groups[name],
                chains=tuple(chains) if chains else None)

    def get(self, name: str) -> SelectionGroup:
        """The group by name; KeyError if there is no such group."""
        return self._groups[name]

    def set_visible(self, name: str, visible: bool) -> None:
        if name in self._groups:
            self._groups[name] = replace(self._groups[name],
                                         visible=bool(visible))

    def covered_residues(self) -> frozenset[int]:
        """Every residue in a visible group — what "the rest" is measured against."""
        covered: set[int] = set()
        for group in self._groups.values():
            if group.visible:
                covered |= group.residues
        return frozenset(covered)


#: Namespaces of things the viewer *derives* — a pore surface, pockets, an
#: ion stream, a docked site, a contact network. Ghosting leaves these solid,
#: because they are what the user ghosted the protein to see: fading them
#: along with everything else hides the very thing being looked for. The
#: structure itself, including a second structure loaded to compare, is not
#: in this list and fades. `test_mesh_ghosting` fails if a controller adds a
#: namespace that is missing here.
FEATURE_PREFIXES: frozenset[str] = frozenset({
    "allosteric_path",
    "component",
    # A map's density is evidence the reader ghosted the protein in order
    # to see; fading it with the protein would defeat the ghosting.
    "density",
    "drug_site",
    "halotag",
    "hybrid",
    "interactions",
    "ion_flux",
    "nanodomain",
    "pockets",
    "pore_surface",
})


#: Namespaces that are deliberately *not* features, and so fade with the
#: rest: an enclosing surface is part of what the user is trying to see
#: past, and a second structure is structure. Listed rather than assumed, so
#: that every namespace in the application is classified one way or the
#: other and a new one cannot slip through unclassified.
GHOSTED_PREFIXES: frozenset[str] = frozenset({
    "micelle_envelope",   # the detergent belt encloses the protein
    "overlay",            # a second structure, superposed to compare
})


def _is_feature(name: str) -> bool:
    """Whether this batch is a derived feature, and so stays solid."""
    return name.split(":", 1)[0] in FEATURE_PREFIXES


def _is_selection(name: str) -> bool:
    """Whether this batch is the selection itself, and so stays solid."""
    return (name.startswith(f"{GROUP_PREFIX}:")
            or name.endswith(":selection")
            or ":selection:" in name)


class SelectionGroupsController:
    """Draws the groups, and ghosts the model behind them."""

    def __init__(self, window) -> None:
        self.win = window
        self.groups = SelectionGroups()
        #: How solid the unselected structure is. 1.0 is untouched.
        self.rest_opacity = 1.0
        #: How the *live* selection is drawn, before anyone keeps it. It
        #: starts gold spheres, as every highlight was before groups existed,
        #: and goes back to that once a selection has been kept — otherwise
        #: the next thing you click silently inherits the last one's look.
        self.current_style = "spheres"
        self.current_colour = SelectionGroup.DEFAULT_COLOUR
        self._drawn = 0

    # ------------------------------------------------- the live selection

    def set_current_style(self, style: str) -> None:
        if style not in STYLES:
            raise ValueError(f"unknown residue style: {style!r}")
        self.current_style = style
        self.redraw_current()

    def set_current_colour(self, colour) -> None:
        self.current_colour = tuple(colour)
        self.redraw_current()

    def reset_current_look(self) -> None:
        self.current_style = "spheres"
        self.current_colour = SelectionGroup.DEFAULT_COLOUR

    def redraw_current(self) -> None:
        """Repaint whatever is selected now, in the chosen style and colour."""
        redraw = getattr(self.win, "_redraw_selection", None)
        if callable(redraw):
            redraw()

    # -------------------------------------------------------------- drawing

    def redraw(self) -> None:
        """Put every visible group on screen and nothing else."""
        scene = getattr(self.win.viewport, "scene", None)
        structure = getattr(self.win, "structure", None)
        if scene is None:
            return
        for index in range(self._drawn):
            scene.remove(f"{GROUP_PREFIX}:{index}:atoms")
            scene.remove(f"{GROUP_PREFIX}:{index}:bonds")
        self._drawn = 0
        if structure is None:
            self._apply_rest_opacity()
            return
        for index, group in enumerate(self.groups):
            if not group.visible:
                continue
            paint_residues(scene, structure, group.mask(structure),
                           name=f"{GROUP_PREFIX}:{index}",
                           style=group.style, colour=group.colour)
            self._drawn = index + 1
        self._apply_rest_opacity()
        self.win.viewport.update()

    def set_rest_opacity(self, value: float) -> None:
        """Ghost the unselected structure so the interior can be seen."""
        self.rest_opacity = max(0.0, min(1.0, float(value)))
        self._apply_rest_opacity()
        self.win.viewport.update()
        # The right-click menu and the tutorials set this as well.
        panel = getattr(self.win, "selection_panel", None)
        if panel is not None:
            panel.show_rest_opacity(self.rest_opacity)

    def _apply_rest_opacity(self) -> None:
        """Fade everything in the scene except what is selected.

        Every batch, not the model's five: a dye tag, a density envelope, a
        second structure and the membrane are each their own batch, and
        "everything apart from the selected items" means all of them. Asking
        the view to fade itself left all of those solid, and the user still
        could not see in.

        Two things stay solid: the selection, and anything the viewer
        derived (`FEATURE_PREFIXES`) — a pore surface, a pocket, an ion
        stream. Those are what someone ghosts the protein in order to see.
        """
        scene = getattr(getattr(self.win, "viewport", None), "scene", None)
        batches = getattr(scene, "batches", None)
        if not batches:
            return
        for name, batch in batches.items():
            if _is_selection(name) or _is_feature(name):
                batch.alpha = 1.0
            elif hasattr(batch, "alpha"):
                batch.alpha = self.rest_opacity

    def refresh(self) -> None:
        """Redraw after a reload: residue numbers outlive the entry."""
        self.redraw()
