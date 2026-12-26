"""Optional, read-only XLSX profiling. Never evaluates macros or formulas."""
from pathlib import Path
from .validate import normalize_header

def profile_xlsx(path):
    if Path(path).suffix.lower() != ".xlsx":
        raise ValueError("Only .xlsx files are supported")
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise ValueError("Excel support requires the optional 'excel' dependency") from exc
    # Do not resolve external workbook links or evaluate formulas.
    book = load_workbook(Path(path), read_only=True, data_only=False, keep_links=False)
    result = {}
    try:
        for sheet in book.worksheets:
            iterator = sheet.iter_rows(values_only=True)
            header = next(iterator, ())
            # Trailing unused cells are not actual header columns.
            names = [normalize_header(str(x)) if x is not None else "" for x in header]
            while names and not names[-1]:
                names.pop()
            if not names:
                result[sheet.title] = {"columns": [], "rows": 0, "empty_rows": 0,
                                       "malformed_rows": 0, "missing_by_column": {}, "empty_header": True}
                continue
            if not all(names) or len(names) != len(set(names)):
                raise ValueError(f"Empty or duplicate normalized headers in worksheet {sheet.title}")
            missing = dict.fromkeys(names, 0)
            rows = empty = malformed = 0
            for row in iterator:
                blank = lambda x: x is None or (isinstance(x, str) and not x.strip())
                if all(blank(x) for x in row):
                    empty += 1
                    continue
                if any(not blank(x) for x in row[len(names):]):
                    malformed += 1
                    continue
                rows += 1
                for index, name in enumerate(names):
                    if index >= len(row) or blank(row[index]):
                        missing[name] += 1
            result[sheet.title] = {"columns": names, "rows": rows, "empty_rows": empty,
                                   "malformed_rows": malformed, "missing_by_column": missing}
    finally:
        book.close()
    return {"sheets": result}
