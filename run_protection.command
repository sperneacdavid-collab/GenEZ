#!/usr/bin/env bash
# Launcher: double-click this on macOS to start the protection script without typing
# It activates the .venv in the repo (if present) and runs main.py in the background.

set -e
cd "$(dirname "$0")"

# Prefer the venv python if available
if [ -f ".venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    source .venv/bin/activate
    PY="$VIRTUAL_ENV/bin/python"
    if [ -z "$PY" ]; then
        PY="$(which python3 || which python)"
    fi
else
    PY="$(which python3 || which python)"
fi

# Run the script in the background, detach from terminal
"$PY" "$(pwd)/main.py" >/dev/null 2>&1 &

disown

exit 0
