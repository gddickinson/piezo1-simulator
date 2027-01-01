"""The app bundle's entry point, and the check that the bundle is whole.

A frozen build runs its entry script as ``__main__`` with no package around
it, so pointing the spec straight at ``piezo1/ui/app.py`` gives "attempted
relative import with no known parent package" the moment the window is asked
for. This imports the package and calls it, which is what the installed
``piezo1-gui`` command does too.

``--self-test`` is here because the thing that goes wrong in a bundle is a
missing resource, and it goes wrong on somebody else's computer. It opens the
window with no display, reads the files the app reads first, prints what it
found and exits non-zero if anything is absent — so whoever builds it can see
the bundle is whole without having a screen to look at.
"""

import sys


def self_test() -> int:
    """Build the window offscreen and report what the bundle carries."""
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    problems = []

    from piezo1 import __version__
    from piezo1.parameters import PARAMETERS
    print(f"version {__version__}")
    print(f"parameters: {len(PARAMETERS.parameters)} registered")
    if len(PARAMETERS.parameters) < 100:
        problems.append("the parameter registry is short: a resource is missing")

    from piezo1.core.annotations import load_annotations
    groups = load_annotations("human").residue_groups
    print(f"annotation: {len(groups)} curated residue groups")
    if not groups:
        problems.append("no curated annotation: piezo1/resources did not ship")

    from pathlib import Path

    import piezo1.render as render
    shaders = sorted(Path(render.__file__).parent.joinpath("shaders").glob("*"))
    print(f"shaders: {len(shaders)} files")
    if len(shaders) < 12:
        problems.append(f"only {len(shaders)} shaders: the window would draw "
                        f"nothing")

    from PyQt6.QtWidgets import QApplication

    from piezo1.ui.main_window import MainWindow
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    print(f"window: {len(window.actions_by_label)} menu entries, "
          f"{len(window.menuBar().actions())} menus")
    if len(window.actions_by_label) < 50:
        problems.append("the menus did not build")
    window.close()
    app.processEvents()

    for line in problems:
        print(f"PROBLEM: {line}")
    print("self-test: " + ("FAILED" if problems else "whole"))
    return 1 if problems else 0


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    from piezo1.ui.app import main as run
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
