# Build PIEZO1 Viewer.exe from this checkout. Run it on Windows, in the
# project's environment:
#
#     powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
#
# It installs PyInstaller into a scratch directory rather than into your
# environment, builds with packaging\piezo1.spec, and leaves the folder
# "PIEZO1 Viewer" in dist\. Inside it is PIEZO1 Viewer.exe; the whole folder
# is the program, so move the folder, not the .exe alone.
#
# UNVERIFIED. This script has not been run: the project is developed on
# macOS, where a Windows executable cannot be built — PyInstaller freezes the
# interpreter and libraries of the machine it runs on. It is written from the
# same spec the macOS build uses and is expected to need adjustment on first
# use. Whoever runs it first should record what it took.
#
# What it does NOT do: sign the executable. SmartScreen warns about an
# unsigned program ("Windows protected your PC" → More info → Run anyway) on
# every machine that has not seen it before. A code-signing certificate is a
# decision for whoever distributes this.
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$scratch = Join-Path $env:TEMP "piezo1-build-tools"
$python = if ($env:PYTHON) { $env:PYTHON } else { "python" }

Write-Host "building from $root with $(& $python -V)"
& $python -c "import PyQt6, moderngl"
if ($LASTEXITCODE -ne 0) {
  throw "PyQt6 and moderngl must be importable: the viewer is what is being packaged. Activate the project environment first."
}

& $python -m pip install --quiet --upgrade --target $scratch `
  "pyinstaller>=6.6" "pyinstaller-hooks-contrib>=2024.6"

Push-Location $root
try {
  $env:PYTHONPATH = "$scratch;$env:PYTHONPATH"
  & $python -m PyInstaller --noconfirm --clean `
    --distpath (Join-Path $root "dist") `
    --workpath (Join-Path $env:TEMP "piezo1-build") `
    (Join-Path $root "packaging\piezo1.spec")
} finally {
  Pop-Location
}

Write-Host ""
Write-Host "checking the bundle is whole (no display needed)..."
& "$out\PIEZO1 Viewer\PIEZO1 Viewer.exe" --self-test
if ($LASTEXITCODE -ne 0) {
  Write-Error "the built app is MISSING something - see the PROBLEM lines above"
  exit 1
}

Write-Host "built: dist\PIEZO1 Viewer\PIEZO1 Viewer.exe"
Write-Host "Move the whole 'PIEZO1 Viewer' folder, not the .exe on its own."
