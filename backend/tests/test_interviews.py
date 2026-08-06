from app import main as main_module


def test_list_interviews_returns_a_list(client):
  response = client.get("/api/interviews")

  assert response.status_code == 200
  assert isinstance(response.json(), list)


def test_get_interview_not_found(client):
  response = client.get("/api/interviews/does-not-exist")

  assert response.status_code == 404


def test_interview_lifecycle_via_websocket(client, monkeypatch):
  async def fake_stream_answer(question, context, resume_profile=None, run=None):
    if run is not None:
      run.run_id = "fake-run"
    yield "An answer."

  monkeypatch.setattr(main_module.conversation_manager.llm, "stream_answer", fake_stream_answer)

  with client.websocket_connect("/ws/conversation") as ws:
    session_msg = ws.receive_json()
    interview_id = session_msg["interviewId"]

    ws.send_json({"type": "transcript.final", "text": "What is your experience?", "speaker": "Speaker 1"})
    final_msg = ws.receive_json()
    question_id = final_msg["item"]["id"]

    ws.send_json({"type": "answer.generate", "questionId": question_id})
    ws.receive_json()  # answer.started
    ws.receive_json()  # answer.delta
    ws.receive_json()  # answer.completed

  detail = client.get(f"/api/interviews/{interview_id}").json()
  assert detail["id"] == interview_id
  assert len(detail["transcript_items"]) == 1
  assert detail["transcript_items"][0]["text"] == "What is your experience?"
  assert detail["transcript_items"][0]["answer_text"] == "An answer."


def test_rename_and_delete_interview(client):
  with client.websocket_connect("/ws/conversation") as ws:
    session_msg = ws.receive_json()
    interview_id = session_msg["interviewId"]

  renamed = client.patch(f"/api/interviews/{interview_id}", json={"title": "Renamed"})
  assert renamed.status_code == 200
  assert renamed.json()["title"] == "Renamed"

  deleted = client.delete(f"/api/interviews/{interview_id}")
  assert deleted.status_code == 204

  missing = client.get(f"/api/interviews/{interview_id}")
  assert missing.status_code == 404


def test_rename_missing_interview_returns_404(client):
  response = client.patch("/api/interviews/does-not-exist", json={"title": "Anything"})

  assert response.status_code == 404
