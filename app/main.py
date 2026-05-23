import tempfile
from io import BytesIO
from io import StringIO
import json
import csv
import os
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import ROOT_DIR, SCHEMES_DIR, SETTINGS_DIR, TASKS_DIR, TERMS_DIR
from app.domain.models import ColumnMapping, ColumnRole, LengthRules, SiteSettings
from app.domain.tasks import TaskRecord
from app.domain.wizard import TemplateScanWizardRecord
from app.services.copy_generation_service import (
    BulletGenerationConfig,
    CopyGenerationService,
    KeywordGenerationConfig,
    TitleGenerationConfig,
)
from app.services.aba_service import AbaCompareService, AbaFileService, AbaTrendService
from app.services.aba_history_service import AbaHistoryService
from app.services.aba_task_service import AbaTaskService
from app.services.aba_pending_import_service import AbaPendingImportService
from app.services.fill_engine import FillEngine
from app.services.field_label_service import label_for
from app.services.fill_runtime_service import FillRuntimeService
from app.services.fill_scheme_service import FillSchemeService
from app.services.info_sheet_service import InfoSheetService
from app.services.info_sheet_workbook_service import InfoSheetWorkbookService
from app.services.keyword_cleaner_service import KeywordCleanerService
from app.services.prohibited_terms_service import ProhibitedTermsService
from app.services.site_settings_service import SiteSettingsService
from app.services.scan_wizard_service import ScanWizardService
from app.services.task_service import TaskService
from app.services.template_scan_service import TemplateScanService
from app.services.term_matcher import TermMatcher
from app.services.validation_service import ValidationService


