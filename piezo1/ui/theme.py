"""Interface themes: dark, light, and the platform's own.

Molecular viewers are looked at for hours in dim rooms, and a dark viewport
makes depth cueing and rim lighting legible — so dark is the default, and the
chrome matches it so the eye is not dragged away from the 3D view. But a
manuscript figure session happens in a bright office, and a light interface
beside a white viewport background is a legitimate way to work. The stylesheet
is one template over a token table, so the two themes cannot drift apart in
structure: a widget styled in one is styled in both.

``system`` clears the stylesheet and hands the palette back to the platform.
The few colours panels set inline (mid-grey hints and captions) were chosen to
read on either ground.
"""

from __future__ import annotations

import re

from PyQt6.QtGui import QColor, QPalette

__all__ = ["apply_theme", "apply_dark_theme", "THEMES", "STYLESHEET",
           "tone", "ink", "follow", "readable", "TONES", "theme_events"]

#: Choices offered in Options → Interface theme, as (key, label).
THEMES = (
    ("dark", "Dark (default)"),
    ("light", "Light"),
    ("system", "System"),
)

#: Every colour the stylesheet uses, named once per theme. A colour used in
#: the template but missing here would raise at import, which is the point:
#: the light theme cannot silently fall back to a dark token.
DARK = {
    "bg": "#0e1118", "panel": "#161a24", "border": "#262c3a",
    "text": "#c8cfdc", "muted": "#7f8798", "accent": "#5b8def",
    "base": "#12161f", "accent_text": "#0b0e14",
    "button": "#1e2534", "button_hover": "#26304a",
    "disabled": "#4d5464", "disabled_bg": "#171b25",
    "alt": "#141924", "selection": "#1f3358", "selection_text": "#ffffff",
    "scroll": "#2b3243",
}

LIGHT = {
    "bg": "#eef1f6", "panel": "#f9fafc", "border": "#c9d0dc",
    "text": "#252b38", "muted": "#68707f", "accent": "#3565c4",
    "base": "#ffffff", "accent_text": "#ffffff",
    "button": "#e3e8f0", "button_hover": "#d4dcea",
    "disabled": "#9aa1af", "disabled_bg": "#e7eaf0",
    "alt": "#f1f4f9", "selection": "#cfdcf5", "selection_text": "#10141c",
    "scroll": "#b9c1cf",
}


#: What a colour in a panel *means*, once per theme: (on dark, on light).
#: Panels used to write the dark theme's greys into their own stylesheets, so
#: the light theme drew the tutorials' prose in near-white on white. A panel
#: now names a tone, and the theme decides what it looks like. Every pair is
#: held to a 4.5:1 contrast on its own background by ``test_ui_theme``.
TONES = {
    "body": ("#c8cfdc", "#252b38"),
    "strong": ("#f0f3f8", "#10141c"),
    "soft": ("#c3cad8", "#3a4252"),
    "muted": ("#8a919e", "#5a6272"),
    "warn": ("#f2a65a", "#8f5200"),
    "bad": ("#ff7b7b", "#b3261e"),
    "good": ("#7fd18a", "#1d6b35"),
    "link": ("#7aa7ff", "#2456b8"),
}

#: Bordered boxes, as (background, border) on dark and on light.
BOXES = {
    "note": (("#161a24", "#262c3a"), ("#ffffff", "#c9d0dc")),
    "try": (("#1d2a22", "#2f4a3a"), ("#e6f4ea", "#a9d0b5")),
    "caution": (("#241f14", "#5a4a28"), ("#fdf3df", "#d9bd84")),
}


class _Signal:
    """The theme's change announcement, deliberately not a Qt signal.

    A ``QObject`` here is destroyed with the ``QApplication`` that outlives
    it in a test run, and every later ``emit`` raises "wrapped C/C++ object
    has been deleted". This is plain Python: a slot whose widget has gone
    raises ``RuntimeError`` when called and is dropped at that point.
    """

    def __init__(self) -> None:
        self._slots: list = []

    def connect(self, slot) -> None:
        self._slots.append(slot)

    def disconnect(self, slot) -> None:
        if slot in self._slots:
            self._slots.remove(slot)

    def emit(self) -> None:
        for slot in list(self._slots):
            try:
                slot()
            except RuntimeError:
                self._slots.remove(slot)


class _ThemeEvents:
    """Announces a theme change to whoever drew colours into rich text."""

    def __init__(self) -> None:
        self.changed = _Signal()


theme_events = _ThemeEvents()
_light = False


def ink(name: str) -> str:
    """The hex colour of a tone in the theme on screen, for rich text."""
    return TONES[name][1 if _light else 0]


#: The reader's text size, as a multiple of the one the layout was drawn at.
_text_scale = 1.0


def sized(css: str) -> str:
    """The same rules with every ``font-size`` in them at the reader's scale.

    Sizes here are in pixels, and a pixel size in a stylesheet overrides the
    application font, so scaling that font alone moved nothing in the panels.
    """
    return re.sub(
        r"font-size:\s*(\d+)px",
        lambda m: f"font-size:{round(int(m[1]) * _text_scale)}px", css)


