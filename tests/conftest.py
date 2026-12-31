"""Shared fixtures.

Tests that need real structures are skipped rather than failed when the data
has not been fetched, so the suite still runs on a fresh clone.
"""

import os
import sys
import tempfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# A developer's own tutorial packs are not part of what is being tested.
os.environ["PIEZO1_TUTORIALS"] = tempfile.mkdtemp(prefix="piezo1_test_packs_")

# The UI suites clear the settings of the window they open. Point them at a
# throwaway file, or a test run erases the developer's own saved layout.
os.environ["PIEZO1_SETTINGS"] = str(
    Path(tempfile.mkdtemp(prefix="piezo1_test_settings_")) / "settings.ini")

from piezo1.config import STRUCTURE_DIR  # noqa: E402
from piezo1.core import Structure  # noqa: E402


def pytest_addoption(parser):
    parser.addoption(
        "--suite", action="append", default=None,
        help="Run one tier of the suite (repeatable): quick, science, ui, "
             "render, records. See tests/tiers.py. No option runs everything.")


def pytest_collection_modifyitems(config, items):
    """Deselect everything outside the chosen tiers.

    Deselect rather than skip, so a short run reports what it *ran* and the
    summary line says how much was set aside — a skipped-forest output would
    bury the real skips, the ones that mean data is missing.
    """
    suites = config.getoption("--suite")
    if not suites:
        return
    from tiers import files_for
    try:
        wanted = files_for(suites)
    except KeyError as exc:
        raise pytest.UsageError(str(exc)) from exc
    kept, dropped = [], []
    for item in items:
        name = Path(str(item.fspath)).name
        (kept if name in wanted else dropped).append(item)
    if dropped:
        config.hook.pytest_deselected(items=dropped)
        items[:] = kept


def _require(pdb: str) -> Path:
    path = STRUCTURE_DIR / f"{pdb}.cif"
    if not path.exists():
        pytest.skip(f"{pdb}.cif not downloaded — run python -m piezo1.io.fetch")
    return path


@pytest.fixture(scope="session")
def human_structure():
    return Structure.from_file(_require("8YEZ"))


@pytest.fixture(scope="session")
def curved_structure():
    return Structure.from_file(_require("7WLT"))


@pytest.fixture(scope="session")
def flat_structure():
    return Structure.from_file(_require("7WLU"))


@pytest.fixture(scope="session")
def structure_6b3r():
    """Guo & MacKinnon 2017's own entry, in mouse numbering.

    The paper's figures are replicated against this one specifically, so it
    gets a fixture of its own rather than going through ``structure_by_id``:
    a test of the replication that silently ran on a different entry would be
    measuring the wrong thing.
    """
    return Structure.from_file(_require("6B3R"))


@pytest.fixture(scope="session")
def open_profile():
    """Pore profile of 11ZC, the one downloaded entry with an open pore."""
    path = STRUCTURE_DIR / "11ZC.cif"
    if not path.exists():
        pytest.skip("11ZC.cif not downloaded — run python -m piezo1.io.fetch")
    from piezo1.structure.frame import apply_frame, canonical_transform
    from piezo1.structure.pore import pore_profile
    from piezo1.structure.protomers import protomer_blocks
    from piezo1.structure.superpose import detect_c3_axis

    st = Structure.from_file(path)
    st = apply_frame(st, canonical_transform(st))
    blocks, _ = protomer_blocks(st)
    return pore_profile(st, detect_c3_axis(blocks), step=1.0)


@pytest.fixture(scope="session")
def qt_app():
    """A QApplication with the GL surface format already configured.

    The format has to be set before the first QOpenGLWidget exists, so it
    cannot be left to the window's own constructor in a test process that may
    already have made one.
    """
    pytest.importorskip("PyQt6.QtWidgets")
    from PyQt6.QtWidgets import QApplication

    from piezo1.ui.gl_widget import configure_surface_format

    app = QApplication.instance()
    if app is None:
        configure_surface_format()
        try:
            app = QApplication([])
        except Exception as exc:                       # pragma: no cover
            pytest.skip(f"no Qt platform available: {exc}")
    return app


@pytest.fixture(scope="session")
def structure_by_id():
    """Load any catalogued entry by id, or ``None`` when it is not downloaded.

    Returns ``None`` rather than skipping, so a test needing two structures can
    decide for itself whether a missing one is fatal.
    """
    cache: dict[str, object] = {}

    def load(pdb: str):
        if pdb not in cache:
            path = STRUCTURE_DIR / f"{pdb}.cif"
            cache[pdb] = Structure.from_file(path) if path.exists() else None
        return cache[pdb]

    return load


def protomer_blocks(st, n=3):
    """Equal-length, identically ordered C-alpha blocks per protomer."""
    import numpy as np
    chains = []
    for ch in st.chains:
        m = st.mask_ca() & (st.chain == ch)
        if m.sum() > 300:
            chains.append((st.xyz[m], st.res_seq[m]))
    if len(chains) < n:
        return None, None
    common = set(chains[0][1].tolist())
    for _, seq in chains[1:n]:
        common &= set(seq.tolist())
    arr = np.array(sorted(common))
    return [xyz[np.searchsorted(seq, arr)].astype(float)
            for xyz, seq in chains[:n]], arr


def wait_until(app, ready, message: str, timeout: float = 180.0) -> None:
    """Pump the Qt event loop until a worker's result lands.

    Shared because every analysis that was moved off the GUI thread turned a
    test that read the result straight after the call into a test that read
    it before it existed.
    """
    import time
    deadline = time.time() + timeout
    while not ready():
        app.processEvents()
        if time.time() > deadline:                     # pragma: no cover
            pytest.fail(message)
        time.sleep(0.02)
