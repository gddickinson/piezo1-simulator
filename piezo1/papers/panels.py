"""Published panels, and how to put the viewer in front of the same thing.

A figure record in :mod:`piezo1.papers.base` says *what* a panel shows and how
far this project can rebuild it. This module is the next step down: one record
per **panel letter**, carrying the two things a side-by-side comparison needs
that a prose record cannot give.

**Where the panel is on the page.** A crop box in page fractions, with the page
number, so the panel can be cut out of the reader's own copy of the PDF. No
figure image is shipped with this project and none is committed: the boxes are
numbers, the picture is made on the reader's machine from the reader's file,
and it lands under ``ref/``, which is git-ignored for exactly this reason.

**What the viewer must do to match it.** A :class:`PanelRecipe` — the camera,
the representation, the colours, which residues are drawn as sticks and
labelled, and the marks that go over the top. The recipe is data, applied by
:mod:`piezo1.ui.panel_setup`, so what a panel claims to be is readable without
starting Qt and can be tested without a window.

Every recipe also carries a `fidelity` sentence saying where the rebuild
departs from the published panel. A panel that cannot be rebuilt at all is
still listed, with `recipe=None` and a reason, because a comparison tool that
silently dropped the panels it cannot do would read as a complete match.
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["Panel", "PanelRecipe", "CropBox", "panel_by_key", "panels_of",
           "all_panels", "panel_image_path", "PANEL_IMAGE_DIR"]

#: Where extracted panel images are written, under the git-ignored reference
#: tree. One folder per paper key.
PANEL_IMAGE_DIR = "figures"


#: Width over height of a page of this paper, 595.276 x 782.362 pt as
#: QtPdf reports it.
PAGE_ASPECT = 595.276 / 782.362


@dataclass(frozen=True)
class CropBox:
    """Where a panel sits on its page, as fractions of the page box.

    Fractions rather than points so the same numbers cut the panel out of a
    rendering at any resolution, and from either the single-column or the
    double-column reprint, which differ in page size but not in layout.
    """

    page: int                      # 1-based, as the PDF numbers its pages
    x0: float
    y0: float
    x1: float
    y1: float
    #: Width over height of the whole page the box is cut from.
    page_aspect: float = PAGE_ASPECT

    def pixels(self, width: int, height: int) -> tuple[int, int, int, int]:
        """The box in pixels of a `width` x `height` page rendering."""
        return (int(round(self.x0 * width)), int(round(self.y0 * height)),
                int(round(self.x1 * width)), int(round(self.y1 * height)))

    @property
    def aspect(self) -> float:
        """Width over height of the cut-out, as it prints on the page.

        The box is given in fractions of the page, and the page is not
        square: this paper's are 595.276 x 782.362 pt, 0.7608 wide for
        every unit of height. A box half the page wide and half the page
        high is therefore 0.76 : 1, not 1 : 1, and a viewer pane framed
        at 1 : 1 beside it shows a different slice of the model.
        """
        height = max(self.y1 - self.y0, 1e-6)
        return (self.x1 - self.x0) / height * self.page_aspect


@dataclass(frozen=True)
class PanelRecipe:
    """How the viewer is set up so its picture answers the published one.

    Everything here is named rather than numeric where a name exists: the
    camera is a canonical view plus turns in degrees, the framing is the set
    of residues the panel is *about* rather than a distance someone tuned, and
    the colours are the paper's own domain palette. A recipe that stored a
    distance would frame a different entry wrongly; a recipe that frames on
    residues gets the same picture from any model that has them.
    """

    #: The entry the panel was built from, and the one the rebuild uses.
    entry: str = "6B3R"
    #: Canonical view from :mod:`piezo1.render.viewpoints`, then turns applied
    #: in this order: yaw about the up axis, pitch about the right axis, roll
    #: about the viewing axis. Degrees.
    view: str = "side"
    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    #: What to fill the frame with. ``"all"``; ``"domains:a,b"``;
    #: ``"residues:2469-2537"`` (mouse numbering, converted per entry);
    #: ``"chain:A"``. Combined with `margin`, this sets the zoom.
    frame: str = "all"
    margin: float = 1.10
    orthographic: bool = False

    #: Representation and drawing.
    style: str = "cartoon"
    preset: str = "paper"
    shading: int = 1
    surface: str = ""              # "" | "molecular" | "pore"
    background: str = "white"

    #: Colour. ``paper_domains`` is the Saotome palette from
    #: :mod:`piezo1.render.figure_style`; ``chain`` gives each protomer its
    #: own colour; ``white`` leaves everything the
    #: ghost grey so only the sticks and the named domains carry colour.
    colours: str = "paper_domains"
    #: Grow each coloured domain to the ends of the helices it sits in,
    #: which is how the paper's panels colour the inner and outer helices.
    whole_helices: bool = True
    #: Domains that keep their colour; everything else is ghosted. Empty
    #: means nothing is ghosted.
    keep_domains: tuple[str, ...] = field(default_factory=tuple)
    #: Domains to name even though the cartoon stays grey. Figure 4's
    #: close-ups write "Inner helix", "Outer helix" and "Anchor" in their
    #: colours over a grey ribbon, with only the side chains coloured.
    name_domains: tuple[str, ...] = field(default_factory=tuple)
    #: Chains that keep their colour. Empty means every chain.
    keep_chains: tuple[str, ...] = field(default_factory=tuple)

    #: Residues drawn as side-chain sticks, in the paper's own (mouse)
    #: numbering, and the colour of their carbons.
    sticks: tuple[int, ...] = field(default_factory=tuple)
    stick_carbon: str = "yellow"
    #: Stick radius in Angstrom. The viewer's figure default is 0.17, thin
    #: enough to read beside a cartoon; the published close-ups draw them
    #: heavier, nearer a quarter of an Angstrom.
    stick_radius: float = 0.25
    #: Residues labelled the way the panel labels them (``F2494``).
    labels: tuple[int, ...] = field(default_factory=tuple)
    #: Draw the sticks on every protomer, not only the one kept in colour.
    #: An axial close-up shows three copies of each residue and the panel
    #: draws all of them; a side view of one blade shows one.
    labels_all_chains: bool = False
    #: A border the colour of this panel's box in its figure's overview
    #: panel, as Figure 4 prints them. Empty for no border.
    border: str = ""

    #: Marks over the picture, each ``(kind, colour, text)`` as
    #: :mod:`piezo1.ui.figure_annotations` names them, plus the panel letter
    #: as a corner caption when `caption` is set.
    marks: tuple[tuple[str, str, str], ...] = field(default_factory=tuple)
    caption: str = ""

    #: Whether any domain is named on the picture. A panel that keeps a
    #: domain in colour usually names it, which is how Figures 1d and 4a
    #: read; the ones that do not — 1e writes Central axis and Domain
    #: swapping, 2f writes Beam pivot — need a way to say so, because an
    #: empty `name_domains` means "work it out", not "name nothing".
    label_domains: bool = True
    #: Gaussian width and iso-level for a surface panel, as multiples of
    #: the van der Waals radius and of one atom's peak. The viewer's own
    #: defaults (0.55, 0.60) draw each atom as its own bead, which reads as
    #: a pile of grapes where a published surface is one smooth skin; 0 on
    #: either leaves the reader's setting alone.
    surface_sigma: float = 0.0
    surface_level: float = 0.0
    #: The colour `colours="uniform"` paints everything, 0-1 RGB.
    uniform_rgb: tuple = ()
    #: Draw the cryo-EM density in a box this many Angstrom around the
    #: framed selection, as a wire mesh, when the reader has a map open.
    #: Figure 4a and 4d make their point with one. 0 draws none.
    density_radius: float = 0.0
    #: Draw only what is within this many Angstrom of the framed selection,
    #: with the neighbours as a faint backbone — the convention every
    #: close-up panel in this paper follows. 0 keeps the whole model.
    isolate: float = 0.0
    #: Draw the entry's lipids, ions and glycans. Off: the published
    #: panels are of the protein alone.
    ligands: bool = False
    #: Components to hide (``cap``) and extras to show (``micelle``,
    #: ``density``, ``pore_surface``).
    hide: tuple[str, ...] = field(default_factory=tuple)
    show: tuple[str, ...] = field(default_factory=tuple)

    def turns(self) -> tuple[float, float, float]:
        return (float(self.yaw), float(self.pitch), float(self.roll))


@dataclass(frozen=True)
class Panel:
    """One lettered panel of one published figure."""

    key: str                       # "saotome2018.1d"
    paper: str                     # "saotome2018"
    figure: str                    # "1"
    letter: str                    # "d"
    label: str                     # "Figure 1d"
    shows: str                     # one sentence, this project's words
    crop: CropBox
    recipe: PanelRecipe | None = None
    #: Where the rebuild departs from the published panel. Required when
    #: there is a recipe: a recreation that does not say where it differs is
    #: the thing this catalogue exists to prevent.
    fidelity: str = ""
    #: Why there is no recipe. Required when `recipe` is None.
    reason: str = ""
    #: What the panel would need that this project does not hold.
    needs: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.recipe is None and not self.reason:
            raise ValueError(f"{self.key}: a panel with no recipe must say "
                             f"why, or a reader will read the silence as a "
                             f"match")
        if self.recipe is not None and not self.fidelity:
            raise ValueError(f"{self.key}: a rebuilt panel must say where it "
                             f"departs from the published one")

    @property
    def buildable(self) -> bool:
        return self.recipe is not None


def _registry() -> dict[str, Panel]:
    from .panels_saotome2018 import SAOTOME2018_PANELS
    from .panels_wu2026 import WU2026_PANELS
    return {panel.key: panel
            for panel in SAOTOME2018_PANELS + WU2026_PANELS}


def all_panels() -> list[Panel]:
    """Every catalogued panel, in catalogue order."""
    return list(_registry().values())


def panels_of(paper: str) -> list[Panel]:
    """The panels of one paper, by its key."""
    return [p for p in all_panels() if p.paper == paper]


def panel_by_key(key: str) -> Panel | None:
    return _registry().get(str(key))


def panel_image_path(panel: Panel):
    """Where this panel's extracted image lives, if it has been extracted.

    Under the git-ignored reference tree, never in the package: the image is
    a piece of a published paper, made on the reader's machine from the
    reader's own copy, and this project neither ships nor redistributes it.
    """
    from ..config import PAPER_DIR
    return PAPER_DIR / PANEL_IMAGE_DIR / panel.paper / f"{panel.key}.png"
