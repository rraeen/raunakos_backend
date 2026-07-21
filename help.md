# Backend Help — Commands

Run these from:

```bat
cd E:\AndroidStudioProjects\raunakOs_backend\backend
```

Use **Command Prompt (cmd)** unless noted. Prefer **one-line** commands in cmd.

---

## Local (without Docker)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy .env.example .env
```

Fill `.env` with `MONGODB_URI`, `JWT_SECRET`, `KIMI_API_KEY`, and Firebase settings.

```bat
python run.py
```

Or:

```bat
uvicorn main:app --reload --port 8000
```

- Health: http://127.0.0.1:8000/health
- Docs: http://127.0.0.1:8000/docs
- WebSocket: `ws://127.0.0.1:8000/ws/chat?token=<JWT>`

```bat
ruff check .
python -m scripts.create_indexes
python -m scripts.seed_db
```

---

## Docker — overview

| Name | Value |
|------|--------|
| Image | `agent-runtime-backend` |
| Container | `agent-runtime` |
| Port | `8000` |

Secrets (`.env`, `firebase-credentials.json`) are **not** baked into the image. Pass them at runtime.

Ensure `.env` has:

```env
FIREBASE_CREDENTIALS_PATH=./firebase-credentials.json
```

---

## Docker — build

```bat
docker build -t agent-runtime-backend .
```

---

## Docker — check image size

```bat
docker images agent-runtime-backend
```

Extra disk usage:

```bat
docker system df
```

---

## Docker — run

One line (recommended for cmd):

```bat
docker run -d --name agent-runtime -p 8000:8000 --env-file .env -v "%CD%\firebase-credentials.json:/app/firebase-credentials.json:ro" agent-runtime-backend
```

Multi-line in cmd (use `^`):

```bat
docker run -d ^
  --name agent-runtime ^
  -p 8000:8000 ^
  --env-file .env ^
  -v "%CD%\firebase-credentials.json:/app/firebase-credentials.json:ro" ^
  agent-runtime-backend
```

PowerShell equivalent:

```powershell
docker run -d `
  --name agent-runtime `
  -p 8000:8000 `
  --env-file .env `
  -v "${PWD}/firebase-credentials.json:/app/firebase-credentials.json:ro" `
  agent-runtime-backend
```

---

## Docker — health

```bat
curl http://localhost:8000/health
```

Or in PowerShell:

```powershell
Invoke-RestMethod http://localhost:8000/health
```

---

## Docker — logs and shell

```bat
docker logs -f agent-runtime
docker exec -it agent-runtime sh
```

---

## Docker — status

```bat
docker ps
docker ps -a
docker inspect agent-runtime
```

---

## Docker — stop / start / remove

```bat
docker stop agent-runtime
docker start agent-runtime
docker rm agent-runtime
docker rm -f agent-runtime
```

---

## Docker — rebuild after code changes

```bat
docker stop agent-runtime
docker rm agent-runtime
docker build -t agent-runtime-backend .
docker run -d --name agent-runtime -p 8000:8000 --env-file .env -v "%CD%\firebase-credentials.json:/app/firebase-credentials.json:ro" agent-runtime-backend
```

---

## Docker — cleanup

```bat
docker rmi agent-runtime-backend
docker image prune -f
docker builder prune -f
```

---

## FCM quick test (after server is up)

1. Login → get JWT  
2. Register device:

```http
POST /api/devices/register
Authorization: Bearer <JWT>
{"fcm_token":"<token>","platform":"android"}
```

3. Send test push (app closed / no WebSocket):

```http
POST /api/notifications/test/message
Authorization: Bearer <JWT>
{"text":"Hi Raunak","speak":true}
```

Expect `"channel":"firebase"` and `"status":"sent"`.

---

## Notes

- In **cmd**, do not use `` ` `` for line breaks (that is PowerShell). Use one line or `^`.
- If the container name already exists: `docker rm -f agent-runtime` then run again.
- First MiniLM/RAG use may download the model inside the container.
