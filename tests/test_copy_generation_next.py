from fastapi.testclient import TestClient

from app.main import create_app


def test_copy_generation_title_respects_manual_order():
    client = TestClient(create_app())
    response = client.post(
        "/copy-generation/title",
        data={
            "site_code": "DE",
            "max_chars": "100",
            "generate_count": "1",
            "module_name_1": "模块1",
            "module_text_1": "alpha",
            "module_order_1": "2",
            "module_name_2": "模块2",
            "module_text_2": "beta",
            "module_order_2": "3",
            "module_name_3": "模块3",
            "module_text_3": "gamma",
            "module_order_3": "1",
        },
    )
    assert response.status_code == 200
    assert "Gamma Alpha Beta" in response.text


def test_copy_generation_title_export_returns_csv():
    client = TestClient(create_app())
    response = client.post(
        "/copy-generation/export",
        data={
            "export_kind": "title",
            "generated_lines": ["Alpha Title", "Beta Title"],
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    text = response.content.decode("utf-8")
    assert "标题" in text
    assert "Alpha Title" in text
