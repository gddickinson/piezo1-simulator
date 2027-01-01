"""**Taking the reader to a control**, wherever the control lives.

"Where did it go?" has one answer in this viewer — select the group, open the
section — and three things now ask it: *Find anything*, the glossary's *show
me*, and a tutorial step that names the control its question is about. Written
once here, so the three cannot drift apart and the sentence the status bar
shows is the same sentence in each case.

It **never runs** the control. Three registered rows are computations, one of
which warns in its own tooltip that the first run takes about two minutes, and
a reader who asked where something is did not ask for it to happen. A window is
the exception: for a feature whose ``where`` is ``window``, the window *is* the
feature, so the caller may ask for it to be opened.
"""

from __future__ import annotations

from .feature_map import Feature, feature_by_path

__all__ = ["reveal", "reveal_path"]


def reveal(window, feature: Feature, *, open_window: bool = False) -> str:
    """Select the feature's group and open its section. Returns what was done.

    The sentence is written for the status bar, with the control's path in it
    so a reader can find the same thing again without this function.
    """
    rail = getattr(window, "rail", None)
    panels = getattr(window, "group_panels", None)
    if rail is None or panels is None:
        return ""
    rail.select(feature.group)
    dock = getattr(window, "panel_dock", None)
    if dock is not None and dock.isHidden():
        dock.show()
    panel = panels[feature.group]
    opened = ""
    for title in (feature.label, feature.menu_label):
        if title and title in panel.section_titles():
            panel.set_open(title, True)
            opened = title
            break
    if open_window and feature.where == "window" and feature.menu_label:
        action = window.actions_by_label.get(feature.menu_label)
        if action is not None and not action.isCheckable():
            action.trigger()
    if opened:
        return f"{feature.path} is open in the panel"
    if feature.where in ("menu", "submenu"):
        return f"{feature.path} is an entry of the {feature.group} menu"
    return f"{feature.path} opens a window of its own"


def reveal_path(window, path: str, *, open_window: bool = False) -> str:
    """The same, for a control named by its ``Group ▸ Label`` path.

    An unknown path returns a sentence saying so rather than nothing: a
    glossary or a tutorial pack naming a control this build lacks must say
    which name was wrong, exactly as the tutorial panel already does.
    """
    feature = feature_by_path(path)
    if feature is None:
        return f"{path} names nothing in this viewer"
    return reveal(window, feature, open_window=open_window)
