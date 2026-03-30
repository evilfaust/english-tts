#!/usr/bin/env python3
import io
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = Path(os.environ.get("KOKORO_MODELS_DIR", BASE_DIR / "kokoro-models")).expanduser()
DEFAULT_VOICE = os.environ.get("KOKORO_DEFAULT_VOICE", "bf_emma")
MAX_TEXT_CHARS = int(os.environ.get("KOKORO_MAX_TEXT_CHARS", "5000"))

_kokoro = None


def get_kokoro():
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        model_path = MODELS_DIR / "kokoro-v1.0.onnx"
        voices_path = MODELS_DIR / "voices-v1.0.bin"
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {model_path}. Run ./download-kokoro.sh first."
            )
        if not voices_path.exists():
            raise FileNotFoundError(
                f"Voices not found: {voices_path}. Run ./download-kokoro.sh first."
            )
        print(f"[kokoro] Loading model from {MODELS_DIR} ...")
        _kokoro = Kokoro(str(model_path), str(voices_path))
        print("[kokoro] Model loaded.")
    return _kokoro


def voice_to_lang(voice: str) -> str:
    """Derive language code from voice name prefix (a* = en-us, b* = en-gb)."""
    if voice.startswith("b"):
        return "en-gb"
    return "en-us"


def synthesize(text: str, voice: str | None, speed: float,
               voice2: str | None = None, mix: float = 0.0) -> bytes:
    import soundfile as sf
    import numpy as np
    kokoro = get_kokoro()
    v = (voice or DEFAULT_VOICE).strip()
    lang = voice_to_lang(v)

    if voice2 and 0.0 < mix <= 1.0:
        v2 = voice2.strip()
        style1 = kokoro.get_voice_style(v)
        style2 = kokoro.get_voice_style(v2)
        blended = (1.0 - mix) * style1 + mix * style2
        samples, sample_rate = kokoro.create(text, voice=blended, speed=speed, lang=lang)
    else:
        samples, sample_rate = kokoro.create(text, voice=v, speed=speed, lang=lang)
    buf = io.BytesIO()
    sf.write(buf, samples, sample_rate, format="WAV")
    return buf.getvalue()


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
            self.wfile.write(b'{"status":"ok","engine":"kokoro"}')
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
            self._send_error(400, f"Text too long (>{MAX_TEXT_CHARS} chars)")
            return

        voice = payload.get("voice")
        voice2 = payload.get("voice2") or None
        try:
            speed = float(payload.get("speed", 1.0))
            speed = max(0.3, min(2.0, speed))
        except (TypeError, ValueError):
            speed = 1.0
        try:
            mix = float(payload.get("mix", 0.0))
            mix = max(0.0, min(1.0, mix))
        except (TypeError, ValueError):
            mix = 0.0

        try:
            audio_bytes = synthesize(text, voice, speed, voice2=voice2, mix=mix)
        except Exception as exc:
            print(f"[kokoro] error: {exc}")
            self._send_error(500, str(exc))
            return

        self.send_response(200)
        self._set_cors()
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(audio_bytes)))
        self.end_headers()
        self.wfile.write(audio_bytes)

    def _send_error(self, status: int, msg: str):
        self.send_response(status)
        self._set_cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"error": msg}).encode("utf-8"))

    def log_message(self, fmt, *args):
        print(f"[kokoro] {fmt % args}")


if __name__ == "__main__":
    host = os.environ.get("KOKORO_HOST", "127.0.0.1")
    port = int(os.environ.get("KOKORO_PORT", "5052"))
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    # Preload model at startup
    try:
        get_kokoro()
    except FileNotFoundError as e:
        print(f"[kokoro] WARNING: {e}")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Kokoro server listening on http://{host}:{port}")
    server.serve_forever()
