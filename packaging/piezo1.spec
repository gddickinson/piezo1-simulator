# PyInstaller spec for the desktop viewer. Built by packaging/build_macos.sh
# and packaging/build_windows.ps1; see packaging/README.md for what each
# produces and what it cannot.
#
# Two rules this file exists to keep:
#
# 1. Every non-Python file the package needs is listed in DATA below, and
#    tests/test_packaging.py fails if a new one appears that is neither listed
#    nor named in EXCLUDED with a reason. A missing resource does not break the
#    build; it breaks the app on someone else's computer, after they have
#    installed it.
# 2. The bundle ships no downloaded structure, no reference PDF and no paper.
#    data/ and ref/ are downloads and stay out, as they stay out of the wheel.
#    The app fetches what it needs on first use and says so.

from pathlib import Path

import PyInstaller.config

SPEC_DIR = Path(SPECPATH)                      # noqa: F821 - PyInstaller global
ROOT = SPEC_DIR.parent

#: (source glob relative to the repository root, destination inside the app).
DATA = [
    ("piezo1/resources/*.json", "piezo1/resources"),
    ("piezo1/render/shaders/*.vert", "piezo1/render/shaders"),
    ("piezo1/render/shaders/*.frag", "piezo1/render/shaders"),
]

#: Non-Python files deliberately left out, each with the reason. Read by the
#: test, so a reason cannot quietly become "we forgot".
EXCLUDED = {
    "piezo1/web/static": "served by the browser build (run_web.py), which is "
                         "not what this bundle starts",
}

datas = []
for pattern, destination in DATA:
    for path in sorted(ROOT.glob(pattern)):
        datas.append((str(path), destination))

hidden = [
    # Qt's platform plugin and the GL stack are loaded by name at run time.
    "PyQt6.QtOpenGLWidgets",
    "OpenGL.platform.osmesa",
    # scipy.spatial's transform module is reached through a lazy import in
    # the superposition code, which PyInstaller's analysis does not follow.
    "scipy.spatial.transform._rotation_groups",
    "scipy.special._cdflib",
]

analysis = Analysis(                                        # noqa: F821
    # The launcher, not piezo1/ui/app.py itself: a frozen entry script runs
    # as __main__ with no package around it, and app.py's relative imports
    # fail at once. See packaging/launch.py.
    [str(SPEC_DIR / "launch.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    runtime_hooks=[],
    # Left out on purpose: each is a developer's tool, and including them adds
    # tens of megabytes to something a student downloads.
    # torch is excluded for a second reason beyond size: PyInstaller's hook
    # for it walks every submodule in an isolated interpreter, which dies with
    # SIGABRT on this machine's build (exit -6) and stops the build outright.
    # Nothing in piezo1 imports torch — it is in the development environment
    # for other projects — so excluding it removes the crash and about a
    # gigabyte with it. The others below are the same kind of thing: big, and
    # reachable only through something the viewer does not run.
    #
    # pandas and matplotlib are deliberately NOT excluded. pandas is what
    # reads an Excel table of a reader's own values (piezo1/io/residue_table),
    # and matplotlib ships the font the storyboard movie falls back to; an app
    # that silently cannot open a .xlsx, or draws its captions in a bitmap
    # face with no em dash, is the kind of packaging loss nobody notices until
    # a student hits it.
    excludes=["torch", "torchvision", "tensorflow", "pytest", "IPython",
              "jupyter", "notebook", "tkinter", "sklearn", "numba", "cupy"],
    noarchive=False,
)
pyz = PYZ(analysis.pure)                                    # noqa: F821

executable = EXE(                                           # noqa: F821
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="PIEZO1 Viewer",
    debug=False,
    strip=False,
    upx=False,
    console=False,
)

collected = COLLECT(                                        # noqa: F821
    executable,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=False,
    name="PIEZO1 Viewer",
)

app = BUNDLE(                                               # noqa: F821
    collected,
    name="PIEZO1 Viewer.app",
    bundle_identifier="org.piezo1simulator.viewer",
    info_plist={
        "CFBundleShortVersionString": "0.23.0",
        "NSHighResolutionCapable": True,
        # The viewer writes nothing outside its own settings and the folder
        # the user chooses, so it asks for no entitlements beyond the network
        # it needs to fetch a structure from the PDB.
        "NSRequiresAquaSystemAppearance": False,
    },
)
