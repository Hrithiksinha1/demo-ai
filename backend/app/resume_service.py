from .db.models import Resume
from .resume_models import ResumeProfile


def resume_profile_from_record(resume: Resume | None) -> ResumeProfile | None:
  """Build a ResumeProfile from a stored Resume, falling back to raw text if
  structured extraction never succeeded (so personalization still degrades
  gracefully instead of failing outright).

  The fallback leaves name and title unclaimed rather than guessing a field:
  the raw text goes into the summary, and the model reads the candidate's
  actual background from there.
  """
  if resume is None:
    return None

  if resume.structured_json:
    return ResumeProfile.model_validate_json(resume.structured_json)

  return ResumeProfile(
    full_name="the candidate",
    role_title="",
    summary=resume.raw_text[:4000],
  )
