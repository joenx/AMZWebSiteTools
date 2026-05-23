from fastapi.testclient import TestClient

from app.main import create_app


def test_homepage_loads():
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert "Amazon Template Filler" in response.text
    assert "/settings" in response.text
    assert "/keyword-cleaner" in response.text
