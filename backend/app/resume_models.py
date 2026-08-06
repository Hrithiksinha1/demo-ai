from pydantic import BaseModel, Field


class ResumeSkillCategory(BaseModel):
  name: str
  items: list[str] = Field(default_factory=list)


class ResumeProject(BaseModel):
  name: str
  description: str


class ResumeExperience(BaseModel):
  title: str
  organization: str | None = None
  period: str | None = None
  highlights: list[str] = Field(default_factory=list)


class ResumeEducation(BaseModel):
  qualification: str
  institution: str | None = None
  period: str | None = None


class ResumeProfile(BaseModel):
  """A profile for any candidate, in any field.

  Every field past `full_name`/`role_title` is optional so a sparse resume — or
  one from a non-technical field with no "projects" or "stack" — still produces
  a usable profile. Older stored profiles that predate the newer fields keep
  validating because the new fields all default to empty.
  """

  full_name: str
  role_title: str
  years_experience: str | None = None
  summary: str | None = None
  skill_categories: list[ResumeSkillCategory] = Field(default_factory=list)
  experience: list[ResumeExperience] = Field(default_factory=list)
  projects: list[ResumeProject] = Field(default_factory=list)
  education: list[ResumeEducation] = Field(default_factory=list)
  certifications: list[str] = Field(default_factory=list)
  achievements: list[str] = Field(default_factory=list)
