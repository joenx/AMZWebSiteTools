from fastapi.testclient import TestClient

from app.main import create_app


def test_copy_generation_page_includes_module_template_hook():
    client = TestClient(create_app())
    response = client.get("/copy-generation")
    assert response.status_code == 200
    assert 'id="title-module-template"' in response.text
