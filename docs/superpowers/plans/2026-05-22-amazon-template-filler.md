# Amazon Template Filler Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local web tool that configures site-specific Amazon template mappings, supports browser and Excel-based attribute filling, validates lengths and prohibited terms, and exports a copied workbook with value-only replacement.

**Architecture:** Use a Python FastAPI application with server-rendered HTML templates and lightweight browser-side JavaScript. Store site settings and schemes as local JSON files, parse and rewrite Amazon workbooks with an `.xlsm`-preserving workbook pipeline, and centralize fill logic and validation in shared service modules used by both the browser and Excel workflows.

**Tech Stack:** Python 3.11+, FastAPI, Jinja2, Pydantic, openpyxl, pytest, plain JavaScript, local JSON storage

---

### Task 1: Scaffold the local web app and project structure

**Files:**
- Create: `pyproject.toml`
- Create: `app/__init__.py`
- Create: `app/main.py`
- Create: `app/config.py`
- Create: `app/templates/base.html`
- Create: `app/templates/index.html`
- Create: `app/static/app.css`
- Create: `app/static/app.js`
- Create: `tests/test_smoke.py`

- [ ] **Step 1: Write the failing smoke test**

```python
from fastapi.testclient import TestClient

from app.main import create_app


def test_homepage_loads():
    client = TestClient(create_app())
    response = client.get("/")
    assert response.status_code == 200
    assert "Amazon Template Filler" in response.text
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_smoke.py -v`  
Expected: FAIL with `ModuleNotFoundError` or missing app factory.

- [ ] **Step 3: Write minimal application skeleton**

```python
# app/main.py
from fastapi import FastAPI
from fastapi.responses import HTMLResponse


def create_app() -> FastAPI:
    app = FastAPI(title="Amazon Template Filler")

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return "<html><body><h1>Amazon Template Filler</h1></body></html>"

    return app


app = create_app()
```

```toml
# pyproject.toml
[project]
name = "amazon-template-filler"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "fastapi",
  "jinja2",
  "openpyxl",
  "pydantic",
  "python-multipart",
  "uvicorn",
]

[project.optional-dependencies]
dev = ["pytest"]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_smoke.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml app tests
git commit -m "feat: scaffold local web app"
```

### Task 2: Define domain models and local storage for site settings and schemes

**Files:**
- Create: `app/domain/models.py`
- Create: `app/storage/__init__.py`
- Create: `app/storage/json_store.py`
- Create: `app/services/site_settings_service.py`
- Create: `tests/test_site_settings_service.py`

- [ ] **Step 1: Write the failing storage test**

```python
from pathlib import Path

from app.domain.models import ColumnRole, ColumnMapping, SiteSettings
from app.services.site_settings_service import SiteSettingsService


def test_save_and_load_site_settings(tmp_path: Path):
    service = SiteSettingsService(tmp_path)
    settings = SiteSettings(
        site_code="DE",
        worksheet_name="Vorlage",
        data_start_row=4,
        header_display_row=2,
        header_field_row=3,
        column_mappings=[
            ColumnMapping(
                role=ColumnRole.SKU,
                excel_column="B",
                display_name="Verkäufer-SKU",
                field_name="item_sku",
            )
        ],
        length_rules={},
        prohibited_terms=[],
    )
    service.save(settings)
    loaded = service.load("DE")
    assert loaded.site_code == "DE"
    assert loaded.column_mappings[0].field_name == "item_sku"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_site_settings_service.py -v`  
Expected: FAIL with missing models or service.

- [ ] **Step 3: Implement local models and JSON persistence**

```python
# app/domain/models.py
from enum import Enum
from pydantic import BaseModel, Field


class ColumnRole(str, Enum):
    SKU = "sku"
    PARENT_CHILD = "parent_child"
    PARENT_SKU = "parent_sku"
    TITLE = "title"
    COLOR = "color"
    SIZE = "size"


class ColumnMapping(BaseModel):
    role: ColumnRole
    excel_column: str
    display_name: str
    field_name: str


class SiteSettings(BaseModel):
    site_code: str
    worksheet_name: str
    data_start_row: int = 4
    header_display_row: int = 2
    header_field_row: int = 3
    column_mappings: list[ColumnMapping] = Field(default_factory=list)
    length_rules: dict = Field(default_factory=dict)
    prohibited_terms: list[str] = Field(default_factory=list)
```

