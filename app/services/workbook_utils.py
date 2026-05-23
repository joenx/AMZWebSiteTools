def safe_close_workbook(workbook) -> None:
    try:
        workbook.close()
    except Exception:
        pass

    for attr_name in ("vba_archive", "_archive"):
        archive = getattr(workbook, attr_name, None)
        if archive is None:
            continue
        try:
            archive.close()
        except Exception:
            pass
