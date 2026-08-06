import pytest

from app.config import AzureSpeechConfig
from app.speech import SpeechConfigurationError, SpeechTokenService


class _FakeResponse:
  def __init__(self, text: str, status_code: int = 200) -> None:
    self.text = text
    self.status_code = status_code

  def raise_for_status(self) -> None:
    return None


async def test_issue_token_missing_config_raises():
  service = SpeechTokenService(
    config=AzureSpeechConfig(key="", region="", endpoint="", recognition_language="en-US", tts_voice="v", tts_model="m")
  )

  with pytest.raises(SpeechConfigurationError):
    await service.issue_token()


@pytest.mark.parametrize("status_code", [401, 403])
async def test_issue_token_rejected_key_raises_actionable_error(monkeypatch, status_code):
  async def fake_post(self, url, headers=None, **kwargs):
    return _FakeResponse("denied", status_code=status_code)

  monkeypatch.setattr("httpx.AsyncClient.post", fake_post)

  service = SpeechTokenService(
    config=AzureSpeechConfig(
      key="stale-key",
      region="eastus",
      endpoint="",
      recognition_language="en-US",
      tts_voice="v",
      tts_model="m",
    )
  )

  with pytest.raises(SpeechConfigurationError) as caught:
    await service.issue_token()

  assert "eastus" in str(caught.value)
  assert "AZURE_SPEECH_KEY" in str(caught.value)


async def test_issue_token_builds_expected_request(monkeypatch):
  captured = {}

  async def fake_post(self, url, headers=None, **kwargs):
    captured["url"] = url
    captured["headers"] = headers
    return _FakeResponse("fake-token")

  monkeypatch.setattr("httpx.AsyncClient.post", fake_post)

  service = SpeechTokenService(
    config=AzureSpeechConfig(
      key="secret-key",
      region="eastus",
      endpoint="",
      recognition_language="en-US",
      tts_voice="v",
      tts_model="m",
    )
  )
  result = await service.issue_token()

  assert result == {"token": "fake-token", "region": "eastus", "language": "en-US"}
  assert captured["url"] == "https://eastus.api.cognitive.microsoft.com/sts/v1.0/issueToken"
  assert captured["headers"] == {"Ocp-Apim-Subscription-Key": "secret-key"}
