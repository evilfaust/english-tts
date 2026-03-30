# English TTS — Инструмент аудирования для кафедры английского языка

Standalone-проект: синтез речи для подготовки аудиоматериалов по английскому языку.
Изначально был частью платформы **Lemma** (математика), выделен в отдельный проект для кафедры английского языка.

---

## Что умеет

- Озвучивание любого текста через 4 движка синтеза речи
- 20 голосов (британские и американские, мужские и женские)
- Клонирование голоса — запись или загрузка образца, синтез в этом голосе
- Смешивание двух голосов (Kokoro)
- Многоязычный синтез: английский, русский, немецкий, французский, испанский, японский, китайский и др.
- Регулировка скорости, высоты тона, громкости
- Скачивание результата в формате WAV

---

## Архитектура

```
english-tts/
├── frontend/
│   └── EnglishTTS.jsx        # React-компонент (UI)
├── backend/
│   ├── server.py             # Piper TTS сервер       (порт 5050)
│   ├── server-kokoro.py      # Kokoro ONNX сервер     (порт 5052)
│   ├── server-coqui.py       # Coqui XTTS v2 сервер   (порт 5051)
│   ├── start.sh              # Запуск Piper
│   ├── start-kokoro.sh       # Запуск Kokoro
│   ├── start-coqui.sh        # Запуск Coqui
│   ├── download-voice.sh     # Загрузка моделей Piper
│   ├── download-kokoro.sh    # Загрузка моделей Kokoro
│   ├── download-coqui.sh     # Загрузка моделей Coqui
│   └── SERVERS.md            # Техническая документация серверов
└── .env.example              # Переменные окружения
```

Фронтенд — это один React-компонент (`EnglishTTS.jsx`), который общается с локальными Python-серверами по HTTP.
PocketBase и другие внешние сервисы **не используются** — проект полностью автономен.

---

## Движки синтеза речи

### 1. Browser (встроенный в браузер)
- Использует Web Speech API
- Не требует установки ничего
- Качество зависит от браузера и ОС
- Поддерживает регулировку скорости, высоты, громкости

### 2. Piper (рекомендуется для быстрого синтеза)
- Локальный ONNX-движок, работает офлайн
- Очень быстрый (~0.2 с на фразу)
- Голоса: `en_US-lessac-medium` (женский), `en_US-ryan-medium` (мужской), `en_GB-alan-medium` (британский)
- Требует Python 3.11–3.12 и бинарник `piper`
- Сервер: порт **5050**

### 3. Kokoro (рекомендуется для высокого качества)
- Локальный ONNX-движок, работает офлайн
- Высокое качество, естественная речь
- **20 голосов**: 8 британских + 12 американских (мужские и женские)
- Смешивание двух голосов с регулировкой пропорции
- Требует Python 3.x + `kokoro-onnx`
- Сервер: порт **5052**

**Голоса Kokoro:**
| Тип | Голоса |
|-----|--------|
| Британский женский | bf_emma, bf_alice, bf_isabella, bf_lily |
| Британский мужской | bm_george, bm_daniel, bm_lewis, bm_fable |
| Американский женский | af_heart, af_sarah, af_nova, af_bella, af_jessica, af_river |
| Американский мужской | am_michael, am_adam, am_echo, am_eric, am_liam, am_onyx |

### 4. Coqui XTTS v2 (клонирование голоса)
- Многоязычная модель XTTS v2 (~2 ГБ)
- Клонирование голоса из 6-секундного аудиообразца
- Встроенные спикеры XTTS v2
- Поддерживаемые языки: EN, RU, ES, FR, DE, JA, ZH, PT, IT
- Требует Python 3.10–3.11 + `coqui-tts` + PyTorch
- Первый запуск загружает модель (~2 ГБ)
- Сервер: порт **5051**

---

## Установка и запуск

### Требования
- Python 3.10+ (3.11 рекомендуется для Coqui)
- Python 3.11–3.12 для Piper
- ~5 ГБ свободного места (все модели)
- macOS / Linux (Windows не тестировался)

### Шаг 1 — Piper

```bash
cd backend

# Установить Piper
python3 -m pip install --user piper-tts

# Если piper не найден, добавить в PATH:
export PATH="$HOME/Library/Python/3.12/bin:$PATH"

# Скачать голос (по умолчанию en_US-lessac-medium, ~60 МБ)
./download-voice.sh

# Запустить сервер
./start.sh
# → http://127.0.0.1:5050
```

### Шаг 2 — Kokoro

```bash
cd backend

# Установить зависимости
pip install kokoro-onnx soundfile numpy

# Скачать модели (~300 МБ)
./download-kokoro.sh

# Запустить сервер
./start-kokoro.sh
# → http://127.0.0.1:5052
```

### Шаг 3 — Coqui XTTS v2

```bash
cd backend

# Установить зависимости (Python 3.10–3.11)
pip install coqui-tts torch torchaudio

# Запустить сервер (первый запуск скачает модель ~2 ГБ)
./start-coqui.sh
# → http://127.0.0.1:5051
```

