# Demo AI Interview Assistant

Real-time voice-enabled interview assistant built with React, TypeScript, FastAPI, Azure Speech, Azure OpenAI, and WebSockets.

## Architecture

- React continuously captures microphone input through the Azure Speech SDK.
- Partial and final transcripts are sent to FastAPI over `/ws/conversation`.
- FastAPI maintains a timestamped conversation timeline and speaker field.
- Final transcripts are evaluated by `QuestionDetector`.
- When a question is detected, the frontend shows `Generate AI Answer`.
- The backend sends the question plus recent context to Azure OpenAI and streams tokens back over the same WebSocket.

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
```

## Run Locally

Backend:

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8010
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

MLflow status is available at `http://127.0.0.1:8010/api/mlflow/status`.
