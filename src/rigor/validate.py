"""Streaming CSV quality profiling; no source rows are changed."""
import csv
import unicodedata
from pathlib import Path

def normalize_header(value: str) -> str:
    return "_".join(unicodedata.normalize("NFKC", value).strip().casefold().split())

def profile_csv(path: Path, delimiter: str = ",") -> dict:
    if len(delimiter) != 1:
        raise ValueError("Delimiter must be a single character")
    with Path(path).open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        headers = next(reader, None)
        if not headers:
            raise ValueError("CSV has no header")
        normalized = [normalize_header(x) for x in headers]
        if any(not x for x in normalized) or len(set(normalized)) != len(normalized):
            raise ValueError("Blank or duplicate normalized CSV headers")
        rows = empty = malformed = 0
        missing = dict.fromkeys(normalized, 0)
        for row in reader:
            if not row or all(not x.strip() for x in row):
                empty += 1
                continue
            if len(row) != len(normalized):
                malformed += 1
                continue
            rows += 1
            for key, value in zip(normalized, row):
                if not value.strip():
                    missing[key] += 1
    return {"columns": normalized, "valid_rows": rows, "empty_rows": empty,
            "malformed_rows": malformed, "missing_by_column": missing}
