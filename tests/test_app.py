from fastapi.testclient import TestClient

from predxt_web_dashboard.app import app


def test_health_boundary() -> None:
    response = TestClient(app).get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert "no execution" in response.json()["boundary"]


def test_demo_orderbook() -> None:
    response = TestClient(app).get("/api/demo/orderbook")
    payload = response.json()

    assert response.status_code == 200
    assert payload["best_bid"] == 0.48
    assert payload["best_ask"] == 0.51
    assert payload["book"]["bids"][0]["price"] == 0.48
