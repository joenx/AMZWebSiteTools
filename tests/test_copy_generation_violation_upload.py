from io import BytesIO

from fastapi.testclient import TestClient

from app.main import create_app


def test_copy_generation_violation_upload_updates_term_count():
    client = TestClient(create_app())
    payload = BytesIO("term1\nterm2\n".encode("utf-8"))
    response = client.post(
        "/copy-generation/violation-terms",
        data={"site_code": "DE"},
        files={"terms_file": ("terms.txt", payload, "text/plain")},
    )
    assert response.status_code == 200
    assert "当前已加载 2 个违规词" in response.text
