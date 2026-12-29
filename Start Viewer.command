#!/usr/bin/env bash
# macOS: double-click in Finder to start the desktop viewer.
# It keeps running after this window closes.
if "$(dirname "$0")/scripts/viewer.sh" start; then
  echo; echo "You can close this window. To stop the viewer, double-click Stop Viewer.command."
else
  echo; read -r -p "Something went wrong (see above). Press Return to close."
fi
