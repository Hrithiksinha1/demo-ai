from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import GeneratedAnswerRecord, Interview, Resume, TranscriptItemRecord


class InterviewRepository:
  def __init__(self, session: AsyncSession) -> None:
    self.session = session

  async def create_interview(self, title: str = "Untitled interview") -> Interview:
    interview = Interview(title=title)
    self.session.add(interview)
    await self.session.commit()
    await self.session.refresh(interview)
    return interview

  async def get_interview(self, interview_id: str) -> Interview | None:
    result = await self.session.execute(
      select(Interview)
      .where(Interview.id == interview_id)
      .options(selectinload(Interview.transcript_items).selectinload(TranscriptItemRecord.answers))
    )
    return result.scalar_one_or_none()

  async def list_interviews(self) -> list[Interview]:
    result = await self.session.execute(select(Interview).order_by(Interview.created_at.desc()))
    return list(result.scalars().all())

  async def rename_interview(self, interview_id: str, title: str) -> None:
    await self.session.execute(update(Interview).where(Interview.id == interview_id).values(title=title))
    await self.session.commit()

  async def delete_interview(self, interview_id: str) -> bool:
    interview = await self.session.get(Interview, interview_id)
    if interview is None:
      return False
    await self.session.delete(interview)
    await self.session.commit()
    return True

  async def add_transcript_item(
    self,
    interview_id: str,
    item_id: str,
    speaker: str,
    text: str,
    is_question: bool,
    timestamp: datetime,
  ) -> TranscriptItemRecord:
    record = TranscriptItemRecord(
      id=item_id,
      interview_id=interview_id,
      speaker=speaker,
      text=text,
      is_question=is_question,
      timestamp=timestamp,
    )
    self.session.add(record)
    await self.session.commit()
    return record

  async def add_generated_answer(
    self,
    transcript_item_id: str,
    interview_id: str,
    answer_text: str,
    model: str | None,
    mlflow_run_id: str | None,
  ) -> GeneratedAnswerRecord:
    record = GeneratedAnswerRecord(
      transcript_item_id=transcript_item_id,
      interview_id=interview_id,
      answer_text=answer_text,
      model=model,
      mlflow_run_id=mlflow_run_id,
    )
    self.session.add(record)
    await self.session.commit()
    return record

  async def load_transcript_items(self, interview_id: str) -> list[TranscriptItemRecord]:
    result = await self.session.execute(
      select(TranscriptItemRecord)
      .where(TranscriptItemRecord.interview_id == interview_id)
      .order_by(TranscriptItemRecord.timestamp)
    )
    return list(result.scalars().all())


class ResumeRepository:
  def __init__(self, session: AsyncSession) -> None:
    self.session = session

  async def create_resume(
    self,
    filename: str,
    content_type: str,
    raw_text: str,
    structured_json: str | None = None,
  ) -> Resume:
    await self.session.execute(update(Resume).values(is_active=False))
    resume = Resume(
      filename=filename,
      content_type=content_type,
      raw_text=raw_text,
      structured_json=structured_json,
      is_active=True,
    )
    self.session.add(resume)
    await self.session.commit()
    await self.session.refresh(resume)
    return resume

  async def set_structured_json(self, resume_id: str, structured_json: str) -> None:
    await self.session.execute(
      update(Resume).where(Resume.id == resume_id).values(structured_json=structured_json)
    )
    await self.session.commit()

  async def get_active_resume(self) -> Resume | None:
    result = await self.session.execute(select(Resume).where(Resume.is_active.is_(True)))
    return result.scalar_one_or_none()

  async def get_resume(self, resume_id: str) -> Resume | None:
    return await self.session.get(Resume, resume_id)

  async def list_resumes(self) -> list[Resume]:
    result = await self.session.execute(select(Resume).order_by(Resume.uploaded_at.desc()))
    return list(result.scalars().all())

  async def activate_resume(self, resume_id: str) -> bool:
    resume = await self.session.get(Resume, resume_id)
    if resume is None:
      return False
    await self.session.execute(update(Resume).values(is_active=False))
    await self.session.execute(update(Resume).where(Resume.id == resume_id).values(is_active=True))
    await self.session.commit()
    return True

  async def delete_resume(self, resume_id: str) -> bool:
    resume = await self.session.get(Resume, resume_id)
    if resume is None:
      return False
    await self.session.delete(resume)
    await self.session.commit()
    return True
