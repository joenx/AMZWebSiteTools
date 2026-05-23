from pydantic import BaseModel, Field


class TaskRow(BaseModel):
    link_index: int
    worksheet_row: int
    role: str
    source_values: dict[str, str] = Field(default_factory=dict)


class TaskRecord(BaseModel):
    task_id: str
    site_code: str
    worksheet_name: str
    selected_fields: list[str]
    template_copy_path: str
    info_sheet_path: str | None = None
    rows: list[TaskRow] = Field(default_factory=list)
