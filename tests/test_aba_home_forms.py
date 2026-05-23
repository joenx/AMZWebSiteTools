from fastapi.testclient import TestClient

from app.main import create_app


def test_aba_home_page_contains_real_task_forms():
    client = TestClient(create_app())
    response = client.get("/aba")
    assert response.status_code == 200
    assert 'action="/aba/import-history"' in response.text
    assert 'action="/aba/single-view"' in response.text
    assert 'action="/aba/compare-view"' in response.text
    assert 'action="/aba/trend-view"' in response.text
