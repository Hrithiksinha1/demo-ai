# Demo AI Interview Assistant

Real-time voice-enabled interview assistant built with React, TypeScript, FastAPI, Azure Speech, Azure OpenAI, and WebSockets.

## Architecture

- React continuously captures microphone input through the Azure Speech SDK.
- Partial and final transcripts are sent to FastAPI over `/ws/conversation`.
- FastAPI maintains a timestamped conversation timeline and speaker field, and persists it to a local SQLite database (`backend/app.db`) so past practice sessions survive a disconnect.
- Final transcripts are evaluated by `QuestionDetector`.
- When a question is detected, the frontend shows `Generate AI Answer`.
- The backend sends the question plus recent context, personalized with the active uploaded resume, to Azure OpenAI and streams tokens back over the same WebSocket.
- The frontend has three tabs: **Practice** (the live conversation), **Resume** (upload/manage resumes used to personalize answers), and **History** (browse and continue past sessions).

This is a single-user local tool — there is no login/auth. All data lives in the local SQLite file.

## Configuration

All LLM, speech, and TTS model settings live in `backend/app/config.py` and are sourced from `backend/.env`.

Expected environment variables:

```bash
AZURE_SPEECH_KEY=
AZURE_SPEECH_REGION=
AZURE_SPEECH_RECOGNITION_LANGUAGE=en-US
AZURE_SPEECH_TTS_VOICE=en-US-JennyNeural
AZURE_SPEECH_TTS_MODEL=azure-neural-voice

AZURE_OPENAI_ENDPOINT=
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_API_VERSION=2024-10-21
AZURE_OPENAI_CHAT_DEPLOYMENT=
AZURE_OPENAI_TEMPERATURE=0.2
AZURE_OPENAI_MAX_TOKENS=900

FRONTEND_ORIGIN=http://localhost:5173

MLFLOW_ENABLED=true
MLFLOW_TRACKING_URI=sqlite:///mlflow.db
MLFLOW_EXPERIMENT_NAME=demo-ai-interview-assistant
MLFLOW_LOG_INPUTS=true
MLFLOW_LOG_OUTPUTS=true

DATABASE_URL=sqlite+aiosqlite:///./app.db
```

## Run Locally

Backend:

```bash
cd backend
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

The Vite dev server proxies `/api` and `/ws` to `http://localhost:8000`. If you run uvicorn on a
different port, start the frontend with a matching `BACKEND_ORIGIN`:

```bash
BACKEND_ORIGIN=http://localhost:8010 npm run dev
```

MLflow status is available at `http://127.0.0.1:8000/api/mlflow/status`.

## Credentials

`backend/.env` is the source of truth locally, and it is loaded with `override=True` so it wins over
whatever happens to be in your shell.

Each credential set is read from a single naming family, never mixed. For the LLM, the family that
supplies the endpoint (`AZURE_OPENAI_ENDPOINT` or `LLM_API_BASE_URL`) also supplies the key, version,
and deployment name. So a leftover machine-level `AZURE_OPENAI_API_KEY` cannot be paired with an
`LLM_API_BASE_URL` from `.env` — a mismatch that surfaces only as an opaque 401.

The chat client talks to the OpenAI-compatible `/openai/v1` surface that Azure AI Foundry exposes.
Point `LLM_API_BASE_URL` at the resource root or at `/openai/v1`; either spelling is normalized.

If the deployment is a reasoning model that accepts only the default temperature, the configured
`LLM_TEMPERATURE` is dropped after the first rejection instead of failing the request.

If Azure Speech is unconfigured or its key is rejected, `Start Listening` falls back to the browser's
built-in speech recognition (Chrome and Edge) and says so in the Controls panel.

## Tests

Backend:

```bash
cd backend
pytest --cov=app
```

Frontend:

```bash
cd frontend
npm run test
```

CI (`.github/workflows/ci.yml`) runs both suites plus lint/type-checking on every push and pull request.
