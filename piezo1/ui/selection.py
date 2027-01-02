"""What is selected, and what a click in the viewport does with it.

Split out of `main_window.py` when it reached the project's 500-line limit, at
the seam a user complaint had just exposed: selection, camera focus and
click-to-measure are one concern, and the window shell around them is another.

The design decision worth keeping in view is that **picking is armed**. A click
in the viewport means "tell me about this residue", and a measurement tool that
silently consumed those clicks would break inspection — so measuring is a mode
you enter. The cost is discoverability, which is paid for here in two ways: a
click always marks what it hit (before this, a click changed only the status
bar, so there was no way to tell it had registered), and the first few unarmed
clicks say where the measuring tool lives.
"""

from __future__ import annotations

import numpy as np

__all__ = ["SelectionMixin", "PICK_HINTS"]

#: How many times an unarmed click says where the measuring tool lives. The
#: status bar's job is to identify the residue clicked, so a permanent nag
#: would crowd out the thing the user asked for; but silence is what left the
#: Measure panel undiscoverable, so it is said a few times and then dropped.
PICK_HINTS = 3


def _adds_to_selection(modifiers) -> bool:
    """Whether this click adds to the selection instead of replacing it.

    Ctrl, Shift and Meta all count. On macOS Qt reports the Command key as
    ControlModifier and the physical Control key as MetaModifier, so honouring
    only one of them would ignore the key the user was actually told to hold.
    """
    from PyQt6.QtCore import Qt

    if modifiers is None:
        return False
    return bool(modifiers & (Qt.KeyboardModifier.ControlModifier
                             | Qt.KeyboardModifier.ShiftModifier
                             | Qt.KeyboardModifier.MetaModifier))