### Шаг 4 — Фронтенд

Компонент `frontend/EnglishTTS.jsx` написан на React + Ant Design.
Встроить его в любое React-приложение:

```bash
# Зависимости
npm install antd react react-dom
```

Скопировать `EnglishTTS.jsx` в проект и подключить:

```jsx
import EnglishTTS from './EnglishTTS';

function App() {
  return <EnglishTTS />;
}
```

Создать `.env` из `.env.example`:

```bash
cp .env.example .env
# Отредактировать при необходимости (порты серверов)
```

Если хочется минимальный standalone HTML без React — компонент легко переписать на чистый JS,
т.к. он только делает `fetch()` к Python-серверам и воспроизводит WAV через Web Audio API.

---

## API серверов

### Piper (порт 5050)

```
POST /tts
Body: { "text": "Hello students", "voice": "en_US-lessac-medium" }
Response: audio/wav

GET /health
Response: { "status": "ok" }
```

### Kokoro (порт 5052)

```
POST /tts
Body: {
  "text": "Hello",
  "voice": "bf_emma",
  "speed": 1.0,
  "voice2": "bm_george",   // опционально — второй голос для смешивания
  "mix": 0.3               // 0.0 = только voice, 1.0 = только voice2
}
Response: audio/wav

GET /health
Response: { "status": "ok", "engine": "kokoro" }
```

### Coqui XTTS v2 (порт 5051)

```
GET  /speakers
Response: { "speakers": ["Ana Florence", "Claribel Dervla", ...] }

GET  /voices
Response: { "voices": ["teacher_voice", ...] }   // сохранённые клоны

POST /voices
Body: { "name": "teacher_voice", "audio_b64": "<base64 WAV>" }
Response: { "name": "teacher_voice", "voices": [...] }

DELETE /voices/{name}
Response: { "voices": [...] }

POST /tts
Body: {
  "text": "Good morning",
  "language": "en",
  "speaker": "Ana Florence"     // встроенный спикер
  // ИЛИ
  "voice_name": "teacher_voice" // клонированный голос
}
Response: audio/wav

GET /health
Response: { "status": "ok", "engine": "coqui" }
```

---

## Переменные окружения серверов

### Piper
| Переменная | По умолчанию | Описание |
|-----------|-------------|---------|
| `PIPER_PORT` | `5050` | Порт сервера |
| `PIPER_HOST` | `127.0.0.1` | Хост |
| `PIPER_MODELS_DIR` | `./models` | Директория с голосами |
| `PIPER_DEFAULT_VOICE` | `en_US-lessac-medium` | Голос по умолчанию |
| `PIPER_BIN` | — | Явный путь к бинарнику piper |
| `PIPER_MAX_TEXT_CHARS` | `5000` | Максимум символов |

### Kokoro
| Переменная | По умолчанию | Описание |
|-----------|-------------|---------|
| `KOKORO_PORT` | `5052` | Порт сервера |
| `KOKORO_HOST` | `127.0.0.1` | Хост |
| `KOKORO_MODELS_DIR` | `./kokoro-models` | Директория с моделями |
| `KOKORO_DEFAULT_VOICE` | `bf_emma` | Голос по умолчанию |
| `KOKORO_MAX_TEXT_CHARS` | `5000` | Максимум символов |

### Coqui
| Переменная | По умолчанию | Описание |
|-----------|-------------|---------|
| `COQUI_PORT` | `5051` | Порт сервера |
| `COQUI_HOST` | `127.0.0.1` | Хост |
| `COQUI_VOICES_DIR` | `./coqui-voices` | Директория с клонами голосов |
| `COQUI_MAX_TEXT_CHARS` | `3000` | Максимум символов |

---

## Идеи для развития проекта

- **Веб-интерфейс** — самостоятельная HTML-страница (без React) для использования в браузере без сборки
- **Пакетная генерация** — загрузить список фраз → получить ZIP с WAV-файлами
- **Сохранение пресетов** — сохранять настройки голоса и скорости для конкретного преподавателя
- **Интеграция с PocketBase** — хранить аудиоматериалы в базе данных, привязывать к урокам
- **Деплой на сервер** — серверы можно запустить на VPS, тогда не нужен локальный Python
- **Docker** — упаковать каждый TTS-сервер в контейнер для простого развёртывания
- **Аудио-тест для студентов** — страница, где студент прослушивает аудио и вводит ответ

---

## Технический стек

| Слой | Технология |
|------|-----------|
| Фронтенд | React 18, Ant Design 5 |
| Piper-сервер | Python 3.12, piper-tts (ONNX) |
| Kokoro-сервер | Python 3.x, kokoro-onnx, soundfile |
| Coqui-сервер | Python 3.11, coqui-tts, PyTorch |
| Аудио | Web Audio API (AudioContext), WAV |
| HTTP | стандартная библиотека Python (http.server) |

---

## Контакт

Проект выделен из платформы **Lemma** (lemma.oipav.ru) — платформы для учителей математики.
По вопросам интеграции и доработки — связаться с разработчиком Lemma.
