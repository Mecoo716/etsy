#!/usr/bin/env python3
"""Shared helpers for the portable Etsy product-development contracts."""

from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path
from typing import Any


CONTRACT_VERSION = "2026-08-03-v2"
CONTRACT_MARKER = f"Product Development Contract: {CONTRACT_VERSION}"
STAGE_STATUSES = {
    "PENDING",
    "RUNNING",
    "PASSED",
    "NEEDS_INPUT",
    "BLOCKED",
    "REWORK",
    "SKIPPED",
}
LISTING_READINESS = {"READY", "NEEDS_CONFIRMATION", "BLOCKED"}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ContractError(ValueError):
    """Raised when a machine contract or declared artifact is invalid."""


def read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise ContractError(f"缺少机器合同：{path}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ContractError(f"机器合同不是有效 UTF-8 JSON：{path}") from exc
    if not isinstance(data, dict):
        raise ContractError(f"机器合同根节点必须是对象：{path}")
    return data


def write_json_text(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise ContractError(f"文件不存在：{path}") from exc
    except UnicodeDecodeError as exc:
        raise ContractError(f"文件不是有效 UTF-8：{path}") from exc


def field(text: str, name: str) -> str | None:
    match = re.search(rf"(?m)^{re.escape(name)}:\s*(\S.*)\s*$", text)
    return match.group(1).strip() if match else None


def require_field(text: str, name: str, label: str) -> str:
    value = field(text, name)
    if not value:
        raise ContractError(f"{label} 缺少字段：{name}")
    return value


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_portable_path(base: Path, value: str, label: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        raise ContractError(f"{label} 必须使用相对路径：{value}")
    resolved_base = base.resolve()
    resolved = (resolved_base / candidate).resolve()
    try:
        resolved.relative_to(resolved_base)
    except ValueError as exc:
        raise ContractError(f"{label} 不能越出所属目录：{value}") from exc
    return resolved


def validate_declared_file(base: Path, entry: dict[str, Any], label: str) -> Path:
    if not isinstance(entry, dict):
        raise ContractError(f"{label} 清单项必须是对象")
    path_value = entry.get("path")
    digest = str(entry.get("sha256", "")).lower()
    if not isinstance(path_value, str) or not path_value.strip():
        raise ContractError(f"{label} 缺少 path")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ContractError(f"{label} 缺少有效 SHA256")
    path = resolve_portable_path(base, path_value, label)
    if not path.is_file():
        raise ContractError(f"{label} 文件不存在：{path_value}")
    actual = sha256_file(path)
    if actual != digest:
        raise ContractError(f"{label} SHA256 不一致：{path_value}")
    return path


def png_info(path: Path) -> tuple[int, int, int]:
    with path.open("rb") as handle:
        header = handle.read(33)
    if len(header) < 33 or header[:8] != PNG_SIGNATURE or header[12:16] != b"IHDR":
        raise ContractError(f"不是有效 PNG：{path}")
    width, height, _depth, color_type = struct.unpack(">IIBB", header[16:26])
    return width, height, color_type


def table_rows(block: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [cell.strip().strip("`") for cell in stripped.strip("|").split("|")]
        if cells and not all(re.fullmatch(r":?-+:?", cell or "-") for cell in cells):
            rows.append(cells)
    return rows


def level2_block(text: str, heading_prefix: str) -> str:
    pattern = rf"(?ms)^##\s+{re.escape(heading_prefix)}.*?\r?\n(.*?)(?=^##\s+|\Z)"
    match = re.search(pattern, text)
    return match.group(1) if match else ""
