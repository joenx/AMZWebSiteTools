class ValidationService:
    @staticmethod
    def build_child_title(title_value: str, color_value: str, size_value: str) -> str:
        return f"{title_value}({color_value},{size_value})"

    def validate_title(
        self,
        role: str,
        title_value: str,
        color_value: str,
        size_value: str,
        parent_limit: int,
        child_limit: int,
    ) -> list[dict]:
        errors: list[dict] = []
        if role == "parent":
            if len(title_value or "") > parent_limit:
                errors.append(
                    {
                        "code": "title_too_long",
                        "length": len(title_value or ""),
                        "limit": parent_limit,
                    }
                )
            return errors

        if not color_value or not size_value:
            errors.append({"code": "child_title_dependency_missing"})
            return errors

        final_title = self.build_child_title(title_value or "", color_value, size_value)
        if len(final_title) > child_limit:
            errors.append(
                {
                    "code": "title_too_long",
                    "length": len(final_title),
                    "limit": child_limit,
                }
            )
        return errors

    def validate_export_payload(
        self,
        rows: list[dict],
        selected_fields: list[str],
        matcher,
        length_rules: dict,
        child_dependencies: dict[int, dict],
    ) -> dict:
        errors: list[dict] = []
        for row in rows:
            link_index = row["link_index"]
            role = row["role"]
            fields = row["fields"]

            if "item_name" in selected_fields:
                deps = child_dependencies.get(link_index, {})
                title_value = fields.get("item_name", "")
                if not title_value:
                    errors.append(
                        {
                            "link_index": link_index,
                            "field": "item_name",
                            "code": "required_value_missing",
                        }
                    )
                title_errors = self.validate_title(
                    role=role,
                    title_value=title_value,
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
                if not value:
                    continue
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

    def validate_task_submission(
        self,
        task_rows: list,
        selected_fields: list[str],
        submitted_rows: list[dict],
        matcher,
        length_rules: dict,
    ) -> dict:
        export_rows: list[dict] = []
        child_dependencies: dict[int, dict] = {}
        errors: list[dict] = []

        for task_row, submitted in zip(task_rows, submitted_rows, strict=False):
            role = task_row.role
            source_values = task_row.source_values
            fields_to_write: dict[str, str] = {}

            for field_name in selected_fields:
                submitted_value = (submitted.get(field_name, "") or "").strip()

                if field_name == "item_name":
                    if not submitted_value:
                        errors.append(
                            {
                                "link_index": task_row.link_index,
                                "field": field_name,
                                "code": "required_value_missing",
                            }
                        )
                    fields_to_write[field_name] = submitted_value
                    continue

                if role == "parent" and not source_values.get(field_name, ""):
                    continue

                if not submitted_value:
                    errors.append(
                        {
                            "link_index": task_row.link_index,
                            "field": field_name,
                            "code": "required_value_missing",
                        }
                    )
                fields_to_write[field_name] = submitted_value

            export_rows.append(
                {
                    "link_index": task_row.link_index,
                    "role": role,
                    "fields": fields_to_write,
                }
            )
            child_dependencies[task_row.link_index] = {
                "color": source_values.get("color_name", ""),
                "size": source_values.get("size_name", ""),
            }

        payload_validation = self.validate_export_payload(
            rows=export_rows,
            selected_fields=selected_fields,
            matcher=matcher,
            length_rules=length_rules,
            child_dependencies=child_dependencies,
        )
        errors.extend(payload_validation["errors"])
        status = "blocked" if errors else "ok"
        return {"status": status, "errors": errors, "export_rows": export_rows}
