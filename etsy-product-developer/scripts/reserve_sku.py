#!/usr/bin/env python3
"""Atomically reserve the next SKU for an Etsy product workspace."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path


RESERVATION_DIR = ".product-development"
RESERVATION_FILE = "sku-reservations.json"
LOCK_DIR = "sku-reservations.lock"
ACTIVE_RESERVATION_STATUSES = {"RESERVED", "COMMITTED"}
FUTURE_SKU_HINTS = (
    "下一",
    "预计",
    "next action",
    "next sku",
    "next unassigned",
    "next unallocated",
    "next available",
)


def parse_start_sku(value: str) -> tuple[str, int, int]:
    match = re.fullmatch(r"(.+?)(\d+)", value.strip().strip("`"))
    if not match:
        raise ValueError("起始 SKU 必须以数字尾号结尾，例如 LCG-001")
    prefix, number = match.groups()
    return prefix, len(number), int(number)


def matching_numbers(text: str, prefix: str, width: int) -> set[int]:
    pattern = re.compile(
        rf"(?<![A-Za-z0-9_-])`?{re.escape(prefix)}(\d{{{width}}})`?(?![A-Za-z0-9_-])",
        re.IGNORECASE,
    )
    return {int(match.group(1)) for match in pattern.finditer(text)}


def matching_document_numbers(text: str, prefix: str, width: int) -> set[int]:
    """读取人工文档中的既有 SKU，但忽略“下一 SKU”之类未来提示。"""
    used: set[int] = set()
    for line in text.splitlines():
        lowered = line.lower()
        if any(hint in lowered for hint in FUTURE_SKU_HINTS):
            continue
        used.update(matching_numbers(line, prefix, width))
    return used


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig", errors="strict")
    except (OSError, UnicodeError):
        return ""


def collect_used(root: Path, prefix: str, width: int) -> set[int]:
    used: set[int] = set()
    for path in root.rglob("*"):
        if not path.is_dir():
            continue
        used.update(matching_numbers(path.name, prefix, width))
    document_names = {
        "项目状态.md",
        "上架生产索引.md",
        "listing_manifest.md",
    }
    machine_names = {
        "listing_unit_contract.json",
        "product_contract.json",
    }
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.name in document_names:
            used.update(matching_document_numbers(read_text(path), prefix, width))
        elif path.name in machine_names:
            used.update(matching_numbers(read_text(path), prefix, width))
    reservation_path = root / RESERVATION_DIR / RESERVATION_FILE
    if reservation_path.is_file():
        try:
            data = read_reservations(reservation_path)
        except (OSError, ValueError, json.JSONDecodeError):
            data = {"reservations": []}
        records = data.get("reservations", [])
        if isinstance(records, list):
            for item in records:
                if not isinstance(item, dict) or item.get("status") not in ACTIVE_RESERVATION_STATUSES:
                    continue
                used.update(matching_numbers(str(item.get("sku", "")), prefix, width))
    return used


class AtomicLock:
    def __init__(self, path: Path, timeout: float = 10.0) -> None:
        self.path = path
        self.timeout = timeout

    def __enter__(self) -> "AtomicLock":
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                self.path.mkdir()
                return self
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("SKU 预留锁等待超时")
                time.sleep(0.05)

    def __exit__(self, *_args: object) -> None:
        try:
            self.path.rmdir()
        except OSError:
            pass


def read_reservations(path: Path) -> dict[str, object]:
    if not path.is_file():
        return {"contract_version": "2026-08-03-v2", "reservations": []}
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("reservations"), list):
        raise ValueError("SKU 预留文件结构无效")
    if data.get("contract_version") != "2026-08-03-v2":
        raise ValueError("SKU 预留文件合同版本无效")
    return data


def atomic_write(path: Path, data: dict[str, object]) -> None:
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def normalize_listing_unit(root: Path, value: str) -> str:
    candidate = Path(value)
    if candidate.is_absolute():
        raise ValueError("Listing 单元必须使用产品根目录相对路径")
    resolved = (root / candidate).resolve()
    try:
        relative = resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError("Listing 单元路径不能越出产品根目录") from exc
    if not relative.parts:
        raise ValueError("Listing 单元不能等于产品根目录")
    return relative.as_posix()


def reserve(root: Path, start_sku: str, listing_unit: str, owner: str, lock_timeout: float = 10.0) -> dict[str, str]:
    prefix, width, start = parse_start_sku(start_sku)
    normalized_unit = normalize_listing_unit(root, listing_unit)
    state_dir = root / RESERVATION_DIR
    state_dir.mkdir(exist_ok=True)
    reservation_path = state_dir / RESERVATION_FILE
    with AtomicLock(state_dir / LOCK_DIR, timeout=lock_timeout):
        data = read_reservations(reservation_path)
        records = data["reservations"]
        assert isinstance(records, list)
        existing = [
            item for item in records
            if isinstance(item, dict)
            and item.get("listing_unit") == normalized_unit
            and item.get("status") in ACTIVE_RESERVATION_STATUSES
        ]
        if len(existing) > 1:
            raise ValueError(f"Listing 单元存在重复有效预留：{normalized_unit}")
        if existing:
            sku = str(existing[0].get("sku", ""))
            if not re.fullmatch(rf"{re.escape(prefix)}\d{{{width}}}", sku, re.IGNORECASE):
                raise ValueError("Listing 单元已有预留与当前 SKU 规则不一致")
            return existing[0]
        used = collect_used(root, prefix, width)
        number = max(used, default=start - 1) + 1
        number = max(number, start)
        sku = f"{prefix}{number:0{width}d}"
        if any(
            isinstance(item, dict)
            and item.get("status") in ACTIVE_RESERVATION_STATUSES
            and str(item.get("sku", "")).lower() == sku.lower()
            for item in records
        ):
            raise ValueError(f"SKU 已被预留：{sku}")
        record = {
            "reservation_id": str(uuid.uuid4()),
            "sku": sku,
            "status": "RESERVED",
            "listing_unit": normalized_unit,
            "owner": owner,
            "reserved_at": datetime.now(timezone.utc).isoformat(),
        }
        records.append(record)
        atomic_write(reservation_path, data)
        return record


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="原子预留下一个 Etsy 产品 SKU。")
    parser.add_argument("--product-root", required=True, type=Path)
    parser.add_argument("--start-sku", required=True)
    parser.add_argument("--listing-unit", required=True, help="计划创建的 Listing 单元相对路径或名称")
    parser.add_argument("--owner", default="product-development")
    parser.add_argument("--lock-timeout", type=float, default=10.0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = args.product_root.resolve()
    if not root.is_dir():
        print(f"SKU_RESERVATION_INVALID\nError: 产品根目录不存在：{root}")
        return 1
    try:
        record = reserve(root, args.start_sku, args.listing_unit, args.owner, args.lock_timeout)
    except (OSError, ValueError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"SKU_RESERVATION_INVALID\nError: {exc}")
        return 1
    print("SKU_RESERVED")
    print(json.dumps(record, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
