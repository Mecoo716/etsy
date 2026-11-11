#!/usr/bin/env python3
"""Scan or apply an on-demand migration to the Etsy v2 machine contracts."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from reserve_sku import AtomicLock, LOCK_DIR


CONTRACT = "2026-08-03-v2"
GLOBAL_MARKER = f"Product Development Contract: {CONTRACT}"
ARTIFACTS = {
    "theme-analysis": ("01_主题分析/主题分析.md", "PD-02-v2"),
    "design-manifest": ("02阶段设计清单.md", "PD-03-v2"),
    "image-manifest": ("03_Etsy图片/图片生产清单.md", "PD-04-v2"),
    "listing-copy": ("04_Listing文案/listing_copy.md", "PD-05-v2"),
    "video-prompt": ("07_视频提示词/15s_video_prompt.md", "PD-06-v2"),
    "listing-manifest": ("06_上架追踪/listing_manifest.md", "PD-07-v2"),
    "manual-handoff": ("06_上架追踪/人工上架表.md", "PD-07-v2"),
}
PRODUCT_ARTIFACTS = {
    "product-analysis": "01_产品分析报告.md",
    "visual-lock": "01B_产品视觉锁定规范.md",
    "project-status": "项目状态.md",
    "production-index": "上架生产索引.md",
}
REQUIRED_SECTIONS = {
    "product-analysis": ("## 1. 产品事实", "## 3. 设计资产计划", "## 4. Listing 图片角色计划"),
    "visual-lock": ("## 1. 产品外观锁定", "## 3. Listing 图片角色计划", "## 4. 返工传播"),
    "project-status": ("Workflow Contract: PD-WORKFLOW-v2", "## 项目总览", "## SKU 预留", "## Listing 单元状态"),
    "production-index": ("Workflow Contract: PD-WORKFLOW-v2", "Artifact Status: ACTIVE", "## 索引"),
    "theme-analysis": ("## 主题身份与买家意图", "## 设计决策", "## 正式设计资产计划"),
    "design-manifest": ("## 正式设计资产", "Expected Asset Count:", "Accepted Asset Count:"),
    "image-manifest": ("## 图片角色计划", "## 正式图片资产", "Expected Asset Count:", "Accepted Asset Count:"),
    "video-prompt": ("## 15-Second Video Prompt (English)", "## Shot Timing", "## Product Lock", "## Negative Prompt / Avoid"),
    "listing-manifest": ("## Artifact 与 SHA256", "## 正式图片顺序", "## 上架状态"),
    "manual-handoff": ("## Etsy Title", "## Description", "## 13 Etsy Tags", "## 图片上传顺序", "## Etsy 七页签人工字段"),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return ""


def status_for(path: Path, artifact: str, stage: str | None = None) -> str:
    if not path.is_file():
        return "PENDING"
    text = read_text(path)
    required = [GLOBAL_MARKER, f"Artifact: {artifact}", *REQUIRED_SECTIONS.get(artifact, ())]
    if stage:
        required.append(f"Stage Contract: {stage}")
        required.append("Stage Status: PASSED")
    if not all(marker in text for marker in required):
        return "REWORK"
    if artifact in {"design-manifest", "image-manifest"}:
        expected = re.search(r"(?m)^Expected Asset Count:\s*(\d+)\s*$", text)
        accepted = re.search(r"(?m)^Accepted Asset Count:\s*(\d+)\s*$", text)
        if not expected or not accepted or int(expected.group(1)) < 1 or expected.group(1) != accepted.group(1):
            return "REWORK"
        if not re.search(r"(?m)^\|\s*\d+\s*\|\s*official\s*\|", text):
            return "REWORK"
    if artifact == "theme-analysis":
        count = re.search(r"(?m)^Design Count:\s*(\d+)\s*$", text)
        if not count or int(count.group(1)) < 1 or not re.search(r"(?m)^\|\s*\d+\s*\|.*\|\s*是\s*\|\s*$", text):
            return "REWORK"
    if artifact == "listing-manifest":
        for marker in ("| image-manifest |", "| listing-copy |", "| manual-handoff |"):
            if marker not in text:
                return "REWORK"
        if not re.search(r"(?m)^\|\s*\d+\s*\|\s*\S+\s*\|\s*\S+\s*\|\s*[0-9a-fA-F]{64}\s*\|\s*$", text):
            return "REWORK"
    if artifact == "manual-handoff":
        if len(re.findall(r"(?m)^###\s+[1-7]\.\s+", text)) != 7:
            return "REWORK"
        for marker in ("| Who made it? |", "| Shipping profile name / ID |", "| Renewal option |"):
            if marker not in text:
                return "REWORK"
    if artifact == "listing-copy":
        validator = Path(__file__).resolve().parents[2] / "etsy-listing-copywriter" / "scripts" / "validate_listing_copy.py"
        result = subprocess.run(
            [sys.executable, str(validator), str(path)],
            text=True,
            capture_output=True,
            encoding="utf-8",
        )
        if result.returncode:
            return "REWORK"
    return "PASSED"


def entry(path: Path, base: Path, status: str, stage_contract: str) -> dict[str, object]:
    return {
        "path": path.relative_to(base).as_posix(),
        "stage_contract": stage_contract,
        "status": status,
        "sha256": sha256(path) if path.is_file() else "",
    }


def identify_mode(root: Path, units: list[Path]) -> str:
    status = read_text(root / "项目状态.md")
    if re.search(r"Sales Mode:\s*DIRECT|销售模式[：:]\s*成品直售型", status):
        return "DIRECT"
    if any("DirectSale" in unit.parts for unit in units):
        return "DIRECT"
    return "THEME"


def identify_extension(root: Path) -> str:
    text = read_text(root / "项目状态.md") + read_text(root / "AGENTS.md") + read_text(root / "AGENTS.MD")
    if re.search(r"USMJ|American Mahjong|美国麻将", text, re.IGNORECASE):
        return "USMJ-v2"
    if re.search(r"15\s*mm|ACRYLIC-15MM|亚克力", text, re.IGNORECASE):
        return "ACRYLIC-15MM-v2"
    return "NONE"


def discover_units(root: Path, explicit: list[Path]) -> list[Path]:
    if explicit:
        result = [(path if path.is_absolute() else root / path).resolve() for path in explicit]
    else:
        result = []
        direct = root / "00_成品直售" / "DirectSale"
        if direct.is_dir():
            result.append(direct.resolve())
        for marker in ("03_Etsy图片", "04_Listing文案"):
            for path in root.rglob(marker):
                if path.is_dir() and path.parent.resolve() not in result:
                    result.append(path.parent.resolve())
    return sorted({path for path in result if path.is_dir()})


def find_sku(unit: Path) -> str:
    match = re.match(r"([A-Za-z][A-Za-z0-9_-]*?\d+)(?:_|$)", unit.name)
    if match:
        return match.group(1)
    for relative in ("listing_unit_contract.json", "06_上架追踪/listing_manifest.md", "04_Listing文案/listing_copy.md"):
        text = read_text(unit / relative)
        match = re.search(r"(?im)^(?:SKU|[-*]\s*SKU[：:])\s*`?([A-Za-z0-9][A-Za-z0-9_-]*\d+)`?", text)
        if match:
            return match.group(1)
    return ""


def png_size(path: Path) -> tuple[int, int] | None:
    try:
        data = path.read_bytes()[:26]
        if len(data) < 26 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
            return None
        return struct.unpack(">II", data[16:24])
    except OSError:
        return None


def official_images(unit: Path) -> list[dict[str, object]]:
    directory = unit / "03_Etsy图片"
    if not directory.is_dir():
        return []
    excluded = re.compile(r"preview|overview|audit|审计|原始|raw|source|版本|archive", re.IGNORECASE)
    result = []
    for path in sorted(directory.glob("*.png")):
        if not re.match(r"^\d{2}[_-]", path.name) or excluded.search(path.name):
            continue
        size = png_size(path)
        if not size:
            continue
        order = len(result) + 1
        image_role = "主图" if order == 1 else f"迁移待复核图位 {order}"
        result.append({
            "order": order, "image_role": image_role,
            "path": path.relative_to(unit).as_posix(), "role": "official", "sha256": sha256(path),
            "width": size[0], "height": size[1],
        })
    return result


def official_designs(unit: Path) -> list[dict[str, object]]:
    excluded = re.compile(r"preview|overview|audit|审计|原始|raw|source|版本|archive", re.IGNORECASE)
    result: list[dict[str, object]] = []
    for directory in sorted(path for path in unit.iterdir() if path.is_dir() and path.name.startswith("02")):
        for path in sorted(directory.rglob("*.png")):
            if excluded.search(path.as_posix()):
                continue
            result.append({
                "order": len(result) + 1, "purpose": "迁移复用候选，需按设计计划复核",
                "path": path.relative_to(unit).as_posix(), "role": "official", "sha256": sha256(path),
            })
    return result


def backup_and_mark(path: Path, root: Path, backup_root: Path, should_mark: bool) -> bool:
    if not should_mark or not path.is_file():
        return False
    text = read_text(path)
    target = backup_root / path.relative_to(root)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)
    if not text.startswith("Migration Status: REWORK"):
        path.write_text(
            "Migration Status: REWORK\n迁移说明：旧合同仅保留为事实来源，必须按 v2 阶段模板返工并重新校验。\n\n" + text,
            encoding="utf-8",
        )
    return True


def atomic_json(path: Path, data: dict[str, object]) -> None:
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def reservation(root: Path, sku: str, unit: Path) -> str:
    state = root / ".product-development"
    state.mkdir(exist_ok=True)
    path = state / "sku-reservations.json"
    with AtomicLock(state / LOCK_DIR):
        data = {"contract_version": CONTRACT, "reservations": []}
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        records = data.setdefault("reservations", [])
        matches = [
            item for item in records
            if isinstance(item, dict) and str(item.get("sku", "")).lower() == sku.lower()
        ]
        if len(matches) > 1:
            raise ValueError(f"SKU 存在重复预留记录：{sku}")
        if matches:
            identifier = str(matches[0].get("reservation_id", ""))
            if not identifier:
                raise ValueError(f"SKU 预留记录缺少 reservation_id：{sku}")
            return identifier
        identifier = str(uuid.uuid4())
        records.append({
            "reservation_id": identifier, "sku": sku, "status": "RESERVED",
            "listing_unit": unit.relative_to(root).as_posix(), "owner": "migration",
            "reserved_at": datetime.now(timezone.utc).isoformat(),
        })
        atomic_json(path, data)
        return identifier


def build_contracts(root: Path, units: list[Path], apply: bool) -> tuple[dict, list[tuple[Path, dict]], list[str]]:
    mode = identify_mode(root, units)
    extension = identify_extension(root)
    notes: list[str] = []
    product_artifacts = {}
    for name, relative in PRODUCT_ARTIFACTS.items():
        path = root / relative
        stage = "PD-01-v2" if name in {"product-analysis", "visual-lock"} else None
        status = status_for(path, name, stage)
        stage_contract = "PD-01-v2" if name in {"product-analysis", "visual-lock"} else "PD-WORKFLOW-v2"
        product_artifacts[name] = entry(path, root, status, stage_contract)
        notes.append(f"- 产品 Artifact `{name}`：{status}，路径 `{relative}`")
    first_sku = next((find_sku(unit) for unit in units if find_sku(unit)), "")
    sku_match = re.fullmatch(r"(.*?)(\d+)", first_sku)
    sku_rule = {
        "prefix": sku_match.group(1) if sku_match else "MIG-",
        "width": len(sku_match.group(2)) if sku_match else 3,
        "starting_number": int(sku_match.group(2)) if sku_match else 1,
    }
    product = {
        "contract_version": CONTRACT, "artifact": "product-contract", "sales_mode": mode,
        "product_family_extension": extension,
        "current_listing_unit": units[0].relative_to(root).as_posix() if units else "",
        "sku": sku_rule, "artifacts": product_artifacts,
    }
    unit_contracts: list[tuple[Path, dict]] = []
    for unit in units:
        sku = find_sku(unit)
        artifact_entries = {}
        for name, (relative, stage) in ARTIFACTS.items():
            path = unit / relative
            status = "SKIPPED" if mode == "DIRECT" and name in {"theme-analysis", "design-manifest"} else status_for(path, name, stage)
            artifact_entries[name] = entry(path, unit, status, stage)
            notes.append(f"- `{unit.relative_to(root).as_posix()}` / `{name}`：{status}")
        images = official_images(unit)
        designs = [] if mode == "DIRECT" else official_designs(unit)
        blockers = []
        if not sku:
            blockers.append("SKU")
        if any(item["status"] in {"PENDING", "REWORK"} for item in artifact_entries.values()):
            blockers.append("存在待返工阶段")
        reservation_id = reservation(root, sku, unit) if apply and sku else ""
        contract = {
            "contract_version": CONTRACT, "artifact": "listing-unit-contract", "sales_mode": mode,
            "product_family_extension": extension, "sku": sku, "sku_reservation_id": reservation_id,
            "listing_readiness": "BLOCKED", "blocking_fields": blockers or ["迁移后需全链路复核"],
            "legacy_directory": bool(mode == "THEME" and sku and not unit.name.startswith(sku)),
            "video": {"status": artifact_entries["video-prompt"]["status"], "reason": ""},
            "artifacts": artifact_entries, "assets": {"design": designs, "images": images},
            "asset_counts": {
                "design_expected": len(designs), "design_accepted": len(designs),
                "images_expected": len(images), "images_accepted": len(images),
            },
            "production_sources": designs[:1], "extensions": {},
        }
        unit_contracts.append((unit, contract))
        notes.append(f"- 正式设计资产：{len(designs)}；正式 Listing 图片：{len(images)}")
    return product, unit_contracts, notes


def main() -> int:
    parser = argparse.ArgumentParser(description="扫描或按需迁移 Etsy 产品开发 v2 合同。")
    parser.add_argument("--product-root", required=True, type=Path)
    parser.add_argument("--listing-unit", action="append", type=Path, default=[])
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--scan", action="store_true", help="只生成中文迁移报告（默认）")
    action.add_argument("--apply", action="store_true", help="备份旧 Markdown 并生成 v2 机器合同")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    root = args.product_root.resolve()
    if not root.is_dir():
        print(f"MIGRATION_INVALID\nError: 产品根目录不存在：{root}")
        return 1
    units = discover_units(root, args.listing_unit)
    try:
        for unit in units:
            unit.relative_to(root)
    except ValueError:
        print("MIGRATION_INVALID\nError: Listing 单元必须位于产品根目录内")
        return 1
    product, unit_contracts, notes = build_contracts(root, units, args.apply)
    modified = 0
    backup_root = root / "migration_backups" / datetime.now().strftime("%Y%m%d_%H%M%S")
    if args.apply:
        markdowns: list[tuple[Path, bool]] = []
        for name, relative in PRODUCT_ARTIFACTS.items():
            markdowns.append((root / relative, product["artifacts"][name]["status"] == "REWORK"))
        for unit, contract in unit_contracts:
            for name, (relative, _stage) in ARTIFACTS.items():
                markdowns.append((unit / relative, contract["artifacts"][name]["status"] == "REWORK"))
        for path, should_mark in markdowns:
            if backup_and_mark(path, root, backup_root, should_mark):
                modified += 1
        # Recalculate hashes after migration notes are written.
        product, unit_contracts, notes = build_contracts(root, units, False)
        for unit, contract in unit_contracts:
            sku = str(contract.get("sku", ""))
            contract["sku_reservation_id"] = reservation(root, sku, unit) if sku else ""
            atomic_json(unit / "listing_unit_contract.json", contract)
        atomic_json(root / "product_contract.json", product)
    report = args.report or (root / "产品开发合同迁移报告.md")
    if not report.is_absolute():
        report = root / report
    report.write_text(
        "# Etsy 产品开发合同迁移报告\n\n"
        f"- 执行模式：{'APPLY' if args.apply else 'SCAN'}\n"
        f"- 目标合同：`{CONTRACT}`\n"
        f"- 产品根目录：`{root}`\n"
        f"- Listing 单元数量：{len(units)}\n"
        f"- 已备份并标记的 Markdown：{modified}\n"
        "- 说明：旧合同、缺少正式资产角色或未通过结构校验的阶段均标记为 `REWORK`；未复制图片或设计大文件。\n\n"
        "## 扫描结果\n\n" + "\n".join(notes) + "\n",
        encoding="utf-8",
    )
    print("MIGRATION_APPLIED" if args.apply else "MIGRATION_SCAN_COMPLETE")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
