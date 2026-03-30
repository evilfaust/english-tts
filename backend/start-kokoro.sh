#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
export PATH="$ROOT_DIR/.venv/bin:$PATH"

python3 "$ROOT_DIR/server-kokoro.py"
