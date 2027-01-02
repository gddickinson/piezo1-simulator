"""Fetching any PDB entry by its code, from inside the window.

Until this existed the viewer could show the 31 entries the catalogue ships and
any file already on the disk, and nothing else: a reader holding a code — a new
PIEZO entry, a structure of their own group's, anything they are reading about —
had to find the RCSB in a browser, download an mmCIF and open it by hand. The
downloader itself was already here (:func:`piezo1.io.fetch.fetch_pdb`, with the
content check that refuses a CDN error page stored as a structure); what was
missing was a way to ask for one.

What arrives is **not** treated as a catalogued PIEZO entry. It goes through
:meth:`~piezo1.ui.alignment.AlignmentMixin.show_opened_structure`, so its
numbering is measured off its own residue names and a file that is not a PIEZO
this project holds annotation for is drawn with the annotation refused rather
than read at PIEZO1's positions. Fetching 1UBQ therefore shows ubiquitin with
every annotation off, which is the honest answer.

The download runs on a worker thread. A structure file is 1-20 MB and the RCSB
is not always quick; inline, the window stopped repainting and macOS offered to
force-quit it.
"""

from __future__ import annotations

import re

from PyQt6.QtCore import QObject, QThread, pyqtSignal
from PyQt6.QtWidgets import QInputDialog, QMessageBox

from ..config import STRUCTURE_DIR
from ..core.structure import Structure
from ..io.fetch import fetch_pdb
from .stay_awake import hold as _stay_awake, release as _let_sleep

__all__ = ["FetchEntryMixin", "valid_code"]

#: A PDB identifier: four characters, the first a digit. The extended
#: eight-character form (``pdb_0000XXXX``) is accepted and reduced, because the
#: RCSB's own files are still served under the short code.
_CODE = re.compile(r"^(?:pdb_0000)?([0-9][A-Za-z0-9]{3})$")


def valid_code(text: str) -> str:
    """The four-character code ``text`` names, upper case, or ``""``."""
    match = _CODE.match(text.strip())
    return match.group(1).upper() if match else ""


class _FetchWorker(QObject):
    """One download, off the GUI thread."""

    done = pyqtSignal(str, object, str)     # code, FetchResult|None, error

    def __init__(self, code: str) -> None:
        super().__init__()
        self.code = code

    def run(self) -> None:
        try:
            self.done.emit(self.code, fetch_pdb(self.code), "")
        except Exception as exc:              # reported in the status bar
            self.done.emit(self.code, None, f"{type(exc).__name__}: {exc}")


class FetchEntryMixin:
    """Ask for a PDB code, download it, and show what arrives."""

    def fetch_entry_from_pdb(self) -> None:
        """Ask for a code and fetch it."""
        code, chosen = QInputDialog.getText(
            self, "Fetch a structure from the PDB",
            "Four-character PDB entry code, for example 8YEZ:")
        if not chosen:
            return
        wanted = valid_code(code)
        if not wanted:
            QMessageBox.warning(
                self, "Not a PDB code",
                f"“{code.strip()}” is not a PDB entry code. A code is four "
                f"characters beginning with a digit, such as 8YEZ or 6B3R.")
            return
        self.fetch_entry(wanted)

    def fetch_entry(self, code: str) -> bool:
        """Download ``code`` and display it. False when one is already running.

        Separate from the dialog so the whole path can be driven in a test,
        which is the same split `show_opened_structure` is made along.
        """
        if getattr(self, "_fetch_thread", None) is not None:
            self._set_status(f"still fetching {self._fetch_code} — one at a "
                             f"time, so the two cannot arrive out of order")
            return False
        self._fetch_code = code
        existing = STRUCTURE_DIR / f"{code}.cif"
        if existing.exists() and existing.stat().st_size > 0:
            self._set_status(f"{code} is already on this machine — opening "
                             f"the copy in {STRUCTURE_DIR}")
            self._show_fetched(code, existing)
            return True
        self._set_status(f"fetching {code} from the RCSB — the window stays "
                         f"usable…")
        self._fetch_thread = QThread()
        self._fetch_worker = _FetchWorker(code)
        self._fetch_worker.moveToThread(self._fetch_thread)
        self._fetch_thread.started.connect(self._fetch_worker.run)
        self._fetch_worker.done.connect(self._fetch_finished)
        _stay_awake(self)             # macOS naps a covered window
        self._fetch_thread.start()
        return True

    def _fetch_finished(self, code: str, result, error: str) -> None:
        thread = getattr(self, "_fetch_thread", None)
        if thread is not None:
            thread.quit()
            thread.wait()
        self._fetch_thread = None
        self._fetch_worker = None
        _let_sleep(self)
        if error or result is None:
            self._set_status(f"{code} could not be fetched: "
                             f"{error or 'no answer from the RCSB'}")
            return
        if result.error:
            # The content check refused it. Say what it refused rather than
            # "failed": a 127-byte error page stored as a structure is the
            # failure mode this project has already had twice.
            self._set_status(f"{code} was refused: {result.error}")
            return
        self._show_fetched(code, result.path, result.size)

    def _show_fetched(self, code: str, path, size: int = 0) -> None:
        """Read the downloaded file and put it on screen."""
        try:
            structure = Structure.from_file(path)
        except Exception as exc:
            QMessageBox.warning(self, "Fetched, but unreadable",
                                f"{path}\n\n{exc}")
            return
        self.show_opened_structure(structure)
        if size:
            self._set_status(f"{self.status_label.text()} · fetched "
                             f"{size / 1e6:.1f} MB from the RCSB")
