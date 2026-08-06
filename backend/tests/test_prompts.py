from app.prompts.system_template import build_system_prompt, format_profile
from app.resume_models import (
  ResumeEducation,
  ResumeExperience,
  ResumeProfile,
  ResumeProject,
  ResumeSkillCategory,
)


def test_prompt_without_profile_stays_generic():
  prompt = build_system_prompt(None)

  assert "the candidate" in prompt
  assert "no resume uploaded yet" in prompt
  assert "SKILLS" not in prompt
  assert "PROJECTS" not in prompt


def test_prompt_carries_a_non_technical_profile_verbatim():
  """A nurse's resume must not be rendered through software-engineer scaffolding."""
  profile = ResumeProfile(
    full_name="Amara Osei",
    role_title="Critical Care Nurse",
    years_experience="11 years",
    summary="ICU nurse specialising in post-operative cardiac recovery.",
    skill_categories=[ResumeSkillCategory(name="Clinical", items=["Triage", "Ventilator management"])],
    experience=[
      ResumeExperience(
        title="Charge Nurse",
        organization="St. Luke's",
        period="2019-2025",
        highlights=["Ran a 14-bed ICU night rotation."],
      )
    ],
    education=[ResumeEducation(qualification="BSN", institution="Univ. of Ghana", period="2014")],
    certifications=["ACLS"],
    achievements=["Cut central-line infections by a third."],
  )

  prompt = build_system_prompt(profile)

  assert "Amara Osei, Critical Care Nurse, 11 years experience" in prompt
  assert "Triage, Ventilator management" in prompt
  assert "Charge Nurse at St. Luke's (2019-2025)" in prompt
  assert "Ran a 14-bed ICU night rotation." in prompt
  assert "BSN, Univ. of Ghana (2014)" in prompt
  assert "ACLS" in prompt
  assert "Cut central-line infections by a third." in prompt
  # No projects on this resume, so no empty PROJECTS heading.
  assert "PROJECTS" not in prompt
  # And nothing pins the answer to a software IC.
  assert "Software Engineer" not in prompt


def test_format_profile_omits_empty_sections():
  profile = ResumeProfile(
    full_name="Sam Reyes",
    role_title="Data Analyst",
    projects=[ResumeProject(name="Churn model", description="Built a churn model.")],
  )

  rendered = format_profile(profile)

  assert "PROJECTS" in rendered
  assert "1. Churn model -- Built a churn model." in rendered
  for absent in ("SUMMARY", "SKILLS", "EXPERIENCE", "EDUCATION", "CERTIFICATIONS", "ACHIEVEMENTS"):
    assert absent not in rendered


def test_format_profile_falls_back_when_every_section_is_empty():
  profile = ResumeProfile(full_name="Sam Reyes", role_title="Data Analyst")

  assert "no resume uploaded yet" in format_profile(profile)


def test_profile_accepts_legacy_stored_json_without_new_fields():
  legacy = '{"full_name": "Jane Doe", "role_title": "Backend Engineer", "projects": [{"name": "API", "description": "Built it."}]}'

  profile = ResumeProfile.model_validate_json(legacy)

  assert profile.experience == []
  assert profile.certifications == []
  assert "API" in build_system_prompt(profile)
