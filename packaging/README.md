# Installing the viewer without a terminal

Two builds, one per platform. Each produces something a person downloads,
double-clicks and uses — no Python, no conda, no command line. Building one
still needs a developer with the project environment; this directory is for
that person, and the three paragraphs under "What to tell whoever receives
it" are for the person who gets the file.

| Platform | Built by | What comes out | Double-click |
|---|---|---|---|
| macOS | `bash packaging/build_macos.sh` | `dist/PIEZO1 Viewer.app` | `PIEZO1 Viewer.app` |
| Windows | `powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1` | `dist\PIEZO1 Viewer\` | `PIEZO1 Viewer.exe` inside that folder |

Both read `packaging/piezo1.spec`, so a resource added to the app is added
once, for both. `tests/test_packaging.py` fails if a file in the package is
neither carried by the spec nor excluded in it with a reason.

## The macOS build is tested; the Windows build is not

The macOS `.app` was built and opened on the machine this project is
developed on. The Windows script has never been run: PyInstaller freezes the
interpreter and the libraries of the machine it runs on, so a Windows
executable can only be built on Windows, and there is no Windows machine
here. It is written from the same spec, and whoever runs it first should
expect to adjust it and should record what it took.

## Neither build is signed, and that is visible to whoever opens it

- **macOS**: an unsigned app shows "PIEZO1 Viewer cannot be opened because
  the developer cannot be verified". The way past it is **right-click the
  app, choose Open, then Open again** — once, per computer. A plain
  double-click gives the refusal with no way forward, which is where most
  people stop.
- **Windows**: SmartScreen shows "Windows protected your PC". **More info →
  Run anyway**, once.

Signing removes both. macOS signing and notarisation need an Apple Developer
account (99 USD a year); Windows needs a code-signing certificate. Those are
decisions for whoever distributes the viewer, not steps a build script can
take, which is why the scripts stop short of them and say so.

## What to tell whoever receives it

**It is one download and no installation.** On macOS, drag `PIEZO1
Viewer.app` to Applications. On Windows, keep the whole `PIEZO1 Viewer`
folder together and make a shortcut to `PIEZO1 Viewer.exe` inside it — the
`.exe` alone will not run.

**It downloads structures the first time you ask for one.** The build carries
the curated annotation, the shaders and the code; it carries no PDB entry,
no paper and no reference PDF. The first structure you open is fetched from
the PDB, which needs a network connection, and the viewer says so while it
waits.

**It needs OpenGL 4.1**, which every Mac since 2012 and essentially every
Windows machine with current graphics drivers has. On a machine without it
the window opens and says that, rather than drawing nothing.

## Size and build time

The bundle is about 400-600 MB unpacked, most of it Qt, SciPy and NumPy, and
takes ten to fifteen minutes to build the first time. Nothing in it is a
download the project made: `data/` and `ref/` are excluded deliberately, as
they are from the wheel.
