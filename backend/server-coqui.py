#!/usr/bin/env python3
"""
Coqui XTTS v2 TTS server with voice cloning and built-in speakers.

Routes:
  GET  /health
  GET  /speakers                      → {speakers: [...]}        built-in XTTS v2 speakers
  GET  /voices                        → {voices: [...]}          user-recorded clones
  POST /voices  {name, audio_b64}     → {name, voices: [...]}
  DELETE /voices/{name}               → {voices: [...]}
  POST /tts {text, language,
             speaker?   (built-in)
             voice_name? (clone)}     → audio/wav
Port: 5051
"""
import base64
import io
import json
import os
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from socketserver import ThreadingMixIn

BASE_DIR = Path(__file__).resolve().parent
VOICES_DIR = Path(os.environ.get("COQUI_VOICES_DIR", BASE_DIR / "coqui-voices"))
MAX_TEXT_CHARS = int(os.environ.get("COQUI_MAX_TEXT_CHARS", "3000"))

_tts = None


def _patch_torch_load():
    """PyTorch 2.6 changed torch.load default weights_only=True which breaks Coqui.
    Patch it back to False for trusted local model files."""
    try:
        import torch
        import functools
        orig = torch.load
        @functools.wraps(orig)
        def _load(*args, **kwargs):
            kwargs.setdefault("weights_only", False)
            return orig(*args, **kwargs)
        torch.load = _load
    except Exception:
        pass


def get_tts():
    global _tts
    if _tts is None:
        _patch_torch_load()
        from TTS.api import TTS
        print("[coqui] Loading XTTS v2 (first run downloads ~2 GB)...")
        _tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2", gpu=False)
        print("[coqui] Model ready.")
    return _tts


def list_voices():
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(p.stem for p in VOICES_DIR.glob("*.wav"))


def save_voice(name: str, wav_bytes: bytes) -> str:
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^\w\-]", "_", name)[:64]
    (VOICES_DIR / f"{safe}.wav").write_bytes(wav_bytes)
    return safe


def delete_voice(name: str) -> bool:
    p = VOICES_DIR / f"{name}.wav"
    if p.exists():
        p.unlink()
        return True
    return False


# Known built-in XTTS v2 speakers (from speakers_xtts.pth bundled with the model)
_XTTS_V2_SPEAKERS = sorted([
    "Abrahan Mack", "Adde Michal", "Baldur Sanjin", "Claribel Duvall",
    "Craig Gutsy", "Damien Black", "Dante Dixie", "Dionisio Schuyler",
    "Gitta Nikolina", "Ilkin Urbano", "Kazuhiko Atallah", "Leonidas Farantouris",
    "Ludvig Milivoj", "Maja Ruoho", "Nova Hogarth", "Royston Min",
    "Tammie Ema", "Viktor Eka", "Wulf Carlevaro",
])


def list_speakers() -> list:
    """Return built-in XTTS v2 speaker names."""
    tts = get_tts()

    # 1. Standard property (works for most multi-speaker models)
    try:
        spk = tts.speakers
        if spk:
            print(f"[coqui] speakers via tts.speakers: {len(spk)}")
            return sorted(spk)
    except Exception as e:
        print(f"[coqui] tts.speakers error: {e}")

    # 2. XTTS v2 stores speakers in synthesizer.tts_model.speaker_manager
    try:
        sm = tts.synthesizer.tts_model.speaker_manager
        if sm is not None:
            names = list(sm.speakers.keys()) if (hasattr(sm, "speakers") and sm.speakers) else []
            if not names and hasattr(sm, "speaker_names"):
                names = list(sm.speaker_names)
            if names:
                print(f"[coqui] speakers via speaker_manager: {len(names)}")
                return sorted(names)
    except Exception as e:
        print(f"[coqui] speaker_manager error: {e}")

    # 3. Hardcoded fallback — known XTTS v2 built-in speakers
    print("[coqui] using hardcoded XTTS v2 speaker list")
    return _XTTS_V2_SPEAKERS