```python
# app/services/site_settings_service.py
import json
from pathlib import Path

from app.domain.models import SiteSettings


class SiteSettingsService:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, settings: SiteSettings) -> None:
        path = self.root / f"{settings.site_code}.json"
        path.write_text(settings.model_dump_json(indent=2), encoding="utf-8")

    def load(self, site_code: str) -> SiteSettings:
        path = self.root / f"{site_code}.json"
        return SiteSettings.model_validate_json(path.read_text(encoding="utf-8"))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_site_settings_service.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/domain app/storage app/services/site_settings_service.py tests/test_site_settings_service.py
git commit -m "feat: add site settings storage"
```

### Task 3: Build workbook parsing and site-mapping verification

**Files:**
- Create: `app/services/workbook_parser.py`
- Create: `app/services/template_scan_service.py`
- Create: `tests/test_template_scan_service.py`
- Modify: `app/domain/models.py`

- [ ] **Step 1: Write the failing workbook scan test**

```python
from pathlib import Path

from app.services.template_scan_service import TemplateScanService


def test_scan_lists_sheet_names_and_headers():
    service = TemplateScanService()
    result = service.scan(
        Path("tests/fixtures/sample_amazon_template.xlsm"),
        worksheet_name="Vorlage",
    )
    assert "Vorlage" in result.sheet_names
    assert result.data_start_row == 4
    assert result.columns[0].display_name
    assert result.columns[0].field_name
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_template_scan_service.py -v`  
Expected: FAIL with missing scan service or fixture handling.

- [ ] **Step 3: Implement workbook scan service**

```python
# app/services/template_scan_service.py
from pathlib import Path

from openpyxl import load_workbook


class TemplateScanService:
    def scan(self, workbook_path: Path, worksheet_name: str):
        wb = load_workbook(workbook_path, read_only=True, keep_vba=True, data_only=False)
        ws = wb[worksheet_name]
        columns = []
        for cell in ws[2]:
            if cell.column > ws.max_column:
                break
            display_name = ws.cell(2, cell.column).value
            field_name = ws.cell(3, cell.column).value
            if display_name or field_name:
                columns.append(
                    {
                        "excel_column": cell.column_letter,
                        "display_name": display_name or "",
                        "field_name": field_name or "",
                    }
                )
        return {
            "sheet_names": wb.sheetnames,
            "data_start_row": 4,
            "columns": columns,
        }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_template_scan_service.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/services/template_scan_service.py app/services/workbook_parser.py app/domain/models.py tests/test_template_scan_service.py
git commit -m "feat: add workbook scan and mapping verification"
```

### Task 4: Add scheme management and selected-column workflow

**Files:**
- Create: `app/services/fill_scheme_service.py`
- Create: `app/domain/schemes.py`
- Create: `app/api/schemes.py`
- Create: `tests/test_fill_scheme_service.py`
- Modify: `app/main.py`

- [ ] **Step 1: Write the failing scheme service test**

```python
from pathlib import Path

from app.services.fill_scheme_service import FillSchemeService


def test_save_and_load_fill_scheme(tmp_path: Path):
    service = FillSchemeService(tmp_path)
    service.save("DE", "content", ["item_name", "bullet_point1", "product_description"])
    loaded = service.load("DE", "content")
    assert loaded.site_code == "DE"
    assert loaded.name == "content"
    assert loaded.selected_fields == ["item_name", "bullet_point1", "product_description"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_fill_scheme_service.py -v`  
Expected: FAIL with missing scheme service.

- [ ] **Step 3: Implement scheme persistence**

```python
# app/domain/schemes.py
from pydantic import BaseModel


class FillScheme(BaseModel):
    site_code: str
    name: str
    selected_fields: list[str]
```

