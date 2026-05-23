from pydantic import BaseModel, Field

from app.domain.models import ScannedColumn


class TemplateScanWizardRecord(BaseModel):
    scan_id: str
    site_code: str
    workbook_path: str
    sheet_names: list[str] = Field(default_factory=list)
    columns_by_sheet: dict[str, list[ScannedColumn]] = Field(default_factory=dict)
