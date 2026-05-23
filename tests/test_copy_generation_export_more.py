from fastapi.testclient import TestClient

from app.main import create_app


def test_copy_generation_bullet_export_returns_csv():
    client = TestClient(create_app())
    response = client.post(
        "/copy-generation/export",
        data={
            "export_kind": "bullet",
            "generated_lines": ["BP1 a | BP2 b | BP3 c | BP4 d | BP5 e"],
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")


def test_copy_generation_keyword_export_returns_csv():
    client = TestClient(create_app())
    response = client.post(
        "/copy-generation/export",
        data={
            "export_kind": "keyword",
            "generated_lines": ["dress casual women"],
        },
    )
    assert response.status_code == 200
    text = response.content.decode("utf-8")
    assert "关键词" in text
