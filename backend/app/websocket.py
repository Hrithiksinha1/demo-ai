import json
import logging
import time
from uuid import uuid4

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from .db.repositories import InterviewRepository, ResumeRepository
from .db.session import AsyncSessionLocal
from .detector import QuestionDetector
from .llm import AnswerRun, LLMService
from .models import (
  ClientMessageType,
  ConversationState,
  GenerateAnswerMessage,
  TranscriptItem,
  TranscriptMessage,
)
from .resume_service import resume_profile_from_record
from .tracking import MLflowTracker

logger = logging.getLogger(__name__)

MAX_MESSAGE_BYTES = 32_000
RATE_LIMIT_MESSAGES = 20
RATE_LIMIT_WINDOW_SECONDS = 1.0


class ConversationManager:
  def __init__(self) -> None:
    self.detector = QuestionDetector()
    self.llm = LLMService()
    self.tracker = MLflowTracker()

  async def handle(self, websocket: WebSocket) -> None:
    await websocket.accept()
    conn_id = uuid4().hex[:8]
    state = ConversationState()
    rate_window_start = time.monotonic()
    messages_in_window = 0

    requested_interview_id = websocket.query_params.get("interviewId")
    async with AsyncSessionLocal() as db:
      interview_repo = InterviewRepository(db)
      interview = await interview_repo.get_interview(requested_interview_id) if requested_interview_id else None
      loaded_items = list(interview.transcript_items) if interview is not None else []
      if interview is None:
        interview = await interview_repo.create_interview()

    for record in loaded_items:
      state.timeline.append(_record_to_transcript_item(record))

    async with AsyncSessionLocal() as db:
      resume = await ResumeRepository(db).get_active_resume()
      resume_profile = resume_profile_from_record(resume)

    logger.info("[%s] conversation connected (interview=%s)", conn_id, interview.id)
    await websocket.send_json({"type": "session.started", "interviewId": interview.id})
    if state.timeline:
      await websocket.send_json({
        "type": "timeline.snapshot",
        "items": [json.loads(item.model_dump_json()) for item in state.timeline],
      })

    try:
      while True:
        payload_text = await websocket.receive_text()

        if len(payload_text.encode("utf-8")) > MAX_MESSAGE_BYTES:
          await websocket.send_json({"type": "error", "message": "Message too large."})
          continue

        now = time.monotonic()
        if now - rate_window_start > RATE_LIMIT_WINDOW_SECONDS:
          rate_window_start = now
          messages_in_window = 0
        messages_in_window += 1
        if messages_in_window > RATE_LIMIT_MESSAGES:
          await websocket.send_json({"type": "error", "message": "Too many messages, slow down."})
          continue

        try:
          payload = json.loads(payload_text)
        except json.JSONDecodeError:
          await websocket.send_json({"type": "error", "message": "Invalid JSON payload."})
          continue

        await self._dispatch(websocket, state, payload, interview.id, resume_profile, conn_id)
    except WebSocketDisconnect:
      logger.info("[%s] conversation disconnected", conn_id)
      return

  async def _dispatch(
    self,
    websocket: WebSocket,
    state: ConversationState,
    payload: dict,
    interview_id: str,
    resume_profile,
    conn_id: str,
  ) -> None:
    message_type = payload.get("type")

    try:
      if message_type == ClientMessageType.TRANSCRIPT_PARTIAL:
        message = TranscriptMessage.model_validate(payload)
        await websocket.send_json({"type": "transcript.partial", "text": message.text})
        return

      if message_type == ClientMessageType.TRANSCRIPT_FINAL:
        message = TranscriptMessage.model_validate(payload)
        is_question = self.detector.is_question(message.text)
        item = state.add_transcript(message.text, message.speaker, is_question)
        await self._persist_transcript_item(interview_id, item)
        self._track_transcript(item)
        await websocket.send_json({"type": "transcript.final", "item": json.loads(item.model_dump_json())})
        return

      if message_type == ClientMessageType.ANSWER_GENERATE:
        message = GenerateAnswerMessage.model_validate(payload)
        await self._stream_answer(websocket, state, message.questionId, interview_id, resume_profile)
        return

      await websocket.send_json({"type": "error", "message": f"Unsupported message type: {message_type}"})
    except ValidationError as exc:
      await websocket.send_json({"type": "error", "message": exc.errors()[0]["msg"]})
    except Exception as exc:
      logger.exception("[%s] error handling message", conn_id)
      await websocket.send_json({"type": "error", "message": str(exc)})

  async def _persist_transcript_item(self, interview_id: str, item) -> None:
    async with AsyncSessionLocal() as db:
      await InterviewRepository(db).add_transcript_item(
        interview_id=interview_id,
        item_id=item.id,
        speaker=item.speaker,
        text=item.text,
        is_question=item.isQuestion,
        timestamp=item.timestamp,
      )

  def _track_transcript(self, item) -> None:
    run_id, _ = self.tracker.start_run(
      "final-transcript",
      tags={
        "operation": "question_detection",
        "transcript_id": item.id,
        "speaker": item.speaker,
      },
    )
    self.tracker.log_params(run_id, {"is_question": item.isQuestion})
    self.tracker.log_metrics(run_id, {"transcript_chars": float(len(item.text))})
    if self.tracker.config.log_inputs:
      self.tracker.log_text(run_id, item.text, "transcript.txt")
    self.tracker.end_run(run_id)

  async def _stream_answer(
    self,
    websocket: WebSocket,
    state: ConversationState,
    question_id: str,
    interview_id: str,
    resume_profile,
  ) -> None:
    question = state.get_question(question_id)
    if question is None:
      await websocket.send_json({"type": "error", "message": "Question was not found in the conversation timeline."})
      return

    await websocket.send_json({"type": "answer.started", "questionId": question.id})
    run = AnswerRun()
    answer_text = ""
    async for token in self.llm.stream_answer(question, state.timeline, resume_profile, run):
      answer_text += token
      await websocket.send_json({"type": "answer.delta", "questionId": question.id, "delta": token})

    async with AsyncSessionLocal() as db:
      await InterviewRepository(db).add_generated_answer(
        transcript_item_id=question.id,
        interview_id=interview_id,
        answer_text=answer_text,
        model=self.llm.config.chat_deployment,
        mlflow_run_id=run.run_id,
      )

    await websocket.send_json({"type": "answer.completed", "questionId": question.id})


def _record_to_transcript_item(record) -> TranscriptItem:
  return TranscriptItem(
    id=record.id,
    speaker=record.speaker,
    text=record.text,
    timestamp=record.timestamp,
    isQuestion=record.is_question,
  )
