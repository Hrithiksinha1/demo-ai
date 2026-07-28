import re


QUESTION_STARTERS = {
  "am",
  "are",
  "can",
  "could",
  "did",
  "do",
  "does",
  "explain",
  "how",
  "is",
  "should",
  "tell",
  "what",
  "when",
  "where",
  "which",
  "who",
  "why",
  "will",
  "would",
}


class QuestionDetector:
  def is_question(self, text: str) -> bool:
    normalized = text.strip().lower()
    if not normalized:
      return False

    if normalized.endswith("?"):
      return True

    first_token = re.sub(r"[^a-z]", "", normalized.split(maxsplit=1)[0])
    if first_token in QUESTION_STARTERS:
      return True

    return bool(re.search(r"\b(i want to know|can you tell me|do you know|help me understand)\b", normalized))
