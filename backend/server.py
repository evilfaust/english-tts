#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = Path(os.environ.get("PIPER_MODELS_DIR", BASE_DIR / "models")).expanduser()
DEFAULT_VOICE = os.environ.get("PIPER_DEFAULT_VOICE", "en_US-lessac-medium")
MAX_TEXT_CHARS = int(os.environ.get("PIPER_MAX_TEXT_CHARS", "5000"))


def find_piper_bin() -> str | None:
    if os.environ.get("PIPER_BIN"):
        return os.environ["PIPER_BIN"]

    found = shutil.which("piper")
    if found:
        return found

    candidates = [
        Path.home() / "Library/Python/3.12/bin/piper",
        Path.home() / "Library/Python/3.11/bin/piper",
        Path.home() / ".local/bin/piper",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)

    return None


def resolve_voice(voice: str | None) -> Path | None:
    if not voice:
        voice = DEFAULT_VOICE

    voice = voice.strip()
    if not voice:
        return None

    voice_path = Path(voice).expanduser()
    if voice_path.is_file() and voice_path.suffix == ".onnx":
        return voice_path

    candidate = MODELS_DIR / voice / f"{voice}.onnx"
    if candidate.exists():
        return candidate

    candidate = MODELS_DIR / f"{voice}.onnx"
    if candidate.exists():
        return candidate

    return None


def synthesize(text: str, voice: str | None) -> bytes:
    piper_bin = find_piper_bin()
    if not piper_bin:
        raise RuntimeError("Piper binary not found. Install piper-tts and ensure 'piper' is in PATH.")

    model_path = resolve_voice(voice)
    if not model_path:
        raise FileNotFoundError("Voice model not found. Download a model and set PIPER_DEFAULT_VOICE or pass voice.")

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        output_path = tmp.name

    try:
        cmd = [piper_bin, "--model", str(model_path), "--output_file", output_path]
        subprocess.run(cmd, input=text.encode("utf-8"), check=True)
        with open(output_path, "rb") as audio_file:
            return audio_file.read()
    finally:
        try:
            os.remove(output_path)
        except OSError:
            pass


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class Handler(BaseHTTPRequestHandler):
    def _set_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._set_cors()
        self.end_headers()

    def do_GET(self):
        if self.path.rstrip("/") == "/health":
            self.send_response(200)
            self._set_cors()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
            return

        self.send_response(404)
        self._set_cors()
        self.end_headers()

    def do_POST(self):
        if self.path.rstrip("/") != "/tts":
            self.send_response(404)
            self._set_cors()
            self.end_headers()
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0

        body = self.rfile.read(length) if length else b""

        try:
            payload = json.loads(body.decode("utf-8")) if body else {}
        except json.JSONDecodeError:
            self._send_error(400, "Invalid JSON")
            return

        text = str(payload.get("text", "")).strip()
        if not text:
            self._send_error(400, "Text is required")
            return

        if len(text) > MAX_TEXT_CHARS:
            self._send_error(400, f"Text is слишком длинный (>{MAX_TEXT_CHARS} символов)")
            return

        voice = payload.get("voice")

        try:
            audio_bytes = synthesize(text, voice)
        except Exception as exc:
            print(f"[piper] error: {exc}")
            self._send_error(500, str(exc))
            return

        self.send_response(200)
        self._set_cors()
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(audio_bytes)))
        self.end_headers()
        self.wfile.write(audio_bytes)

    def _send_error(self, status: int, message: str):
        self.send_response(status)
        self._set_cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        payload = json.dumps({"error": message}).encode("utf-8")
        self.wfile.write(payload)


if __name__ == "__main__":
    host = os.environ.get("PIPER_HOST", "127.0.0.1")
    port = int(os.environ.get("PIPER_PORT", "5050"))
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Piper server listening on http://{host}:{port}")
    server.serve_forever()
