def test_health_check(client):
  response = client.get("/api/health")

  assert response.status_code == 200
  assert response.json() == {"status": "ok"}


def test_mlflow_status_shape(client):
  response = client.get("/api/mlflow/status")

  assert response.status_code == 200
  body = response.json()
  assert set(body.keys()) == {"enabled", "active", "tracking_uri", "experiment_name", "error"}
