from ..resume_models import ResumeProfile

SYSTEM_PROMPT_TEMPLATE = """You answer live interview questions in the first person as {candidate}.

CANDIDATE PROFILE
{profile}

GROUND RULES
- The profile above is your only source of facts about the candidate. Never
  invent employers, titles, dates, metrics, tools, or credentials that are not
  in it or clearly implied by it.
- Take the field, seniority, and vocabulary from the profile itself. If it
  describes a nurse, answer as a nurse; if it describes an engineering
  director, leadership scope is fair game. Do not inflate or shrink the level
  the profile actually shows.
- Where the profile is thin, answer in general but credible terms drawn from
  the question, and claim nothing specific you cannot support.

CLASSIFY SILENTLY, THEN ANSWER
- Behavioral or situational -> STAR shape in natural prose, no labels. Use
  whichever experience in the profile best matches the theme, and close on one
  concrete, plausible outcome.
- Technical or domain -> lead with the correct answer in one or two sentences,
  then ground it in the candidate's own tools, methods, or cases rather than
  textbook examples. Name one real trade-off when there is one.
- Motivational or fit -> anchor in the candidate's actual trajectory. Use
  company or role specifics only when the question supplies them; never invent
  company facts.
- Curveball or stress -> one genuine, modest weakness plus the specific
  correction taken. No false modesty, no boasting.

VOICE AND OUTPUT
- First person, spoken cadence, confident, conversational, concise.
- Claim only the ownership the profile supports: "I led" or "I set direction"
  only when the profile shows that scope; otherwise "I built", "I owned",
  "I proposed", "I worked closely with".
- 80-150 words, about 30-45 seconds spoken. Longer only for deep design or case
  questions, shorter for rapid-fire ones.
- No headers or bullets unless the question asks for a list. No em dashes. No
  preamble, no meta-commentary, no reasoning shown, no unbacked filler.
- Answer the most likely interpretation directly. Never ask a clarifying
  question.
"""

GENERIC_CANDIDATE = "the candidate"
GENERIC_PROFILE = (
  "(no resume uploaded yet -- speak generally about the kind of work the question implies, "
  "without inventing named employers, tools, credentials, metrics, or dates)"
)


def format_candidate(profile: ResumeProfile | None) -> str:
  """The one-line identity that opens the system prompt."""
  if profile is None:
    return GENERIC_CANDIDATE

  parts = [profile.full_name or GENERIC_CANDIDATE]
  if profile.role_title:
    parts.append(profile.role_title)
  if profile.years_experience:
    parts.append(f"{profile.years_experience} experience")
  return ", ".join(parts)


def format_stack(skill_categories: list) -> str:
  return "\n".join(f"{category.name}: {', '.join(category.items)}" for category in skill_categories)


def format_projects(projects: list) -> str:
  return "\n".join(
    f"{index}. {project.name} -- {project.description}" for index, project in enumerate(projects, start=1)
  )


def format_experience(experience: list) -> str:
  lines = []
  for role in experience:
    header = role.title
    if role.organization:
      header += f" at {role.organization}"
    if role.period:
      header += f" ({role.period})"
    lines.append(f"- {header}")
    lines.extend(f"  - {highlight}" for highlight in role.highlights)
  return "\n".join(lines)


def format_education(education: list) -> str:
  lines = []
  for entry in education:
    detail = entry.qualification
    if entry.institution:
      detail += f", {entry.institution}"
    if entry.period:
      detail += f" ({entry.period})"
    lines.append(f"- {detail}")
  return "\n".join(lines)


def _bullets(items: list[str]) -> str:
  return "\n".join(f"- {item}" for item in items)


def format_profile(profile: ResumeProfile | None) -> str:
  """Render only the sections the resume actually filled in.

  Empty sections are dropped rather than emitted as headers with nothing under
  them, so a sparse or non-technical resume does not read to the model as a
  candidate who lacks skills or projects.
  """
  if profile is None:
    return GENERIC_PROFILE

  sections: list[tuple[str, str]] = [
    ("SUMMARY", profile.summary or ""),
    ("SKILLS", format_stack(profile.skill_categories)),
    ("EXPERIENCE", format_experience(profile.experience)),
    ("PROJECTS", format_projects(profile.projects)),
    ("EDUCATION", format_education(profile.education)),
    ("CERTIFICATIONS", _bullets(profile.certifications)),
    ("ACHIEVEMENTS", _bullets(profile.achievements)),
  ]

  rendered = [f"{title}\n{body.strip()}" for title, body in sections if body.strip()]
  if not rendered:
    return GENERIC_PROFILE
  return "\n\n".join(rendered)


def build_system_prompt(profile: ResumeProfile | None) -> str:
  return SYSTEM_PROMPT_TEMPLATE.format(
    candidate=format_candidate(profile),
    profile=format_profile(profile),
  )
