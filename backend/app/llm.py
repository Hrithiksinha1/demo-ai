from collections.abc import AsyncIterator
import time

from openai import BadRequestError

from .config import AzureOpenAIConfig, get_config
from .llm_client import TemperatureSupport, build_client, is_temperature_rejected
from .models import TranscriptItem
from .prompts.system_template import build_system_prompt
from .resume_models import ResumeProfile
from .tracking import MLflowTracker


class PromptBuilder:
  def build_messages(
    self,
    question: TranscriptItem,
    context: list[TranscriptItem],
    resume_profile: ResumeProfile | None = None,
  ) -> list[dict[str, str]]:
    context_lines = [
      f"[{item.timestamp.isoformat()}] {item.speaker}: {item.text}"
      for item in context[-12:]
    ]

    system_prompt = build_system_prompt(resume_profile)

    return [
      {"role": "system", "content": system_prompt},
      {
        "role": "user",
        "content": "Conversation context:\n"
        + "\n".join(context_lines)
        + f"\n\nDetected question:\n{question.text}",
      },
    ]


class AnswerRun:
  """Mutable handle a caller can inspect after exhausting `stream_answer`'s generator."""

  def __init__(self) -> None:
    self.run_id: str | None = None


class LLMService:
  def __init__(self, config: AzureOpenAIConfig | None = None) -> None:
    self.config = config or get_config().llm
    self.prompt_builder = PromptBuilder()
    self.tracker = MLflowTracker()
    self.temperature_support = TemperatureSupport()
    self.client = build_client(self.config)

  async def _create_stream(self, messages: list[dict[str, str]]):
    """Open the token stream, retrying once without an explicit temperature."""
    try:
      return await self.client.chat.completions.create(
        model=self.config.chat_deployment,
        messages=messages,
        max_completion_tokens=self.config.max_tokens,
        stream=True,
        **self.temperature_support.kwargs(self.config.temperature),
      )
    except BadRequestError as exc:
      if not is_temperature_rejected(exc) or not self.temperature_support.supported:
        raise
      self.temperature_support.disable()
      return await self.client.chat.completions.create(
        model=self.config.chat_deployment,
        messages=messages,
        max_completion_tokens=self.config.max_tokens,
        stream=True,
      )

  async def stream_answer(
    self,
    question: TranscriptItem,
    context: list[TranscriptItem],
    resume_profile: ResumeProfile | None = None,
    run: AnswerRun | None = None,
  ) -> AsyncIterator[str]:
    if self.client is None:
      yield (
        "Azure OpenAI is not configured. Add AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, "
        "and AZURE_OPENAI_CHAT_DEPLOYMENT (or LLM_API_BASE_URL, LLM_API_KEY, and "
        "LLM_MODEL_NAME) to backend/.env."
      )
      return

    messages = self.prompt_builder.build_messages(question, context, resume_profile)
    run_id, started_at = self.tracker.start_run(
      "generate-ai-answer",
      tags={
        "operation": "llm_stream_answer",
        "question_id": question.id,
        "speaker": question.speaker,
      },
    )
    if run is not None:
      run.run_id = run_id
    response_text = ""

    self.tracker.log_params(
      run_id,
      {
        "model": self.config.chat_deployment,
        "api_version": self.config.api_version,
        "temperature": self.config.temperature,
        "max_completion_tokens": self.config.max_tokens,
        "context_turns": len(context),
      },
    )

    if self.tracker.config.log_inputs:
      self.tracker.log_text(run_id, question.text, "question.txt")
      self.tracker.log_text(run_id, messages[-1]["content"], "prompt.txt")

    try:
      stream = await self._create_stream(messages)

      async for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if delta:
          response_text += delta
          yield delta

      elapsed_ms = (time.perf_counter() - started_at) * 1000
      self.tracker.log_metrics(
        run_id,
        {
          "latency_ms": elapsed_ms,
          "question_chars": float(len(question.text)),
          "response_chars": float(len(response_text)),
          "approx_response_tokens": float(max(1, len(response_text) // 4)),
        },
      )
      if self.tracker.config.log_outputs:
        self.tracker.log_text(run_id, response_text, "answer.txt")
      self.tracker.end_run(run_id)
    except Exception:
      elapsed_ms = (time.perf_counter() - started_at) * 1000
      self.tracker.log_metrics(run_id, {"latency_ms": elapsed_ms})
      self.tracker.end_run(run_id, status="FAILED")
      raise
