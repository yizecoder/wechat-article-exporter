from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def load_urls(path: Path, column: str = "链接") -> list[str]:
    """Load article URLs from JSON, TXT, CSV, or XLSX."""
    if not path.is_file():
        raise FileNotFoundError(f"输入文件不存在：{path}")

    suffix = path.suffix.lower()
    if suffix == ".json":
        values = _load_json(path)
    elif suffix in {".txt", ".list"}:
        values = path.read_text(encoding="utf-8-sig").splitlines()
    elif suffix == ".csv":
        values = _load_csv(path, column)
    elif suffix == ".xlsx":
        values = _load_xlsx(path, column)
    else:
        raise ValueError(f"不支持的输入格式：{suffix or '无扩展名'}")

    urls = [str(value).strip() for value in values if value is not None and str(value).strip()]
    if not urls:
        raise ValueError("输入文件中没有有效链接")
    return urls


def _load_json(path: Path) -> list[Any]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict):
        data = data.get("links")
    if not isinstance(data, list):
        raise ValueError("JSON 必须是数组，或包含 links 数组")

    values: list[Any] = []
    for item in data:
        if isinstance(item, dict):
            values.append(item.get("url") or item.get("链接"))
        else:
            values.append(item)
    return values


def _load_csv(path: Path, column: str) -> list[str]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or column not in reader.fieldnames:
            raise ValueError(f"CSV 中找不到列：{column}")
        return [row.get(column, "") for row in reader]


def _load_xlsx(path: Path, column: str) -> list[Any]:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError('读取 XLSX 需要安装可选依赖：pip install ".[excel]"') from exc

    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook.active
        rows = sheet.iter_rows(values_only=True)
        headers = next(rows, None)
        if not headers or column not in headers:
            raise ValueError(f"XLSX 中找不到列：{column}")
        column_index = headers.index(column)
        return [row[column_index] if column_index < len(row) else None for row in rows]
    finally:
        workbook.close()
