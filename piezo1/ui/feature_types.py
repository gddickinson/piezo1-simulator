"""What a feature row *is*: the two records, the groups, and the row builder.

Split from :mod:`piezo1.ui.feature_map` when that file passed the project's
500-line limit. The seam is the one the registry already had: this file is the
**shape** — two frozen dataclasses, the six group names, the path separator and
the helper every row is built with — and it never changes, while
``feature_map`` is the **list**, which grows with every feature.

``feature_map`` re-exports everything here, so nothing else in the project
imports this module: a reader still looks in one place for what the viewer can
do, and the dependency runs one way.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Feature", "Family", "GROUPS", "SEPARATOR", "feature_row"]

#: The six task groups, in the order the rail and the menu bar show them.
GROUPS = ("Structure", "Annotate", "Measure", "Compare", "Tags & ligands",
          "Learn")

#: Between a group and a label in a feature's path. A marker reads
#: ``[[Measure ▸ Pore profile]]``.
SEPARATOR = " ▸ "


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


def feature_row(key, label, group, where, summary, shortcut="",
                menu_label=""):
    """One row, built positionally so a table of them reads as a table."""
    return Feature(key=key, label=label, group=group, where=where,
                   summary=summary, shortcut=shortcut, menu_label=menu_label)
