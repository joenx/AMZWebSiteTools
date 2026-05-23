from fastapi.testclient import TestClient

from app.main import create_app


def test_copy_generation_title_route_returns_results():
    client = TestClient(create_app())
    response = client.post(
        "/copy-generation/title",
        data={
            "site_code": "DE",
            "module_name_1": "押词",
            "module_text_1": "summer\nwinter",
            "module_name_2": "品类",
            "module_text_2": "shirt",
            "module_name_3": "材质",
            "module_text_3": "cotton",
            "max_chars": "40",
            "generate_count": "3",
        },
    )
    assert response.status_code == 200
    assert "标题构建" in response.text
    assert "生成结果" in response.text


def test_copy_generation_bullet_route_returns_groups():
    client = TestClient(create_app())
    response = client.post(
        "/copy-generation/bullet",
        data={
            "site_code": "DE",
            "bp1": "a1\na2",
            "bp2": "b1\nb2",
            "bp3": "c1\nc2",
            "bp4": "d1\nd2",
            "bp5": "e1\ne2",
            "max_chars": "80",
            "generate_count": "2",
        },
    )
    assert response.status_code == 200
    assert "五点描述" in response.text
    assert "BP1" in response.text


def test_copy_generation_keyword_route_returns_lines():
    client = TestClient(create_app())
    response = client.post(
        "/copy-generation/keyword",
        data={
            "site_code": "DE",
            "keyword_pool": "dress women casual party summer",
            "max_chars": "60",
            "generate_count": "3",
        },
    )
    assert response.status_code == 200
    assert "关键词组合" in response.text
    assert "生成结果" in response.text
