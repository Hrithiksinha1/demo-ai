import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


def env_value(*names: str, default: str = "") -> str:
  for name in names:
    value = os.getenv(name)
    if value:
      return value
  return default


@dataclass(frozen=True)
class AzureSpeechConfig:
  key: str
  region: str
  endpoint: str
  recognition_language: str
  tts_voice: str
  tts_model: str


@dataclass(frozen=True)
class AzureOpenAIConfig:
  endpoint: str
  api_key: str
  api_version: str
  chat_deployment: str
  temperature: float
  max_tokens: int


@dataclass(frozen=True)
class MLflowConfig:
  enabled: bool
  tracking_uri: str
  experiment_name: str
  log_inputs: bool
  log_outputs: bool


@dataclass(frozen=True)
class AppConfig:
  frontend_origin: str
  speech: AzureSpeechConfig
  llm: AzureOpenAIConfig
  mlflow: MLflowConfig


@lru_cache
def get_config() -> AppConfig:
  return AppConfig(
    frontend_origin=os.getenv("FRONTEND_ORIGIN", "http://localhost:5173"),
    speech=AzureSpeechConfig(
      key=env_value("AZURE_SPEECH_KEY", "SPEECH_KEY"),
      region=env_value("AZURE_SPEECH_REGION", "SPEECH_REGION"),
      endpoint=env_value("AZURE_SPEECH_ENDPOINT", "SPEECH_ENDPOINT"),
      recognition_language=env_value("AZURE_SPEECH_RECOGNITION_LANGUAGE", "SPEECH_RECOGNITION_LANGUAGE", default="en-US"),
      tts_voice=env_value("AZURE_SPEECH_TTS_VOICE", "SPEECH_TTS_VOICE", default="en-US-JennyNeural"),
      tts_model=env_value("AZURE_SPEECH_TTS_MODEL", "SPEECH_TTS_MODEL", default="azure-neural-voice"),
    ),
    llm=AzureOpenAIConfig(
      endpoint=env_value("AZURE_OPENAI_ENDPOINT", "LLM_API_BASE_URL"),
      api_key=env_value("AZURE_OPENAI_API_KEY", "LLM_API_KEY"),
      api_version=env_value("AZURE_OPENAI_API_VERSION", "LLM_API_VERSION", default="2024-10-21"),
      chat_deployment=env_value("AZURE_OPENAI_CHAT_DEPLOYMENT", "LLM_MODEL_NAME"),
      temperature=float(env_value("AZURE_OPENAI_TEMPERATURE", "LLM_TEMPERATURE", default="0.2")),
      max_tokens=int(env_value("AZURE_OPENAI_MAX_TOKENS", "LLM_MAX_TOKENS", default="900")),
    ),
    mlflow=MLflowConfig(
      enabled=env_value("MLFLOW_ENABLED", default="true").lower() == "true",
      tracking_uri=env_value("MLFLOW_TRACKING_URI", default="sqlite:///mlflow.db"),
      experiment_name=env_value("MLFLOW_EXPERIMENT_NAME", default="demo-ai-interview-assistant"),
      log_inputs=env_value("MLFLOW_LOG_INPUTS", default="true").lower() == "true",
      log_outputs=env_value("MLFLOW_LOG_OUTPUTS", default="true").lower() == "true",
    ),
  )
