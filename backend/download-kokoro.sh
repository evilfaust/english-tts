#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MODELS_DIR="$ROOT_DIR/kokoro-models"
VENV="$ROOT_DIR/.venv"

echo "=== Kokoro TTS setup ==="

# Install Python deps
echo "[1/3] Installing kokoro-onnx + soundfile ..."
"$VENV/bin/pip" install --quiet kokoro-onnx soundfile
echo "      Done."

# Download model files
mkdir -p "$MODELS_DIR"

ONNX_FILE="$MODELS_DIR/kokoro-v1.0.onnx"
VOICES_FILE="$MODELS_DIR/voices-v1.0.bin"

BASE_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"

if [[ -f "$ONNX_FILE" ]]; then
  echo "[2/3] kokoro-v1.0.onnx already exists, skipping."
else
  echo "[2/3] Downloading kokoro-v1.0.onnx (~310 MB) ..."
  curl -L --progress-bar "$BASE_URL/kokoro-v1.0.onnx" -o "$ONNX_FILE"
  echo "      Saved to $ONNX_FILE"
fi

if [[ -f "$VOICES_FILE" ]]; then
  echo "[3/3] voices-v1.0.bin already exists, skipping."
else
  echo "[3/3] Downloading voices-v1.0.bin (~12 MB) ..."
  curl -L --progress-bar "$BASE_URL/voices-v1.0.bin" -o "$VOICES_FILE"
  echo "      Saved to $VOICES_FILE"
fi

echo ""
echo "=== Done! Start server with: ./start-kokoro.sh ==="