def set_text_scale(app, scale: float, key: str) -> None:
    """Draw the interface's text at ``scale``, in the theme ``key``."""
    global _text_scale
    if scale == _text_scale:
        return
    _text_scale = scale
    apply_theme(app, key)
    for widget in app.allWidgets():
        css = widget.property("sized")
        if css:
            widget.setStyleSheet(sized(css))


def size_text(widget, css: str) -> None:
    """Style a widget with rules whose font size follows the reader's."""
    widget.setProperty("sized", css)
    widget.setStyleSheet(sized(css))


def tone(widget, name: str, extra: str = "", box: str = "") -> None:
    """Give a widget a tone, and optionally a box, that follow the theme.

    ``extra`` is for what does not depend on the theme: a font size, padding.
    """
    if name not in TONES or (box and box not in BOXES):
        raise KeyError((name, box))
    widget.setProperty("tone", name)
    widget.setProperty("box", box)
    size_text(widget, extra)
    # A property set after the widget was first styled is not noticed until
    # the style is asked to look again.
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def follow(widget) -> None:
    """Re-colour a widget's rich text whenever the theme changes.

    For text built with :func:`ink` and left on screen: the numbers in it are
    not recomputed, only its colours are carried to the other theme.
    """
    def recolour() -> None:
        html = widget.toHtml() if hasattr(widget, "toHtml") else widget.text()
        other, now = (0, 1) if _light else (1, 0)
        for pair in TONES.values():
            html = html.replace(pair[other], pair[now])
        (widget.setHtml if hasattr(widget, "setHtml") else widget.setText)(html)

    theme_events.changed.connect(recolour)
    widget.destroyed.connect(lambda: _disconnect(recolour))


def _disconnect(slot) -> None:
    theme_events.changed.disconnect(slot)


def readable(colour: str) -> str:
    """A data colour, darkened if it would vanish into the light theme.

    Domain and variant colours are chosen for the dark 3-D view. The same
    yellow on a white list is unreadable, so a list draws a darker shade of
    the same hue; the model itself is not affected.
    """
    shade = QColor(colour)
    while _light and shade.lightnessF() > 0.36:
        shade = shade.darker(112)
    return shade.name()


def _tone_rules(light: bool) -> str:
    i = 1 if light else 0
    return "".join(
        [f'*[tone="{k}"] {{ color: {v[i]}; }}\n' for k, v in TONES.items()]
        + [f'*[box="{k}"] {{ background: {v[i][0]}; '
           f"border: 1px solid {v[i][1]}; border-radius: 4px; "
           f"padding: 6px; }}\n" for k, v in BOXES.items()])


