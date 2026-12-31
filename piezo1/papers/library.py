"""Machine-read papers, kept on the reader's own machine.

Under :data:`piezo1.config.DATA_DIR`, which is gitignored: this
repository must not accumulate anyone's papers. The PDF itself is never
copied in — only what was read out of it, what was dropped in
verification, and where the file was, so the reader can find it again.
"""

from __future__ import annotations

import json
import re
from hashlib import blake2b
from pathlib import Path

from ..config import DATA_DIR
from .reader import MachineReadPaper

__all__ = ["Library", "LIBRARY_DIR"]

#: Where a machine-read library lives unless one is given.
LIBRARY_DIR = DATA_DIR / "paper_library"

_SLUG = re.compile(r"[^a-z0-9]+")


def _slug(text: str) -> str:
    return _SLUG.sub("-", text.lower()).strip("-")[:60] or "untitled"


class Library:
    """Papers a model has read, one JSON file each."""

    def __init__(self, root: Path | str | None = None) -> None:
        self.root = Path(root) if root is not None else LIBRARY_DIR

    # ------------------------------------------------------------- writing

    def add(self, paper: MachineReadPaper) -> str:
        """Store it and return its key.

        The key carries a hash of the title *and* the DOI and source
        path, so two readings of different papers with the same title do
        not overwrite each other.
        """
        self.root.mkdir(parents=True, exist_ok=True)
        stamp = blake2b(
            f"{paper.title}|{paper.doi_as_read}|{paper.source_path}".encode(),
            digest_size=4).hexdigest()
        key = f"{_slug(paper.title)}-{stamp}"
        (self.root / f"{key}.json").write_text(
            json.dumps(self._as_dict(paper), indent=2), encoding="utf-8")
        return key

    def remove(self, key: str) -> None:
        path = self.root / f"{key}.json"
        if path.exists():
            path.unlink()

    # ------------------------------------------------------------- reading

    def papers(self) -> list[MachineReadPaper]:
        """Everything readable in the library, newest name order.

        A file that will not parse is skipped rather than fatal: one bad
        entry must not cost the reader the rest of their library.
        """
        if not self.root.exists():
            return []
        out = []
        for path in sorted(self.root.glob("*.json")):
            paper = self._load(path)
            if paper is not None:
                out.append(paper)
        return out

    def get(self, key: str) -> MachineReadPaper:
        paper = self._load(self.root / f"{key}.json")
        if paper is None:
            raise KeyError(key)
        return paper

    def entries(self) -> list[tuple[str, MachineReadPaper]]:
        """Each readable paper with its own key.

        ``papers()`` skips a file that will not parse and ``keys()`` does
        not, so a caller that indexes one by the other's row number
        deletes the wrong paper. This is the pairing to index.
        """
        if not self.root.exists():
            return []
        out = []
        for path in sorted(self.root.glob("*.json")):
            paper = self._load(path)
            if paper is not None:
                out.append((path.stem, paper))
        return out

    def keys(self) -> list[str]:
        if not self.root.exists():
            return []
        return [p.stem for p in sorted(self.root.glob("*.json"))]

    # -------------------------------------------------------------- pieces

    @staticmethod
    def _as_dict(paper: MachineReadPaper) -> dict:
        return {"title": paper.title,
                # Stored under a name that says it was read, not
                # resolved: nothing here checks a DOI against a registry.
                "doi_as_read": paper.doi_as_read,
                "doi_verified": False,
                "figures": paper.figures, "dropped": paper.dropped,
                "source_text_chars": paper.source_text_chars,
                "source_path": paper.source_path,
                "status": paper.status}

    @staticmethod
    def _load(path: Path) -> MachineReadPaper | None:
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
        if not isinstance(data, dict):
            return None
        return MachineReadPaper(
            title=data.get("title", "Untitled"),
            doi_as_read=data.get("doi_as_read", ""),
            # Never trusted from the file, for the same reason status is
            # not: nothing in this application resolves a DOI, so nothing
            # may read one back as resolved.
            doi_verified=False,
            figures=data.get("figures", []),
            dropped=data.get("dropped", []),
            source_text_chars=int(data.get("source_text_chars", 0)),
            source_path=data.get("source_path", ""),
            # Never promoted on the way back in, whatever the file says.
            status="machine_read")
