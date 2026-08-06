import json
import logging

from openai import BadRequestError

from .config import AzureOpenAIConfig, get_config
from .llm_client import TemperatureSupport, build_client, is_temperature_rejected
from .resume_models import ResumeProfile
from .tracking import MLflowTracker

logger = logging.getLogger(__name__)

EXTRACTION_SYSTEM_PROMPT = """Extract a structured profile from the resume text provided by the user.
The resume may come from any field -- engineering, medicine, finance, design, teaching, sales,
operations, research, or anything else -- so do not assume a software background.
Return strict JSON matching this shape:
{
  "full_name": string,
  "role_title": string,
  "years_experience": string or null,
  "summary": string or null,
  "skill_categories": [{"name": string, "items": [string, ...]}],
  "experience": [{"title": string, "organization": string or null, "period": string or null,
                  "highlights": [string, ...]}],
  "projects": [{"name": string, "description": string}],
  "education": [{"qualification": string, "institution": string or null, "period": string or null}],
  "certifications": [string, ...],
  "achievements": [string, ...]
}

Rules:
- Only use information present in the resume text. Never invent skills, employers, dates,
  credentials, metrics, or experience that are not stated or clearly implied.
- "role_title" is the candidate's current or most recent title, in their own field's wording.
- "skill_categories" groups whatever the resume treats as skills for that field (clinical
  procedures, languages, lab techniques, tools, methodologies). Use an empty list if none.
- Leave any section empty rather than padding it. A resume with no projects gets [].
- Keep each project description and each highlight to one or two sentences."""


class ResumeExtractor:
  def __init__(self, config: AzureOpenAIConfig | None = None) -> None:
    self.config = config or get_config().llm
    self.tracker = MLflowTracker()
    self.temperature_support = TemperatureSupport()
    self.client = build_client(self.config)

  async def _create_completion(self, raw_text: str):
    """Ask for the profile JSON, retrying once without an explicit temperature."""
    request = {
      "model": self.config.chat_deployment,
      "messages": [
        {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
        {"role": "user", "content": raw_text[:12000]},
      ],
      "response_format": {"type": "json_object"},
    }
    try:
      return await self.client.chat.completions.create(**request, **self.temperature_support.kwargs(0))
    except BadRequestError as exc:
      if not is_temperature_rejected(exc) or not self.temperature_support.supported:
        raise
      self.temperature_support.disable()
      return await self.client.chat.completions.create(**request)

  async def extract_structured(self, raw_text: str) -> ResumeProfile | None:
    if self.client is None:
      logger.warning("Resume uploaded but Azure OpenAI is not configured; storing raw text only.")
      return None

    run_id, _ = self.tracker.start_run("resume-extraction", tags={"operation": "resume_extraction"})

    try:
      response = await self._create_completion(raw_text)
      content = response.choices[0].message.content or "{}"
      profile = ResumeProfile.model_validate(json.loads(content))
      self.tracker.log_metrics(run_id, {"resume_chars": float(len(raw_text))})
      self.tracker.end_run(run_id)
      return profile
    except Exception:
      # Upload still succeeds on a failed extraction: the resume falls back to
      # raw text, so log loudly instead of failing the request.
      logger.exception("Structured resume extraction failed; falling back to raw resume text.")
      self.tracker.end_run(run_id, status="FAILED")
      return None
