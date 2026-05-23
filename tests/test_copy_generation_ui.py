from fastapi.testclient import TestClient

from app.main import create_app


def test_homepage_shows_copy_generation_entry():
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert "文案生成" in response.text


def test_copy_generation_page_loads():
    client = TestClient(create_app())
    response = client.get("/copy-generation")
    assert response.status_code == 200
    assert "标题构建" in response.text
    assert "五点描述" in response.text
    assert "关键词组合" in response.text
    assert "模板替换" not in response.text