def text_to_lines(text: str) -> list[str]:
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def create_app() -> FastAPI:
    app = FastAPI(title="Amazon Template Filler")
    templates = Jinja2Templates(directory=str(ROOT_DIR / "app" / "templates"))
    app.mount("/static", StaticFiles(directory=str(ROOT_DIR / "app" / "static")), name="static")
    scan_service = TemplateScanService()
    aba_file_service = AbaFileService()
    aba_compare_service = AbaCompareService()
    aba_trend_service = AbaTrendService()
    aba_history_db = Path(os.environ.get("ABA_HISTORY_DB_PATH", str(TASKS_DIR / "aba_history.db")))
    aba_history_service = AbaHistoryService(aba_history_db)
    aba_task_service = AbaTaskService(TASKS_DIR)
    aba_pending_import_service = AbaPendingImportService(TASKS_DIR)
    site_service = SiteSettingsService(SETTINGS_DIR)
    scheme_service = FillSchemeService(SCHEMES_DIR)
    keyword_service = KeywordCleanerService()
    term_service = ProhibitedTermsService(TERMS_DIR)
    copy_generation_service = CopyGenerationService()
    runtime_service = FillRuntimeService()
    task_service = TaskService(TASKS_DIR)
    validation_service = ValidationService()
    fill_engine = FillEngine()
    info_sheet_service = InfoSheetService()
    info_sheet_workbook_service = InfoSheetWorkbookService()
    scan_wizard_service = ScanWizardService(TASKS_DIR)

    @app.get("/")
    def home(request: Request):
        field_labels = {
            "item_name": label_for("item_name"),
            "bullet_point1": label_for("bullet_point1"),
            "product_description": label_for("product_description"),
            "generic_keywords": label_for("generic_keywords"),
        }
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "title": "Amazon Template Filler",
                "sites": site_service.list_all(),
                "schemes": [scheme for site in site_service.list_all() for scheme in scheme_service.list_for_site(site.site_code)],
                "field_labels": field_labels,
            },
        )

    @app.post("/start-task")
    async def start_task(
        request: Request,
        site_code: str = Form(...),
        scheme_name: str = Form(""),
        flow_type: str = Form(...),
        selected_fields: list[str] = Form(default=[]),
        template_file: UploadFile = File(...),
    ):
        if scheme_name.strip():
            selected_fields = scheme_service.load(site_code, scheme_name.strip()).selected_fields

        if not selected_fields:
            return JSONResponse({"status": "blocked", "errors": [{"code": "no_selected_fields"}]}, status_code=400)

        if flow_type == "browser":
            return await browser_fill(request, site_code=site_code, selected_fields=selected_fields, template_file=template_file)
        if flow_type == "excel":
            return await excel_export(site_code=site_code, selected_fields=selected_fields, template_file=template_file)
        return JSONResponse({"status": "blocked", "errors": [{"code": "invalid_flow_type"}]}, status_code=400)

    @app.get("/settings")
    def settings(request: Request):
        return templates.TemplateResponse(
            request=request,
            name="settings.html",
            context={"title": "Site Settings", "sites": site_service.list_all()},
        )

    @app.post("/settings/scan")
    async def settings_scan(
        request: Request,
        site_code: str = Form(...),
        template_file: UploadFile = File(...),
    ):
        suffix = Path(template_file.filename or "template.xlsm").suffix or ".xlsm"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(await template_file.read())
            temp_path = Path(temp_file.name)
        try:
            scan_id = scan_wizard_service.new_id()
            copied_template = scan_wizard_service.create_scan_file(scan_id, temp_path)
            workbook_scan = scan_service.scan_workbook(copied_template)
            sheet_names = list(workbook_scan.keys())
            default_sheet = "Vorlage" if "Vorlage" in sheet_names else sheet_names[0]
            record = TemplateScanWizardRecord(
                scan_id=scan_id,
                site_code=site_code.strip(),
                workbook_path=str(copied_template),
                sheet_names=sheet_names,
                columns_by_sheet={sheet: result.columns for sheet, result in workbook_scan.items()},
            )
            scan_wizard_service.save(record)
        finally:
            temp_path.unlink(missing_ok=True)

        return templates.TemplateResponse(
            request=request,
            name="settings_scan.html",
            context={
                "title": "Scan Template for Site Setup",
                "site_code": site_code.strip(),
                "scan_id": scan_id,
                "sheet_names": sheet_names,
                "default_sheet": default_sheet,
                "columns": record.columns_by_sheet[default_sheet],
            },
        )

    @app.post("/settings/save")
    async def settings_save(
        site_code: str = Form(...),
        worksheet_name: str = Form(...),
        sku_column: str = Form(...),
        sku_display_name: str = Form(...),
        sku_field_name: str = Form(...),
        parent_child_column: str = Form(...),
        parent_child_display_name: str = Form(...),
        parent_child_field_name: str = Form(...),
        parent_sku_column: str = Form(...),
        parent_sku_display_name: str = Form(...),
        parent_sku_field_name: str = Form(...),
        title_column: str = Form(...),
        title_display_name: str = Form(...),
        title_field_name: str = Form(...),
        color_column: str = Form(...),
        color_display_name: str = Form(...),
        color_field_name: str = Form(...),
        size_column: str = Form(...),
        size_display_name: str = Form(...),
        size_field_name: str = Form(...),
        bullet_column: str = Form(...),
        bullet_display_name: str = Form(...),
        bullet_field_name: str = Form(...),
        description_column: str = Form(...),
        description_display_name: str = Form(...),
        description_field_name: str = Form(...),
        st_keyword_column: str = Form(...),
        st_keyword_display_name: str = Form(...),
        st_keyword_field_name: str = Form(...),
        parent_title_max: int = Form(...),
        child_title_max: int = Form(...),
        bullet_max: int = Form(...),
        description_max: int = Form(...),
        st_keyword_max: int = Form(...),
    ):
        site_service.save(
            SiteSettings(
                site_code=site_code.strip(),
                worksheet_name=worksheet_name.strip(),
                column_mappings=[
                    ColumnMapping(role=ColumnRole.SKU, excel_column=sku_column.strip(), display_name=sku_display_name.strip(), field_name=sku_field_name.strip()),
                    ColumnMapping(role=ColumnRole.PARENT_CHILD, excel_column=parent_child_column.strip(), display_name=parent_child_display_name.strip(), field_name=parent_child_field_name.strip()),
                    ColumnMapping(role=ColumnRole.PARENT_SKU, excel_column=parent_sku_column.strip(), display_name=parent_sku_display_name.strip(), field_name=parent_sku_field_name.strip()),
                    ColumnMapping(role=ColumnRole.TITLE, excel_column=title_column.strip(), display_name=title_display_name.strip(), field_name=title_field_name.strip()),
                    ColumnMapping(role=ColumnRole.COLOR, excel_column=color_column.strip(), display_name=color_display_name.strip(), field_name=color_field_name.strip()),
                    ColumnMapping(role=ColumnRole.SIZE, excel_column=size_column.strip(), display_name=size_display_name.strip(), field_name=size_field_name.strip()),
                    ColumnMapping(role=ColumnRole.BULLET, excel_column=bullet_column.strip(), display_name=bullet_display_name.strip(), field_name=bullet_field_name.strip()),
                    ColumnMapping(role=ColumnRole.DESCRIPTION, excel_column=description_column.strip(), display_name=description_display_name.strip(), field_name=description_field_name.strip()),
                    ColumnMapping(role=ColumnRole.ST_KEYWORD, excel_column=st_keyword_column.strip(), display_name=st_keyword_display_name.strip(), field_name=st_keyword_field_name.strip()),
                ],
                length_rules=LengthRules(
                    parent_title_max=parent_title_max,
                    child_title_max=child_title_max,
                    bullet_max=bullet_max,
                    description_max=description_max,
                    st_keyword_max=st_keyword_max,
                ),
                prohibited_terms=term_service.load_terms(site_code.strip()),
            )
        )
        return RedirectResponse(url="/settings", status_code=303)

    @app.post("/settings/save-from-scan")
    async def settings_save_from_scan(
        scan_id: str = Form(...),
        site_code: str = Form(...),
        worksheet_name: str = Form(...),
        sku_column: str = Form(...),
        parent_child_column: str = Form(...),
        parent_sku_column: str = Form(...),
        title_column: str = Form(...),
        color_column: str = Form(...),
        size_column: str = Form(...),
        bullet_column: str = Form(...),
        description_column: str = Form(...),
        st_keyword_column: str = Form(...),
        parent_title_max: int = Form(...),
        child_title_max: int = Form(...),
        bullet_max: int = Form(...),
        description_max: int = Form(...),
        st_keyword_max: int = Form(...),
    ):
        record = scan_wizard_service.load(scan_id)
        columns = {column.excel_column: column for column in record.columns_by_sheet[worksheet_name]}

        def mapping(role: ColumnRole, excel_column: str) -> ColumnMapping:
            column = columns[excel_column]
            return ColumnMapping(
                role=role,
                excel_column=column.excel_column,
                display_name=column.display_name,
                field_name=column.field_name,
            )

        site_service.save(
            SiteSettings(
                site_code=site_code.strip(),
                worksheet_name=worksheet_name,
                column_mappings=[
                    mapping(ColumnRole.SKU, sku_column),
                    mapping(ColumnRole.PARENT_CHILD, parent_child_column),
                    mapping(ColumnRole.PARENT_SKU, parent_sku_column),
                    mapping(ColumnRole.TITLE, title_column),
                    mapping(ColumnRole.COLOR, color_column),
                    mapping(ColumnRole.SIZE, size_column),
                    mapping(ColumnRole.BULLET, bullet_column),
                    mapping(ColumnRole.DESCRIPTION, description_column),
                    mapping(ColumnRole.ST_KEYWORD, st_keyword_column),
                ],
                length_rules=LengthRules(
                    parent_title_max=parent_title_max,
                    child_title_max=child_title_max,
                    bullet_max=bullet_max,
                    description_max=description_max,
                    st_keyword_max=st_keyword_max,
                ),
                prohibited_terms=term_service.load_terms(site_code.strip()),
            )
        )
        return RedirectResponse(url="/settings", status_code=303)

    @app.post("/fill/browser")
    async def browser_fill(
        request: Request,
        site_code: str = Form(...),
        selected_fields: list[str] = Form(default=[]),
        template_file: UploadFile = File(...),
    ):
        settings = site_service.load(site_code)
        suffix = Path(template_file.filename or "template.xlsm").suffix or ".xlsm"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(await template_file.read())
            temp_path = Path(temp_file.name)
        try:
            copied_template = task_service.copy_template_into_task(task_service.new_id(), temp_path)
            scan = scan_service.scan(copied_template, settings.worksheet_name)
            rows = runtime_service.build_rows(copied_template, settings)
            link_count = max(0, len(rows))
            task_id = copied_template.parent.name
            task_record = TaskRecord(
                task_id=task_id,
                site_code=site_code,
                worksheet_name=settings.worksheet_name,
                selected_fields=selected_fields,
                template_copy_path=str(copied_template),
                rows=rows,
            )
            task_service.create(task_record)
        finally:
            temp_path.unlink(missing_ok=True)

        return templates.TemplateResponse(
            request=request,
            name="browser_fill.html",
            context={
                "title": "Browser Fill",
                "site_code": site_code,
                "worksheet_name": settings.worksheet_name,
                "link_count": link_count,
                "selected_fields": selected_fields,
                "selected_field_labels": [label_for(field_name) for field_name in selected_fields],
                "field_labels": {field_name: label_for(field_name) for field_name in selected_fields},
                "rows": rows,
                "task_id": task_id,
                "browser_validation_data": json.dumps(
                    {
                        "rows": [
                            {
                                "link_index": row["link_index"],
                                "role": row["role"],
                                "color": row["source_values"].get("color_name", ""),
                                "size": row["source_values"].get("size_name", ""),
                            }
                            for row in rows
                        ],
                        "parent_title_max": settings.length_rules.parent_title_max,
                        "child_title_max": settings.length_rules.child_title_max,
                        "prohibited_terms": term_service.load_terms(site_code),
                    },
                    ensure_ascii=False,
                ),
            },
        )

    @app.post("/fill/browser/export")
    async def browser_export(request: Request):
        form = await request.form()
        task_id = str(form.get("task_id") or "")
        task = task_service.load(task_id)
        settings = site_service.load(task.site_code)
        matcher = TermMatcher(term_service.load_terms(task.site_code))
        submitted_rows: list[dict] = []
        for row in task.rows:
            submitted = {}
            for field_name in task.selected_fields:
                submitted[field_name] = str(form.get(f"{field_name}__{row.link_index}") or "")
            submitted_rows.append(submitted)

        validation = validation_service.validate_task_submission(
            task_rows=task.rows,
            selected_fields=task.selected_fields,
            submitted_rows=submitted_rows,
            matcher=matcher,
            length_rules={
                "parent_title_max": settings.length_rules.parent_title_max,
                "child_title_max": settings.length_rules.child_title_max,
                "product_description_max": settings.length_rules.description_max,
                "bullet_max": settings.length_rules.bullet_max,
                "st_keyword_max": settings.length_rules.st_keyword_max,
            },
        )
        if validation["errors"]:
            return JSONResponse({"status": "blocked", "errors": validation["errors"]}, status_code=400)

        output_path = Path(task.template_copy_path).with_name(f"{Path(task.template_copy_path).stem}_filled.xlsm")
        fill_engine.apply_fill(
            source_path=Path(task.template_copy_path),
            output_path=output_path,
            settings=settings,
            selected_fields=task.selected_fields,
            filled_rows=[row["fields"] for row in validation["export_rows"]],
        )
        return FileResponse(output_path, media_type="application/vnd.ms-excel.sheet.macroEnabled.12", filename=output_path.name)

    @app.post("/fill/excel/export")
    async def excel_export(
        site_code: str = Form(...),
        selected_fields: list[str] = Form(default=[]),
        template_file: UploadFile = File(...),
    ):
        settings = site_service.load(site_code)
        suffix = Path(template_file.filename or "template.xlsm").suffix or ".xlsm"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(await template_file.read())
            temp_path = Path(temp_file.name)
        try:
            task_id = task_service.new_id()
            copied_template = task_service.copy_template_into_task(task_id, temp_path)
            rows = runtime_service.build_rows(copied_template, settings)
            task_record = TaskRecord(
                task_id=task_id,
                site_code=site_code,
                worksheet_name=settings.worksheet_name,
                selected_fields=selected_fields,
                template_copy_path=str(copied_template),
                rows=rows,
            )
            info_sheet_path = copied_template.parent / "information_sheet.xlsx"
            info_sheet_workbook_service.export_sheet(task_record, settings, info_sheet_path)
            task_record.info_sheet_path = str(info_sheet_path)
            task_service.create(task_record)
        finally:
            temp_path.unlink(missing_ok=True)
        return FileResponse(
            info_sheet_path,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=info_sheet_path.name,
        )

    @app.post("/fill/excel/process")
    async def excel_process(info_sheet_file: UploadFile = File(...)):
        suffix = Path(info_sheet_file.filename or "information_sheet.xlsx").suffix or ".xlsx"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(await info_sheet_file.read())
            temp_path = Path(temp_file.name)
        try:
            loaded = info_sheet_workbook_service.load_sheet(temp_path)
            task = task_service.load(loaded["task_id"])
            settings = site_service.load(task.site_code)
            info_validation = info_sheet_service.validate_rows(loaded["rows"], len(task.rows))
            if info_validation["errors"]:
                return JSONResponse({"status": "paused", "errors": info_validation["errors"]}, status_code=400)

            matcher = TermMatcher(term_service.load_terms(task.site_code))
            validation = validation_service.validate_task_submission(
                task_rows=task.rows,
                selected_fields=task.selected_fields,
                submitted_rows=loaded["rows"][: len(task.rows)],
                matcher=matcher,
                length_rules={
                    "parent_title_max": settings.length_rules.parent_title_max,
                    "child_title_max": settings.length_rules.child_title_max,
                    "product_description_max": settings.length_rules.description_max,
                    "bullet_max": settings.length_rules.bullet_max,
                    "st_keyword_max": settings.length_rules.st_keyword_max,
                },
            )
            if validation["errors"]:
                return JSONResponse({"status": "blocked", "errors": validation["errors"]}, status_code=400)

            output_path = Path(task.template_copy_path).with_name(f"{Path(task.template_copy_path).stem}_excel_filled.xlsm")
            fill_engine.apply_fill(
                source_path=Path(task.template_copy_path),
                output_path=output_path,
                settings=settings,
                selected_fields=task.selected_fields,
                filled_rows=[row["fields"] for row in validation["export_rows"]],
            )
            return FileResponse(output_path, media_type="application/vnd.ms-excel.sheet.macroEnabled.12", filename=output_path.name)
        finally:
            temp_path.unlink(missing_ok=True)

    @app.get("/keyword-cleaner")
    def keyword_cleaner(request: Request):
        return templates.TemplateResponse(
            request=request,
            name="keyword_cleaner.html",
            context={"title": "Keyword Cleaner", "service": keyword_service},
        )

    @app.get("/copy-generation")
    def copy_generation(request: Request):
        return templates.TemplateResponse(
            request=request,
            name="copy_generation.html",
            context={
                "title": "文案生成",
                "title_result": None,
                "bullet_result": None,
                "keyword_result": None,
                "title_module_count": 3,
                "violation_terms_count": len(term_service.load_terms("DE")),
                "violation_terms": term_service.load_terms("DE"),
            },
        )

    @app.post("/copy-generation/title")
    async def copy_generation_title(request: Request):
        form = await request.form()
        site_code = str(form.get("site_code") or "DE")
        max_chars = int(form.get("max_chars") or 149)
        generate_count = int(form.get("generate_count") or 20)

        module_indexes = sorted(
            {
                int(key.split("_")[-1])
                for key in form.keys()
                if key.startswith("module_name_") or key.startswith("module_text_") or key.startswith("module_order_")
            }
        )
        modules = []
        for idx in module_indexes:
            name = str(form.get(f"module_name_{idx}") or "")
            text = str(form.get(f"module_text_{idx}") or "")
            order = int(form.get(f"module_order_{idx}") or idx)
            modules.append({"name": name, "text": text, "order": order, "lines": text_to_lines(text)})
        result = copy_generation_service.generate_titles_with_order(
            modules=modules,
            config=TitleGenerationConfig(max_chars=max_chars, count=generate_count),
            prohibited_terms=set(term_service.load_terms(site_code)),
        )
        return templates.TemplateResponse(
            request=request,
            name="copy_generation.html",
            context={
                "title": "文案生成",
                "title_result": result,
                "bullet_result": None,
                "keyword_result": None,
                "title_form": {"site_code": site_code, "max_chars": max_chars, "generate_count": generate_count, "modules": modules},
                "title_module_count": max(3, len(modules)),
                "violation_terms_count": len(term_service.load_terms(site_code)),
                "violation_terms": term_service.load_terms(site_code),
            },
        )

    @app.post("/copy-generation/bullet")
    async def copy_generation_bullet(
        request: Request,
        site_code: str = Form("DE"),
        max_chars: int = Form(500),
        generate_count: int = Form(10),
        bp1: str = Form(""),
        bp2: str = Form(""),
        bp3: str = Form(""),
        bp4: str = Form(""),
        bp5: str = Form(""),
    ):
        result = copy_generation_service.generate_bullet_groups(
            pools=[text_to_lines(bp1), text_to_lines(bp2), text_to_lines(bp3), text_to_lines(bp4), text_to_lines(bp5)],
            config=BulletGenerationConfig(max_chars=max_chars, count=generate_count),
            prohibited_terms=set(term_service.load_terms(site_code)),
        )
        return templates.TemplateResponse(
            request=request,
            name="copy_generation.html",
            context={
                "title": "文案生成",
                "title_result": None,
                "bullet_result": result,
                "keyword_result": None,
                "bullet_form": {
                    "site_code": site_code,
                    "max_chars": max_chars,
                    "generate_count": generate_count,
                    "bp1": bp1,
                    "bp2": bp2,
                    "bp3": bp3,
                    "bp4": bp4,
                    "bp5": bp5,
                },
                "title_module_count": 3,
                "violation_terms_count": len(term_service.load_terms(site_code)),
                "violation_terms": term_service.load_terms(site_code),
            },
        )

    @app.post("/copy-generation/keyword")
    async def copy_generation_keyword(
        request: Request,
        site_code: str = Form("DE"),
        keyword_pool: str = Form(""),
        max_chars: int = Form(249),
        generate_count: int = Form(20),
    ):
        result = copy_generation_service.generate_keyword_lines(
            pool_text=keyword_pool,
            config=KeywordGenerationConfig(max_chars=max_chars, count=generate_count),
            prohibited_terms=set(term_service.load_terms(site_code)),
        )
        return templates.TemplateResponse(
            request=request,
            name="copy_generation.html",
            context={
                "title": "文案生成",
                "title_result": None,
                "bullet_result": None,
                "keyword_result": result,
                "keyword_form": {
                    "site_code": site_code,
                    "keyword_pool": keyword_pool,
                    "max_chars": max_chars,
                    "generate_count": generate_count,
                },
                "title_module_count": 3,
                "violation_terms_count": len(term_service.load_terms(site_code)),
                "violation_terms": term_service.load_terms(site_code),
            },
        )

    @app.post("/copy-generation/export")
    async def copy_generation_export(export_kind: str = Form(...), generated_lines: list[str] = Form(default=[])):
        output = StringIO()
        writer = csv.writer(output)
        header = "标题" if export_kind == "title" else "关键词" if export_kind == "keyword" else "文案"
        writer.writerow([header])
        for line in generated_lines:
            writer.writerow([line])
        return StreamingResponse(
            iter([output.getvalue().encode("utf-8")]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{export_kind}_generated.csv"'},
        )

    @app.post("/copy-generation/violation-terms")
    async def copy_generation_violation_terms(
        request: Request,
        site_code: str = Form("DE"),
        terms_file: UploadFile = File(...),
    ):
        text = (await terms_file.read()).decode("utf-8")
        terms = [line.strip() for line in text.replace(",", "\n").splitlines() if line.strip()]
        term_service.replace_terms(site_code, terms)
        return templates.TemplateResponse(
            request=request,
            name="copy_generation.html",
            context={
                "title": "文案生成",
                "title_result": None,
                "bullet_result": None,
                "keyword_result": None,
                "title_module_count": 3,
                "violation_terms_count": len(term_service.load_terms(site_code)),
                "violation_terms": term_service.load_terms(site_code),
            },
        )

    @app.post("/copy-generation/violation-terms/clear")
    async def copy_generation_violation_terms_clear(request: Request, site_code: str = Form("DE")):
        term_service.replace_terms(site_code, [])
        return templates.TemplateResponse(
            request=request,
            name="copy_generation.html",
            context={
                "title": "文案生成",
                "title_result": None,
                "bullet_result": None,
                "keyword_result": None,
                "title_module_count": 3,
                "violation_terms_count": len(term_service.load_terms(site_code)),
                "violation_terms": term_service.load_terms(site_code),
            },
        )

    @app.get("/aba")
    def aba_home(request: Request):
        return templates.TemplateResponse(
            request=request,
            name="aba.html",
            context={"title": "ABA关键词分析"},
        )

    @app.get("/aba/trend")
    def aba_trend_form(request: Request):
        return templates.TemplateResponse(
            request=request,
            name="aba_trend_form.html",
            context={"title": "查看某个词的月趋势"},
        )

    @app.post("/aba/import-history")
    async def aba_import_history(request: Request, aba_file: UploadFile = File(...)):
        suffix = Path(aba_file.filename or "aba.csv").suffix or ".csv"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(await aba_file.read())
            temp_path = Path(temp_file.name)
        try:
            parsed = aba_file_service.load_csv(temp_path)
            if parsed["meta"].get("file_type") != "full":
                return JSONResponse({"message": "filtered 文件不能进入历史库"}, status_code=400)
            if aba_history_service.exists_snapshot(parsed["meta"]):
                pending_id = aba_pending_import_service.create(temp_path, parsed["meta"])
                return templates.TemplateResponse(
                    request=request,
                    name="aba_import_duplicate.html",
                    context={
                        "title": "导入历史 Full",
                        "pending_id": pending_id,
                        "site": parsed["meta"]["site"],
                        "period": parsed["meta"]["period"],
                        "report_date": parsed["meta"]["report_date"],
                        "scope": parsed["meta"]["scope"],
                    },
                )
            aba_history_service.import_full(parsed["meta"], parsed["dataframe"])
        finally:
            temp_path.unlink(missing_ok=True)
        return templates.TemplateResponse(
            request=request,
            name="aba_import.html",
            context={"title": "导入历史 Full", "message": "入库成功"},
        )

    @app.post("/aba/import-history/duplicate-action")
    async def aba_import_history_duplicate_action(
        request: Request,
        action: str = Form(...),
        pending_id: str = Form(""),
        site: str = Form(...),
        period: str = Form(...),
        report_date: str = Form(...),
        scope: str = Form(...),
    ):
        if action == "skip":
            message = "已跳过重复快照"
        elif action == "overwrite":
            if pending_id:
                pending = aba_pending_import_service.load(pending_id)
                pending_meta = pending["meta"]
                aba_history_service.delete_snapshot(pending_meta)
                parsed = aba_file_service.load_csv(Path(pending["file_path"]))
                aba_history_service.import_full(parsed["meta"], parsed["dataframe"])
            message = "已执行覆盖"
        elif action == "cancel":
            message = "已取消入库"
        else:
            message = f"暂未实现动作：{action}"
        return templates.TemplateResponse(
            request=request,
            name="aba_import_result.html",
            context={"title": "导入历史 Full", "message": message},
        )

    @app.post("/aba/single-view")
    async def aba_single_view(
        request: Request,
        aba_file: UploadFile | None = File(default=None),
        task_id: str = Form(""),
        keyword_contains: str = Form(""),
        rank_min: int | None = Form(default=None),
        rank_max: int | None = Form(default=None),
    ):
        if task_id:
            task_payload = aba_task_service.load(task_id)
            parsed = {"meta": task_payload["meta"], "rows": task_payload["rows"]}
            rows = task_payload["rows"]
        else:
            suffix = Path(aba_file.filename or "aba.csv").suffix or ".csv"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
                temp_file.write(await aba_file.read())
                temp_path = Path(temp_file.name)
            try:
                parsed = aba_file_service.load_csv(temp_path)
            finally:
                temp_path.unlink(missing_ok=True)
            rows = parsed["rows"]
        if keyword_contains.strip():
            needle = keyword_contains.strip().lower()
            rows = [row for row in rows if needle in str(row["搜索词"]).strip().lower()]
        if rank_min is not None:
            rows = [row for row in rows if int(row["搜索频率排名"]) >= rank_min]
        if rank_max is not None:
            rows = [row for row in rows if int(row["搜索频率排名"]) <= rank_max]
        if not task_id:
            task_id = aba_task_service.new_id()
            aba_task_service.save(
                task_id,
                {
                    "type": "single",
                    "meta": parsed["meta"],
                    "site": parsed["meta"].get("site", ""),
                    "period": parsed["meta"].get("period", ""),
                    "scope": parsed["meta"].get("scope", ""),
                    "rows": parsed["rows"],
                },
            )
        return templates.TemplateResponse(
            request=request,
            name="aba_single.html",
            context={
                "title": "快速查看 1 个文件",
                "rows": rows,
                "meta": parsed["meta"],
                "keyword_contains": keyword_contains,
                "rank_min": rank_min if rank_min is not None else "",
                "rank_max": rank_max if rank_max is not None else "",
                "task_id": task_id,
            },
        )

    @app.post("/aba/compare-view")
    async def aba_compare_view(
        request: Request,
        base_file: UploadFile | None = File(default=None),
        compare_file: UploadFile | None = File(default=None),
        task_id: str = Form(""),
        keyword_contains: str = Form(""),
        change_type: str = Form(""),
        compare_rank_min: int | None = Form(default=None),
        compare_rank_max: int | None = Form(default=None),
        change_value_min: int | None = Form(default=None),
        change_value_max: int | None = Form(default=None),
    ):
        if task_id:
            task_payload = aba_task_service.load(task_id)
            base_parsed = {"meta": task_payload["base_meta"]}
            compare_parsed = {"meta": task_payload["compare_meta"]}
            rows = task_payload["rows"]
        else:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as base_temp:
                base_temp.write(await base_file.read())
                base_path = Path(base_temp.name)
            with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as compare_temp:
                compare_temp.write(await compare_file.read())
                compare_path = Path(compare_temp.name)
            try:
                base_parsed = aba_file_service.load_csv(base_path)
                compare_parsed = aba_file_service.load_csv(compare_path)
                compare_error = aba_compare_service.validate_compare_meta(base_parsed["meta"], compare_parsed["meta"])
                if compare_error:
                    return JSONResponse({"message": compare_error}, status_code=400)
                rows = aba_compare_service.compare(base_parsed["dataframe"], compare_parsed["dataframe"])
            finally:
                base_path.unlink(missing_ok=True)
                compare_path.unlink(missing_ok=True)
        if keyword_contains.strip():
            needle = keyword_contains.strip().lower()
            rows = [row for row in rows if needle in str(row["关键词"]).lower()]
        if change_type.strip():
            rows = [row for row in rows if row["变化方向"] == change_type.strip()]
        if compare_rank_min is not None:
            rows = [row for row in rows if row["对比期排名"] != "--" and int(row["对比期排名"]) >= compare_rank_min]
        if compare_rank_max is not None:
            rows = [row for row in rows if row["对比期排名"] != "--" and int(row["对比期排名"]) <= compare_rank_max]
        if change_value_min is not None:
            rows = [row for row in rows if row["排名变化值"] != "--" and int(row["排名变化值"]) >= change_value_min]
        if change_value_max is not None:
            rows = [row for row in rows if row["排名变化值"] != "--" and int(row["排名变化值"]) <= change_value_max]
        summary = {
            "total": len(rows),
            "up": sum(1 for row in rows if row["变化方向"] == "上升"),
            "down": sum(1 for row in rows if row["变化方向"] == "下降"),
            "new": sum(1 for row in rows if row["新晋词"]),
            "dropped": sum(1 for row in rows if row["掉出榜单"]),
        }
        if not task_id:
            task_id = aba_task_service.new_id()
            aba_task_service.save(
                task_id,
                {
                    "type": "compare",
                    "site": base_parsed["meta"].get("site", ""),
                    "period": base_parsed["meta"].get("period", ""),
                    "scope": base_parsed["meta"].get("scope", ""),
                    "base_meta": base_parsed["meta"],
                    "compare_meta": compare_parsed["meta"],
                    "rows": rows,
                },
            )
        return templates.TemplateResponse(
            request=request,
            name="aba_compare.html",
            context={
                "title": "快速比较 2 个文件",
                "rows": rows,
                "summary": summary,
                "site": base_parsed["meta"].get("site", ""),
                "scope": base_parsed["meta"].get("scope", ""),
                "period": base_parsed["meta"].get("period", ""),
                "task_id": task_id,
                "keyword_contains": keyword_contains,
                "change_type": change_type,
                "compare_rank_min": compare_rank_min if compare_rank_min is not None else "",
                "compare_rank_max": compare_rank_max if compare_rank_max is not None else "",
                "change_value_min": change_value_min if change_value_min is not None else "",
                "change_value_max": change_value_max if change_value_max is not None else "",
            },
        )

    @app.get("/aba/trend-view")
    async def aba_trend_view(request: Request, site: str, scope: str, keyword: str):
        rows = aba_trend_service.build_trend(aba_history_service.load_all(), site=site, scope=scope, keyword=keyword)
        return templates.TemplateResponse(
            request=request,
            name="aba_trend.html",
            context={"title": "月趋势", "rows": rows, "keyword": keyword, "site": site, "scope": scope, "chart_svg": aba_trend_service.build_svg(rows)},
        )

    @app.get("/aba/trend-export")
    async def aba_trend_export(site: str, scope: str, keyword: str):
        rows = aba_trend_service.build_trend(aba_history_service.load_all(), site=site, scope=scope, keyword=keyword)
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["月份", "搜索频率排名"])
        for row in rows:
            writer.writerow([row["report_date"], row["搜索频率排名"]])
        filename = f"{site}_Month_{scope}_{keyword}_trend.csv"
        return StreamingResponse(
            iter([output.getvalue().encode("utf-8")]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @app.post("/aba/export-selection")
    async def aba_export_selection(
        task_id: str = Form(""),
        export_type: str = Form(...),
        keywords: list[str] = Form(default=[]),
        site: str = Form(""),
        period: str = Form(""),
        scope: str = Form(""),
    ):
        output = StringIO()
        writer = csv.writer(output)
        if task_id:
            task_payload = aba_task_service.load(task_id)
            rows = task_payload.get("rows", [])
            selected = [row for row in rows if row.get("关键词") in keywords or row.get("搜索词") in keywords]
            if export_type == "compare":
                writer.writerow(["关键词", "基准期排名", "对比期排名", "排名变化值", "变化方向", "新晋词", "掉出榜单"])
                for row in selected:
                    writer.writerow(
                        [
                            row["关键词"],
                            row["基准期排名"],
                            row["对比期排名"],
                            row["排名变化值"],
                            row["变化方向"],
                            "是" if row["新晋词"] else "",
                            "是" if row["掉出榜单"] else "",
                        ]
                    )
            else:
                writer.writerow(["关键词", "排名"])
                for row in selected:
                    keyword_value = row.get("搜索词", row.get("关键词", ""))
                    rank_value = row.get("搜索频率排名", row.get("排名", ""))
                    writer.writerow([keyword_value, rank_value])
        else:
            writer.writerow(["关键词"])
            for keyword in keywords:
                writer.writerow([keyword])
        data = output.getvalue()
        filename = "_".join(part for part in [site, period, scope, export_type] if part) or "selection"
        return StreamingResponse(
            iter([data.encode("utf-8")]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'},
        )

    @app.post("/keyword-cleaner/detect")
    async def keyword_cleaner_detect(
        site_code: str = Form(...),
        keywords: str = Form(""),
        ignored_terms: list[str] = Form(default=[]),
    ):
        matcher = TermMatcher(term_service.load_terms(site_code))
        lines = [line for line in keywords.splitlines() if line.strip()]
        result = keyword_service.detect(lines, matcher, set(ignored_terms))
        return result

    @app.post("/keyword-cleaner/deduplicate")
    async def keyword_cleaner_deduplicate(keywords: str = Form("")):
        lines = keywords.splitlines()
        return {"lines": keyword_service.deduplicate(lines)}

    @app.post("/keyword-cleaner/remove")
    async def keyword_cleaner_remove(
        keywords: str = Form(""),
        matched_keywords: list[str] = Form(default=[]),
    ):
        matched_rows = [{"keyword": keyword} for keyword in matched_keywords]
        lines = [line for line in keywords.splitlines() if line.strip()]
        return {"lines": keyword_service.remove_matched_rows(lines, matched_rows)}

    return app


app = create_app()
