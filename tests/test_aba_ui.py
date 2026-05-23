from fastapi.testclient import TestClient

from app.main import create_app


def test_homepage_shows_aba_entry():
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert "ABA关键词分析" in response.text


def test_aba_module_page_shows_four_task_entries():
    client = TestClient(create_app())
    response = client.get("/aba")
    assert response.status_code == 200
    assert "导入历史 Full" in response.text
    assert "快速查看 1 个文件" in response.text
    assert "快速比较 2 个文件" in response.text
    assert "查看某个词的月趋势" in response.text
