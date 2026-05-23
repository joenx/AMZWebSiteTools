from enum import Enum

from pydantic import BaseModel, Field


class ColumnRole(str, Enum):
    SKU = "sku"
    PARENT_CHILD = "parent_child"
    PARENT_SKU = "parent_sku"
    TITLE = "title"
    COLOR = "color"
    SIZE = "size"
    BULLET = "bullet"
    DESCRIPTION = "description"
    ST_KEYWORD = "st_keyword"


class ColumnMapping(BaseModel):
    role: ColumnRole
    excel_column: str
    display_name: str
    field_name: str


class LengthRules(BaseModel):
    parent_title_max: int
    child_title_max: int
    bullet_max: int
    description_max: int
    st_keyword_max: int


class SiteSettings(BaseModel):
    site_code: str
    worksheet_name: str
    data_start_row: int = 4
    header_display_row: int = 2
    header_field_row: int = 3
    column_mappings: list[ColumnMapping] = Field(default_factory=list)
    length_rules: LengthRules
    prohibited_terms: list[str] = Field(default_factory=list)


class ScannedColumn(BaseModel):
    excel_column: str
    display_name: str
    field_name: str


class TemplateScanResult(BaseModel):
    sheet_names: list[str]
    data_start_row: int
    columns: list[ScannedColumn]
