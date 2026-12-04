from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app, raise_server_exceptions=False)


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["message"] == "Hello from DevOps Task!"
    assert body["status"] == "running"
    assert "version" in body


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_metrics():
    client.get("/")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "http_request_duration_seconds_bucket" in response.text


def test_errors_are_counted():
    def boom():
        raise RuntimeError("test error")

    app.add_api_route("/boom", boom)  # exists only during tests
    assert client.get("/boom").status_code == 500
    metrics = client.get("/metrics").text
    assert 'http_errors_total{method="GET",path="/boom"}' in metrics