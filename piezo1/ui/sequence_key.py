"""What the colours in the sequence mean, read from what paints them.

A sequence window with five colouring schemes and no key is a picture the
reader cannot interpret: green means "polar" under one scheme, "functional
site" under another, and nothing tells them which they are looking at.

Every entry here is derived from the table the drawing itself uses — the
chemistry palette, the domain palette file, the variant classes — so a colour
cannot be explained as one thing and drawn as another.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["KeyEntry", "key_entries", "mode_note"]


@dataclass(frozen=True)
class KeyEntry:
    """One swatch: its colour, what it means, and what falls under it."""

    colour: str
    label: str
    detail: str = ""


#: The broad classes the chemistry palette paints, in the order a reader meets
#: them in a textbook. The residues come from the palette itself.
_CHEMISTRY_CLASSES = (
    ("Hydrophobic", "AVLIMFWPC"),
    ("Polar", "STNQGY"),
    ("Acidic (negative)", "DE"),
    ("Basic (positive)", "KRH"),
)

#: How the window classifies variants, with the colours it gives them.
_VARIANT_CLASSES = (
    ("#f26d6d", "Gain of function", "more current than wild type"),
    ("#6fb1ff", "Loss of function", "less current, or none"),
    ("#8a919e", "Engineered", "made in a laboratory, not found in a patient"),
    ("#f2a65a", "Other or unclassified", "reported, effect not settled here"),
)

#: One sentence per mode, for the top of the key.
_NOTES = {
    "chemistry": "Side-chain chemistry of each residue. The default, and the "
                 "only scheme that needs no structure loaded.",
    "domain": "Which part of the channel each residue belongs to, from this "
              "numbering's domain table.",
    "variants": "Positions with a reported variant, coloured by what the "
                "variant does to the current.",
    "sites": "Positions in a curated functional group — a gate, a binding "
             "site, a pore lining.",
    "plain": "No colouring: every residue is drawn the same, for reading the "
             "sequence itself.",
}

#: What a curated functional site is painted.
SITE_COLOUR = "#7ed67e"


def mode_note(mode: str) -> str:
    return _NOTES.get(mode, "")


def key_entries(mode: str, *, numbering: str = "human",
                annotations=None) -> tuple[KeyEntry, ...]:
    """The swatches for one colouring mode, in the order they are shown."""
    if mode == "chemistry":
        from .sequence_view import CHEMISTRY
        out = []
        for label, residues in _CHEMISTRY_CLASSES:
            colour = CHEMISTRY.get(residues[0], "")
            out.append(KeyEntry(colour, label, " ".join(residues)))
        return tuple(out)

    if mode == "variants":
        return tuple(KeyEntry(colour, label, detail)
                     for colour, label, detail in _VARIANT_CLASSES)

    if mode == "sites":
        labels = []
        if annotations is not None:
            labels = [group.label for group in annotations.residue_groups]
        return (KeyEntry(SITE_COLOUR, "In a curated functional group",
                         ", ".join(labels[:6]) if labels
                         else "gates, binding sites, pore lining"),)

    if mode == "domain":
        from ..render.colormaps import load_domain_palette
        palette = load_domain_palette(numbering)
        out = []
        for entry in palette.domains:
            span = entry[palette.species]
            if span["start"] is None or span["end"] is None:
                continue
            out.append(KeyEntry(
                entry["color"], entry.get("name", ""),
                f"{int(span['start'])}–{int(span['end'])}"))
        return tuple(out)

    return ()
