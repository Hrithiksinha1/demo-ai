"""Shared construction of the Azure AI Foundry / Azure OpenAI chat client.

The deployments this app targets expose the OpenAI-compatible ``/openai/v1``
surface, so we talk to them with ``AsyncOpenAI`` and an explicit ``base_url``.
``AsyncAzureOpenAI`` rewrites request paths into the older
``/openai/deployments/{name}/...`` form, which 404s against that surface.
"""

import logging

from openai import AsyncOpenAI, BadRequestError

from .config import AzureOpenAIConfig

logger = logging.getLogger(__name__)

V1_SUFFIX = "/openai/v1"


def normalize_base_url(endpoint: str) -> str:
  """Point any of the endpoint spellings people paste into `.env` at `/openai/v1`."""
  base = endpoint.rstrip("/")
  if base.endswith(V1_SUFFIX):
    return base
  if base.endswith("/openai"):
    return f"{base}/v1"
  return f"{base}{V1_SUFFIX}"


def build_client(config: AzureOpenAIConfig) -> AsyncOpenAI | None:
  """Return a client, or None when the deployment is not configured."""
  if not (config.endpoint and config.api_key and config.chat_deployment):
    return None
  return AsyncOpenAI(base_url=normalize_base_url(config.endpoint), api_key=config.api_key)


def is_temperature_rejected(exc: Exception) -> bool:
  """Reasoning deployments accept only the default temperature and 400 otherwise."""
  return isinstance(exc, BadRequestError) and "temperature" in str(exc).lower()


class TemperatureSupport:
  """Remembers whether the deployment accepted an explicit temperature.

  The first request tries the configured value; if the deployment rejects it we
  drop the parameter for that request and every one after it, so the retry
  happens once per process rather than on every answer.
  """

  def __init__(self) -> None:
    self.supported = True

  def kwargs(self, temperature: float) -> dict[str, float]:
    return {"temperature": temperature} if self.supported else {}

  def disable(self) -> None:
    if self.supported:
      logger.info("Deployment rejected an explicit temperature; using the model default from now on.")
    self.supported = False
