from fastapi.testclient import TestClient

from app.main import create_app


def test_homepage_uses_primary_task_and_tools_sections():
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert "开始新任务" in response.text
    assert "常用工具" in response.text
    assert "站点设置" in response.text
    assert "关键词清洗" in response.text


def test_homepage_marks_start_task_as_primary_card():
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert 'class="card primary-card"' in response.text
    assert 'class="tool-grid"' in response.text
