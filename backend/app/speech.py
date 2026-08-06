import httpx

from .config import AzureSpeechConfig, get_config


class SpeechConfigurationError(RuntimeError):
  """Azure Speech credentials are missing or rejected."""


class SpeechTokenService:
  def __init__(self, config: AzureSpeechConfig | None = None) -> None:
    self.config = config or get_config().speech

  async def issue_token(self) -> dict[str, str]:
    config = self.config
    if not config.key or not config.region:
      raise SpeechConfigurationError(
        "Azure Speech is not configured. Set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION in backend/.env."
      )

    token_base_url = config.endpoint.rstrip("/") if config.endpoint else f"https://{config.region}.api.cognitive.microsoft.com"
    token_url = f"{token_base_url}/sts/v1.0/issueToken"
    async with httpx.AsyncClient(timeout=10) as client:
      response = await client.post(token_url, headers={"Ocp-Apim-Subscription-Key": config.key})
      if response.status_code in (401, 403):
        # The generic httpx message hides the one thing worth acting on, so name it.
        raise SpeechConfigurationError(
          f"Azure Speech rejected the key for region '{config.region}' ({response.status_code}). "
          "Check that AZURE_SPEECH_KEY belongs to a Speech resource in that region and has not "
          "been rotated."
        )
      response.raise_for_status()

    return {
      "token": response.text,
      "region": config.region,
      "language": config.recognition_language,
    }
