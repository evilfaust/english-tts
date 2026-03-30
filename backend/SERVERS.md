# Piper TTS Server (local)

Локальный HTTP-сервер для озвучки текста через Piper.

## Быстрый старт

1. Установить Piper:

```bash
python3 -m pip install --user piper-tts
```

Если команда `piper` не находится, добавьте в PATH:

```bash
export PATH="$HOME/Library/Python/3.12/bin:$PATH"
```

2. Скачать голос (по умолчанию `en_US-lessac-medium`):

```bash
./download-voice.sh
```

3. Запустить сервер:

```bash
./start.sh
```

Сервер поднимется на `http://127.0.0.1:5050`.

## API

`POST /tts`

```json
{
  "text": "Hello students",
  "voice": "en_US-lessac-medium"
}
```

Ответ: `audio/wav`.

`GET /health` → `{ "status": "ok" }`

## Переменные окружения

- `PIPER_PORT` (default `5050`)
- `PIPER_HOST` (default `127.0.0.1`)
- `PIPER_MODELS_DIR` (default `./models`)
- `PIPER_DEFAULT_VOICE` (default `en_US-lessac-medium`)
- `PIPER_BIN` (явный путь к бинарнику `piper`)
- `PIPER_MAX_TEXT_CHARS` (default `5000`)

## Голоса

Скрипт `download-voice.sh` использует официальный репозиторий голосов Piper на Hugging Face.
Скачать другие голоса можно, добавив их в `models/<voice>/<voice>.onnx`.

## Coqui TTS (alternative local server)

Запуск Coqui-сервера на отдельном порту (`5051`):

```bash
./start-coqui.sh
```

Сервер поднимется на `http://127.0.0.1:5051`.

По умолчанию используется модель `tts_models/en/ljspeech/tacotron2-DDC`.

Переменные окружения:

- `COQUI_HOST` (default `127.0.0.1`)
- `COQUI_PORT` (default `5051`)
- `COQUI_MODEL` (default `tts_models/en/ljspeech/tacotron2-DDC`)
- `COQUI_MAX_TEXT_CHARS` (default `5000`)

### Troubleshooting Coqui

Если `/tts` возвращает ошибку про `Coqui import failed` или `Model file not found in the output path`:

```bash
cd /Users/evilfaust/Documents/APP/generation-test/ege-tasks/tts-server
rm -rf "$HOME/Library/Application Support/tts/tts_models--en--ljspeech--tacotron2-DDC"
./start-coqui.sh
```

`start-coqui.sh` автоматически проверяет импорт `TTS` и при необходимости ставит совместимые зависимости
(`coqui-tts`, `transformers<5`, `torch`, `torchaudio`, `torchcodec`).

### Download British Coqui voices/models

```bash
cd /Users/evilfaust/Documents/APP/generation-test/ege-tasks/tts-server
./download-coqui-british.sh
```

Скрипт предзагружает:

- `tts_models/en/vctk/vits` (multi-speaker)
- британские `speaker_id`: `p225`, `p226`
