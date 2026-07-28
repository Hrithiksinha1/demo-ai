import httpx

from .config import get_config


class SpeechTokenService:
  async def issue_token(self) -> dict[str, str]:
    config = get_config().speech
    if not config.key or not config.region:
      raise RuntimeError("Azure Speech is not configured. Set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION.")

    token_base_url = config.endpoint.rstrip("/") if config.endpoint else f"https://{config.region}.api.cognitive.microsoft.com"
    token_url = f"{token_base_url}/sts/v1.0/issueToken"
    async with httpx.AsyncClient(timeout=10) as client:
      response = await client.post(token_url, headers={"Ocp-Apim-Subscription-Key": config.key})
      response.raise_for_status()

    return {
      "token": response.text,
      "region": config.region,
      "language": config.recognition_language,
    }
