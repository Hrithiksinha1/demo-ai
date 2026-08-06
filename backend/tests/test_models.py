from app.models import ConversationState


def test_add_transcript_appends_and_returns_item():
  state = ConversationState()
  item = state.add_transcript("Hello there", "Speaker 1", False)

  assert state.timeline == [item]
  assert item.speaker == "Speaker 1"
  assert item.text == "Hello there"
  assert item.isQuestion is False


def test_get_question_returns_none_for_non_question():
  state = ConversationState()
  item = state.add_transcript("Hello there", "Speaker 1", False)

  assert state.get_question(item.id) is None


def test_get_question_returns_matching_question():
  state = ConversationState()
  item = state.add_transcript("What do you think?", "Speaker 1", True)

  assert state.get_question(item.id) is item


def test_get_question_returns_none_for_missing_id():
  state = ConversationState()

  assert state.get_question("missing-id") is None
