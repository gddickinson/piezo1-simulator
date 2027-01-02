"""Saving and opening a project file from the File menu.

A session hands a colleague the camera and none of what it was pointed at.
This gathers the rest — the measured records, the storyboard, the reader's own
labels and notes — and writes one file they can open.

Two rules it exists to keep, both from :mod:`piezo1.io.project_file`:

**A measurement is a frozen record, never a restored state.** Opening a project
puts the *view* back by replaying the session, exactly as Load session does, and
shows the measured records in a window stamped with the structure and parameter
set each was computed under. It does not write a stored bottleneck radius into
the analysis panel: a number from somebody else's run, displayed as this run's
result, is the exact failure ``io/session.py`` refused to allow in the first
place.

**Nothing half-loads.** A file this build cannot read is refused with a sentence
naming what it is, and the window is left exactly as it was. The load applies
the session only after the whole project has parsed.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from PyQt6.QtWidgets import QDialog, QFileDialog, QMessageBox

from ..config import PROJECT_ROOT
from ..io.project_file import (Measurement, ProjectFile, ProjectFileError,
                               ReaderNote, StoredLabel, WHAT_IS_WHAT,
                               load_project, save_project)

__all__ = ["ProjectController", "collect_measurements",
           "collect_reader_notes", "collect_labels",
           "restore_labels", "GENERATED_SETS"]


def collect_measurements(win) -> list[Measurement]:
    """Every value this application has measured in this session, frozen.

    Each record names the structure and numbering it was computed on and
    whether the parameter registry was at its documented defaults, because a
    number produced under an override is not comparable with the documented
    ones and the record has to carry that with it rather than rely on the
    reader remembering.
    """
    from ..parameters import PARAMETERS

    structure = getattr(win, "structure", None)
    record = getattr(win, "record", None)
    name = record.pdb if record is not None else (
        structure.name if structure is not None else "")
    species = record.numbering_species if record is not None else "human"
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    defaults = not PARAMETERS.modified
    overrides = dict(PARAMETERS.overrides())

    def make(key: str, values: dict) -> Measurement:
        return Measurement(key=key, structure=name, species=species,
                           values=values, parameters_default=defaults,
                           parameter_overrides=overrides, measured_at=stamp)

    out: list[Measurement] = []
    analysis = getattr(win, "analysis", None)
    if analysis is not None and getattr(analysis, "pore", None) is not None:
        out.append(make("pore", {
            "bottleneck_radius_A": float(analysis.pore.bottleneck_radius),
            "bottleneck_z_A": float(analysis.pore.bottleneck_z),
            "lining": [int(r) for r in analysis.pore.bottleneck_lining()[:8]]}))
    if analysis is not None and getattr(analysis, "hydration", None) is not None:
        wetting = analysis.hydration
        if getattr(wetting, "available", False):
            out.append(make("wetting", {"verdict": str(wetting.verdict)}))
    if analysis is not None and getattr(analysis, "pockets", None):
        out.append(make("pockets", {
            "n_pockets": len(analysis.pockets),
            "largest_volume_A3": float(max(p.volume
                                           for p in analysis.pockets))}))
    for key, values in getattr(analysis, "scalars", {}).items():
        out.append(make(key, {"n_residues": len(values)}))
    if getattr(win, "modes", None) is not None:
        out.append(make("modes", {
            "n_modes": int(win.modes.n_modes),
            "first_eigenvalue": float(win.modes.eigenvalues[0])}))
    dome = getattr(getattr(win, "physics_panel", None), "dome_result", None)
    if dome is not None:
        out.append(make("dome", {
            "radius_of_curvature_nm": float(dome.radius_of_curvature) / 10.0}))
    table = getattr(getattr(win, "side_by_side", None), "table", None)
    if table is not None:
        out.append(make("side_by_side", {
            "reference": table.reference, "mobile": table.mobile,
            "fit_mode": table.fit_mode, "rmsd_A": float(table.rmsd),
            "n_common": int(table.n_common),
            "max_displacement_A": float(table.max_displacement)}))
    return out


#: Label sets this application writes itself. They are rebuilt from the
#: model whenever the thing they describe is drawn, so saving them would
#: restore a reader's copy of something the next version may compute
#: differently — and a contact label nobody wrote is not the reader's own.
GENERATED_SETS = ("contacts", "membrane")


def collect_labels(win) -> list[StoredLabel]:
    """The reader's own labels, with the position they put each one in.

    Excludes the generated sets by the same rule as the notes. A label's
    anchor is stored as the residue it names, never as a coordinate: the
    point of the anchor is that the label follows its residue.
    """
    store = getattr(win, "label_store", None)
    if store is None:
        return []
    out: list[StoredLabel] = []
    for group in store.sets():
        if group.name in GENERATED_SETS:
            continue
        for label in group.labels:
            anchor = label.anchor
            out.append(StoredLabel(
                text=label.text, set_name=group.name,
                res_seq=getattr(anchor, "res_seq", None),
                chain=str(getattr(anchor, "chain", "")),
                atom=str(getattr(anchor, "atom", "")),
                xyz=tuple(getattr(anchor, "xyz", ()) or ()),
                offset=(float(label.offset[0]), float(label.offset[1])),
                radial=float(getattr(label, "radial", 0.0)),
                style=label.style, size=int(getattr(label, "size", 12)),
                colour=tuple(label.colour), visible=bool(group.visible)))
    return out


def restore_labels(win, labels) -> int:
    """Put saved labels back in the store, replacing the reader's own sets.

    The generated sets are left alone: they belong to whatever is drawn now,
    not to the file. Returns how many labels were restored.
    """
    from .labels import Label, LabelSet, PointAnchor, ResidueAnchor

    store = getattr(win, "label_store", None)
    if store is None:
        return 0
    for name in list(store.names()):
        if name not in GENERATED_SETS:
            store.clear(name)
    count = 0
    for saved in labels:
        anchor = (ResidueAnchor(int(saved.res_seq), saved.chain, saved.atom)
                  if saved.res_seq is not None
                  else PointAnchor(tuple(saved.xyz)))
        group: LabelSet = store.get(saved.set_name or "My labels")
        group.visible = bool(saved.visible)
        group.labels.append(Label(
            text=saved.text, anchor=anchor, offset=tuple(saved.offset),
            style=saved.style, colour=tuple(saved.colour),
            size=int(saved.size), radial=float(saved.radial)))
        count += 1
    return count


def collect_reader_notes(win) -> list[ReaderNote]:
    """The reader's own labels, read as the notes they are.

    A label anchored to a residue is a sentence the reader wrote about that
    position. Nothing generated by an analysis goes in here: the contact-label
    set is written by the interaction inventory, so it is excluded by name.
    """
    store = getattr(win, "label_store", None)
    if store is None:
        return []
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    notes = []
    for group in store.sets():
        if group.name in GENERATED_SETS:
            continue
        for label in group.labels:
            # `ResidueAnchor.res_seq`; a `PointAnchor` has no residue at all.
            where = getattr(label.anchor, "res_seq", None)
            notes.append(ReaderNote(
                text=label.text,
                about=(f"residue {where}" if where is not None
                       else f"label set {group.name}"),
                written_at=stamp))
    return notes


class ProjectController:
    """File-menu actions for the project file."""

    def __init__(self, window) -> None:
        self.win = window
        self.path: Path | None = None

    # -------------------------------------------------------------- saving

    def gather(self) -> ProjectFile:
        """Assemble the project from the window, without writing anything."""
        board = getattr(getattr(self.win, "storyboard", None), "board", None)
        if self.path is not None:
            title = self.path.stem
        elif self.win.record is not None:
            title = f"{self.win.record.pdb} project"
        else:
            title = "Untitled project"
        project = ProjectFile(
            title=title,
            session=self.win.session._capture(),
            measurements=collect_measurements(self.win),
            notes=collect_reader_notes(self.win),
            labels=collect_labels(self.win))
        if board is not None:
            project.storyboard = board
        return project

    def save(self) -> None:
        if self.win.structure is None:
            self.win._set_status("nothing to save — load a structure first")
            return
        from .project_dialog import ProjectSummaryDialog

        project = self.gather()
        dialog = ProjectSummaryDialog(project, self.win)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            self.win._set_status("project not saved")
            return
        dialog.apply()
        start = str(self.path or (PROJECT_ROOT / "project.piezo1.json"))
        name, _ = QFileDialog.getSaveFileName(
            self.win, "Save project", start, "Project (*.json)")
        if not name:
            return
        try:
            save_project(project, Path(name))
        except Exception as exc:
            QMessageBox.warning(self.win, "Could not save the project",
                                f"{type(exc).__name__}: {exc}")
            return
        self.path = Path(name)
        self.win._set_status(f"project saved to {name} — {project.describe()}")

    # ------------------------------------------------------------- opening

    def open(self) -> None:
        start = str(self.path or PROJECT_ROOT)
        name, _ = QFileDialog.getOpenFileName(
            self.win, "Open project", start, "Project (*.json)")
        if not name:
            return
        self.open_path(Path(name))

    def open_path(self, path: Path) -> bool:
        """Read and apply a project. False when it was refused, untouched."""
        try:
            project = load_project(path)
        except ProjectFileError as exc:
            QMessageBox.warning(self.win, "Could not open that project",
                                str(exc))
            self.win._set_status(f"project not opened — {exc}")
            return False
        self.path = path
        self.apply(project)
        return True

    def apply(self, project: ProjectFile) -> None:
        """Put the view back, load the storyboard, and show the records."""
        self.win.session.apply(project.session)
        board_owner = getattr(self.win, "storyboard", None)
        if board_owner is not None:
            board_owner.board = project.storyboard
            board_owner.path = None
            board_owner._refresh(0)
        restored = restore_labels(self.win, project.labels)
        if restored:
            self.win.refresh_labels()
            panel = getattr(self.win, "label_panel", None)
            if panel is not None:
                panel.refresh()
        self.win._set_status(
            f"project opened — {project.describe()}"
            + (f" · {project.provenance_warning()}"
               if project.provenance_warning() else ""))
        self.show_records(project)

    def show_records(self, project: ProjectFile) -> None:
        """The measured half, as a record stamped with where it came from."""
        from .result_dialog import ResultDialog

        data = {
            "what is what": WHAT_IS_WHAT,
            "measured by this application (frozen records, not recomputed)": [
                {"measurement": m.key, "structure": m.structure,
                 "numbering": m.species, "values": m.values,
                 "parameters at documented defaults": m.parameters_default,
                 "measured at": m.measured_at}
                for m in project.measurements] or ["nothing measured"],
            "written by the reader": {
                "views": [v.describe() for v in project.storyboard.views],
                "notes": [f"{n.about}: {n.text}" for n in project.notes],
                "labels": [
                    f"{x.text} on residue {x.res_seq}"
                    f"{' chain ' + x.chain if x.chain else ''}, placed "
                    f"{int(round(x.offset[0]))} px right and "
                    f"{int(round(-x.offset[1]))} px up"
                    for x in project.labels],
                "files": [f.path for f in project.files]},
        }
        dialog = ResultDialog(
            f"Project: {project.title}", data,
            caveat=("The measured half is a RECORD of what was computed when "
                    "the project was saved, on the structure and parameter set "
                    "each row names. Nothing here was recomputed on opening, "
                    "and nothing here has been applied to the model."),
            parent=self.win,
            structure_name=project.session.structure,
            species=project.session.species)
        dialog.show()
        self._dialog = dialog
