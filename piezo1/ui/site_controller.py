"""What a candidate drug site puts on the 3-D view.

`View -> Pockets` draws what the detector finds at the parameter registry's
defaults. That is a different question from *where is row 3*, and the two are
not index-comparable. The registry's rows come from the stored
benchmark-chosen settings (``cluster_distance`` 1.75, 566 pockets on 7WLT);
the overlay runs at the registry default of 2.0 — the setting that **failed**
the detector benchmark — and shows the top 30, which is `find_pockets`'
``max_pockets`` cap and not the clustering: at 2.0 the detector finds 560
cavities on 7WLT, within six of the calibrated run's 566. So the two differ in
how the spheres are clustered *and* in where the list is truncated, and pocket
3 there is a different object from row 3 here, which is why this module exists
rather than a flag on that one.

Two things reach the screen, and they cost very different amounts:

``mark_row``
    The row's lining residues, highlighted. Free and exact — the numbers are
    already in the result, in the entry's own numbering.
``show_cavity``
    The cavity itself, as the alpha spheres it was detected with. Needs the
    detector re-run at the stored settings, which is minutes, so it runs in a
    worker and only when asked for.

**The caveat is not optional.** A drawn cavity is the most persuasive picture
this application can produce and the easiest to over-read: the evidence
ceiling is geometric, no deposited PIEZO entry resolves a bound small-molecule
modulator, and the shape score did not recover the one proposed site above
chance. Every path that draws anything here writes the ceiling and the row's
own ``not_this`` to the status line.
"""

from __future__ import annotations

import numpy as np
from PyQt6.QtCore import QObject, QThread, pyqtSignal
from .stay_awake import hold as _stay_awake, release as _let_sleep

__all__ = ["DrugSiteController", "SiteWorker", "NAME", "CAVITY_COLOR",
           "LINING_LABEL"]

#: Scene batch prefix, so `clear` can find what it drew.
NAME = "drug_site"

#: One colour, deliberately. `POCKET_COLORS` distinguishes several pockets
#: from each other; here exactly one cavity is drawn at a time and the colour
#: carries no ranking — a graded palette would imply the order means more
#: than it does.
CAVITY_COLOR = (0.95, 0.45, 0.15)

LINING_LABEL = "candidate site"


class SiteWorker(QObject):
    """Runs the site registry, or one cavity's detection, off the GUI thread.

    Its own worker rather than `AnalysisWorker` because that one drives the
    Analysis panel's busy state, and these runs belong to a different panel.
    The discipline that matters is copied rather than the plumbing: every run
    is stamped with the structure it was launched for (see
    `DrugSiteController._stale`), because a worker cannot be interrupted and
    `assess` takes minutes — long enough for the user to load another entry
    and be shown one structure's cavity inside another's.
    """

    finished = pyqtSignal(str, object)
    failed = pyqtSignal(str, str)

    def __init__(self, kind: str, payload: dict) -> None:
        super().__init__()
        self.kind = kind
        self.payload = payload

    def run(self) -> None:
        try:
            self.finished.emit(self.kind, getattr(self, f"_{self.kind}")())
        except Exception as exc:                      # shown in the status bar
            self.failed.emit(self.kind, f"{type(exc).__name__}: {exc}")

    # ------------------------------------------------------------- the runs

    def _sites(self) -> dict:
        """The registry, through the shared `ANALYSES` entry.

        Not `drug_sites.assess` directly: the result window and this panel must
        show the same payload, and `report_sites` is where nan becomes None and
        the `CandidateList` counts are read before anything slices the rows.
        """
        from ..analysis.report import ANALYSES

        return ANALYSES["sites"](self.payload["structure"],
                                 self.payload["species"])

    def _cavity(self) -> dict:
        """The alpha spheres of one pocket, at the settings the rows used."""
        from ..analysis.druggability import chosen_detection_settings
        from ..analysis.pockets import find_pockets

        settings = chosen_detection_settings()
        if settings is None:
            raise RuntimeError(
                "no detection setting recovers the benchmark, so the rows "
                "this would draw do not exist")
        pockets = find_pockets(self.payload["structure"], **settings)
        index = int(self.payload["pocket_index"])
        for pocket in pockets:
            if int(pocket.index) == index:
                return {"pocket": pocket, "settings": settings,
                        "n_detected": len(pockets)}
        raise RuntimeError(
            f"pocket {index} is not in this detection run ({len(pockets)} "
            "pockets); the stored settings may have changed since the rows "
            "were computed")


