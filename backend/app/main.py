from fastapi import FastAPI, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from .config import get_config
from .speech import SpeechTokenService
from .tracking import MLflowTracker
from .websocket import ConversationManager

config = get_config()
app = FastAPI(title="Demo AI Interview Assistant")
conversation_manager = ConversationManager()
speech_service = SpeechTokenService()
mlflow_tracker = MLflowTracker()

app.add_middleware(
  CORSMiddleware,
  allow_origins=[config.frontend_origin, "http://localhost:5173"],
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
  return {"status": "ok"}


@app.get("/api/speech-token")
async def speech_token():
  try:
    return await speech_service.issue_token()
  except Exception as exc:
    raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/mlflow/status")
def mlflow_status():
  return {
    "enabled": config.mlflow.enabled,
    "active": mlflow_tracker.is_enabled,
    "tracking_uri": config.mlflow.tracking_uri,
    "experiment_name": config.mlflow.experiment_name,
    "error": mlflow_tracker.error,
  }


@app.websocket("/ws/conversation")
async def conversation_socket(websocket: WebSocket):
  await conversation_manager.handle(websocket)
