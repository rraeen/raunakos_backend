# Agent Runtime Backend

Reusable Python backend that powers an AI agent (Agent Runtime Platform).

## Requirements

- Python 3.11+
- MongoDB Atlas connection string
- Kimi API key

## Setup

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
pip install -e ".[dev]"
copy .env.example .env
```

Fill `.env` with `MONGODB_URI`, `JWT_SECRET`, and `KIMI_API_KEY`.

## Run

```bash
python run.py
```

Or:

```bash
uvicorn main:app --reload --port 8000
```

- Health: http://192.168.1.20:8000/health (or http://127.0.0.1:8000/health)
- Docs: http://192.168.1.20:8000/docs
- WebSocket chat: `ws://192.168.1.20:8000/ws/chat?token=<JWT>`

The server binds to `0.0.0.0:8000` so it is reachable on your LAN IP.

## Main APIs

| Method | Path | Auth |
|--------|------|------|
| POST | `/api/auth/register` | No |
| POST | `/api/auth/login` | No |
| GET | `/api/auth/me` | Yes |
| POST | `/api/chat/message` | Yes |
| GET | `/api/chat/history/{id}` | Yes |
| CRUD | `/api/tasks` | Yes |
| CRUD | `/api/memory` | Yes |
| POST/GET/DELETE | `/api/knowledge` | Yes |
| GET/POST | `/api/tools` | Yes |
| GET/POST | `/api/runtime/*` | Yes |
| GET/PATCH | `/api/users/profile` | Yes |
| POST/DELETE | `/api/devices/*` | Yes |
| POST | `/api/notifications/test/*` | Yes |

## WebSocket protocol

Connect with JWT query param, then send:

```json
{"type":"chat.message","conversation_id":null,"message":"Hello"}
```

Server events: `connected`, `status`, `token`, `done`, `outbound_event`, `error`.

Active sockets are registered so outbound events prefer WebSocket when the user is online; otherwise FCM is used.

## Push notifications (FCM)

1. Place your Firebase service account JSON at `secrets/firebase-service-account.json` (or set `FIREBASE_CREDENTIALS_PATH`).
2. After login, Android registers the device token:

```http
POST /api/devices/register
{"fcm_token":"...","platform":"android","device_id":"optional"}
```

3. Test delivery (no planner/LLM):

```http
POST /api/notifications/test/message
{"text":"Hi Raunak","speak":true}
```

- App open with WS connected → channel `websocket`
- App closed / offline → channel `firebase` (requires credentials + registered token)
- Every attempt is logged in Mongo `notification_logs`

```env
FIREBASE_CREDENTIALS_PATH=secrets/firebase-service-account.json
FIREBASE_ENABLED=true
```

## Embeddings / RAG

Knowledge upload uses local **SentenceTransformer** `all-MiniLM-L6-v2` (384-dim) and stores vectors in MongoDB (`knowledge.embedding`).

No OpenAI credits required. First run downloads the model once.

Search uses cosine similarity (keyword fallback if embeddings are missing).

```env
EMBEDDING_PROVIDER=minilm
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

**Important:** Re-upload knowledge after switching from OpenAI — old 1536-dim vectors are incompatible with MiniLM.

```bash
python -m scripts.create_indexes
python -m scripts.seed_db
```

## Lint

```bash
ruff check .
```

## Docker

Multi-stage, CPU-only build (avoids pulling CUDA torch via `sentence-transformers`).
Secrets (`.env`, `firebase-credentials.json`, `google-services.json`, `secrets/`) are
excluded from the image via `.dockerignore` — pass them in at runtime instead.

Build the image:

```bash
docker build -t agent-runtime-backend .
```

Run it (mounting your local secrets/env instead of baking them in):

```bash
docker run -d \
  --name agent-runtime \
  -p 8000:8000 \
  --env-file .env \
  -v "$(pwd)/firebase-credentials.json:/app/firebase-credentials.json:ro" \
  agent-runtime-backend
```

Check image size:

```bash
docker images agent-runtime-backend
```

Verify it's healthy:

```bash
curl http://localhost:8000/health
```

Useful lifecycle commands:

```bash
docker logs -f agent-runtime      # follow logs
docker stop agent-runtime         # stop the container
docker rm agent-runtime           # remove the stopped container
docker start agent-runtime        # start it again
docker exec -it agent-runtime sh  # shell into the running container
```

Rebuild after code changes:

```bash
docker stop agent-runtime && docker rm agent-runtime
docker build -t agent-runtime-backend .
docker run -d --name agent-runtime -p 8000:8000 --env-file .env \
  -v "$(pwd)/firebase-credentials.json:/app/firebase-credentials.json:ro" \
  agent-runtime-backend
```
