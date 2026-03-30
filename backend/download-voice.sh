#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VOICE_NAME="en_US-lessac-medium"
VOICE_DIR="$ROOT_DIR/models/$VOICE_NAME"

mkdir -p "$VOICE_DIR"

BASE_URL="https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/lessac/medium"

curl -L "$BASE_URL/${VOICE_NAME}.onnx" -o "$VOICE_DIR/${VOICE_NAME}.onnx"
curl -L "$BASE_URL/${VOICE_NAME}.onnx.json" -o "$VOICE_DIR/${VOICE_NAME}.onnx.json"

echo "Downloaded $VOICE_NAME to $VOICE_DIR"