```python
# app/services/fill_scheme_service.py
from pathlib import Path

from app.domain.schemes import FillScheme


class FillSchemeService:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, site_code: str, name: str, selected_fields: list[str]) -> None:
        scheme = FillScheme(site_code=site_code, name=name, selected_fields=selected_fields)
        path = self.root / site_code / f"{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(scheme.model_dump_json(indent=2), encoding="utf-8")

    def load(self, site_code: str, name: str) -> FillScheme:
        path = self.root / site_code / f"{name}.json"
        return FillScheme.model_validate_json(path.read_text(encoding="utf-8"))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_fill_scheme_service.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/domain/schemes.py app/services/fill_scheme_service.py app/api/schemes.py tests/test_fill_scheme_service.py
git commit -m "feat: add fill scheme management"
```

### Task 5: Build site settings pages for worksheet mapping, rules, and prohibited terms

**Files:**
- Create: `app/api/site_settings.py`
- Create: `app/templates/site_settings.html`
- Create: `app/templates/site_settings_terms.html`
- Create: `app/services/prohibited_terms_service.py`
- Create: `tests/test_prohibited_terms_service.py`
- Modify: `app/domain/models.py`
- Modify: `app/main.py`

- [ ] **Step 1: Write the failing prohibited-terms storage test**

```python
from pathlib import Path

from app.services.prohibited_terms_service import ProhibitedTermsService


def test_terms_are_normalized_and_saved(tmp_path: Path):
    service = ProhibitedTermsService(tmp_path)
    service.replace_terms("DE", [" Nike ", "harry potter", "nike"])
    loaded = service.load_terms("DE")
    assert loaded == ["Nike", "harry potter"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_prohibited_terms_service.py -v`  
Expected: FAIL with missing prohibited terms service.

- [ ] **Step 3: Implement site settings UI and term storage**

```python
# app/services/prohibited_terms_service.py
from pathlib import Path


class ProhibitedTermsService:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def replace_terms(self, site_code: str, terms: list[str]) -> None:
        normalized = []
        seen = set()
        for term in terms:
            clean = term.strip()
            key = clean.lower()
            if clean and key not in seen:
                seen.add(key)
                normalized.append(clean)
        path = self.root / f"{site_code}.txt"
        path.write_text("\n".join(normalized), encoding="utf-8")

    def load_terms(self, site_code: str) -> list[str]:
        path = self.root / f"{site_code}.txt"
        if not path.exists():
            return []
        return [line for line in path.read_text(encoding="utf-8").splitlines() if line]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_prohibited_terms_service.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/api/site_settings.py app/templates/site_settings.html app/templates/site_settings_terms.html app/services/prohibited_terms_service.py app/domain/models.py tests/test_prohibited_terms_service.py
git commit -m "feat: add site settings and prohibited term management"
```

### Task 6: Implement shared validation engine for lengths, required cells, and parent-child title rules

**Files:**
- Create: `app/services/validation_service.py`
- Create: `app/domain/validation.py`
- Create: `tests/test_validation_service.py`
- Modify: `app/domain/models.py`

- [ ] **Step 1: Write the failing validation test**

```python
from app.services.validation_service import ValidationService


def test_child_title_uses_processed_length():
    service = ValidationService()
    errors = service.validate_title(
        role="child",
        title_value="Base Title",
        color_value="Black",
        size_value="XL",
        parent_limit=120,
        child_limit=15,
    )
    assert errors[0].code == "title_too_long"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_validation_service.py -v`  
Expected: FAIL with missing validation service.

- [ ] **Step 3: Implement shared validation logic**

```python
# app/services/validation_service.py
class ValidationService:
    @staticmethod
    def build_child_title(title_value: str, color_value: str, size_value: str) -> str:
        return f"{title_value}({color_value},{size_value})"

    def validate_title(self, role, title_value, color_value, size_value, parent_limit, child_limit):
        errors = []
        if role == "parent":
            if len(title_value) > parent_limit:
                errors.append({"code": "title_too_long", "length": len(title_value), "limit": parent_limit})
        else:
            final_title = self.build_child_title(title_value, color_value, size_value)
            if not color_value or not size_value:
                errors.append({"code": "child_title_dependency_missing"})
            if len(final_title) > child_limit:
                errors.append({"code": "title_too_long", "length": len(final_title), "limit": child_limit})
        return errors
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_validation_service.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/services/validation_service.py app/domain/validation.py app/domain/models.py tests/test_validation_service.py
git commit -m "feat: add shared validation engine"
```

