#!/usr/bin/env bash
# Start and stop the desktop viewer (python -m piezo1) in the background.
#
#   scripts/viewer.sh start [viewer options, e.g. --structure 8YEZ]
#   scripts/viewer.sh stop
#   scripts/viewer.sh status
#
# "Start Viewer.command" and "Stop Viewer.command" in the project folder call
# this. Only the viewer started here is ever stopped, never one run by hand.
cd "$(dirname "$0")/.." || exit 1

ENV_NAME="${ENV_NAME:-piezo1}"
PID_FILE=data/viewer.pid
LOG_FILE=data/viewer.log
QUIT_WAIT=15     # seconds to let the window close before forcing it

# The environment's own interpreter, not `conda run`: that would leave a
# wrapper process between the recorded pid and the viewer.
find_python() {
  local base
  for base in "$(conda info --base 2>/dev/null)" /opt/anaconda3 \
              /opt/miniconda3 "$HOME/miniconda3" "$HOME/anaconda3" \
              "$HOME/miniforge3"; do
    if [ -n "$base" ] && [ -x "$base/envs/$ENV_NAME/bin/python" ]; then
      echo "$base/envs/$ENV_NAME/bin/python"
      return 0
    fi
  done
  return 1
}

# Prints the pid if our viewer is running. The command line is checked too,
# because a pid left over from before a reboot may belong to something else.
running_pid() {
  local pid
  pid="$(cat "$PID_FILE" 2>/dev/null)"
  [ -n "$pid" ] || return 1
  # Both tests: a shell or editor can have "-m piezo1" in its arguments.
  case "$(ps -p "$pid" -o comm= 2>/dev/null)" in
    */python*) ;;
    *) return 1 ;;
  esac
  case "$(ps -p "$pid" -o command= 2>/dev/null)" in
    *" -u -m piezo1"*) echo "$pid" ;;
    *) return 1 ;;
  esac
}

# The same request as Cmd-Q, so the window's closeEvent runs and the panel
# layout is saved. A plain SIGTERM would skip that.
ask_to_quit() {
  osascript -l JavaScript -e "ObjC.import('AppKit');
    \$.NSRunningApplication.runningApplicationWithProcessIdentifier($1).terminate" \
    >/dev/null 2>&1 || kill "$1" 2>/dev/null
}

start() {
  local pid python
  if pid="$(running_pid)"; then
    echo "The viewer is already running (pid $pid)."
    return 0
  fi
  if ! python="$(find_python)"; then
    echo "No '$ENV_NAME' conda environment found. Create it with: make env"
    return 1
  fi
  mkdir -p data
  nohup "$python" -u -m piezo1 "$@" >"$LOG_FILE" 2>&1 </dev/null &
  pid=$!
  echo "$pid" >"$PID_FILE"
  sleep 3        # long enough for an import or argument error to show
  if ! running_pid >/dev/null; then
    rm -f "$PID_FILE"
    echo "The viewer did not start. End of $LOG_FILE:"
    tail -n 20 "$LOG_FILE"
    return 1
  fi
  echo "Viewer started (pid $pid). Log: $LOG_FILE"
}

stop() {
  local pid i
  if ! pid="$(running_pid)"; then
    rm -f "$PID_FILE"
    echo "No viewer started from here is running."
    return 0
  fi
  ask_to_quit "$pid"
  for ((i = 0; i < QUIT_WAIT * 2; i++)); do
    if ! running_pid >/dev/null; then
      rm -f "$PID_FILE"
      echo "Viewer stopped."
      return 0
    fi
    sleep 0.5
  done
  echo "The viewer did not close within $QUIT_WAIT s; forcing it."
  kill "$pid" 2>/dev/null; sleep 2
  if running_pid >/dev/null; then kill -9 "$pid" 2>/dev/null; sleep 1; fi
  if running_pid >/dev/null; then echo "Could not stop pid $pid."; return 1; fi
  rm -f "$PID_FILE"
  echo "Viewer stopped (the panel layout may not have been saved)."
}

case "${1:-}" in
  start) shift; start "$@" ;;
  stop) stop ;;
  status)
    if pid="$(running_pid)"; then echo "Running (pid $pid)."
    else echo "Not running."; fi ;;
  *) sed -n '2,9p' "$0"; exit 2 ;;
esac