class DrugSiteController:
    """Owns the drawn candidate site under View -> Candidate drug sites."""

    def __init__(self, window) -> None:
        self.win = window
        #: The `sites` payload, or None before it has been computed.
        self.result: dict | None = None
        #: The row currently selected, as a dict from the payload.
        self.row: dict | None = None
        self._names: list[str] = []
        self._thread: QThread | None = None
        self._worker: SiteWorker | None = None
        self._active = ""
        self._for_structure = None

    # ----------------------------------------------------------------- state

    @property
    def visible(self) -> bool:
        return bool(self._names)

    @property
    def rows(self) -> list:
        return list((self.result or {}).get("candidates") or [])

    def reset(self) -> None:
        """Called by `load_structure`: nothing here describes the new entry."""
        self.clear()
        self.result = None
        self.row = None
        panel = getattr(self.win, "site_panel", None)
        if panel is not None:
            panel.set_rows([], "")

    def clear(self) -> None:
        scene = self.win.viewport.scene
        if scene is not None:
            for name in self._names:
                scene.remove(name)
        self._names = []
        self.win.viewport.update()

    # ------------------------------------------------------------- computing

    def compute(self) -> None:
        """Run the registry for the loaded entry. Minutes, in a worker."""
        if self.win.structure is None:
            self.win._set_status("load a structure first")
            return
        self._start("sites", {"structure": self.win.structure,
                              "species": self._species()})

    def _species(self) -> str:
        from ..core.numbering_check import piezo1_numbering

        return piezo1_numbering(self.win.structure) or "human"

    def _start(self, kind: str, payload: dict) -> None:
        if self._thread is not None:
            self.win._set_status(f"{self._active} already running")
            return
        self._active = kind
        self._for_structure = self.win.structure
        panel = getattr(self.win, "site_panel", None)
        if panel is not None:
            panel.set_busy(True, kind)
        self.win._set_status(
            "ranking candidate sites — about two minutes…" if kind == "sites"
            else "detecting the cavity at the registry's own settings…")

        self._thread = QThread()
        self._worker = SiteWorker(kind, payload)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        _stay_awake(self)             # macOS naps a covered window
        self._thread.start()

    def _stale(self) -> bool:
        """Held by identity: a run belongs to the structure it started on."""
        return self._for_structure is not self.win.structure

    def cleanup(self) -> None:
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
        self._thread = None
        self._worker = None
        self._active = ""
        _let_sleep(self)
        panel = getattr(self.win, "site_panel", None)
        if panel is not None:
            panel.set_busy(False, "")

    def _on_failed(self, kind: str, message: str) -> None:
        self.cleanup()
        self.win._set_status(f"{kind} failed: {message}")

    def _on_finished(self, kind: str, result) -> None:
        stale = self._stale()
        self.cleanup()
        if stale:
            # The entry changed while this ran. Dropping it is the whole point
            # of the stamp: the alternative is one entry's cavity drawn in
            # another's lumen, which looks exactly like a correct picture.
            self.win._set_status(
                f"discarded a {kind} result for a structure no longer loaded")
            return
        if kind == "sites":
            self.result = result
            panel = getattr(self.win, "site_panel", None)
            if panel is not None:
                panel.set_rows(self.rows, self.summary())
            self.win._set_status(self.summary())
        else:
            self._draw_cavity(result)

    # -------------------------------------------------------------- drawing

    def mark_row(self, row: dict | None) -> None:
        """Highlight the row's lining residues. Free: they are in the result."""
        self.row = row
        if not row:
            return
        residues = [int(r) for r in row.get("residues") or []]
        if not residues:
            self.win._set_status(
                f"row {row.get('rank')} carries no lining residues to mark")
            return
        self.win._highlight(residues, f"{LINING_LABEL} {row.get('rank')}")
        self.win._set_status(self.row_status(row))

    def show_cavity(self, row: dict | None = None) -> None:
        """Draw the cavity itself, re-detected at the registry's settings."""
        row = row or self.row
        if not row:
            self.win._set_status("select a candidate row first")
            return
        if self.win.structure is None or self.win.viewport.scene is None:
            self.win._set_status("load a structure first")
            return
        self.row = row
        self._start("cavity", {"structure": self.win.structure,
                               "pocket_index": row["pocket_index"]})

    def _draw_cavity(self, result: dict) -> None:
        self.clear()
        scene = self.win.viewport.scene
        if scene is None:
            return
        pocket = result["pocket"]
        centers = np.asarray(pocket.centers, dtype=np.float32)
        radii = np.asarray(pocket.radii, dtype=np.float32)
        colour = np.tile(np.array(CAVITY_COLOR, np.float32), (len(centers), 1))
        name = f"{NAME}:{pocket.index}"
        batch = scene.spheres(name)
        batch.upload(centers, radii, colour)
        self._names.append(name)
        self.win.viewport.update()
        self.win._set_status(self.cavity_status(result))

    # ------------------------------------------------- the other two asks

    def show_state(self, entry: str) -> None:
        """Draw another gating state beside this one.

        The four keys of ``state_volumes_A3`` are deposited entry ids, so this
        is the ordinary companion path rather than anything new: the analyses
        keep running on the primary, which the companion machinery says on
        every add.
        """
        if not entry:
            return
        try:
            self.win.add_companion(entry)
        except Exception as exc:                      # not downloaded, usually
            self.win._set_status(f"could not draw {entry}: {exc}")
            return
        volume = (self.row or {}).get("state_volumes_A3", {}).get(entry)
        reading = ("unavailable in this state" if volume is None
                   else "absent in this state" if volume == 0
                   else f"{volume:.0f} Å³ in this state")
        self.win._set_status(
            f"{entry} drawn beside the loaded entry; row "
            f"{(self.row or {}).get('rank', '?')} is {reading}. A volume "
            f"that differs between states is a difference in the detector's "
            f"output, not a demonstrated conformational change: resolution "
            f"and modelled extent differ between these entries too.")

    def show_annotation(self, name: str) -> None:
        """Highlight the curated group a row overlaps, so it can be judged.

        Overlap is a pointer, never evidence. A resolved lipid contacts much
        of the transmembrane region, so `lipid:` entries are named rather than
        drawn as a curated group — they are not one.
        """
        if not name:
            return
        if name.startswith("lipid:"):
            self.win._set_status(
                f"{name} is a resolved-lipid contact, not a curated group. "
                "Lipids contact much of the transmembrane region, so this "
                "overlap is generous and says nothing about a site; the "
                "ligand display shows where that lipid actually sits.")
            return
        from .model_actions import highlight_residues

        residues, label = highlight_residues(self.win, f"site:{name}")
        if not residues:
            self.win._set_status(f"{name} cannot be marked here: {label}")
            return
        self.win._highlight(residues, label)
        self.win._set_status(
            f"{label}: {len(residues)} curated residues. Shared lining "
            f"residues say this row sits near the group, not that the group "
            f"is the site. {self.CEILING}")

    # ------------------------------------------------------------- reporting

    def summary(self) -> str:
        """The counts a reader needs before the rows mean anything."""
        res = self.result or {}
        if not res:
            return "no candidate sites computed yet"
        if res.get("error"):
            # A refusal is a reported result, not a failure to report.
            return f"candidate sites refused: {res['error']}"
        # `summary()` is the CandidateList's own sentence, carrying the counts
        # read before anything sliced the rows. Not rebuilt here: two sentences
        # saying the same thing is two places for it to go wrong.
        return f"{res.get('summary', '')} Evidence ceiling: {self.CEILING}"

    def row_status(self, row: dict) -> str:
        return (f"row {row.get('rank')} (pocket {row.get('pocket_index')}), "
                f"{len(row.get('residues') or [])} lining residues in "
                f"{row.get('numbering', '?')} numbering. "
                f"{self.CEILING} {row.get('not_this', '')}").strip()

    #: Said on every draw. Not a preference.
    CEILING = ("Geometric evidence only: no deposited PIEZO structure "
               "resolves a bound small-molecule modulator, and the shape "
               "score did not recover the one proposed site above chance.")

    def cavity_status(self, result: dict) -> str:
        pocket = result["pocket"]
        row = self.row or {}
        settings = result.get("settings") or {}
        return (f"cavity for row {row.get('rank', '?')} (pocket "
                f"{pocket.index}): {len(pocket.centers)} alpha spheres, union "
                f"volume {float(pocket.volume):.0f} Å³ — summing the spheres "
                f"overcounts it several fold. Detected at the stored "
                f"benchmark-chosen settings "
                f"({', '.join(f'{k}={v:g}' for k, v in sorted(settings.items()))}), "
                f"not the registry defaults, so this is the same run the row "
                f"came from. {self.CEILING} {row.get('not_this', '')}").strip()