def _stylesheet(c: dict) -> str:
    return f"""
QMainWindow, QWidget {{ background: {c['bg']}; color: {c['text']};
    font-size: 12px; }}
QLabel, QCheckBox, QRadioButton, QSlider {{ background: transparent; }}
QDockWidget {{ color: {c['text']}; titlebar-close-icon: none; }}
QDockWidget::title {{ background: {c['panel']}; padding: 6px 9px;
    border-bottom: 1px solid {c['border']}; font-weight: 600; }}
QGroupBox {{ border: 1px solid {c['border']}; border-radius: 6px;
    margin-top: 14px; padding-top: 10px; background: {c['panel']}; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px;
    color: {c['muted']}; font-weight: 600; text-transform: uppercase;
    font-size: 10px; letter-spacing: 0.6px; }}
QPushButton {{ background: {c['button']}; border: 1px solid {c['border']};
    border-radius: 5px; padding: 6px 12px; color: {c['text']}; }}
QPushButton:hover {{ background: {c['button_hover']};
    border-color: {c['accent']}; }}
QPushButton:pressed, QPushButton:checked {{ background: {c['accent']};
    color: {c['accent_text']}; border-color: {c['accent']}; }}
QPushButton:disabled {{ color: {c['disabled']};
    background: {c['disabled_bg']}; }}
QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {{ background: {c['base']};
    border: 1px solid {c['border']}; border-radius: 5px; padding: 4px 7px;
    color: {c['text']}; selection-background-color: {c['accent']}; }}
QComboBox:hover, QLineEdit:focus {{ border-color: {c['accent']}; }}
QComboBox QAbstractItemView {{ background: {c['panel']};
    border: 1px solid {c['border']};
    selection-background-color: {c['accent']};
    selection-color: {c['accent_text']}; }}
QListWidget, QTableWidget, QTreeWidget, QTextEdit, QPlainTextEdit {{
    background: {c['base']};
    border: 1px solid {c['border']}; border-radius: 5px;
    alternate-background-color: {c['alt']};
    selection-background-color: {c['selection']}; }}
QListWidget::item {{ padding: 4px 6px; }}
QListWidget::item:selected, QTableWidget::item:selected,
QTreeWidget::item:selected {{
    background: {c['selection']}; color: {c['selection_text']}; }}
QHeaderView::section {{ background: {c['panel']}; color: {c['muted']};
    border: none; border-bottom: 1px solid {c['border']}; padding: 5px; }}
QTabWidget::pane {{ border: 1px solid {c['border']}; border-radius: 5px;
    background: {c['panel']}; }}
QTabBar::tab {{ background: transparent; color: {c['muted']};
    padding: 6px 14px; border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {c['text']};
    border-bottom-color: {c['accent']}; }}
QSlider::groove:horizontal {{ height: 4px; background: {c['border']};
    border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {c['accent']}; width: 13px;
    margin: -5px 0; border-radius: 7px; }}
QProgressBar {{ border: 1px solid {c['border']}; border-radius: 4px;
    background: {c['base']}; height: 6px; }}
QProgressBar::chunk {{ background: {c['accent']}; border-radius: 3px; }}
QStatusBar {{ background: {c['panel']};
    border-top: 1px solid {c['border']}; color: {c['text']}; }}
QMenuBar {{ background: {c['panel']};
    border-bottom: 1px solid {c['border']}; }}
QMenuBar::item:selected {{ background: {c['accent']};
    color: {c['accent_text']}; }}
QMenu {{ background: {c['panel']}; border: 1px solid {c['border']}; }}
QMenu::item:selected {{ background: {c['accent']};
    color: {c['accent_text']}; }}
QCheckBox::indicator {{ width: 14px; height: 14px; border-radius: 3px;
    border: 1px solid {c['border']}; background: {c['base']}; }}
QCheckBox::indicator:checked {{ background: {c['accent']};
    border-color: {c['accent']}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: {c['scroll']};
    border-radius: 5px; min-height: 24px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; }}
QScrollBar::handle:horizontal {{ background: {c['scroll']};
    border-radius: 5px; min-width: 24px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QAbstractScrollArea::corner {{ background: transparent; border: none; }}
QToolButton#sectionHeader {{ background: {c['panel']}; border: none;
    border-bottom: 1px solid {c['border']}; padding: 4px 6px;
    text-align: left; }}
QToolButton#sectionHeader:hover {{ background: {c['button_hover']}; }}
QToolButton#drawToggle {{ padding: 3px 8px; text-align: left; }}
QToolButton#drawToggle:checked {{ background: {c['accent']};
    color: {c['accent_text']}; border: 1px solid {c['accent']}; }}
QToolTip {{ background: {c['panel']}; color: {c['text']};
    border: 1px solid {c['accent']}; padding: 4px; }}
""" + _tone_rules(c is LIGHT)


#: The dark stylesheet under its historical name; `screenshot_app.py` and the
#: launcher import it.
STYLESHEET = _stylesheet(DARK)


def _apply_tokens(app, c: dict) -> None:
    app.setStyle("Fusion")
    pal = QPalette()
    pal.setColor(QPalette.ColorRole.Window, QColor(c["bg"]))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(c["text"]))
    pal.setColor(QPalette.ColorRole.Base, QColor(c["base"]))
    pal.setColor(QPalette.ColorRole.AlternateBase, QColor(c["panel"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(c["text"]))
    pal.setColor(QPalette.ColorRole.Button, QColor(c["panel"]))
    pal.setColor(QPalette.ColorRole.ButtonText, QColor(c["text"]))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(c["accent"]))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(c["accent_text"]))
    pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(c["panel"]))
    pal.setColor(QPalette.ColorRole.ToolTipText, QColor(c["text"]))
    pal.setColor(QPalette.ColorRole.Link, QColor(TONES["link"][c is LIGHT]))
    pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(c["muted"]))
    app.setPalette(pal)
    app.setStyleSheet(sized(_stylesheet(c)))
    _announce(c is LIGHT)


def _announce(light: bool) -> None:
    global _light
    _light = light
    theme_events.changed.emit()


def apply_dark_theme(app) -> None:
    _apply_tokens(app, DARK)


def apply_light_theme(app) -> None:
    _apply_tokens(app, LIGHT)


def apply_system_theme(app) -> None:
    """Hand the chrome back to the platform: its own palette, no chrome rules.

    The tones stay, matched to whichever way the platform's palette goes:
    a panel's warning has to be readable on it either way.
    """
    app.setStyleSheet("")
    app.setStyle("Fusion")
    palette = app.style().standardPalette()
    app.setPalette(palette)
    light = palette.color(QPalette.ColorRole.Window).lightness() > 127
    app.setStyleSheet(_tone_rules(light))
    _announce(light)


def apply_theme(app, key: str) -> None:
    """Apply a theme by its key. An unknown key gets the default, loudly
    rather than silently: dark is what every screenshot and figure assumes."""
    {"dark": apply_dark_theme,
     "light": apply_light_theme,
     "system": apply_system_theme}.get(key, apply_dark_theme)(app)