class SelectionMixin:
    """Highlighting, camera focus and the pick-to-measure path."""

    # ------------------------------------------------------------ highlight

    def _highlight(self, residues, label: str, chains=None) -> None:
        """Mark residues on the model. ``chains`` restricts it to some of them.

        Annotations select a residue *number*, which in a homotrimer means all
        three copies — that is what a user asking for "the gate" wants. A click
        means one specific copy, the one under the cursor, so it passes the
        chain it landed on.
        """
        if self.view is None or self.structure is None:
            return
        self.selected_residues = [int(r) for r in (residues or [])]
        self.selection_label = label
        #: The protomers this selection covers, or None for all of them.
        #: Kept so that keeping the selection as a group preserves it: a click
        #: means one copy of a residue, and a group made from that click must
        #: not quietly spread to the other two.
        self.selection_chains = tuple(chains) if chains else None
        panel = getattr(self, "selection_panel", None)
        if panel is not None:
            panel.refresh_live()
        st = self.structure
        if not residues:
            self.view.highlight = None
        else:
            self.view.highlight = np.isin(
                st.res_seq, np.asarray(list(residues), dtype=np.int32))
            if chains is not None:
                self.view.highlight &= np.isin(st.chain, list(chains))
        # The selection is drawn on top of whatever representation is active,
        # by the same painter that draws a kept group — which writes two
        # batches, so both go when the selection does.
        for suffix in ("atoms", "bonds"):
            self.viewport.scene.remove(f"{self.view.name}:selection:{suffix}")
        # One current selection at a time: marking a residue on the primary
        # structure replaces any marked feature atom, and vice versa.
        self.viewport.scene.remove("feature:selection")
        if residues:
            mask = self.view.highlight
            n = int(mask.sum())
            if n:
                self._paint_selection(mask)
                asked = {int(r) for r in residues}
                there = len(asked & set(st.res_seq[mask].tolist()))
                part = (f" · {there} of its {len(asked)} residues are modelled "
                        f"here" if there < len(asked) else "")
                self._set_status(f"{label}: {n} atoms highlighted{part}")
            else:
                self._set_status(f"{label}: no atoms — residues not modelled "
                                 f"in {self.record.pdb if self.record else '?'}")
        self.viewport.update()
        # Every path that selects anything — a click, an annotation row, a
        # domain button, a tutorial step, a Find result — arrives here, which
        # is why the undo stack is fed from this one line rather than from
        # each of them.
        undo = getattr(self, "undo", None)
        if undo is not None:
            undo.record(f"selecting {label}" if label and residues
                        else "clearing the selection")

    def _extend_selection(self, residue: int, chain: str) -> None:
        """Add this residue to the selection, or take it out if it is in it.

        Toggling rather than only adding, because the same gesture has to
        undo a mistake: a user who ctrl-clicks one residue too many should be
        able to ctrl-click it again rather than start the selection over.

        A multi-residue selection keeps the chains of every click, so two
        clicks on two protomers select both copies and nothing else.
        """
        residues = list(getattr(self, "selected_residues", []) or [])
        chains = list(getattr(self, "selection_chains", None) or [])
        if residue in residues:
            residues.remove(residue)
        else:
            residues.append(residue)
            if chain not in chains:
                chains.append(chain)
        if not residues:
            self._highlight([], "")
            return
        label = (f"{len(residues)} residues"
                 if len(residues) > 1 else f"residue {residues[0]}")
        self._highlight(residues, label, chains=chains or None)

    def _paint_selection(self, mask) -> None:
        """Draw the live selection in the style and colour currently chosen.

        Gold spheres until somebody changes it — the colour that said
        "annotation, not structure" before selections could be styled at all.
        It goes through the same painter as a kept group, so a selection looks
        the same before and after it is given a name.
        """
        from .residue_paint import paint_residues

        groups = getattr(self, "selection_groups", None)
        style = groups.current_style if groups else "spheres"
        colour = groups.current_colour if groups else (1.0, 0.83, 0.2)
        paint_residues(self.viewport.scene, self.structure, mask,
                       name=f"{self.view.name}:selection",
                       style=style, colour=colour)

    def _redraw_selection(self) -> None:
        """Repaint the live selection after its style or colour changed."""
        if self.view is None or self.structure is None:
            return
        mask = getattr(self.view, "highlight", None)
        if mask is None or not mask.any():
            return
        self._paint_selection(mask)
        self.viewport.update()

    def mark_imported_positions(self, source: str) -> None:
        """Mark a set of positions the **census** recorded, not this project.

        A curated site is in the Annotation panel, where it belongs — these are
        somebody else's result, recorded in human numbering, and they get their
        own entry point so nothing suggests they were measured here. The
        conversion into the loaded entry's numbering, and the refusal when it
        cannot be made, are in :func:`piezo1.ui.model_actions.highlight_residues`.
        """
        from .model_actions import highlight_residues

        residues, label = highlight_residues(self, source)
        if not residues:
            self._set_status(label)
            return
        self._highlight(residues, label)
        self._focus_residues(residues)
        self._set_status(
            f"marked {len(residues)} {'residue' if len(residues) == 1 else 'residues'}"
            f" — {label}. These positions are the piezo_genes census's, not "
            f"measured here; what is under the marker is this entry's own "
            f"residue at that position.")

    def _focus_residues(self, residues) -> None:
        """Move the camera to a selection, if the user has asked for that."""
        mode = self.focus_mode()
        if (mode == "none" or self.structure is None
                or self.viewport.scene is None or not residues):
            return
        mask = np.isin(self.structure.res_seq,
                       np.asarray(list(residues), dtype=np.int32))
        if not mask.any():
            return
        camera = self.viewport.scene.camera
        if mode == "frame":
            # Keep the orientation the user has set; only the pivot and the
            # distance change. Reframing rotation as well would throw away the
            # view they had chosen, which is the complaint this option exists
            # to answer.
            camera.frame(self.structure.xyz[mask])
        else:
            camera.pivot = self.structure.xyz[mask].mean(axis=0)
        self.viewport.update()

    def _set_measure_mode(self, on: bool) -> None:
        self.viewport.measure_mode = on
        self._refresh_measurements()
        self._set_status("measure mode: click atoms to pick" if on
                         else "measure mode off")

    def _known_structure_ids(self) -> set:
        """Every PDB entry this application catalogues.

        The reader's guard against an invented PDB ID is only as good as
        this list, so it comes from the registry rather than a constant.
        """
        return {str(record.pdb).upper() for record in self.registry}

    def _structure_by_id(self, pdb: str):
        """Load a catalogued entry, or ``None`` when it is not downloaded.

        Returning None matters: the verifier treats an entry it cannot
        open as one whose residues it cannot check, and drops the figure
        rather than accepting the numbers on trust.
        """
        from ..core.structure import Structure

        record = self.registry.get(str(pdb).upper())
        if record is None or not record.available:
            return None
        try:
            return Structure.from_file(record.path)
        except Exception:
            return None

    def _assistant_backend(self):
        """The backend the reader chose in Ask Claude, or None.

        Reusing that choice means a key entered once is not asked for
        again, and the reader's route (CLI or API) is honoured here too.
        """
        window = getattr(self, "_assistant_window", None)
        if window is None:
            try:
                self._show_assistant()
            except Exception:
                return None
            window = getattr(self, "_assistant_window", None)
        if window is None:
            return None
        try:
            return window.backend
        except Exception:
            return None

    def _show_paper_library(self) -> None:
        """Open the drop-a-paper window, keeping one instance."""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout

        from ..papers.library import Library
        from .panels.paper_drop_panel import PaperDropPanel

        if getattr(self, "_paper_library_window", None) is None:
            window = QDialog(self)
            window.setWindowTitle("Read a paper of your own")
            window.resize(620, 760)
            layout = QVBoxLayout(window)
            window.panel = PaperDropPanel(
                library=Library(),
                backend_for=self._assistant_backend,
                known_ids=self._known_structure_ids,
                structure_for=self._structure_by_id)
            layout.addWidget(window.panel)
            self._paper_library_window = window
        self._paper_library_window.show()
        self._paper_library_window.raise_()

    def _show_paper_view(self) -> None:
        """Open the figure chooser, keeping one instance."""
        from .paper_view import PaperViewDialog

        if getattr(self, "_paper_view_dialog", None) is None:
            self._paper_view_dialog = PaperViewDialog(self)
        self._paper_view_dialog.show()
        self._paper_view_dialog.raise_()

    def _show_panel_compare(self, panel_key: str = "") -> None:
        """Open the side-by-side comparison, keeping one instance.

        `panel_key` opens it on one catalogued panel and sets the viewer
        up for it — how the paper window hands over the figure the reader
        is looking at.
        """
        from .panel_compare import PanelCompareDialog

        if getattr(self, "_panel_compare_window", None) is None:
            self._panel_compare_window = PanelCompareDialog(self)
        window = self._panel_compare_window
        window.show()
        window.raise_()
        # A menu action passes its checked state as the first argument, so
        # the key is only a key when it is a string.
        panel_key = panel_key if isinstance(panel_key, str) else ""
        if panel_key:
            window.show_panel(panel_key)
        else:
            window.refresh_live()

    def _save_view_image(self) -> None:
        """Ask where to put it, then write it at twice screen resolution."""
        from PyQt6.QtWidgets import QFileDialog

        path, _ = QFileDialog.getSaveFileName(
            self, "Save the view as an image", "piezo1-view.png",
            "PNG image (*.png)")
        if not path:
            return
        ok = self.save_view_image(path, scale=2)
        self._set_status(f"Saved {path}" if ok
                         else f"Could not write {path}")

    def open_density_map(self) -> None:
        """Ask for a map file and hand it to the density controller."""
        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getOpenFileName(
            self, "Open a density map", "",
            "Density maps (*.mrc *.map *.ccp4);;All files (*)")
        if not path:
            return
        if self.density.load(path):
            self.density.show(True)

    def save_view_image(self, path: str, scale: int = 1) -> bool:
        """Write the viewport to an image file; True when it was written.

        ``viewport.grab()`` rather than a framebuffer read, because the
        labels, the scale bar and the colour key are child widgets
        painted over the GL surface: a framebuffer read would drop every
        one of them.
        """
        from PyQt6.QtCore import Qt

        pixmap = self.viewport.grab()
        scale = max(1, int(scale))
        if scale > 1:
            pixmap = pixmap.scaled(
                pixmap.width() * scale, pixmap.height() * scale,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation)
        return bool(pixmap.save(path))

    def refresh_labels(self) -> None:
        """Redraw the anchored labels against the structure now loaded.

        Called when a label changes and when a structure is loaded: an
        anchor the new entry has no residue for is dropped, not drawn at
        the origin.
        """
        store = getattr(self, "label_store", None)
        if store is None:
            return
        self.viewport.set_overlay_annotations(
            store.drawn(getattr(self, "structure", None)))
        self.viewport.update()

    def _refresh_measurements(self) -> None:
        """Push labels and picked-atom markers into the viewport."""
        if self.viewport.scene is None or self.structure is None:
            return
        self.viewport.set_overlay_labels(self.measure_panel.overlay_labels())
        self.viewport.set_overlay_lines(self.measure_panel.overlay_lines())
        name = "measure:picks"
        self.viewport.scene.remove(name)
        picked = self.measure_panel.highlighted_atoms()
        if picked:
            idx = np.asarray(sorted(set(picked)), dtype=int)
            idx = idx[idx < self.structure.n_atoms]
            if len(idx):
                batch = self.viewport.scene.spheres(name)
                batch.upload(self.structure.xyz[idx],
                             self.structure.vdw_radii()[idx] * 1.15,
                             np.tile(np.array([0.47, 0.78, 1.0], np.float32),
                                     (len(idx), 1)),
                             np.ones(len(idx), np.float32))
        self.viewport.update()

    def _on_pick(self, index: int, modifiers=None) -> None:
        if index < 0 or self.structure is None:
            self._set_status("nothing under the cursor")
            return
        st = self.structure
        if self.measure_panel.armed:
            label = (f"{st.res_name[index]}{int(st.res_seq[index])}"
                     f"{st.chain[index]}.{st.atom_name[index]}")
            self.measure_panel.add_pick(int(index), st.xyz[index].astype(float),
                                        label)
            return
        res = int(st.res_seq[index])
        chain = str(st.chain[index])
        bits = [f"{st.res_name[index]}{res} chain {chain} "
                f"atom {st.atom_name[index]}"]
        if st.hetero[index]:
            # The curated domains, sites and variants are protein annotation,
            # looked up by residue number. A lipid's author-assigned number can
            # land inside the protein's range, so looking it up would confidently
            # name a domain the lipid is not part of.
            bits.append("HETATM — a resolved ligand, lipid, glycan or ion; "
                        "modelled density, not a docked pose")
        else:
            info = self.annotations.annotate_residue(res)
            if info["domain"]:
                bits.append(f"domain: {info['domain']}")
            if info["groups"]:
                bits.append("sites: " + ", ".join(info["groups"]))
            for v in info["variants"]:
                bits.append(f"variant {v['label']} ({v['classification']})")

        # Mark it on the model. Without this a click changed only the status
        # bar, so there was no way to tell which atom had been hit — or that
        # the click had registered at all.
        if _adds_to_selection(modifiers):
            self._extend_selection(res, chain)
        else:
            self._highlight([res], f"{st.res_name[index]}{res}{chain}",
                            chains=[chain])
        self._pick_hints += 1
        if not self.measure_panel.armed and self._pick_hints <= PICK_HINTS:
            bits.append("to measure, press Start picking in [[Measure ▸ Distances and angles]]")
        self._set_status("   ·   ".join(bits))

    # -------------------------------------------------------- feature picks

    #: Marker drawn on a picked feature atom, Angstrom. Fixed rather than van
    #: der Waals because a feature source is bare coordinates — the tag's
    #: sphere centre has no element to look a radius up by.
    FEATURE_MARK_RADIUS = 2.0

    def _feature_registry(self) -> dict:
        # Lazy, so the mixin needs nothing from __init__.
        if not hasattr(self, "_pick_feature_map"):
            self._pick_feature_map: dict = {}
        return self._pick_feature_map

    def register_pick_feature(self, name: str, coords, describe) -> None:
        """Make a drawn feature's atoms answer clicks like the model's do.

        ``describe(index) -> str`` must say **what the thing is**, not only
        which atom — a modelled tag, an extra structure, a predicted residue —
        because the click's whole job is identification, and a feature
        identified as if it were the loaded structure would be the confident
        wrong answer this project spends most of its guards on.
        """
        coords = np.asarray(coords, np.float64).reshape(-1, 3)
        self._feature_registry()[name] = (coords, describe)
        self.viewport.set_feature_pick_source(name, coords)

    def unregister_pick_feature(self, name: str) -> None:
        """Drop a feature's atoms from picking; safe to call when absent."""
        self._feature_registry().pop(name, None)
        self.viewport.set_feature_pick_source(name, None)
        scene = self.viewport.scene
        if scene is not None:
            # Its marker may be the current selection; a marker outliving the
            # thing it marked would float in empty space.
            scene.remove("feature:selection")

    def _on_feature_pick(self, name: str, index: int) -> None:
        entry = self._feature_registry().get(name)
        if entry is None:
            return
        coords, describe = entry
        if not (0 <= index < len(coords)):
            return
        text = str(describe(int(index)))
        if self.measure_panel.armed:
            # Refuse out loud rather than swallow the click: measurements are
            # atom indices into the primary structure, and a distance to a
            # modelled position would be a measurement of a guess.
            self._set_status("measurements are taken on the primary structure"
                             f"   ·   this click hit {text}")
            return
        # Mark it, exactly as a primary click marks its residue — replacing
        # the previous selection, whichever kind it was.
        self._highlight([], "")
        scene = self.viewport.scene
        if scene is not None:
            batch = scene.spheres("feature:selection")
            batch.upload(coords[[index]].astype(np.float32),
                         np.full(1, self.FEATURE_MARK_RADIUS, np.float32),
                         np.array([[1.0, 0.83, 0.2]], np.float32),
                         np.ones(1, np.float32))
        self._set_status(text)
        self.viewport.update()
