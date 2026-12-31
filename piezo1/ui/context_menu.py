"""The right-click menu: what to do with the thing under the cursor.

Two rules shape what is in here.

**Nothing is implemented twice.** Every entry drives the same widget or
controller the rest of the interface uses — the Model panel's own combo boxes
for style and colouring, `_highlight` for selection, the Measure panel for
picking. Setting the combo rather than calling `_set_style` directly matters:
otherwise the panel would go on saying "Cartoon" while the model showed
spheres, and the two would drift apart the first time anyone used this menu.

**Opening the menu is not a selection.** A right-click identifies what is under
the cursor so the entries can name it, but changes nothing; dismissing the menu
leaves the model exactly as it was. That is why the viewport has `atom_at`
alongside `_pick_at` — the first answers the question, the second announces it.

The menu is context-sensitive in one direction only: with an atom under the
cursor it gains the entries that act on that residue, and without one it keeps
everything that acts on the view. It is never empty, because a menu that
sometimes does not appear reads as a broken control.
"""

from __future__ import annotations

from PyQt6.QtGui import QAction, QActionGroup
from PyQt6.QtWidgets import QMenu

from .panels.structure_panel import COLOR_LABELS, STYLE_LABELS

__all__ = ["ContextMenuMixin", "build_context_menu"]


def _header(menu: QMenu, text: str) -> None:
    """A non-clickable caption naming what the menu was opened on."""
    action = QAction(text, menu)
    action.setEnabled(False)
    menu.addAction(action)
    menu.addSeparator()


def build_context_menu(win, index: int) -> QMenu:
    """The menu for a right-click on atom ``index`` (-1 for empty space)."""
    menu = QMenu(win)
    menu.setToolTipsVisible(True)

    structure = win.structure
    if structure is not None and 0 <= index < structure.n_atoms:
        _residue_entries(win, menu, index)

    # Grouped rather than listed. A flat menu of a dozen entries makes the
    # reader scan all of them to find the one they want; three named groups
    # let them skip two thirds of it. What was clicked stays at the top,
    # unnested, because that is what the click was about.
    _selection_entries(win, menu.addMenu("Selection"))
    model = menu.addMenu("Whole model")
    _appearance_entries(win, model)
    _ghost_entries(win, model)
    _view_entries(win, menu.addMenu("View"))
    return menu


# --------------------------------------------------------- the clicked atom

def _residue_entries(win, menu: QMenu, index: int) -> None:
    st = win.structure
    residue = int(st.res_seq[index])
    chain = str(st.chain[index])
    name = str(st.res_name[index])
    label = f"{name}{residue}{chain}"

    info = win.annotations.annotate_residue(residue)
    caption = f"{name}{residue} · chain {chain} · {st.atom_name[index]}"
    if info["domain"]:
        caption += f" · {info['domain']}"
    _header(menu, caption)

    act = menu.addAction(f"Select {name}{residue} (chain {chain})")
    act.setToolTip("Mark this residue on the model — the copy you clicked")
    act.triggered.connect(
        lambda: win._highlight([residue], label, chains=[chain]))

    n_chains = len(st.chains)
    act = menu.addAction(f"Select {name}{residue} in all {n_chains} chains")
    act.setToolTip("The same residue number in every protomer, which is what "
                   "an annotation means by a residue")
    act.triggered.connect(lambda: win._highlight([residue], f"{name}{residue}"))

    act = menu.addAction(f"Select the whole of chain {chain}")
    act.setToolTip("Every modelled residue of this protomer")
    act.triggered.connect(lambda: _select_chain(win, chain))

    menu.addSeparator()

    act = menu.addAction("Add to measurement")
    act.setToolTip("Start picking if it is not already on, and use this atom "
                   "as the next point of the measurement")
    act.triggered.connect(lambda: _add_to_measurement(win, index, label))

    act = menu.addAction("Centre the view here")
    act.setToolTip("Move the camera pivot to this residue without reframing")
    act.triggered.connect(lambda: _centre_on(win, residue, chain))

    act = menu.addAction(f"Copy “{label}”")
    act.setToolTip("Put the residue label on the clipboard")
    act.triggered.connect(lambda: _copy(win, label))

    for variant in info["variants"]:
        act = menu.addAction(
            f"Variant here: {variant['label']} ({variant['classification']})")
        act.setEnabled(False)

    menu.addSeparator()


def _select_chain(win, chain: str) -> None:
    st = win.structure
    residues = sorted({int(r) for r in st.res_seq[st.chain == chain]})
    win._highlight(residues, f"chain {chain}", chains=[chain])


