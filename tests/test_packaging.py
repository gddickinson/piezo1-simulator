"""Every file the installed app needs is in the spec, or excluded with a reason.

A packaging mistake is invisible here and obvious on somebody else's computer:
the app starts, and the first thing that reads a resource raises. This checks
the spec against the repository rather than against the last build — a new
annotation file or a new shader must appear in one of the spec's patterns, or
be named in its ``EXCLUDED`` with the reason it is left out.

It does not build anything. Building takes ten minutes and a gigabyte, and a
build cannot run in a test suite that has to finish; what a test can do is
guarantee the build's inputs are complete and that the scripts say plainly
what they do not do.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / "packaging" / "piezo1.spec"
PACKAGE = ROOT / "piezo1"

#: Suffixes that are code or caches, not data the app has to carry.
CODE = {".py", ".pyc", ".pyo", ".pyi"}


def spec_values(name: str):
    """A literal assignment out of the spec, without executing it.

    The spec imports PyInstaller, which the project does not depend on, so it
    is read rather than run.
    """
    tree = ast.parse(SPEC.read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
                getattr(t, "id", "") == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError(f"{name} is not a literal assignment in the spec")


def shipped_files() -> list[Path]:
    return sorted(p for p in PACKAGE.rglob("*")
                  if p.is_file() and p.suffix not in CODE
                  and "__pycache__" not in p.parts)


def test_the_spec_exists_and_both_build_scripts_do():
    assert SPEC.exists()
    assert (ROOT / "packaging" / "build_macos.sh").exists()
    assert (ROOT / "packaging" / "build_windows.ps1").exists()
    assert (ROOT / "packaging" / "README.md").exists()


def test_every_shipped_file_is_carried_or_excluded_with_a_reason():
    patterns = [pattern for pattern, _destination in spec_values("DATA")]
    excluded = spec_values("EXCLUDED")
    carried = {p for pattern in patterns for p in ROOT.glob(pattern)}

    missing = []
    for path in shipped_files():
        if path in carried:
            continue
        relative = path.relative_to(ROOT).as_posix()
        if any(relative.startswith(prefix) for prefix in excluded):
            continue
        missing.append(relative)
    assert not missing, (
        "these files are in the package but would not be in the app: "
        + ", ".join(missing)
        + " — add a pattern to DATA in packaging/piezo1.spec, or name them in "
          "EXCLUDED with the reason")


def test_each_exclusion_gives_a_reason_long_enough_to_be_one():
    for prefix, reason in spec_values("EXCLUDED").items():
        assert len(reason) > 30, f"{prefix}: {reason!r} is not a reason"


def test_the_spec_carries_the_resources_the_app_reads_first():
    """The two directories whose absence breaks the app on the first screen."""
    patterns = [pattern for pattern, _d in spec_values("DATA")]
    carried = {p for pattern in patterns for p in ROOT.glob(pattern)}
    assert (PACKAGE / "resources" / "parameters.json") in carried
    shaders = [p for p in carried if p.suffix in (".vert", ".frag")]
    assert len(shaders) == len(list((PACKAGE / "render" / "shaders")
                                    .glob("*.*"))), (
        "every shader must ship: a missing one is a black window")


def test_no_download_is_packaged():
    """Structures, references and papers are fetched, never shipped."""
    spec = SPEC.read_text()
    for pattern, _destination in spec_values("DATA"):
        assert not pattern.startswith(("data/", "ref/")), pattern
    assert "data/ and ref/ are downloads" in spec


def test_the_windows_script_says_it_is_unverified():
    """It cannot be built or run here, and the file has to admit that."""
    text = (ROOT / "packaging" / "build_windows.ps1").read_text()
    assert "UNVERIFIED" in text
    assert "macOS" in text, "it must say why it has not been run"


@pytest.mark.parametrize("name,warning", [
    ("build_macos.sh", "Gatekeeper"),
    ("build_windows.ps1", "SmartScreen"),
])
def test_each_script_states_what_an_unsigned_build_costs_its_user(name,
                                                                  warning):
    """A student who hits the warning and no explanation stops there."""
    text = (ROOT / "packaging" / name).read_text()
    assert warning in text
    assert re.search(r"not? sign|unsigned|signing", text), name


def test_the_readme_tells_a_reader_which_file_to_double_click():
    text = (ROOT / "packaging" / "README.md").read_text()
    assert "PIEZO1 Viewer.app" in text
    assert "PIEZO1 Viewer.exe" in text
    assert "right-click" in text.lower()


def test_the_launcher_imports_the_package_rather_than_being_it():
    """A frozen entry script runs as __main__ with no package around it.

    Pointing the spec at piezo1/ui/app.py built an app that died on launch
    with "attempted relative import with no known parent package", which no
    test of the source tree can see: the import works there.
    """
    text = (ROOT / "packaging" / "launch.py").read_text()
    assert "from piezo1.ui.app import main" in text
    spec = (ROOT / "packaging" / "piezo1.spec").read_text()
    assert "launch.py" in spec
    assert 'ui" / "app.py"' not in spec


def test_both_build_scripts_check_the_bundle_before_calling_it_built():
    """A missing resource breaks the app on somebody else's computer."""
    mac = (ROOT / "packaging" / "build_macos.sh").read_text()
    win = (ROOT / "packaging" / "build_windows.ps1").read_text()
    for name, text in (("build_macos.sh", mac), ("build_windows.ps1", win)):
        assert "--self-test" in text, f"{name} never runs the self-test"


def test_the_self_test_fails_when_something_is_missing():
    """It must be able to say no, or it says nothing."""
    text = (ROOT / "packaging" / "launch.py").read_text()
    assert "return 1 if problems else 0" in text
    for signal in ("parameters", "annotation", "shaders", "menus did not "
                   "build"):
        assert signal in text, f"the self-test never checks {signal}"