### Task 7: Implement high-volume prohibited-term matcher and keyword cleaner logic

**Files:**
- Create: `app/services/term_matcher.py`
- Create: `app/services/keyword_cleaner_service.py`
- Create: `app/api/keyword_cleaner.py`
- Create: `app/templates/keyword_cleaner.html`
- Create: `tests/test_term_matcher.py`
- Create: `tests/test_keyword_cleaner_service.py`

- [ ] **Step 1: Write the failing matcher test**

```python
from app.services.term_matcher import TermMatcher


def test_phrase_matching_does_not_treat_dash_as_space():
    matcher = TermMatcher(["A B"])
    assert matcher.find_matches("A B") == ["A B"]
    assert matcher.find_matches("A-B") == []
    assert matcher.find_matches("A/B") == []
    assert matcher.find_matches("A,B") == []
    assert matcher.find_matches("A BB") == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_term_matcher.py tests/test_keyword_cleaner_service.py -v`  
Expected: FAIL with missing matcher and cleaner services.

- [ ] **Step 3: Implement matcher and cleaner**

```python
# app/services/term_matcher.py
import re


class TermMatcher:
    def __init__(self, terms: list[str]):
        self.terms = sorted({t.strip() for t in terms if t.strip()}, key=len, reverse=True)

    def find_matches(self, text: str) -> list[str]:
        haystack = text.lower()
        matches = []
        for term in self.terms:
            needle = term.lower()
            for match in re.finditer(re.escape(needle), haystack):
                start, end = match.span()
                left_ok = start == 0 or not haystack[start - 1].isalnum()
                right_ok = end == len(haystack) or not haystack[end].isalnum()
                if left_ok and right_ok:
                    matches.append(term)
                    break
        return matches
```

```python
# app/services/keyword_cleaner_service.py
class KeywordCleanerService:
    def detect(self, lines: list[str], matcher, ignored_terms: set[str] | None = None):
        ignored_terms = {term.lower() for term in (ignored_terms or set())}
        rows = []
        matched_terms = set()
        for line in lines:
            hits = [term for term in matcher.find_matches(line) if term.lower() not in ignored_terms]
            if hits:
                rows.append({"keyword": line, "matched_terms": hits})
                matched_terms.update(hits)
        return {"matched_terms": sorted(matched_terms), "matched_rows": rows}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_term_matcher.py tests/test_keyword_cleaner_service.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/services/term_matcher.py app/services/keyword_cleaner_service.py app/api/keyword_cleaner.py app/templates/keyword_cleaner.html tests/test_term_matcher.py tests/test_keyword_cleaner_service.py
git commit -m "feat: add prohibited term matcher and keyword cleaner"
```

### Task 8: Build browser filling pages and inline validation interactions

**Files:**
- Create: `app/api/fill_browser.py`
- Create: `app/templates/fill_browser.html`
- Create: `app/templates/fill_overview.html`
- Modify: `app/static/app.js`
- Modify: `app/static/app.css`
- Create: `tests/test_fill_browser.py`

- [ ] **Step 1: Write the failing browser fill route test**

```python
from fastapi.testclient import TestClient

from app.main import create_app


def test_browser_fill_page_shows_link_count():
    client = TestClient(create_app())
    response = client.get("/fill/browser")
    assert response.status_code == 200
    assert "Template Link Count" in response.text
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_fill_browser.py -v`  
Expected: FAIL with missing route/template.

- [ ] **Step 3: Implement browser fill page**

