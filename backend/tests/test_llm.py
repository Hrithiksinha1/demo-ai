import httpx
from openai import BadRequestError

from app.config import AzureOpenAIConfig
from app.llm import LLMService, PromptBuilder
from app.models import TranscriptItem
from app.resume_models import ResumeProfile, ResumeProject, ResumeSkillCategory


def _question(text="What is your experience with FastAPI?"):
  return TranscriptItem(speaker="Speaker 1", text=text, isQuestion=True)


def test_build_messages_without_resume_uses_generic_fallback():
  builder = PromptBuilder()
  messages = builder.build_messages(_question(), [], resume_profile=None)

  assert messages[0]["role"] == "system"
  assert "the candidate" in messages[0]["content"]
  assert "no resume uploaded yet" in messages[0]["content"]
  assert messages[1]["role"] == "user"
  assert "What is your experience with FastAPI?" in messages[1]["content"]


def test_build_messages_with_resume_profile_includes_stack_and_projects():
  profile = ResumeProfile(
    full_name="Jane Doe",
    role_title="Backend Engineer",
    years_experience="5 years",
    skill_categories=[ResumeSkillCategory(name="Core", items=["Python", "FastAPI"])],
    projects=[ResumeProject(name="Widget API", description="Built a widget API.")],
  )
  builder = PromptBuilder()
  messages = builder.build_messages(_question(), [], resume_profile=profile)

  system_prompt = messages[0]["content"]
  assert "Jane Doe" in system_prompt
  assert "Backend Engineer" in system_prompt
  assert "5 years" in system_prompt
  assert "Python, FastAPI" in system_prompt
  assert "Widget API" in system_prompt


def test_build_messages_truncates_context_to_last_twelve():
  builder = PromptBuilder()
  context = [TranscriptItem(speaker="Speaker 1", text=f"Message {i}") for i in range(20)]
  messages = builder.build_messages(_question(), context, resume_profile=None)

  user_content = messages[1]["content"]
  assert "Message 19" in user_content
  assert "Message 8" in user_content
  assert "Message 7" not in user_content


async def test_stream_answer_without_config_yields_message():
  config = AzureOpenAIConfig(
    endpoint="", api_key="", api_version="2024-10-21", chat_deployment="", temperature=0.2, max_tokens=100
  )
  service = LLMService(config=config)
  assert service.client is None

  tokens = [token async for token in service.stream_answer(_question(), [])]

  assert len(tokens) == 1
  assert "not configured" in tokens[0]


class _FakeCompletions:
  """Rejects an explicit temperature the way a reasoning deployment does."""

  def __init__(self) -> None:
    self.calls: list[dict] = []

  async def create(self, **kwargs):
    self.calls.append(kwargs)
    if "temperature" in kwargs:
      request = httpx.Request("POST", "https://example.invalid/chat/completions")
      raise BadRequestError(
        "Unsupported value: 'temperature' does not support 0.2 with this model.",
        response=httpx.Response(400, request=request),
        body=None,
      )
    return "stream-handle"


def _configured_service() -> LLMService:
  return LLMService(
    config=AzureOpenAIConfig(
      endpoint="https://example.services.ai.azure.com/openai/v1",
      api_key="key",
      api_version="2026-07-09",
      chat_deployment="gpt-test",
      temperature=0.2,
      max_tokens=100,
    )
  )


async def test_create_stream_retries_without_unsupported_temperature():
  service = _configured_service()
  completions = _FakeCompletions()
  service.client.chat.completions = completions

  assert await service._create_stream([{"role": "user", "content": "hi"}]) == "stream-handle"

  assert len(completions.calls) == 2
  assert completions.calls[0]["temperature"] == 0.2
  assert "temperature" not in completions.calls[1]
  assert service.temperature_support.supported is False


async def test_create_stream_skips_temperature_on_later_calls():
  service = _configured_service()
  completions = _FakeCompletions()
  service.client.chat.completions = completions

  await service._create_stream([{"role": "user", "content": "hi"}])
  await service._create_stream([{"role": "user", "content": "again"}])

  # Two calls for the first request (rejected + retry), one for the second.
  assert len(completions.calls) == 3
  assert "temperature" not in completions.calls[2]
