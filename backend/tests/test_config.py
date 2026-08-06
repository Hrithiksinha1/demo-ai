from app.config import LLM_ENV_FAMILIES, SPEECH_ENV_FAMILIES, get_config, resolve_family

AZURE_FAMILY, LLM_FAMILY = LLM_ENV_FAMILIES


def _clear(monkeypatch, *families):
  for family in families:
    for name in family.values():
      monkeypatch.delenv(name, raising=False)


def test_llm_family_follows_the_endpoint_not_a_stray_key(monkeypatch):
  """A machine-level AZURE_OPENAI_API_KEY must not hijack an LLM_* deployment.

  Mixing the two families sends one resource's key to another resource's
  endpoint, which fails with an opaque 401.
  """
  _clear(monkeypatch, AZURE_FAMILY, LLM_FAMILY)
  monkeypatch.setenv("AZURE_OPENAI_API_KEY", "stray-machine-key")
  monkeypatch.setenv("LLM_API_BASE_URL", "https://example.services.ai.azure.com/openai/v1")
  monkeypatch.setenv("LLM_API_KEY", "dotenv-key")

  family = resolve_family(LLM_ENV_FAMILIES, "endpoint")

  assert family is LLM_FAMILY
  assert family["api_key"] == "LLM_API_KEY"


def test_llm_family_prefers_azure_names_when_they_supply_the_endpoint(monkeypatch):
  _clear(monkeypatch, AZURE_FAMILY, LLM_FAMILY)
  monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com")
  monkeypatch.setenv("LLM_API_BASE_URL", "https://other.services.ai.azure.com/openai/v1")

  assert resolve_family(LLM_ENV_FAMILIES, "endpoint") is AZURE_FAMILY


def test_llm_family_defaults_to_azure_names_when_nothing_is_set(monkeypatch):
  _clear(monkeypatch, AZURE_FAMILY, LLM_FAMILY)

  assert resolve_family(LLM_ENV_FAMILIES, "endpoint") is AZURE_FAMILY


def test_speech_family_follows_the_key(monkeypatch):
  azure_speech, plain_speech = SPEECH_ENV_FAMILIES
  _clear(monkeypatch, azure_speech, plain_speech)
  monkeypatch.setenv("SPEECH_KEY", "plain-key")

  assert resolve_family(SPEECH_ENV_FAMILIES, "key") is plain_speech


def test_get_config_pairs_endpoint_and_key_from_one_family(monkeypatch):
  _clear(monkeypatch, AZURE_FAMILY, LLM_FAMILY)
  monkeypatch.setenv("AZURE_OPENAI_API_KEY", "stray-machine-key")
  monkeypatch.setenv("LLM_API_BASE_URL", "https://example.services.ai.azure.com/openai/v1")
  monkeypatch.setenv("LLM_API_KEY", "dotenv-key")
  monkeypatch.setenv("LLM_MODEL_NAME", "gpt-test")

  get_config.cache_clear()
  try:
    config = get_config()
  finally:
    get_config.cache_clear()

  assert config.llm.endpoint == "https://example.services.ai.azure.com/openai/v1"
  assert config.llm.api_key == "dotenv-key"
  assert config.llm.chat_deployment == "gpt-test"
