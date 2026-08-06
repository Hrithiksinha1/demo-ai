from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from .db.repositories import InterviewRepository
from .db.session import get_db

router = APIRouter(prefix="/api/interviews", tags=["interviews"])


class InterviewSummary(BaseModel):
  id: str
  title: str
  started_at: datetime
  ended_at: datetime | None
  created_at: datetime


class TranscriptItemOut(BaseModel):
  id: str
  speaker: str
  text: str
  is_question: bool
  timestamp: datetime
  answer_text: str | None = None


class InterviewDetail(InterviewSummary):
  transcript_items: list[TranscriptItemOut]


class RenameRequest(BaseModel):
  title: str


def _to_summary(interview) -> InterviewSummary:
  return InterviewSummary(
    id=interview.id,
    title=interview.title,
    started_at=interview.started_at,
    ended_at=interview.ended_at,
    created_at=interview.created_at,
  )


def _to_detail(interview) -> InterviewDetail:
  items = [
    TranscriptItemOut(
      id=item.id,
      speaker=item.speaker,
      text=item.text,
      is_question=item.is_question,
      timestamp=item.timestamp,
      answer_text=item.answers[-1].answer_text if item.answers else None,
    )
    for item in interview.transcript_items
  ]
  return InterviewDetail(**_to_summary(interview).model_dump(), transcript_items=items)


@router.get("", response_model=list[InterviewSummary])
async def list_interviews(db: AsyncSession = Depends(get_db)) -> list[InterviewSummary]:
  repository = InterviewRepository(db)
  interviews = await repository.list_interviews()
  return [_to_summary(interview) for interview in interviews]


@router.get("/{interview_id}", response_model=InterviewDetail)
async def get_interview(interview_id: str, db: AsyncSession = Depends(get_db)) -> InterviewDetail:
  repository = InterviewRepository(db)
  interview = await repository.get_interview(interview_id)
  if interview is None:
    raise HTTPException(status_code=404, detail="Interview not found.")
  return _to_detail(interview)


@router.patch("/{interview_id}", response_model=InterviewSummary)
async def rename_interview(
  interview_id: str, payload: RenameRequest, db: AsyncSession = Depends(get_db)
) -> InterviewSummary:
  repository = InterviewRepository(db)
  interview = await repository.get_interview(interview_id)
  if interview is None:
    raise HTTPException(status_code=404, detail="Interview not found.")
  await repository.rename_interview(interview_id, payload.title)
  interview = await repository.get_interview(interview_id)
  return _to_summary(interview)


@router.delete("/{interview_id}", status_code=204)
async def delete_interview(interview_id: str, db: AsyncSession = Depends(get_db)) -> None:
  repository = InterviewRepository(db)
  deleted = await repository.delete_interview(interview_id)
  if not deleted:
    raise HTTPException(status_code=404, detail="Interview not found.")