def synthesize(text: str, language: str, voice_path: str = None, speaker: str = None) -> bytes:
    import soundfile as sf
    tts = get_tts()
    if speaker:
        wav = tts.tts(text=text, speaker=speaker, language=language)
    elif voice_path:
        wav = tts.tts(text=text, speaker_wav=voice_path, language=language)
    else:
        raise ValueError("Either 'speaker' (built-in) or 'voice_name' (clone) is required")
    buf = io.BytesIO()
    sf.write(buf, wav, 24000, format="WAV")
    return buf.getvalue()


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def _read_json(self):
        try:
            n = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            n = 0
        body = self.rfile.read(n) if n else b""
        try:
            return json.loads(body.decode("utf-8")) if body else {}
        except json.JSONDecodeError:
            return None

    def _json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.rstrip("/")
        if path == "/health":
            self._json(200, {"status": "ok", "engine": "coqui-xtts-v2"})
        elif path == "/speakers":
            try:
                self._json(200, {"speakers": list_speakers()})
            except Exception as exc:
                self._json(500, {"error": str(exc)})
        elif path == "/voices":
            self._json(200, {"voices": list_voices()})
        else:
            self._json(404, {"error": "Not found"})

    def do_POST(self):
        path = self.path.rstrip("/")

        if path == "/tts":
            payload = self._read_json()
            if payload is None:
                self._json(400, {"error": "Invalid JSON"})
                return

            text = str(payload.get("text", "")).strip()
            if not text:
                self._json(400, {"error": "text is required"})
                return
            if len(text) > MAX_TEXT_CHARS:
                self._json(400, {"error": f"Text too long (>{MAX_TEXT_CHARS})"})
                return

            language = str(payload.get("language", "en")).strip() or "en"
            voice_name = str(payload.get("voice_name", "")).strip()
            speaker    = str(payload.get("speaker", "")).strip()

            if speaker:
                # Built-in XTTS v2 speaker
                try:
                    audio_bytes = synthesize(text, language, speaker=speaker)
                except Exception as exc:
                    print(f"[coqui] synthesis error: {exc}")
                    self._json(500, {"error": str(exc)})
                    return
            elif voice_name:
                # User-recorded clone
                voice_path = VOICES_DIR / f"{voice_name}.wav"
                if not voice_path.exists():
                    self._json(404, {"error": f"Voice '{voice_name}' not found"})
                    return
                try:
                    audio_bytes = synthesize(text, language, voice_path=str(voice_path))
                except Exception as exc:
                    print(f"[coqui] synthesis error: {exc}")
                    self._json(500, {"error": str(exc)})
                    return
            else:
                self._json(400, {"error": "Provide 'speaker' (built-in) or 'voice_name' (clone)"})
                return

            self.send_response(200)
            self._cors()
            self.send_header("Content-Type", "audio/wav")
            self.send_header("Content-Length", str(len(audio_bytes)))
            self.end_headers()
            self.wfile.write(audio_bytes)

        elif path == "/voices":
            payload = self._read_json()
            if payload is None:
                self._json(400, {"error": "Invalid JSON"})
                return

            name = str(payload.get("name", "")).strip()
            audio_b64 = payload.get("audio_b64", "")

            if not name:
                self._json(400, {"error": "name is required"})
                return
            if not audio_b64:
                self._json(400, {"error": "audio_b64 is required"})
                return

            try:
                wav_bytes = base64.b64decode(audio_b64)
                saved = save_voice(name, wav_bytes)
            except Exception as exc:
                print(f"[coqui] save voice error: {exc}")
                self._json(500, {"error": str(exc)})
                return

            self._json(200, {"name": saved, "voices": list_voices()})

        else:
            self._json(404, {"error": "Not found"})

    def do_DELETE(self):
        m = re.match(r"^/voices/([^/]+)$", self.path)
        if m:
            name = m.group(1)
            if delete_voice(name):
                self._json(200, {"voices": list_voices()})
            else:
                self._json(404, {"error": f"Voice '{name}' not found"})
        else:
            self._json(404, {"error": "Not found"})

    def log_message(self, fmt, *args):
        print(f"[coqui] {fmt % args}")


if __name__ == "__main__":
    host = os.environ.get("COQUI_HOST", "127.0.0.1")
    port = int(os.environ.get("COQUI_PORT", "5051"))
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    try:
        get_tts()
    except Exception as e:
        print(f"[coqui] WARNING: preload failed: {e}")
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Coqui XTTS v2 server on http://{host}:{port}")
    server.serve_forever()
