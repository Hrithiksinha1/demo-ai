from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware

from .config import get_config
from .db.session import engine
from .interviews import router as interviews_router
from .logging_config import configure_logging
from .resumes import router as resumes_router
from .speech import SpeechConfigurationError, SpeechTokenService
from .tracking import MLflowTracker
from .websocket import ConversationManager

configure_logging()

config = get_config()
conversation_manager = ConversationManager()
speech_service = SpeechTokenService()
mlflow_tracker = MLflowTracker()


@asynccontextmanager
async def lifespan(_app: FastAPI):
  yield
  await engine.dispose()


app = FastAPI(title="Demo AI Interview Assistant", lifespan=lifespan)

app.add_middleware(
  CORSMiddleware,
  allow_origins=[config.frontend_origin, "http://localhost:5173"],
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)

app.include_router(interviews_router)
app.include_router(resumes_router)


@app.get("/api/health")
def health_check():
  return {"status": "ok"}


@app.get("/api/speech-token")
async def speech_token():
  try:
    return await speech_service.issue_token()
  except SpeechConfigurationError as exc:
    # 503 rather than 500: the service is fine, its upstream credentials are not.
    raise HTTPException(status_code=503, detail=str(exc)) from exc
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