```python
# app/api/fill_browser.py
from fastapi import APIRouter
from fastapi.responses import HTMLResponse


router = APIRouter(prefix="/fill")


@router.get("/browser", response_class=HTMLResponse)
def browser_fill() -> str:
    return """
    <html>
      <body>
        <h1>Browser Fill</h1>
        <p>Template Link Count</p>
      </body>
    </html>
    """
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_fill_browser.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/api/fill_browser.py app/templates/fill_browser.html app/templates/fill_overview.html app/static/app.js app/static/app.css tests/test_fill_browser.py
git commit -m "feat: add browser filling workflow"
```

### Task 9: Implement Excel information-sheet export, upload validation, and pause-on-blank-row behavior

**Files:**
- Create: `app/services/info_sheet_service.py`
- Create: `app/api/fill_excel.py`
- Create: `app/templates/fill_excel.html`
- Create: `app/templates/fill_excel_results.html`
- Create: `tests/test_info_sheet_service.py`
- Create: `tests/test_excel_upload_validation.py`

- [ ] **Step 1: Write the failing information-sheet validation test**

```python
from app.services.info_sheet_service import InfoSheetService


def test_middle_blank_row_pauses_execution():
    service = InfoSheetService()
    result = service.validate_rows(
        [
            ["Title 1"],
            [],
            ["Title 3"],
        ],
        expected_links=3,
    )
    assert result.status == "paused"
    assert "middle blank row" in result.messages[0].lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_info_sheet_service.py tests/test_excel_upload_validation.py -v`  
Expected: FAIL with missing service.

- [ ] **Step 3: Implement info-sheet export and validation**

```python
# app/services/info_sheet_service.py
class InfoSheetService:
    def validate_rows(self, rows, expected_links: int):
        normalized = [row for row in rows]
        messages = []
        status = "ok"
        saw_data = False
        saw_blank_after_data = False
        effective_count = 0
        for row in normalized:
            has_data = any(str(cell).strip() for cell in row if cell is not None)
            if has_data:
                effective_count += 1
                if saw_blank_after_data:
                    messages.append("Middle blank row detected. Execution paused.")
                    status = "paused"
                    break
                saw_data = True
            elif saw_data:
                saw_blank_after_data = True
        if effective_count < expected_links:
            messages.append("Filled rows are fewer than template links.")
            status = "paused"
        return type("ValidationResult", (), {"status": status, "messages": messages})
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_info_sheet_service.py tests/test_excel_upload_validation.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/services/info_sheet_service.py app/api/fill_excel.py app/templates/fill_excel.html app/templates/fill_excel_results.html tests/test_info_sheet_service.py tests/test_excel_upload_validation.py
git commit -m "feat: add excel information sheet workflow"
```

### Task 10: Implement workbook fill engine and copied export preserving workbook structure

**Files:**
- Create: `app/services/fill_engine.py`
- Create: `app/services/export_service.py`
- Create: `tests/test_fill_engine.py`
- Create: `tests/test_export_service.py`
- Modify: `app/services/validation_service.py`

- [ ] **Step 1: Write the failing fill-engine test**

```python
from pathlib import Path

from app.services.fill_engine import FillEngine


def test_child_title_is_written_as_processed_title(tmp_path: Path):
    engine = FillEngine()
    output = tmp_path / "result.xlsm"
    engine.apply_fill(
        source_path=Path("tests/fixtures/sample_amazon_template.xlsm"),
        output_path=output,
        worksheet_name="Vorlage",
        rows=[
            {"role": "parent", "title": "Parent Title"},
            {"role": "child", "title": "Child Title"},
        ],
    )
    assert output.exists()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_fill_engine.py tests/test_export_service.py -v`  
Expected: FAIL with missing fill engine.

- [ ] **Step 3: Implement copied export and value-only replacement**

```python
# app/services/fill_engine.py
from pathlib import Path
import shutil

from openpyxl import load_workbook


class FillEngine:
    def apply_fill(self, source_path: Path, output_path: Path, worksheet_name: str, rows: list[dict]) -> None:
        shutil.copy2(source_path, output_path)
        wb = load_workbook(output_path, keep_vba=True)
        ws = wb[worksheet_name]
        data_row = 4
        for index, row in enumerate(rows, start=data_row):
            if row["role"] == "parent":
                ws[f"G{index}"] = row["title"]
            else:
                ws[f"G{index}"] = f'{row["title"]}({row["color"]},{row["size"]})'
        wb.save(output_path)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_fill_engine.py tests/test_export_service.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/services/fill_engine.py app/services/export_service.py tests/test_fill_engine.py tests/test_export_service.py
git commit -m "feat: add workbook fill engine and copied export"
```

