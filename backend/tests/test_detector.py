import pytest

from app.detector import QuestionDetector


@pytest.mark.parametrize(
  "text,expected",
  [
    ("What is your experience with FastAPI?", True),
    ("Can you tell me about a challenge you faced", True),
    ("Tell me about yourself", True),
    ("I built a pipeline for this project.", False),
    ("", False),
    ("   ", False),
    ("Do you know how to use React", True),
    ("I want to know more about the role", True),
    ("Help me understand your approach", True),
    ("This is just a statement.", False),
  ],
)
def test_is_question(text, expected):
  assert QuestionDetector().is_question(text) is expected
