from pathlib import Path

from openpyxl import Workbook


def create_sample_template(path: Path) -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Vorlage"

    ws["A1"] = "TemplateType=fptcustom"
    ws["B1"] = "Version=2026.0301"

    display_headers = [
        "Produkttyp",
        "Verkäufer-SKU",
        "Variantenbestandteil",
        "SKU des übergeordneten Produkts",
        "Produktname",
        "Farbe",
        "Größe",
        "Attribut",
        "Produktbeschreibung",
        "Allgemeine Schlüsselwörter",
    ]
    field_headers = [
        "feed_product_type",
        "item_sku",
        "parent_child",
        "parent_sku",
        "item_name",
        "color_name",
        "size_name",
        "bullet_point1",
        "product_description",
        "generic_keywords",
    ]

    for idx, value in enumerate(display_headers, start=1):
        ws.cell(2, idx, value)
    for idx, value in enumerate(field_headers, start=1):
        ws.cell(3, idx, value)

    rows = [
        [
            "pants",
            "PARENT-001",
            "Parent",
            "",
            "Base Parent Title",
            "",
            "",
            "Parent bullet",
            "Parent description",
            "parent keywords",
        ],
        [
            "pants",
            "CHILD-001",
            "Child",
            "PARENT-001",
            "Base Child Title",
            "Black",
            "L",
            "Child bullet 1",
            "Child description",
            "child keywords",
        ],
        [
            "pants",
            "CHILD-002",
            "Child",
            "PARENT-001",
            "Base Child Title Two",
            "Blue",
            "XL",
            "Child bullet 2",
            "Child description 2",
            "child keywords 2",
        ],
    ]
    for row_offset, row_values in enumerate(rows, start=4):
        for col_offset, value in enumerate(row_values, start=1):
            ws.cell(row_offset, col_offset, value)

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
