from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api.main import app
from modules.customer import CustomerNotFoundError
from shared.openai_client import OpenAIClientError


def test_health_endpoint():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_dashboard_returns_404_when_customer_missing():
    client = TestClient(app)
    with patch(
        "app.api.main.get_customer_dashboard",
        side_effect=CustomerNotFoundError("Không tìm thấy CIF_404"),
    ):
        resp = client.get("/api/customers/CIF_404/dashboard")
    assert resp.status_code == 404


def test_analyze_returns_502_when_openai_fails_without_fallback():
    client = TestClient(app)
    with patch(
        "app.api.main.analyze_customer",
        side_effect=OpenAIClientError("Thiếu OPENAI_API_KEY"),
    ):
        resp = client.post("/api/customers/CIF1/analyze")
    assert resp.status_code == 502
    assert "OPENAI_API_KEY" in resp.json()["detail"]


def test_chat_returns_502_when_openai_fails_without_fallback():
    client = TestClient(app)
    with patch(
        "app.api.main.chat_with_copilot",
        side_effect=OpenAIClientError("quota exceeded"),
    ):
        resp = client.post(
            "/api/customers/CIF1/chat",
            json={"message": "Tư vấn gì?", "history": []},
        )
    assert resp.status_code == 502
    assert "quota exceeded" in resp.json()["detail"]
