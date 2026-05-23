from pydantic import BaseModel


class FillScheme(BaseModel):
    site_code: str
    name: str
    selected_fields: list[str]
