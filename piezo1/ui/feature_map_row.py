"""What one row of the feature map is, and the helper that writes one.

Separate from :mod:`piezo1.ui.feature_map` only so that the rows themselves
can live in two files without either importing the other: the map passed the
project's 500-line limit, and a list split across files must not become two
lists that can disagree about their own shape.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Feature", "Family", "SEPARATOR", "_f"]

#: Between a group and a label in a feature's path.
SEPARATOR = " \u25b8 "


@dataclass(frozen=True)
class Feature:
    """One thing the viewer can do, and where the user finds it."""

    key: str
    label: str
    group: str
    #: ``panel`` — a section of its group's panel; ``menu`` — an entry in its
    #: group's menu; ``submenu`` — a named submenu holding a set of related
    #: entries; ``window`` — opens a window of its own.
    where: str
    summary: str
    shortcut: str = ""
    #: The menu entry's text, when the feature is one. Carried without its
    #: ``&`` so prose and tests can match on what the user reads.
    menu_label: str = ""

    @property
    def path(self) -> str:
        return f"{self.group}{SEPARATOR}{self.label}"


@dataclass(frozen=True)
class Family:
    """A set of entries built at runtime, named by where its members come from."""

    key: str
    group: str
    source: str
    summary: str


def _f(key, label, group, where, summary, shortcut="", menu_label=""):
    return Feature(key=key, label=label, group=group, where=where,
                   summary=summary, shortcut=shortcut, menu_label=menu_label)


