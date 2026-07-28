import json

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from .detector import QuestionDetector
from .llm import LLMService
from .models import (
  ClientMessageType,
  ConversationState,
  GenerateAnswerMessage,
  TranscriptMessage,
)
from .tracking import MLflowTracker


class ConversationManager:
  def __init__(self) -> None:
    self.detector = QuestionDetector()
    self.llm = LLMService()
    self.tracker = MLflowTracker()

  async def handle(self, websocket: WebSocket) -> None:
    await websocket.accept()
    state = ConversationState()

    try:
      while True:
        payload = await websocket.receive_json()
        await self._dispatch(websocket, state, payload)
    except WebSocketDisconnect:
      return

  async def _dispatch(self, websocket: WebSocket, state: ConversationState, payload: dict) -> None:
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
        self._track_transcript(item)
        await websocket.send_json({"type": "transcript.final", "item": json.loads(item.model_dump_json())})
        return

      if message_type == ClientMessageType.ANSWER_GENERATE:
        message = GenerateAnswerMessage.model_validate(payload)
        await self._stream_answer(websocket, state, message.questionId)
        return

      await websocket.send_json({"type": "error", "message": f"Unsupported message type: {message_type}"})
    except ValidationError as exc:
      await websocket.send_json({"type": "error", "message": exc.errors()[0]["msg"]})
    except Exception as exc:
      await websocket.send_json({"type": "error", "message": str(exc)})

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

  async def _stream_answer(self, websocket: WebSocket, state: ConversationState, question_id: str) -> None:
    question = state.get_question(question_id)
    if question is None:
      await websocket.send_json({"type": "error", "message": "Question was not found in the conversation timeline."})
      return

    await websocket.send_json({"type": "answer.started", "questionId": question.id})
    async for token in self.llm.stream_answer(question, state.timeline):
      await websocket.send_json({"type": "answer.delta", "questionId": question.id, "delta": token})
    await websocket.send_json({"type": "answer.completed", "questionId": question.id})
