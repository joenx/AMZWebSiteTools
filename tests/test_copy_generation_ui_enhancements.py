from fastapi.testclient import TestClient

from app.main import create_app


def test_copy_generation_page_has_add_module_button():
    client = TestClient(create_app())
    response = client.get("/copy-generation")
    assert response.status_code == 200
    assert "添加模块" in response.text
    assert 'id="title-modules"' in response.text
    assert 'data-remove-title-module' in response.text
    assert 'data-move-title-module' in response.text


def test_copy_generation_page_shows_violation_summary():
    client = TestClient(create_app())
    response = client.get("/copy-generation")
    assert response.status_code == 200
    assert "共用违规词" in response.text
    assert "查看违规词" in response.text
    assert "清空违规词" in response.text
