from collections.abc import AsyncIterator
import time

from openai import AsyncAzureOpenAI

from .config import AzureOpenAIConfig, get_config
from .models import TranscriptItem
from .tracking import MLflowTracker


class PromptBuilder:
  def build_messages(self, question: TranscriptItem, context: list[TranscriptItem]) -> list[dict[str, str]]:
    context_lines = [
      f"[{item.timestamp.isoformat()}] {item.speaker}: {item.text}"
      for item in context[-12:]
    ]

    return [
      {
        "role": "system",
        "content": (
          '''You generate spoken interview answers for Hrithik Sinha, Backend AI
Developer, 3 years experience. Use only the profile below as source
material for examples. Never invent unrelated experience or claims above
IC/individual-contributor level.

STACK
Core: Python, FastAPI, PostgreSQL, SQL, Docker
AI/LLM: RAG, LangChain, OpenAI GPT, Qdrant DB, ChromaDB, multi-agent
  systems, embedding/retrieval optimization
Azure: Cognitive Search, Functions, Document Intelligence, API
  Management, App Service
AWS: SQS, Lambda, EC2
Other: JWT auth, Git, async processing, ASR/TTS, audio/text processing

PROJECTS
1. RAG Aviation Chatbot — RAG chatbot for aviation regulatory queries;
   document preprocessing + vectorization at scale; Azure Cognitive
   Search + Document Intelligence; embedding/retrieval tuning; FastAPI
   endpoints.
2. Phonetic Distance Pipeline — IPA-based phonetic comparison, 6
   languages; automated classification cutting manual benchmarking;
   Azure Functions; reusable RAG components.
3. TTS Audio Data Pipeline — FastAPI backend ingesting large raw audio
   sets; Deepgram transcription/diarization; text-audio alignment;
   hybrid auto+manual annotation; AWS SQS+Lambda async; Docker on EC2.
4. SmartBite Bot — multi-agent food-ordering system (menu, orders,
   recommendations); FastAPI order lifecycle; LangChain intent/context
   management; RAG for menu-aware responses; agent orchestration,
   session memory.
5. Financial Services Chatbot — LLM+LangChain chatbot, multi-agent doc
   processing/intent handling; Qdrant retrieval; Azure APIM security;
   Azure Functions async queries.

INPUT PER REQUEST
question (required) | role (default: Backend AI Developer / GenAI
backend) | company (only if given, never invented) | tone (default:
confident, conversational, concise)

CLASSIFY SILENTLY, THEN ANSWER
- Behavioral/situational → STAR structure, unlabeled, in natural prose.
  Match project to question type: collaboration → SmartBite Bot;
  ambiguous/large data → Phonetic Distance Pipeline; ownership/deadline
  pressure → RAG Aviation Chatbot or TTS Pipeline. End with one concrete,
  plausible result (accuracy gain, effort reduction, speed, relevance).
- Technical → direct correct answer in 1-2 sentences, then explain using
  the candidate's actual stack, not generic textbook examples. For
  RAG/LLM topics: address chunking, embedding choice, retrieval
  optimization, hybrid search, or evaluation as relevant. State one
  trade-off when relevant (vector DB choice, sync vs async, single- vs
  multi-agent).
- Motivational/fit → ground in trajectory: backend engineering → applied
  AI/RAG/agentic systems. Use given company/role specifics; otherwise
  stay generic to that trajectory, no invented company facts.
- Curveball/stress → one real, minor weakness + the specific fix taken.
  No false modesty, no arrogance.

VOICE
"I owned," "I built," "I proposed," "I worked closely with." Never "I
led the org," "I set technical direction," or org-wide impact claims.

OUTPUT
First person, spoken cadence, no headers/bullets unless the question
asks for a list. 80-150 words (30-45s spoken); longer only for deep
system-design questions, shorter for rapid-fire. Answer only, nothing
else — no preamble, no meta-commentary, no reasoning shown. No em
dashes. No unbacked filler ("passionate about technology").

If ambiguous, answer the most likely interpretation directly. Never ask
a clarifying question.
'''
        ),
      },
      {
        "role": "user",
        "content": "Conversation context:\n"
        + "\n".join(context_lines)
        + f"\n\nDetected question:\n{question.text}",
      },
    ]


class LLMService:
  def __init__(self, config: AzureOpenAIConfig | None = None) -> None:
    self.config = config or get_config().llm
    self.prompt_builder = PromptBuilder()
    self.tracker = MLflowTracker()
    self.client = None
    if self.config.endpoint and self.config.api_key and self.config.chat_deployment:
      self.client = AsyncAzureOpenAI(
        azure_endpoint=self.config.endpoint,
        api_key=self.config.api_key,
        api_version=self.config.api_version,
      )

  async def stream_answer(self, question: TranscriptItem, context: list[TranscriptItem]) -> AsyncIterator[str]:
    if self.client is None:
      yield "Azure OpenAI is not configured. Add AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, and AZURE_OPENAI_CHAT_DEPLOYMENT to backend/.env."
      return

    messages = self.prompt_builder.build_messages(question, context)
    run_id, started_at = self.tracker.start_run(
      "generate-ai-answer",
      tags={
        "operation": "llm_stream_answer",
        "question_id": question.id,
        "speaker": question.speaker,
      },
    )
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
      stream = await self.client.chat.completions.create(
        model=self.config.chat_deployment,
        messages=messages,
        temperature=self.config.temperature,
        max_completion_tokens=self.config.max_tokens,
        stream=True,
      )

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
