class InfoSheetService:
    def validate_rows(self, rows: list[dict], expected_links: int) -> dict:
        errors: list[dict] = []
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

        return {"status": "paused" if errors else "ok", "errors": errors}
