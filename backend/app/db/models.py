from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


def _uuid() -> str:
  return str(uuid4())


def _now() -> datetime:
  return datetime.now(timezone.utc)


class Interview(Base):
  __tablename__ = "interviews"

  id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
  title: Mapped[str] = mapped_column(String(200), default="Untitled interview")
  started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
  ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

  transcript_items: Mapped[list["TranscriptItemRecord"]] = relationship(
    back_populates="interview",
    cascade="all, delete-orphan",
    order_by="TranscriptItemRecord.timestamp",
  )


class TranscriptItemRecord(Base):
  __tablename__ = "transcript_items"

  id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
  interview_id: Mapped[str] = mapped_column(ForeignKey("interviews.id", ondelete="CASCADE"))
  speaker: Mapped[str] = mapped_column(String(100))
  text: Mapped[str] = mapped_column(Text)
  is_question: Mapped[bool] = mapped_column(Boolean, default=False)
  timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

  interview: Mapped["Interview"] = relationship(back_populates="transcript_items")
  answers: Mapped[list["GeneratedAnswerRecord"]] = relationship(
    back_populates="transcript_item",
    cascade="all, delete-orphan",
    order_by="GeneratedAnswerRecord.created_at",
  )


class GeneratedAnswerRecord(Base):
  __tablename__ = "generated_answers"

  id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
  transcript_item_id: Mapped[str] = mapped_column(ForeignKey("transcript_items.id", ondelete="CASCADE"))
  interview_id: Mapped[str] = mapped_column(ForeignKey("interviews.id", ondelete="CASCADE"))
  answer_text: Mapped[str] = mapped_column(Text)
  model: Mapped[str | None] = mapped_column(String(200), nullable=True)
  mlflow_run_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
  created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

  transcript_item: Mapped["TranscriptItemRecord"] = relationship(back_populates="answers")


class Resume(Base):
  __tablename__ = "resumes"

  id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
  filename: Mapped[str] = mapped_column(String(255))
  content_type: Mapped[str] = mapped_column(String(100))
  raw_text: Mapped[str] = mapped_column(Text)
  structured_json: Mapped[str | None] = mapped_column(Text, nullable=True)
  is_active: Mapped[bool] = mapped_column(Boolean, default=False)
  uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
