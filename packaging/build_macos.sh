#!/usr/bin/env bash
# Build "PIEZO1 Viewer.app" from this checkout. Run it on a Mac with the
# project's environment active:
#
#     bash packaging/build_macos.sh [output directory]
#
# It installs PyInstaller into a scratch directory rather than into your
# environment, builds with packaging/piezo1.spec, and leaves the .app in
# dist/ (or the directory you name). Ten to fifteen minutes and about 1 GB
# of scratch space the first time.
#
# What this does NOT do: sign or notarize the app. An unsigned app shows
# Gatekeeper's "cannot be opened because the developer cannot be verified"
# on every Mac but the one that built it, and the person opening it has to
# right-click ▸ Open once. Signing needs an Apple Developer account, which
# is a decision for whoever distributes this, not a step a script can take.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
out="${1:-$root/dist}"
scratch="${TMPDIR:-/tmp}/piezo1-build-tools"
python="${PYTHON:-python3}"

echo "building from $root with $("$python" -V)"
"$python" -c "import PyQt6, moderngl" || {
  echo "PyQt6 and moderngl must be importable: the viewer is what is being
packaged. Activate the project environment first." >&2
  exit 1
}

"$python" -m pip install --quiet --upgrade --target "$scratch" \
  "pyinstaller>=6.6" "pyinstaller-hooks-contrib>=2024.6"

cd "$root"
PYTHONPATH="$scratch${PYTHONPATH:+:$PYTHONPATH}" \
  "$python" -m PyInstaller --noconfirm --clean \
  --distpath "$out" --workpath "${TMPDIR:-/tmp}/piezo1-build" \
  packaging/piezo1.spec

echo
echo "checking the bundle is whole (no display needed)..."
"$out/PIEZO1 Viewer.app/Contents/MacOS/PIEZO1 Viewer" --self-test || {
  echo "the built app is MISSING something — see the PROBLEM lines above" >&2
  exit 1
}

echo
echo "built: $out/PIEZO1 Viewer.app"
echo "first run on another Mac: right-click the app, choose Open, then Open"
echo "again — it is not signed, and Gatekeeper refuses a double-click."
