"""Cut the published panels out of the reader's own copy of a paper.

Qt renders the PDF — ``QPdfDocument`` ships with PyQt6 — so this needs no
poppler, no ImageMagick and no second Python stack. One page is rendered once
and every panel on it is cropped from that rendering, which matters for a
figure whose six panels sit on one page.

**Nothing extracted here is redistributed.** The images land under ``ref/``,
which is git-ignored, they are made from a file the reader already has, and
the project ships only the crop boxes. A panel image is a piece of a
copyrighted figure; it belongs on the machine of someone who holds the paper,
beside the viewer's own picture of the same coordinates, and nowhere else.
"""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QSize

from ..papers.panels import Panel, all_panels, panel_image_path

__all__ = ["extract_panels", "extract_one", "page_image", "PAGE_WIDTH",
           "ExtractionError"]

#: Width in pixels each page is rendered at before cropping. 2,400 px across
#: an A4 page is about 290 dpi: a panel 60 mm wide then comes out near 700 px,
#: which is more than the screen shows it at and keeps the paper's own text
#: readable when the two pictures are put side by side.
PAGE_WIDTH = 2400


class ExtractionError(RuntimeError):
    """The PDF could not be read, or holds no such page."""


def _load(pdf_path):
    from PyQt6.QtPdf import QPdfDocument

    path = Path(pdf_path)
    if not path.exists():
        raise ExtractionError(f"no such file: {path}")
    doc = QPdfDocument(None)
    status = doc.load(str(path))
    # Qt names success `Error.None_`; an encrypted or damaged file comes back
    # as another member and then renders blank pages rather than raising, so
    # the check has to happen here or the reader gets white rectangles.
    if status != QPdfDocument.Error.None_ or doc.pageCount() == 0:
        raise ExtractionError(
            f"Qt could not read {path.name} as a PDF ({status.name}). "
            f"An encrypted or damaged file reads this way.")
    return doc


def _check_paper(doc, paper: str, name: str) -> None:
    """Refuse a PDF that is another catalogued paper.

    Crop boxes cut from the wrong file come out as pictures of something,
    saved under the right name, and nothing on screen would say so. Only a
    first page carrying another catalogued paper's DOI is refused: a copy
    with no DOI on it is taken at the reader's word.
    """
    from ..papers import PAPERS

    text = "".join(doc.getAllText(0).text().split()).lower()
    dois = {p.key: p.doi.lower() for p in PAPERS}
    if not paper or dois.get(paper, "") in text:
        return
    for other in PAPERS:
        if other.key != paper and dois[other.key] in text:
            wanted = next((p for p in PAPERS if p.key == paper), None)
            raise ExtractionError(
                f"{name} is {other.authors.split(',')[0]} {other.year}, "
                f"not the paper this panel is from"
                + (f" ({wanted.authors.split(',')[0]} {wanted.year})."
                   if wanted else "."))


def page_image(doc, page: int, width: int = PAGE_WIDTH):
    """Render a 1-based page to a ``QImage`` `width` pixels across."""
    index = int(page) - 1
    if index < 0 or index >= doc.pageCount():
        raise ExtractionError(
            f"page {page} is outside this file, which has {doc.pageCount()}")
    size = doc.pagePointSize(index)
    if size.width() <= 0 or size.height() <= 0:
        raise ExtractionError(f"page {page} has no size")
    height = int(round(width * size.height() / size.width()))
    return doc.render(index, QSize(int(width), height))


def extract_one(doc, panel: Panel, width: int = PAGE_WIDTH,
                out_dir: Path | None = None) -> Path:
    """Crop one panel out of an open document and write its PNG."""
    image = page_image(doc, panel.crop.page, width)
    x0, y0, x1, y1 = panel.crop.pixels(image.width(), image.height())
    cropped = image.copy(x0, y0, max(x1 - x0, 1), max(y1 - y0, 1))
    path = (Path(out_dir) / f"{panel.key}.png" if out_dir
            else panel_image_path(panel))
    path.parent.mkdir(parents=True, exist_ok=True)
    if not cropped.save(str(path)):
        raise ExtractionError(f"could not write {path}")
    return path


def extract_panels(pdf_path, paper: str = "", width: int = PAGE_WIDTH,
                   out_dir: Path | None = None) -> list[Path]:
    """Write every catalogued panel of `paper` from `pdf_path`.

    Pages are rendered once each and shared by the panels on them, so a
    six-panel figure costs one rendering rather than six.
    """
    panels = [p for p in all_panels() if not paper or p.paper == paper]
    if not panels:
        raise ExtractionError(f"no panels catalogued for {paper!r}")
    doc = _load(pdf_path)
    _check_paper(doc, paper, Path(pdf_path).name)
    written: list[Path] = []
    cache: dict[int, object] = {}
    for panel in panels:
        page = panel.crop.page
        if page not in cache:
            cache[page] = page_image(doc, page, width)
        image = cache[page]
        x0, y0, x1, y1 = panel.crop.pixels(image.width(), image.height())
        cropped = image.copy(x0, y0, max(x1 - x0, 1), max(y1 - y0, 1))
        path = (Path(out_dir) / f"{panel.key}.png" if out_dir
                else panel_image_path(panel))
        path.parent.mkdir(parents=True, exist_ok=True)
        if not cropped.save(str(path)):
            raise ExtractionError(f"could not write {path}")
        written.append(path)
    return written
