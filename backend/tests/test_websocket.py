import pytest

from app import main as main_module


@pytest.fixture()
def mock_llm(monkeypatch):
  async def fake_stream_answer(question, context, resume_profile=None, run=None):
    if run is not None:
      run.run_id = "fake-run-id"
    for token in ["Hello", " world"]:
      yield token

  monkeypatch.setattr(main_module.conversation_manager.llm, "stream_answer", fake_stream_answer)


def test_transcript_partial_echo(client, mock_llm):
  with client.websocket_connect("/ws/conversation") as ws:
    session_msg = ws.receive_json()
    assert session_msg["type"] == "session.started"

    ws.send_json({"type": "transcript.partial", "text": "Hello"})
    response = ws.receive_json()
    assert response == {"type": "transcript.partial", "text": "Hello"}


def test_transcript_final_detects_question(client, mock_llm):
  with client.websocket_connect("/ws/conversation") as ws:
    ws.receive_json()  # session.started

    ws.send_json({"type": "transcript.final", "text": "What is your experience?", "speaker": "Speaker 1"})
    response = ws.receive_json()

    assert response["type"] == "transcript.final"
    assert response["item"]["isQuestion"] is True
    assert response["item"]["text"] == "What is your experience?"


def test_answer_generate_streams_tokens(client, mock_llm):
  with client.websocket_connect("/ws/conversation") as ws:
    ws.receive_json()  # session.started

    ws.send_json({"type": "transcript.final", "text": "What is your experience?", "speaker": "Speaker 1"})
    final_msg = ws.receive_json()
    question_id = final_msg["item"]["id"]

    ws.send_json({"type": "answer.generate", "questionId": question_id})

    started = ws.receive_json()
    assert started == {"type": "answer.started", "questionId": question_id}

    delta1 = ws.receive_json()
    assert delta1 == {"type": "answer.delta", "questionId": question_id, "delta": "Hello"}

    delta2 = ws.receive_json()
    assert delta2 == {"type": "answer.delta", "questionId": question_id, "delta": " world"}

    completed = ws.receive_json()
    assert completed == {"type": "answer.completed", "questionId": question_id}


def test_answer_generate_unknown_question_errors(client, mock_llm):
  with client.websocket_connect("/ws/conversation") as ws:
    ws.receive_json()  # session.started

    ws.send_json({"type": "answer.generate", "questionId": "does-not-exist"})
    response = ws.receive_json()

    assert response["type"] == "error"


def test_unknown_message_type_errors(client, mock_llm):
  with client.websocket_connect("/ws/conversation") as ws:
    ws.receive_json()  # session.started

    ws.send_json({"type": "bogus"})
    response = ws.receive_json()

    assert response["type"] == "error"
