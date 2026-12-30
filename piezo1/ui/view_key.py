"""What the colours in the 3-D view mean, for each colouring mode.

Qt-free, so the key cannot drift from the renderer by living in a widget: it
reads the same tables `MolecularView.atom_colors` dispatches to. Two shapes of
answer, because the modes come in two kinds — a set of named classes (domains,
chains, secondary structure) gets swatches, and a continuous quantity (B-factor,
hydropathy) gets a ramp with both ends labelled, since naming a value in the
middle of a ramp would be a false precision.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..render.representations import SS_COLORS, ColorBy

__all__ = ["KeyEntry", "Ramp", "ViewKey", "view_key"]


@dataclass(frozen=True)
class KeyEntry:
    colour: tuple[float, float, float]
    label: str


@dataclass(frozen=True)
class Ramp:
    """A continuous scale: the colours in order, and what each end means."""

    colours: tuple[tuple[float, float, float], ...]
    low: str
    high: str


@dataclass(frozen=True)
class ViewKey:
    title: str
    entries: tuple[KeyEntry, ...] = ()
    ramp: Ramp | None = None
    note: str = field(default="")


def _viridis_ramp(low: str, high: str, note: str = "") -> ViewKey:
    import numpy as np

    from ..render.colormaps import _viridis

    stops = _viridis(np.linspace(0.0, 1.0, 9))
    colours = tuple(tuple(float(c) for c in row) for row in stops)
    return ViewKey("", ramp=Ramp(colours, low, high), note=note)


def view_key(mode, view=None, structure=None) -> ViewKey:
    """The key for one colouring mode, from the tables that paint it."""
    mode = ColorBy(mode)

    if mode is ColorBy.UNIFORM:
        return ViewKey("One colour: it carries no meaning",
                       note="Nothing is being mapped — use another scheme to "
                            "colour by a property.")

    if mode is ColorBy.SECONDARY:
        names = ("Coil or loop", "Helix", "Strand")
        return ViewKey("Secondary structure", tuple(
            KeyEntry(tuple(float(c) for c in SS_COLORS[i]), name)
            for i, name in enumerate(names)))

    if mode is ColorBy.PLDDT:
        from ..render.colormaps import PLDDT_BANDS
        words = ("Very high (pLDDT ≥ 90)", "Confident (70–90)",
                 "Low (50–70)", "Very low (< 50)")
        return ViewKey(
            "AlphaFold pLDDT: confidence, 0–100",
            tuple(KeyEntry(tuple(colour), word)
                  # strict: a band added to the renderer without a word here
                  # should fail loudly, not drop silently off the key.
                  for (_cut, colour), word in zip(PLDDT_BANDS, words,
                                                  strict=True)),
            note="pLDDT grades confidence, not correctness.")

    if mode is ColorBy.PROVENANCE:
        from ..render.colormaps import PROVENANCE_COLORS
        words = {"measured": "Measured — in the deposited map",
                 "blade": "Predicted — AlphaFold's blade",
                 "gap": "Predicted — a gap AlphaFold filled in"}
        return ViewKey(
            "Measured or predicted",
            tuple(KeyEntry(PROVENANCE_COLORS[k], words[k])
                  for k in ("measured", "blade", "gap")),
            note="Which atoms are really there, as opposed to how sure the "
                 "prediction is.")

    if mode is ColorBy.RESIDUE:
        from ..render.colormaps import RESIDUE_CLASSES, RESIDUE_COLORS
        out = []
        for cls in ("hydrophobic", "polar", "acidic", "basic", "special"):
            members = sorted(RESIDUE_CLASSES.get(cls, ()))
            if not members:
                continue
            out.append(KeyEntry(tuple(RESIDUE_COLORS[members[0]]),
                                f"{cls.capitalize()} ({len(members)})"))
        return ViewKey("Residue type: hue by class, shade by member",
                       tuple(out),
                       note="Each class holds one hue; members differ in "
                            "shade, so a single residue can still be picked "
                            "out by eye.")

    if mode is ColorBy.ELEMENT:
        from ..core.structure import ELEMENT_COLORS
        names = {"C": "Carbon", "N": "Nitrogen", "O": "Oxygen",
                 "S": "Sulphur", "P": "Phosphorus", "H": "Hydrogen"}
        return ViewKey("Element", tuple(
            KeyEntry(tuple(ELEMENT_COLORS[el]), names.get(el, el))
            for el in ELEMENT_COLORS if el in names))

    if mode is ColorBy.CHAIN:
        from ..render.colormaps import SEQUENCE_COLORS
        chains = list(getattr(structure, "chains", []) or [])
        if not chains:
            return ViewKey("Chain: one colour per protomer",
                           note="Load a structure to list its chains.")
        return ViewKey("Chain: one colour per protomer", tuple(
            KeyEntry(tuple(SEQUENCE_COLORS[i % len(SEQUENCE_COLORS)]),
                     f"Chain {chain}")
            for i, chain in enumerate(chains)))

    if mode is ColorBy.DOMAIN:
        from ..render.colormaps import load_domain_palette
        try:
            palette = load_domain_palette("human")
        except Exception:
            return ViewKey("Domain", note="The domain table did not load.")
        out = []
        for entry in palette.domains:
            span = entry[palette.species]
            if span["start"] is None or span["end"] is None:
                continue
            from ..render.colormaps import hex_to_rgb
            out.append(KeyEntry(hex_to_rgb(entry["color"]),
                                entry.get("name", "")))
        return ViewKey("Domain", tuple(out))

    if mode is ColorBy.HYDROPHOBICITY:
        key = _viridis_ramp("−4.5 (most polar)", "+4.5 (most apolar)",
                            "Kyte-Doolittle hydropathy on a fixed scale, so "
                            "two structures can be compared.")
        return ViewKey("Hydrophobicity (Kyte-Doolittle)", ramp=key.ramp,
                       note=key.note)

    if mode is ColorBy.BFACTOR:
        key = _viridis_ramp("low", "high")
        return ViewKey("B-factor: how much each atom moves", ramp=key.ramp,
                       note="Scaled to this structure, so the colours mean "
                            "nothing across two of them.")

    if mode is ColorBy.POTENTIAL:
        return ViewKey("Electrostatic potential", ramp=Ramp(
            ((0.85, 0.15, 0.15), (1.0, 1.0, 1.0), (0.15, 0.30, 0.85)),
            "negative", "positive"),
            note="A fixed scale, so two structures can be compared.")

    key = _viridis_ramp("low", "high")
    return ViewKey("Computed value", ramp=key.ramp,
                   note="Scaled to the values on screen.")
