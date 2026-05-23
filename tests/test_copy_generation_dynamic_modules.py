from fastapi.testclient import TestClient

from app.main import create_app


def test_copy_generation_title_supports_more_than_three_modules():
    client = TestClient(create_app())
    response = client.post(
        "/copy-generation/title",
        data={
            "site_code": "DE",
            "max_chars": "120",
            "generate_count": "1",
            "module_name_1": "模块1",
            "module_text_1": "alpha",
            "module_order_1": "1",
            "module_name_2": "模块2",
            "module_text_2": "beta",
            "module_order_2": "2",
            "module_name_3": "模块3",
            "module_text_3": "gamma",
            "module_order_3": "3",
            "module_name_4": "模块4",
            "module_text_4": "delta",
            "module_order_4": "4",
        },
    )
    assert response.status_code == 200
    assert "Alpha Beta Gamma Delta" in response.text
