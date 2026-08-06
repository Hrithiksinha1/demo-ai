from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from .db.repositories import ResumeRepository
from .db.session import get_db
from .resume_extractor import ResumeExtractor
from .resume_parser import SUPPORTED_CONTENT_TYPES, UnsupportedResumeFormat, parse_resume

router = APIRouter(prefix="/api/resumes", tags=["resumes"])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


class ResumeSummary(BaseModel):
  id: str
  filename: str
  content_type: str
  is_active: bool
  uploaded_at: str
  has_structured_profile: bool


def _to_summary(resume) -> ResumeSummary:
  return ResumeSummary(
    id=resume.id,
    filename=resume.filename,
    content_type=resume.content_type,
    is_active=resume.is_active,
    uploaded_at=resume.uploaded_at.isoformat(),
    has_structured_profile=resume.structured_json is not None,
  )


@router.post("", response_model=ResumeSummary)
async def upload_resume(file: UploadFile, db: AsyncSession = Depends(get_db)) -> ResumeSummary:
  if file.content_type not in SUPPORTED_CONTENT_TYPES:
    raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}")

  content = await file.read()
  if len(content) > MAX_UPLOAD_BYTES:
    raise HTTPException(status_code=400, detail="Resume file is too large (5MB limit).")

  try:
    raw_text = parse_resume(content, file.content_type)
  except UnsupportedResumeFormat as exc:
    raise HTTPException(status_code=400, detail=str(exc)) from exc

  if not raw_text:
    raise HTTPException(status_code=400, detail="Could not extract any text from the uploaded file.")

  extractor = ResumeExtractor()
  profile = await extractor.extract_structured(raw_text)
  structured_json = profile.model_dump_json() if profile else None

  repository = ResumeRepository(db)
  resume = await repository.create_resume(
    filename=file.filename or "resume",
    content_type=file.content_type,
    raw_text=raw_text,
    structured_json=structured_json,
  )
  return _to_summary(resume)


@router.get("", response_model=list[ResumeSummary])
async def list_resumes(db: AsyncSession = Depends(get_db)) -> list[ResumeSummary]:
  repository = ResumeRepository(db)
  resumes = await repository.list_resumes()
  return [_to_summary(resume) for resume in resumes]


@router.get("/active", response_model=ResumeSummary | None)
async def get_active_resume(db: AsyncSession = Depends(get_db)) -> ResumeSummary | None:
  repository = ResumeRepository(db)
  resume = await repository.get_active_resume()
  return _to_summary(resume) if resume else None


@router.patch("/{resume_id}/activate", response_model=ResumeSummary)
async def activate_resume(resume_id: str, db: AsyncSession = Depends(get_db)) -> ResumeSummary:
  repository = ResumeRepository(db)
  activated = await repository.activate_resume(resume_id)
  if not activated:
    raise HTTPException(status_code=404, detail="Resume not found.")
  resume = await repository.get_resume(resume_id)
  return _to_summary(resume)


@router.delete("/{resume_id}", status_code=204)
async def delete_resume(resume_id: str, db: AsyncSession = Depends(get_db)) -> None:
  repository = ResumeRepository(db)
  deleted = await repository.delete_resume(resume_id)
  if not deleted:
    raise HTTPException(status_code=404, detail="Resume not found.")