def _add_to_measurement(win, index: int, label: str) -> None:
    """Route this atom into the Measure panel, arming it if need be.

    Arming here rather than refusing is the point: this menu is where a user
    who has not found the Measure button ends up, and telling them to go and
    press it first would repeat the problem the menu is meant to solve.
    """
    panel = win.measure_panel
    if not panel.armed:
        panel.arm_button.setChecked(True)
    st = win.structure
    panel.add_pick(int(index), st.xyz[index].astype(float), label)


def _centre_on(win, residue: int, chain: str) -> None:
    st = win.structure
    mask = (st.res_seq == residue) & (st.chain == chain)
    if not mask.any() or win.viewport.scene is None:
        return
    win.viewport.scene.camera.pivot = st.xyz[mask].mean(axis=0)
    win.viewport.update()


def _copy(win, text: str) -> None:
    from PyQt6.QtWidgets import QApplication

    QApplication.clipboard().setText(text)
    win._set_status(f"copied “{text}”")


# ------------------------------------------------------------- the selection

def _selection_entries(win, menu: QMenu) -> None:
    """What can be done with whatever is selected right now."""
    from .residue_paint import STYLES

    menu.setToolTipsVisible(True)
    has = bool(getattr(win, "selected_residues", None))
    groups = getattr(win, "selection_groups", None)

    drawn = menu.addMenu("Drawn as")
    drawn.setToolTipsVisible(True)
    drawn.setEnabled(has and groups is not None)
    style_group = QActionGroup(drawn)
    style_group.setExclusive(True)
    for key, spec in STYLES.items():
        act = drawn.addAction(spec.label)
        act.setCheckable(True)
        act.setChecked(groups is not None and groups.current_style == key)
        act.setToolTip(f"Draw the selected residues as {spec.label.lower()}")
        act.triggered.connect(
            lambda _checked=False, k=key: groups.set_current_style(k))
        style_group.addAction(act)

    act = menu.addAction("Colour…")
    act.setEnabled(has and groups is not None)
    act.setToolTip("Choose the colour of the selected residues")
    act.triggered.connect(lambda: _pick_selection_colour(win))

    menu.addSeparator()
    act = menu.addAction("Keep as a group")
    act.setEnabled(has)
    act.setToolTip("Store this selection under its name, so it stays drawn "
                   "while you select something else")
    act.triggered.connect(win.selection_panel.keep_current)

    # The same keep, but on every protomer. A click lands on one chain and
    # that is usually right for a site; the trimer is C3 symmetric, so a
    # reader showing "the gate" wants all three copies of it.
    act = menu.addAction("Keep as a group, in all chains")
    act.setEnabled(has)
    act.setToolTip("Store this selection and draw it on all three "
                   "protomers, not only the one you clicked")
    act.triggered.connect(win.selection_panel.keep_current_all_chains)

    act = menu.addAction("Clear selection")
    act.setEnabled(has)
    act.setToolTip("Unmark whatever is currently highlighted")
    act.triggered.connect(lambda: win._highlight([], ""))


def _pick_selection_colour(win) -> None:
    from PyQt6.QtGui import QColor
    from PyQt6.QtWidgets import QColorDialog

    groups = win.selection_groups
    chosen = QColorDialog.getColor(QColor.fromRgbF(*groups.current_colour),
                                   win, "Colour for the selection")
    if chosen.isValid():
        groups.set_current_colour(
            (chosen.redF(), chosen.greenF(), chosen.blueF()))


def _ghost_entries(win, menu: QMenu) -> None:
    """Fade everything outside the selection groups."""
    from .menus_flux import OPACITIES

    groups = getattr(win, "selection_groups", None)
    ghost = menu.addMenu("Ghost the rest")
    ghost.setToolTipsVisible(True)
    ghost.setEnabled(groups is not None)
    bucket = QActionGroup(ghost)
    bucket.setExclusive(True)
    for label, value in OPACITIES:
        act = ghost.addAction(label)
        act.setCheckable(True)
        act.setChecked(groups is not None
                       and abs(groups.rest_opacity - value) < 1e-6)
        act.setToolTip("How solid everything outside your selection groups "
                       "is drawn. Below 100% you can see through it to a "
                       "site inside the pore.")
        act.triggered.connect(
            lambda _checked=False, v=value: _set_ghost(win, v))
        bucket.addAction(act)


def _set_ghost(win, value: float) -> None:
    win.selection_groups.set_rest_opacity(value)
    panel = getattr(win, "selection_panel", None)
    if panel is not None:
        panel.ghost_slider.setValue(int(round(value * 100)))


# ------------------------------------------------------------- how it looks