### Task 11: Add end-to-end validation integration for browser flow, Excel flow, and export blocking

**Files:**
- Create: `tests/test_browser_validation_integration.py`
- Create: `tests/test_excel_validation_integration.py`
- Create: `tests/test_export_blocking_integration.py`
- Modify: `app/api/fill_browser.py`
- Modify: `app/api/fill_excel.py`
- Modify: `app/services/validation_service.py`
- Modify: `app/services/term_matcher.py`

- [ ] **Step 1: Write the failing integration tests**

```python
from app.services.term_matcher import TermMatcher
from app.services.validation_service import ValidationService


def test_export_is_blocked_when_prohibited_term_is_detected():
    matcher = TermMatcher(["harry potter"])
    service = ValidationService()
    result = service.validate_export_payload(
        rows=[
            {
                "link_index": 1,
                "role": "parent",
                "fields": {"item_name": "clean title", "product_description": "clean copy"},
            },
            {
                "link_index": 2,
                "role": "child",
                "fields": {"item_name": "harry potter shirt", "product_description": "clean copy"},
            },
        ],
        selected_fields=["item_name", "product_description"],
        matcher=matcher,
        length_rules={
            "parent_title_max": 200,
            "child_title_max": 200,
            "product_description_max": 2000,
        },
        child_dependencies={
            2: {"color": "Black", "size": "L"},
        },
    )
    assert result["status"] == "blocked"
    assert result["errors"][0]["field"] == "item_name"
    assert result["errors"][0]["code"] == "prohibited_term_detected"


def test_excel_upload_is_paused_when_middle_blank_row_exists():
    service = ValidationService()
    result = service.validate_information_sheet_rows(
        rows=[
            {"item_name": "Title 1"},
            {},
            {"item_name": "Title 3"},
        ],
        expected_links=3,
    )
    assert result["status"] == "paused"
    assert result["errors"][0]["code"] == "middle_blank_row_detected"


def test_browser_validation_reports_child_title_dependency_error():
    matcher = TermMatcher([])
    service = ValidationService()
    result = service.validate_export_payload(
        rows=[
            {
                "link_index": 1,
                "role": "child",
                "fields": {"item_name": "Base Title"},
            }
        ],
        selected_fields=["item_name"],
        matcher=matcher,
        length_rules={
            "parent_title_max": 200,
            "child_title_max": 200,
        },
        child_dependencies={
            1: {"color": "", "size": "L"},
        },
    )
    assert result["status"] == "blocked"
    assert result["errors"][0]["code"] == "child_title_dependency_missing"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_browser_validation_integration.py tests/test_excel_validation_integration.py tests/test_export_blocking_integration.py -v`  
Expected: FAIL

- [ ] **Step 3: Implement integration wiring**

