#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$ROOT_DIR/.venv-coqui"

echo "=== Coqui XTTS v2 setup ==="
echo "    (TTS requires Python 3.9–3.11; uses separate venv: .venv-coqui)"
echo ""

# Find Python 3.11 or 3.10 or 3.9
PY=""
for candidate in \
    /opt/homebrew/bin/python3.11 \
    /usr/local/bin/python3.11 \
    "$(command -v python3.11 2>/dev/null || true)" \
    /opt/homebrew/bin/python3.10 \
    /usr/local/bin/python3.10 \
    "$(command -v python3.10 2>/dev/null || true)" \
    /opt/homebrew/bin/python3.9 \
    /usr/local/bin/python3.9 \
    "$(command -v python3.9 2>/dev/null || true)"; do
  if [ -n "$candidate" ] && [ -x "$candidate" ]; then
    PY="$candidate"
    break
  fi
done

if [ -z "$PY" ]; then
  echo "ERROR: Python 3.9–3.11 not found."
  echo ""
  echo "Coqui TTS does not support Python 3.12+."
  echo "Install Python 3.11 via Homebrew:"
  echo "  brew install python@3.11"
  echo ""
  echo "Then re-run: ./download-coqui.sh"
  exit 1
fi

PY_VER=$("$PY" --version 2>&1)
echo "[0/2] Using $PY_VER at $PY"

# Create venv if missing
if [ ! -f "$VENV/bin/pip" ]; then
  echo "[0/2] Creating .venv-coqui ..."
  "$PY" -m venv "$VENV"
  echo "      Done."
fi

echo "[1/2] Installing TTS (Coqui) + soundfile ..."
echo "      (PyTorch + зависимости ~1-2 ГБ, займёт 10-20 минут)"
"$VENV/bin/pip" install --quiet --upgrade pip
"$VENV/bin/pip" install TTS soundfile
# Pin transformers: newer versions (4.40+) removed BeamSearchScorer used by Coqui TTS
"$VENV/bin/pip" install "transformers==4.33.0"
echo "      Done."

echo "[2/2] The XTTS v2 model (~2 GB) will be downloaded automatically"
echo "      on first server start (./start-coqui.sh)."
echo "      Model location: ~/.local/share/tts/tts_models--multilingual--multi-dataset--xtts_v2/"
echo ""
echo "=== Done! Start server with: ./start-coqui.sh ==="
