from fastapi.testclient import TestClient

from app.main import create_app


def test_copy_generation_page_includes_frontend_add_module_hook():
    client = TestClient(create_app())
    response = client.get("/copy-generation")
    assert response.status_code == 200
    assert 'data-add-title-module' in response.text