def _appearance_entries(win, menu: QMenu) -> None:
    """Style and colouring, driven through the Model panel's own combos.

    Calling `_set_style` directly would leave the panel showing the old value.
    """
    panel = win.structure_panel

    styles = menu.addMenu("Representation")
    styles.setToolTipsVisible(True)
    group = QActionGroup(styles)
    for i, (text, _style) in enumerate(STYLE_LABELS):
        act = styles.addAction(text)
        act.setCheckable(True)
        act.setChecked(panel.style_combo.currentIndex() == i)
        group.addAction(act)
        act.triggered.connect(
            lambda _checked=False, i=i: panel.style_combo.setCurrentIndex(i))

    colours = menu.addMenu("Colour by")
    colours.setToolTipsVisible(True)
    group = QActionGroup(colours)
    for i, (text, _color) in enumerate(COLOR_LABELS):
        act = colours.addAction(text)
        act.setCheckable(True)
        act.setChecked(panel.color_combo.currentIndex() == i)
        group.addAction(act)
        act.triggered.connect(
            lambda _checked=False, i=i: panel.color_combo.setCurrentIndex(i))
    menu.addSeparator()


# ------------------------------------------------------------- the camera

def _view_entries(win, menu: QMenu) -> None:
    scene = win.viewport.scene

    act = menu.addAction("Reset the view\tR")
    act.setToolTip("Frame the whole model again")
    act.triggered.connect(win._reset_camera)

    act = menu.addAction("Spin\tSpace")
    act.setCheckable(True)
    act.setChecked(bool(win.viewport._spin_speed))
    act.toggled.connect(
        lambda on: win.viewport.set_spin(30.0 if on else 0.0))

    act = menu.addAction("Orthographic projection\tO")
    act.setCheckable(True)
    act.setChecked(bool(scene is not None and scene.camera.orthographic))
    act.setToolTip("No perspective foreshortening — parallel lines stay "
                   "parallel, which is what a measured figure wants")
    act.toggled.connect(lambda on: _set_orthographic(win, on))

    menu.addSeparator()
    _background_entries(win, menu.addMenu("Background"))


def _background_entries(win, menu: QMenu) -> None:
    """The colour behind the structure: a black/white flip, presets, a picker.

    The flip is first and unnested because switching between a dark screen and
    a white page is the one background change made repeatedly, and it is the
    reason this entry exists at all. The presets stay as radio items so the
    menu also says which colour is in force, including a picked one — a
    ``#rrggbb`` key leaves all five unchecked and is named on the picker
    entry instead.
    """
    from .preferences import BACKGROUNDS

    menu.setToolTipsVisible(True)
    current = win.background_key()

    act = menu.addAction("Switch between black and white")
    act.setToolTip("Black for a dark room, white for a figure on a page. "
                   "The depth-cue fog follows the background, so distant "
                   "atoms recede into it rather than into a haze.")
    act.triggered.connect(win._toggle_background_black_white)

    menu.addSeparator()
    group = QActionGroup(menu)
    group.setExclusive(True)
    for key, label, _colour in BACKGROUNDS:
        act = menu.addAction(label)
        act.setCheckable(True)
        act.setChecked(key == current)
        act.triggered.connect(
            lambda _checked=False, k=key: win._set_background(k))
        group.addAction(act)

    menu.addSeparator()
    custom = current.startswith("#")
    act = menu.addAction(f"Other colour… ({current})" if custom
                         else "Other colour…")
    act.setCheckable(True)
    act.setChecked(custom)
    act.setToolTip("Any colour, from the system colour picker")
    act.triggered.connect(lambda: win._choose_background_colour())


def _set_orthographic(win, on: bool) -> None:
    if win.viewport.scene is None:
        return
    win.viewport.scene.camera.orthographic = bool(on)
    win.viewport.update()


# --------------------------------------------------------------- the mixin

class ContextMenuMixin:
    """Shows the right-click menu. Mixed into MainWindow."""

    #: The menu currently on screen. Held as an attribute for two reasons: a
    #: menu shown with ``popup()`` is garbage-collected the moment the last
    #: reference goes, and it is the only way a test can see what was built.
    _context_menu = None

    def _show_context_menu(self, pos, index: int) -> None:
        """Pop the menu up at ``pos``, non-modally.

        ``popup()`` rather than ``exec()`` because ``exec()`` spins its own
        event loop and does not return until the user chooses something — which
        is fine for a person and impossible for a test, so the whole path would
        have gone uncovered.
        """
        if self.structure is None:
            return
        self._context_menu = build_context_menu(self, int(index))
        self._context_menu.popup(self.viewport.mapToGlobal(pos))
