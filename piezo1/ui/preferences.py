"""Remembered settings and the menu actions that change them.

A mixin rather than a separate object because every one of these is a small
piece of window behaviour that the menus call directly; routing them through a
controller would add a layer without removing a dependency. Split out of
`main_window.py` to keep it under the project's 500-line limit.

Everything persists through ``QSettings``, so the application reopens the way it
was left — including, deliberately, the panel layout, which is the setting a
user is most likely to have spent time arranging.
"""

from __future__ import annotations

import json
import re

from PyQt6.QtWidgets import QTabWidget

from .help_dialog import HelpDialog, open_document
from .theme import tone

__all__ = ["PreferencesMixin", "BACKGROUNDS", "background_rgba",
           "background_hex", "is_background_key"]

#: Viewport background choices, as (key, label, RGBA). The default is the
#: RenderSettings default, asserted below rather than assumed: two copies of
#: one colour drift, and a "default" that silently differed from a fresh
#: start would make the option lie. These are the named steps — dark room
#: versus manuscript figure — and any other colour is carried as a
#: ``#rrggbb`` key instead, so one stored string covers both cases and a
#: session file round-trips a picked colour without a second field.
BACKGROUNDS = (
    ("midnight", "Midnight (default)", (0.055, 0.063, 0.086, 1.0)),
    ("black", "Black", (0.0, 0.0, 0.0, 1.0)),
    ("slate", "Dark grey", (0.16, 0.17, 0.20, 1.0)),
    ("pearl", "Light grey", (0.82, 0.84, 0.87, 1.0)),
    ("white", "White", (1.0, 1.0, 1.0, 1.0)),
)

_HEX = re.compile(r"#[0-9a-fA-F]{6}\Z")


def is_background_key(key: str) -> bool:
    """True for a named preset or a ``#rrggbb`` colour."""
    return (any(k == key for k, _l, _c in BACKGROUNDS)
            or bool(_HEX.match(str(key))))


def background_rgba(key: str) -> tuple[float, float, float, float]:
    """The RGBA a stored background key means; the default if it means none."""
    for k, _label, colour in BACKGROUNDS:
        if k == key:
            return tuple(colour)
    text = str(key)
    if _HEX.match(text):
        return (int(text[1:3], 16) / 255.0, int(text[3:5], 16) / 255.0,
                int(text[5:7], 16) / 255.0, 1.0)
    return tuple(BACKGROUNDS[0][2])


def background_hex(rgb) -> str:
    """``#rrggbb`` for a 0-1 RGB(A) triple, as a background key."""
    r, g, b = (max(0.0, min(1.0, float(v))) for v in tuple(rgb)[:3])
    return f"#{round(r * 255):02x}{round(g * 255):02x}{round(b * 255):02x}"


def _assert_default_matches() -> None:
    from ..config import RenderSettings
    assert BACKGROUNDS[0][2] == RenderSettings().background, (
        "the 'default' background option differs from RenderSettings — "
        "choosing it would change the picture")


_assert_default_matches()


