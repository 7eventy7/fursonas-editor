#!/usr/bin/env bash
# Launch the editor against a site folder.
#   ./run.sh ../sonas
#   FURSONAS_SITE=../sonas ./run.sh
# A relative path is resolved from the directory you run this in.
set -euo pipefail

EDITOR_DIR="$(cd "$(dirname "$0")" && pwd)"

if [[ $# -gt 1 ]]; then
  echo "Usage: ./run.sh [site-folder]" >&2
  exit 1
fi

if [[ ! -x "$EDITOR_DIR/.venv/bin/python" ]]; then
  echo "This editor has no virtualenv yet. From the editor folder, run:" >&2
  echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi

if [[ $# -eq 1 ]]; then
  exec "$EDITOR_DIR/.venv/bin/python" "$EDITOR_DIR/app.py" --site "$1"
fi

exec "$EDITOR_DIR/.venv/bin/python" "$EDITOR_DIR/app.py"
