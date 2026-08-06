import httpx
import pytest
from openai import AsyncOpenAI, BadRequestError

from app.config import AzureOpenAIConfig
from app.llm_client import TemperatureSupport, build_client, is_temperature_rejected, normalize_base_url


def _config(**overrides) -> AzureOpenAIConfig:
  values = {
    "endpoint": "https://example.services.ai.azure.com",
    "api_key": "key",
    "api_version": "2026-07-09",
    "chat_deployment": "gpt-test",
    "temperature": 0.2,
    "max_tokens": 100,
  }
  values.update(overrides)
  return AzureOpenAIConfig(**values)


@pytest.mark.parametrize(
  ("endpoint", "expected"),
  [
    ("https://example.services.ai.azure.com", "https://example.services.ai.azure.com/openai/v1"),
    ("https://example.services.ai.azure.com/", "https://example.services.ai.azure.com/openai/v1"),
    ("https://example.services.ai.azure.com/openai", "https://example.services.ai.azure.com/openai/v1"),
    ("https://example.services.ai.azure.com/openai/v1", "https://example.services.ai.azure.com/openai/v1"),
    ("https://example.services.ai.azure.com/openai/v1/", "https://example.services.ai.azure.com/openai/v1"),
    ("https://example.openai.azure.com", "https://example.openai.azure.com/openai/v1"),
  ],
)
def test_normalize_base_url_always_targets_the_v1_surface(endpoint, expected):
  assert normalize_base_url(endpoint) == expected


def test_build_client_targets_v1_surface():
  client = build_client(_config())

  assert isinstance(client, AsyncOpenAI)
  assert str(client.base_url).rstrip("/") == "https://example.services.ai.azure.com/openai/v1"


@pytest.mark.parametrize("missing", ["endpoint", "api_key", "chat_deployment"])
def test_build_client_returns_none_when_unconfigured(missing):
  assert build_client(_config(**{missing: ""})) is None


def _temperature_error() -> BadRequestError:
  request = httpx.Request("POST", "https://example.invalid/chat/completions")
  response = httpx.Response(400, request=request)
  return BadRequestError(
    "Unsupported value: 'temperature' does not support 0.2 with this model.",
    response=response,
    body=None,
  )


def _other_error() -> BadRequestError:
  request = httpx.Request("POST", "https://example.invalid/chat/completions")
  response = httpx.Response(400, request=request)
  return BadRequestError("Invalid value for 'messages'.", response=response, body=None)


def test_is_temperature_rejected_matches_only_temperature_failures():
  assert is_temperature_rejected(_temperature_error()) is True
  assert is_temperature_rejected(_other_error()) is False
  assert is_temperature_rejected(ValueError("temperature")) is False


def test_temperature_support_drops_the_parameter_after_rejection():
  support = TemperatureSupport()
  assert support.kwargs(0.2) == {"temperature": 0.2}

  support.disable()

  assert support.supported is False
  assert support.kwargs(0.2) == {}
