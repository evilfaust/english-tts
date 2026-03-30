#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [[ -x "$ROOT_DIR/.venv/bin/piper" ]]; then
  export PIPER_BIN="$ROOT_DIR/.venv/bin/piper"
  export PATH="$ROOT_DIR/.venv/bin:$PATH"
else
  export PATH="$HOME/Library/Python/3.12/bin:$PATH"
fi

python3 "$ROOT_DIR/server.py"