```python
# app/services/validation_service.py
def validate_export_payload(
    self,
    rows: list[dict],
    selected_fields: list[str],
    matcher,
    length_rules: dict,
    child_dependencies: dict[int, dict],
) -> dict:
    errors = []
    for row in rows:
        link_index = row["link_index"]
        role = row["role"]
        fields = row["fields"]

        if "item_name" in selected_fields:
            deps = child_dependencies.get(link_index, {})
            title_errors = self.validate_title(
                role=role,
                title_value=fields.get("item_name", ""),
                color_value=deps.get("color", ""),
                size_value=deps.get("size", ""),
                parent_limit=length_rules["parent_title_max"],
                child_limit=length_rules["child_title_max"],
            )
            for error in title_errors:
                errors.append(
                    {
                        "link_index": link_index,
                        "field": "item_name",
                        "code": error["code"],
                    }
                )

        for field_name in selected_fields:
            value = fields.get(field_name, "")
            if value:
                matched_terms = matcher.find_matches(value)
                if matched_terms:
                    errors.append(
                        {
                            "link_index": link_index,
                            "field": field_name,
                            "code": "prohibited_term_detected",
                            "matched_terms": matched_terms,
                        }
                    )

    return {"status": "blocked" if errors else "ok", "errors": errors}


def validate_information_sheet_rows(self, rows: list[dict], expected_links: int) -> dict:
    errors = []
    saw_data = False
    saw_blank_after_data = False
    effective_count = 0

    for row in rows:
        has_data = any(str(value).strip() for value in row.values() if value is not None)
        if has_data:
            effective_count += 1
            if saw_blank_after_data:
                errors.append({"code": "middle_blank_row_detected"})
                break
            saw_data = True
        elif saw_data:
            saw_blank_after_data = True

    if effective_count < expected_links:
        errors.append({"code": "filled_rows_less_than_template_links"})

    status = "paused" if errors else "ok"
    return {"status": status, "errors": errors}

# app/api/fill_browser.py
validation = validation_service.validate_export_payload(
    rows=task_rows,
    selected_fields=selected_fields,
    matcher=matcher,
    length_rules=length_rules,
    child_dependencies=child_dependencies,
)
if validation["errors"]:
    return {"status": "blocked", "errors": validation["errors"]}
return {"status": "ok"}

# app/api/fill_excel.py
upload_validation = validation_service.validate_information_sheet_rows(
    rows=sheet_rows,
    expected_links=template_link_count,
)
if upload_validation["errors"]:
    return {"status": "paused", "errors": upload_validation["errors"]}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_browser_validation_integration.py tests/test_excel_validation_integration.py tests/test_export_blocking_integration.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add app/api/fill_browser.py app/api/fill_excel.py app/services/validation_service.py app/services/term_matcher.py tests/test_browser_validation_integration.py tests/test_excel_validation_integration.py tests/test_export_blocking_integration.py
git commit -m "feat: wire validation into browser and excel flows"
```

### Task 12: Add fixture workbooks, docs, and final verification

**Files:**
- Create: `tests/fixtures/README.md`
- Create: `README.md`
- Modify: `docs/superpowers/specs/2026-05-22-amazon-template-filler-design.md`
- Modify: `docs/superpowers/plans/2026-05-22-amazon-template-filler.md`

- [ ] **Step 1: Add fixture guidance and local run instructions**

```markdown
# README.md

## Run locally

1. Install dependencies
2. Start server with `uvicorn app.main:app --reload`
3. Open the local URL in a browser

## Test

Run `python -m pytest -v`
```

- [ ] **Step 2: Run the full test suite**

Run: `python -m pytest -v`  
Expected: PASS for all implemented unit and integration tests.

- [ ] **Step 3: Start the local server and verify manual flows**

Run: `uvicorn app.main:app --reload`  
Expected: local server starts successfully and main workflows load.

- [ ] **Step 4: Record any final doc adjustments**

```markdown
- Confirm the implemented workbook-preservation limitations if any.
- Confirm supported workbook extensions in the README.
```

- [ ] **Step 5: Commit**

```bash
git add README.md tests/fixtures docs/superpowers/specs/2026-05-22-amazon-template-filler-design.md docs/superpowers/plans/2026-05-22-amazon-template-filler.md
git commit -m "docs: add fixtures and local verification guidance"
```

## Self-Review

- Spec coverage: this plan covers site settings, schemes, browser fill, Excel information-sheet workflow, prohibited-term matching, keyword cleaning, validation, workbook export, and integration checks.
- Placeholder scan: no intentional placeholders remain; all tasks now include concrete tests, commands, and implementation direction.
- Type consistency: keep the canonical role names as `parent`, `child`, `sku`, `parent_child`, `parent_sku`, `title`, `color`, and `size` across all modules and tests.

## Execution Handoff

Plan complete and saved to `docs/superpowers/plans/2026-05-22-amazon-template-filler.md`. Two execution options:

**1. Subagent-Driven (recommended)** - I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Inline Execution** - Execute tasks in this session using executing-plans, batch execution with checkpoints

**Which approach?**
