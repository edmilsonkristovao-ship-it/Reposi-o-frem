"""Declarative CSV data quality contracts; streaming, read-only validation."""
import csv
import json
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from .validate import normalize_header

TYPES = {"string", "integer", "decimal", "date", "boolean"}

def _contract(spec):
    if not isinstance(spec, dict) or not isinstance(spec.get("columns"), dict) or not spec["columns"]:
        raise ValueError("Contract must define a nonempty columns object")
    columns = {}
    for key, rule in spec["columns"].items():
        if not isinstance(key, str) or not isinstance(rule, dict):
            raise ValueError("Column rules must be objects")
        name = normalize_header(key)
        if not name or name in columns:
            raise ValueError("Contract contains empty or duplicate normalized column names")
        if rule.get("type", "string") not in TYPES:
            raise ValueError(f"Unknown type for {name}")
        if type(rule.get("required", False)) is not bool:
            raise ValueError(f"required must be boolean for {name}")
        columns[name] = rule
    if type(spec.get("allow_extra_columns", True)) is not bool:
        raise ValueError("allow_extra_columns must be boolean")
    return columns

def _valid(value, kind):
    try:
        if kind == "integer":
            int(value)
            return value.lstrip("+-").isascii() and value.lstrip("+-").isdigit()
        if kind == "decimal":
            return Decimal(value).is_finite()
        if kind == "date":
            return date.fromisoformat(value).isoformat() == value
        if kind == "boolean":
            return value.casefold() in {"true", "false", "1", "0", "yes", "no"}
        return True
    except (ValueError, InvalidOperation):
        return False

def validate_contract(path, contract, delimiter=",", max_examples=20):
    if isinstance(contract, (str, Path)):
        contract = json.loads(Path(contract).read_text(encoding="utf-8"))
    columns = _contract(contract)
    if not isinstance(max_examples, int) or max_examples < 0:
        raise ValueError("max_examples must be a nonnegative integer")
    examples = []
    issues = {}
    def issue(code, line=None, column=None):
        issues[code] = issues.get(code, 0) + 1
        if len(examples) < max_examples:
            examples.append({"code": code, "line": line, "column": column})
    rows = valid = blank = 0
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter=delimiter, strict=True)
        header = next(reader, None)
        if not header:
            raise ValueError("CSV has no header")
        names = [normalize_header(x) for x in header]
        if len(names) != len(set(names)) or not all(names):
            raise ValueError("Empty or duplicate normalized headers")
        for col in columns:
            if col not in names:
                issue("missing_column", 1, col)
        if not contract.get("allow_extra_columns", True):
            for col in names:
                if col not in columns:
                    issue("extra_column", 1, col)
        for row in reader:
            if not row or all(not x.strip() for x in row):
                blank += 1
                continue
            rows += 1
            if len(row) != len(names):
                issue("malformed_row", reader.line_num)
                continue
            before = sum(issues.values())
            for name, value in zip(names, row):
                if name not in columns:
                    continue
                rule = columns[name]
                value = value.strip()
                if not value:
                    if rule.get("required", False):
                        issue("required_value", reader.line_num, name)
                elif not _valid(value, rule.get("type", "string")):
                    issue("invalid_type", reader.line_num, name)
            if sum(issues.values()) == before:
                valid += 1
    return {"passed": not issues, "rows": rows, "valid_rows": valid,
            "blank_rows": blank, "issues": issues, "examples": examples}
