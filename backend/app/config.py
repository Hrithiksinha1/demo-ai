import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

# override=True so backend/.env is authoritative locally. Without it a stray
# machine-level AZURE_OPENAI_API_KEY silently wins over LLM_API_KEY from the
# file, pairing someone else's key with this file's endpoint and 401-ing. The
# container image ships no .env, so deployments still take their OS env.
load_dotenv(override=True)


def env_value(*names: str, default: str = "") -> str:
  for name in names:
    value = os.getenv(name)
    if value:
      return value
  return default


def resolve_family(families: tuple[dict[str, str], ...], anchor: str) -> dict[str, str]:
  """Pick one naming family and read every credential from it.

  Both `AZURE_OPENAI_*` and `LLM_*` spellings are supported, but they must not
  be mixed: a stray machine-level `AZURE_OPENAI_API_KEY` paired with the
  `LLM_API_BASE_URL` from `.env` sends the wrong key to the wrong resource and
  fails with an opaque 401. The family that supplies `anchor` (the endpoint)
  wins, and its own names supply the rest.
  """
  for family in families:
    if os.getenv(family[anchor]):
      return family
  return families[0]


def family_value(family: dict[str, str], key: str, default: str = "") -> str:
  return env_value(family[key], default=default)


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
class DatabaseConfig:
  url: str
  echo: bool


@dataclass(frozen=True)
class AppConfig:
  frontend_origin: str
  speech: AzureSpeechConfig
  llm: AzureOpenAIConfig
  mlflow: MLflowConfig
  database: DatabaseConfig


LLM_ENV_FAMILIES = (
  {
    "endpoint": "AZURE_OPENAI_ENDPOINT",
    "api_key": "AZURE_OPENAI_API_KEY",
    "api_version": "AZURE_OPENAI_API_VERSION",
    "chat_deployment": "AZURE_OPENAI_CHAT_DEPLOYMENT",
    "temperature": "AZURE_OPENAI_TEMPERATURE",
    "max_tokens": "AZURE_OPENAI_MAX_TOKENS",
  },
  {
    "endpoint": "LLM_API_BASE_URL",
    "api_key": "LLM_API_KEY",
    "api_version": "LLM_API_VERSION",
    "chat_deployment": "LLM_MODEL_NAME",
    "temperature": "LLM_TEMPERATURE",
    "max_tokens": "LLM_MAX_TOKENS",
  },
)

SPEECH_ENV_FAMILIES = (
  {
    "endpoint": "AZURE_SPEECH_ENDPOINT",
    "key": "AZURE_SPEECH_KEY",
    "region": "AZURE_SPEECH_REGION",
    "recognition_language": "AZURE_SPEECH_RECOGNITION_LANGUAGE",
    "tts_voice": "AZURE_SPEECH_TTS_VOICE",
    "tts_model": "AZURE_SPEECH_TTS_MODEL",
  },
  {
    "endpoint": "SPEECH_ENDPOINT",
    "key": "SPEECH_KEY",
    "region": "SPEECH_REGION",
    "recognition_language": "SPEECH_RECOGNITION_LANGUAGE",
    "tts_voice": "SPEECH_TTS_VOICE",
    "tts_model": "SPEECH_TTS_MODEL",
  },
)


@lru_cache
def get_config() -> AppConfig:
  speech_env = resolve_family(SPEECH_ENV_FAMILIES, "key")
  llm_env = resolve_family(LLM_ENV_FAMILIES, "endpoint")

  return AppConfig(
    frontend_origin=os.getenv("FRONTEND_ORIGIN", "http://localhost:5173"),
    speech=AzureSpeechConfig(
      key=family_value(speech_env, "key"),
      region=family_value(speech_env, "region"),
      endpoint=family_value(speech_env, "endpoint"),
      recognition_language=family_value(speech_env, "recognition_language", default="en-US"),
      tts_voice=family_value(speech_env, "tts_voice", default="en-US-JennyNeural"),
      tts_model=family_value(speech_env, "tts_model", default="azure-neural-voice"),
    ),
    llm=AzureOpenAIConfig(
      endpoint=family_value(llm_env, "endpoint"),
      api_key=family_value(llm_env, "api_key"),
      api_version=family_value(llm_env, "api_version", default="2024-10-21"),
      chat_deployment=family_value(llm_env, "chat_deployment"),
      temperature=float(family_value(llm_env, "temperature", default="0.2")),
      max_tokens=int(family_value(llm_env, "max_tokens", default="900")),
    ),
    mlflow=MLflowConfig(
      enabled=env_value("MLFLOW_ENABLED", default="true").lower() == "true",
      tracking_uri=env_value("MLFLOW_TRACKING_URI", default="sqlite:///mlflow.db"),
      experiment_name=env_value("MLFLOW_EXPERIMENT_NAME", default="demo-ai-interview-assistant"),
      log_inputs=env_value("MLFLOW_LOG_INPUTS", default="true").lower() == "true",
      log_outputs=env_value("MLFLOW_LOG_OUTPUTS", default="true").lower() == "true",
    ),
    database=DatabaseConfig(
      url=env_value("DATABASE_URL", default="sqlite+aiosqlite:///./app.db"),
      echo=env_value("DATABASE_ECHO", default="false").lower() == "true",
    ),
  )
