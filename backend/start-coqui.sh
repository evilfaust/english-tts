#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV="$ROOT_DIR/.venv-coqui"

if [ ! -f "$VENV/bin/python" ]; then
  echo "ERROR: .venv-coqui not found. Run ./download-coqui.sh first."
  exit 1
fi

export PATH="$VENV/bin:$PATH"
python "$ROOT_DIR/server-coqui.py"
