import io

import pytest

from app.resume_extractor import ResumeExtractor


@pytest.fixture(autouse=True)
def _no_llm_extraction(monkeypatch):
  async def fake_extract(self, raw_text):
    return None

  monkeypatch.setattr(ResumeExtractor, "extract_structured", fake_extract)


def test_upload_resume_text_file(client):
  content = b"Jane Doe\nBackend Engineer\nPython, FastAPI"

  response = client.post(
    "/api/resumes",
    files={"file": ("resume.txt", io.BytesIO(content), "text/plain")},
  )

  assert response.status_code == 200
  body = response.json()
  assert body["filename"] == "resume.txt"
  assert body["is_active"] is True
  assert body["has_structured_profile"] is False


def test_upload_rejects_unsupported_type(client):
  response = client.post(
    "/api/resumes",
    files={"file": ("resume.png", io.BytesIO(b"not a resume"), "image/png")},
  )

  assert response.status_code == 400


def test_list_and_activate_resume(client):
  client.post("/api/resumes", files={"file": ("first.txt", io.BytesIO(b"First resume text"), "text/plain")})
  second = client.post(
    "/api/resumes", files={"file": ("second.txt", io.BytesIO(b"Second resume text"), "text/plain")}
  ).json()

  listing = client.get("/api/resumes").json()
  assert len(listing) >= 2

  active = client.get("/api/resumes/active").json()
  assert active["id"] == second["id"]

  first_id = next(r["id"] for r in listing if r["filename"] == "first.txt")
  activated = client.patch(f"/api/resumes/{first_id}/activate")
  assert activated.status_code == 200
  assert activated.json()["is_active"] is True

  active_after = client.get("/api/resumes/active").json()
  assert active_after["id"] == first_id


def test_delete_resume(client):
  created = client.post(
    "/api/resumes", files={"file": ("delete-me.txt", io.BytesIO(b"Some resume text"), "text/plain")}
  ).json()

  response = client.delete(f"/api/resumes/{created['id']}")
  assert response.status_code == 204

  listing = client.get("/api/resumes").json()
  assert all(r["id"] != created["id"] for r in listing)


def test_activate_missing_resume_returns_404(client):
  response = client.patch("/api/resumes/does-not-exist/activate")

  assert response.status_code == 404
