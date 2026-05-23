from io import BytesIO

from fastapi.testclient import TestClient

from app.main import create_app


def test_copy_generation_violation_upload_shows_terms():
    client = TestClient(create_app())
    payload = BytesIO("term1\nterm2\n".encode("utf-8"))
    response = client.post(
        "/copy-generation/violation-terms",
        data={"site_code": "DE"},
        files={"terms_file": ("terms.txt", payload, "text/plain")},
    )
    assert response.status_code == 200
    assert "term1" in response.text
    assert "term2" in response.text


def test_copy_generation_violation_clear_resets_count():
    client = TestClient(create_app())
    response = client.post(
        "/copy-generation/violation-terms/clear",
        data={"site_code": "DE"},
    )
    assert response.status_code == 200
    assert "当前已加载 0 个违规词" in response.text
