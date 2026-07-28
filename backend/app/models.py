from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class ClientMessageType(str, Enum):
  TRANSCRIPT_PARTIAL = "transcript.partial"
  TRANSCRIPT_FINAL = "transcript.final"
  ANSWER_GENERATE = "answer.generate"


class TranscriptMessage(BaseModel):
  type: ClientMessageType
  text: str
  speaker: str = "Speaker 1"


class GenerateAnswerMessage(BaseModel):
  type: ClientMessageType
  questionId: str


class TranscriptItem(BaseModel):
  id: str = Field(default_factory=lambda: str(uuid4()))
  speaker: str
  text: str
  timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
  isQuestion: bool = False


class ConversationState(BaseModel):
  timeline: list[TranscriptItem] = Field(default_factory=list)

  def add_transcript(self, text: str, speaker: str, is_question: bool) -> TranscriptItem:
    item = TranscriptItem(speaker=speaker, text=text, isQuestion=is_question)
    self.timeline.append(item)
    return item

  def get_question(self, question_id: str) -> TranscriptItem | None:
    return next((item for item in self.timeline if item.id == question_id and item.isQuestion), None)
