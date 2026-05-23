from fastapi.testclient import TestClient

from app.main import create_app


def test_homepage_shows_workbench_actions():
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert "站点设置" in response.text
    assert "网页填写" in response.text
    assert "信息表填写" in response.text
    assert "关键词清洗" in response.text


def test_keyword_cleaner_page_shows_form_actions():
    client = TestClient(create_app())
    response = client.get("/keyword-cleaner")
    assert response.status_code == 200
    assert "检测违规词" in response.text
    assert "检测前去重" in response.text
    assert "删除命中行" in response.text