class PreferencesMixin:
    """Menu handlers for layout, options and help. Mixed into MainWindow."""

    #: What selecting an annotation does to the camera. Default is to leave it
    #: alone: on a 2500-residue trimer the view jumping on every click in a
    #: list is disorienting, and the highlight is usually visible anyway.
    FOCUS_MODES = ("none", "centre", "frame")

    def focus_mode(self) -> str:
        return str(self.settings.value("options/focus_mode", "none", type=str))

    def _set_focus_mode(self, mode: str) -> None:
        self.settings.setValue("options/focus_mode", mode)
        self._set_status({
            "none": "selections will not move the view",
            "centre": "the view will centre on each selection",
            "frame": "the view will centre and zoom on each selection",
        }[mode])


    # ----------------------------------------------------------- appearance

    def background_key(self) -> str:
        key = str(self.settings.value("options/background", "midnight",
                                      type=str))
        return key if is_background_key(key) else "midnight"

    def background_colour(self) -> tuple[float, float, float, float]:
        """The viewport background now in force, as RGBA."""
        return background_rgba(self.background_key())

    def _set_background(self, key: str) -> None:
        """Set the background to a named preset or a ``#rrggbb`` colour."""
        if not is_background_key(key):
            return
        self.settings.setValue("options/background", key)
        self._apply_background()
        self._set_status(f"viewport background: {key}. The scale bar and "
                         f"readouts keep their dark halo, so they stay "
                         f"legible on any of these.")

    def _toggle_background_black_white(self) -> None:
        """Swap between black and white, the two colours figures are made on.

        One entry rather than two radio buttons because this is the switch a
        reader actually flips — dark on screen, white for the page — and a
        toggle can be reached twice from the same place without reading the
        menu the second time. Anything other than black lands on white, so the
        first use from midnight or a picked colour goes to the page colour.
        """
        key = "black" if self.background_key() == "white" else "white"
        self._set_background(key)

    def _choose_background_colour(self) -> None:
        """Pick any background colour. Stored as its ``#rrggbb`` key.

        Opened from the right-click menu and from Options, so the dialog lives
        here beside the setting it writes rather than in either menu.
        """
        from PyQt6.QtGui import QColor
        from PyQt6.QtWidgets import QColorDialog

        current = QColor.fromRgbF(*self.background_colour()[:3])
        chosen = QColorDialog.getColor(current, self, "Viewport background")
        if chosen.isValid():
            self._set_background(background_hex(
                (chosen.redF(), chosen.greenF(), chosen.blueF())))

    def _apply_background(self) -> None:
        """Push the stored choice into the render settings.

        The scene reads ``settings.background`` every frame for both the
        clear and the depth-cue fog — the fog *is* the background colour, so
        changing one without the other would haze everything toward the old
        colour. Sharing the settings object is what keeps them one value.
        """
        self.viewport.settings.background = self.background_colour()
        self.viewport.update()

    def ui_theme(self) -> str:
        from .theme import THEMES
        key = str(self.settings.value("options/ui_theme", "dark", type=str))
        return key if any(k == key for k, _l in THEMES) else "dark"

    def _set_ui_theme(self, key: str) -> None:
        from .theme import THEMES
        if not any(k == key for k, _l in THEMES):
            return
        self.settings.setValue("options/ui_theme", key)
        self._apply_ui_theme()
        self._set_status(f"interface theme: {key}. The viewport background "
                         f"is a separate option, beside this one.")

    def _apply_ui_theme(self) -> None:
        from PyQt6.QtWidgets import QApplication

        from .theme import apply_theme
        app = QApplication.instance()
        if app is not None:
            apply_theme(app, self.ui_theme())

    # ------------------------------------------------------- menu handlers

    def show_amino_acids(self):
        """Open the amino-acid reference, reusing the window if it is up."""
        from .amino_acid_dialog import AminoAcidDialog

        if getattr(self, "_amino_acids", None) is None:
            self._amino_acids = AminoAcidDialog(self)
        self._amino_acids.show()
        self._amino_acids.raise_()
        return self._amino_acids

    def show_annotation_section(self, title: str) -> None:
        """Bring one of Annotate's sections forward: select, then open.

        What the site and variant actions need. They used to set the current
        index of the annotation panel's tab widget, whose pages now live in
        this accordion, so the call did nothing while the action told the user
        the list had moved with the selection.
        """
        rail = getattr(self, "rail", None)
        if rail is None:
            return
        rail.select("Annotate")
        self.group_panels["Annotate"].set_open(title, True)
        if self.panel_dock.isHidden():
            self.panel_dock.show()

    def _reset_layout(self) -> None:
        """Put every panel back where it started, including closed ones."""
        self.docks.reset()
        self._set_status("panel layout reset")

    def _show_help(self, topic: str = "") -> None:
        """Open the guide, reusing the window if it is already up."""
        if self._help is None:
            self._help = HelpDialog(self)
        if topic == "shortcuts":
            tabs = self._help.findChild(QTabWidget)
            if tabs is not None:
                tabs.setCurrentIndex(1)       # the shortcuts table
        elif topic:
            self._help.show_topic_named(topic)
        self._help.show()
        self._help.raise_()
        self._help.activateWindow()

    def _open_document(self, path: str) -> None:
        if open_document(path):
            self._set_status(f"opened {path}")
        else:
            self._set_status(f"{path} has not been generated yet")

    def _set_remember_layout(self, on: bool) -> None:
        self.settings.setValue("options/remember_layout", bool(on))
        self._set_status("layout will be remembered on exit" if on
                         else "layout will not be remembered")

    def _set_show_hints(self, on: bool) -> None:
        self.hint_label.setVisible(bool(on))
        self.settings.setValue("options/show_hints", bool(on))

    def _spin_speed(self) -> float:
        return float(self.settings.value("options/spin_speed", 28.0, type=float))

    def _set_spin_speed(self, speed: float) -> None:
        self.settings.setValue("options/spin_speed", float(speed))
        self.viewport.set_spin(speed if self.structure_panel.spin_check.isChecked()
                               else 0.0)
        self._set_status(f"spin speed {speed:.0f} deg/s")

    def _reset_options(self) -> None:
        self.settings.clear()
        self.docks.reset()
        self._size_to_screen()
        # The two appearance options act immediately when chosen, so they
        # must also act immediately when forgotten — a reset that left a
        # white viewport behind would not be a reset.
        self._apply_background()
        self._apply_ui_theme()
        self._set_status("options and layout restored to defaults")

    # ------------------------------------------------------- presentation

    def _toggle_fullscreen(self) -> None:
        self.presentation.toggle()
        self._set_status("presentation mode — press F11 or Escape to leave"
                         if self.presentation.active else "windowed")

    def _show_display_options(self) -> None:
        from .presentation import DisplayOptionsDialog
        dialog = DisplayOptionsDialog(self.viewport.hud, self)
        if dialog.exec():
            dialog.apply()
            self.settings.setValue("hud/settings",
                                   json.dumps(self.viewport.hud.settings.as_dict()))
            self.presentation.refresh()
            self._set_status("display options updated")

    def _restore_hud_settings(self) -> None:
        from .hud import HudSettings
        raw = self.settings.value("hud/settings", "", type=str)
        if not raw:
            return
        try:
            self.viewport.hud.settings = HudSettings.from_dict(json.loads(raw))
        except (ValueError, TypeError):
            # A settings file written by an older build should not stop the
            # application starting; fall back to defaults silently.
            pass

    def _show_find(self) -> None:
        """Open Find anything, reusing the one window if it is already up."""
        from .find_anything import FindAnything
        if getattr(self, "_find_window", None) is None:
            self._find_window = FindAnything(self)
        self._find_window.show()
        self._find_window.raise_()
        self._find_window.query.setFocus()
        self._find_window.query.selectAll()

    def _show_sequences(self) -> None:
        """Open the sequence window, creating it on first use."""
        from .sequence_window import SequenceWindow
        if self._sequence_window is None:
            self._sequence_window = SequenceWindow(self)
            self._sequence_window.residues_selected.connect(self._highlight)
        if self.structure is not None:
            species = (self.record.numbering_species if self.record else "human")
            self._sequence_window.set_structure(self.structure, species)
        self._sequence_window.show()
        self._sequence_window.raise_()
        self._sequence_window.activateWindow()

    def _show_topology(self) -> None:
        """Open the monomer topology diagram, creating it on first use.

        The reference passed is the structure's **own** numbering, not mouse:
        the diagram places helices by residue number, so reading a human entry
        with the mouse transmembrane table would shift every one of them by up
        to 26 residues and the picture would look entirely reasonable.
        """
        from .topology_window import TopologyWindow
        if self._topology_window is None:
            self._topology_window = TopologyWindow(self)
            self._topology_window.residues_selected.connect(
                self._highlight_topology_range)
        if self.structure is not None:
            species = (self.record.numbering_species if self.record else "human")
            self._topology_window.set_structure(self.structure, species)
        self._topology_window.show()
        self._topology_window.raise_()
        self._topology_window.activateWindow()

    def _show_papers(self) -> None:
        """Open the paper interpreter, creating it on first use."""
        from .paper_window import PaperWindow
        if getattr(self, "_paper_window", None) is None:
            self._paper_window = PaperWindow(self)
            self._paper_window.figure_chosen.connect(self._show_paper_figure)
            self._paper_window.walk_chosen.connect(self._start_tour)
            self._paper_window.compare_chosen.connect(self._show_panel_compare)
        self._paper_window.show()
        self._paper_window.raise_()
        self._paper_window.activateWindow()

    def _show_assistant(self) -> None:
        """Open the Claude panel, creating it on first use.

        The state is read at the moment a question is asked, not now: a user
        opens this, loads a different structure and then types, and the
        briefing has to describe what is on screen then.
        """
        from .assistant_state import viewer_state
        from .assistant_window import AssistantWindow
        if getattr(self, "_assistant_window", None) is None:
            self._assistant_window = AssistantWindow(
                self, state_provider=lambda: viewer_state(self))
        self._assistant_window.show()
        self._assistant_window.raise_()
        self._assistant_window.activateWindow()

    def _show_paper_figure(self, paper_key: str, figure_key: str) -> None:
        """Set one catalogued figure up, as that paper's walk-through step.

        Routed through the tutorial panel rather than straight at the tour
        controller, so the step's live measurement lands where every other
        measurement does and the reader can walk on from there.
        """
        from ..papers import paper_by_key, walk_through
        paper = paper_by_key(paper_key)
        if paper is None:
            return
        keys = [step.key for step in walk_through(paper)]
        if figure_key not in keys:
            return
        self._show_tour_dock()
        self.tour_panel.set_tutorial(f"paper:{paper_key}")
        self.tour_panel.steps.setCurrentRow(keys.index(figure_key))

    def _highlight_topology_range(self, lo: int, hi: int,
                                  numbering: str) -> None:
        """Select a residue range from the topology diagram on the model.

        All three protomers, because a topology diagram is of *a* protomer and
        the number it gives is a residue number rather than one copy of it —
        the same rule an annotation click follows.
        """
        self._highlight(list(range(int(lo), int(hi) + 1)),
                        f"topology {lo}-{hi} ({numbering})")

    def _show_parameters(self) -> None:
        """Open the parameter registry editor."""
        from ..parameters import PARAMETERS
        from .parameters_dialog import ParametersDialog

        dialog = ParametersDialog(self._reference_lookup(), self)
        dialog.changed.connect(self._on_parameters_changed)
        dialog.exec()
        self._on_parameters_changed()
        del PARAMETERS

    @staticmethod
    def _reference_lookup() -> dict:
        """Citation key -> formatted reference, for the parameter tooltips."""
        import json

        from ..config import RESOURCE_DIR
        path = RESOURCE_DIR / "references.json"
        if not path.exists():
            return {}
        out = {}
        for entry in json.loads(path.read_text())["references"]:
            bits = [entry.get("authors", ""), entry.get("title", ""),
                    entry.get("journal", ""), str(entry.get("year", ""))]
            out[entry["key"]] = " ".join(b for b in bits if b)
            if entry.get("pmid"):
                out[entry["key"]] += f" PMID {entry['pmid']}"
        return out

    def _on_parameters_changed(self) -> None:
        """Make a non-default parameter set visible wherever a number appears.

        Silent overrides are the failure this whole mechanism exists to
        prevent, so the status bar says so persistently rather than once.
        """
        from ..parameters import PARAMETERS
        if PARAMETERS.modified:
            self._set_status("⚠ " + PARAMETERS.override_summary())
            self.hint_label.setText(
                f"⚠ {len(PARAMETERS.overrides())} non-default parameter(s)")
            tone(self.hint_label, "warn")
            self.hint_label.setVisible(True)
        else:
            self._set_status("parameters at their documented defaults")
            self.hint_label.setText(
                "drag rotate · shift+drag pan · wheel zoom · R reset · "
                "space spin · click to identify")
            tone(self.hint_label, "muted")

    def _start_tour(self, key: str = "") -> None:
        """Open the tutorials and begin the named one, or the one chosen."""
        self._show_tour_dock()
        if key:
            self.tour_panel.set_tutorial(key)
        self.tour_panel.start()

    def _show_tour_dock(self) -> None:
        """Bring the tutorials forward: select Learn, and open its section.

        Before Round 95 this raised a dock that shared the left column with the
        Model panel and had to be given four fifths of the height, or the
        measurement under each step fell below the fold. With one dock and a
        rail, bringing a feature forward *is* selecting its group. The section
        is opened explicitly: a collapsed accordion section would leave a
        first-time user looking at a heading and nothing else.
        """
        rail = getattr(self, "rail", None)
        if rail is None:
            return
        rail.select("Learn")
        self.group_panels["Learn"].set_open("Tutorials", True)
        if self.panel_dock.isHidden():
            self.panel_dock.show()
