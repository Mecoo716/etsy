#!/usr/bin/env python3
"""Validate a complete PD-07-v2 manual handoff from exact machine-contract paths."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


MARKER = "Product Development Contract: 2026-08-03-v2"
CONTRACT_VERSION = "2026-08-03-v2"
LISTING_COPY_CONTRACT = "2026-08-04-v5"
READINESS = {"READY", "NEEDS_CONFIRMATION", "BLOCKED"}
FIELD_STATUSES = {"已确认", "条件不适用", "待人工确认"}
PLACEHOLDER = re.compile(r"(?i)\b(?:tbd|todo|placeholder|xxx+)\b|待填写|示例占位|稍后补充")
HAN = re.compile(r"[\u3400-\u9fff]")


def read_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"JSON 根节点不是对象：{path}")
    return data


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve(base: Path, value: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        raise ValueError(f"机器合同路径必须是相对路径：{value}")
    path = (base / candidate).resolve()
    path.relative_to(base.resolve())
    return path


def field(text: str, name: str) -> str:
    match = re.search(rf"(?m)^{re.escape(name)}:\s*(.*?)\s*$", text)
    return match.group(1).strip() if match else ""


def bullet(block: str, name: str) -> str:
    match = re.search(rf"(?m)^-\s*{re.escape(name)}[：:]\s*(.*?)\s*$", block)
    return match.group(1).strip().strip("`") if match else ""


def section(text: str, heading: str, level: int = 2) -> str:
    marks = "#" * level
    match = re.search(rf"(?ms)^{marks}\s+{re.escape(heading)}.*?\r?\n(.*?)(?=^{marks}\s+|\Z)", text)
    return match.group(1).strip() if match else ""


def rows(block: str) -> list[list[str]]:
    result: list[list[str]] = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", cell or "-") for cell in cells):
            continue
        result.append(cells)
    return result


def declared_path(
    base: Path,
    entry: object,
    label: str,
    errors: list[str],
    *,
    stage_contract: str | None = None,
    require_passed: bool = False,
) -> Path | None:
    if not isinstance(entry, dict):
        errors.append(f"缺少 {label} 机器合同项")
        return None
    if stage_contract and entry.get("stage_contract") != stage_contract:
        errors.append(f"{label} 阶段合同不一致")
    if require_passed and entry.get("status") != "PASSED":
        errors.append(f"{label} 状态不是 PASSED")
    value = entry.get("path")
    digest = str(entry.get("sha256", "")).lower()
    if not isinstance(value, str) or not value:
        errors.append(f"{label} 缺少路径")
        return None
    try:
        path = resolve(base, value)
    except (ValueError, OSError) as exc:
        errors.append(f"{label} 路径无效：{exc}")
        return None
    if not path.is_file():
        errors.append(f"{label} 不存在：{value}")
        return None
    if not re.fullmatch(r"[0-9a-f]{64}", digest) or sha256(path) != digest:
        errors.append(f"{label} SHA256 不一致：{value}")
        return None
    return path


def validate(product_root: Path, listing_unit: Path) -> list[str]:
    errors: list[str] = []
    try:
        listing_unit.relative_to(product_root)
    except ValueError:
        return ["Listing 单元必须位于产品根目录内"]
    try:
        product = read_json(product_root / "product_contract.json")
        unit = read_json(listing_unit / "listing_unit_contract.json")
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        return [f"机器合同读取失败：{exc}"]
    if product.get("contract_version") != CONTRACT_VERSION or product.get("artifact") != "product-contract":
        errors.append("product_contract.json 合同或 artifact 无效")
    if unit.get("contract_version") != CONTRACT_VERSION or unit.get("artifact") != "listing-unit-contract":
        errors.append("listing_unit_contract.json 合同或 artifact 无效")
    if product.get("sales_mode") != unit.get("sales_mode") or product.get("product_family_extension") != unit.get("product_family_extension"):
        errors.append("产品合同与 Listing 单元的销售模式或产品族不一致")
    artifacts = unit.get("artifacts", {})
    manual_path = declared_path(listing_unit, artifacts.get("manual-handoff") if isinstance(artifacts, dict) else None, "manual-handoff", errors, stage_contract="PD-07-v2", require_passed=True)
    manifest_path = declared_path(listing_unit, artifacts.get("listing-manifest") if isinstance(artifacts, dict) else None, "listing-manifest", errors, stage_contract="PD-07-v2", require_passed=True)
    copy_path = declared_path(listing_unit, artifacts.get("listing-copy") if isinstance(artifacts, dict) else None, "listing-copy", errors, stage_contract="PD-05-v2", require_passed=True)
    if not manual_path or not manifest_path or not copy_path:
        return errors
    manual = manual_path.read_text(encoding="utf-8-sig")
    manifest = manifest_path.read_text(encoding="utf-8-sig")
    copy = copy_path.read_text(encoding="utf-8-sig")
    if f"Listing Copy Contract: {LISTING_COPY_CONTRACT}" not in copy:
        errors.append("Listing 文案不是 v5 合同")
    if field(manual, "Source Listing Copy Contract") != LISTING_COPY_CONTRACT:
        errors.append("人工上架表未声明 v5 文案来源合同")
    if re.search(r"(?im)^\|\s*Personalization\s*\||personalization_is_required|personalization_char_count_max|personalization_instructions", manual):
        errors.append("人工上架表不得保留旧 Personalization 字段")
    for name, text, artifact in (("人工上架表", manual, "manual-handoff"), ("Listing manifest", manifest, "listing-manifest")):
        for marker in (MARKER, f"Artifact: {artifact}", "Stage Contract: PD-07-v2", "Stage Status: PASSED"):
            if marker not in text:
                errors.append(f"{name} 缺少标识：{marker}")
    sku = str(unit.get("sku", ""))
    for name, text in (("人工上架表", manual), ("Listing manifest", manifest)):
        if field(text, "SKU").strip("`") != sku:
            errors.append(f"{name} SKU 与机器合同不一致")
    readiness = str(unit.get("listing_readiness", ""))
    blockers = unit.get("blocking_fields", [])
    if readiness not in READINESS:
        errors.append("机器合同 Listing Readiness 无效")
    if not isinstance(blockers, list):
        errors.append("机器合同 blocking_fields 必须是数组")
        blockers = []
    if readiness == "READY" and blockers:
        errors.append("机器合同 READY 状态仍有阻塞项")
    if readiness != "READY" and not blockers:
        errors.append("机器合同非 READY 状态未列阻塞项")
    blocker_text = ", ".join(str(item) for item in blockers) if isinstance(blockers, list) else ""
    for name, text in (("人工上架表", manual), ("Listing manifest", manifest)):
        if field(text, "Listing Readiness") != readiness:
            errors.append(f"{name} Listing Readiness 与机器合同不一致")
        declared = field(text, "Blocking Fields")
        if readiness == "READY" and declared.upper() != "NONE":
            errors.append(f"{name} READY 状态仍有阻塞项")
        if readiness != "READY" and (not declared or declared.upper() == "NONE"):
            errors.append(f"{name} 非 READY 状态未列阻塞项")
        if blocker_text and not all(str(item).lower() in declared.lower() for item in blockers):
            errors.append(f"{name} 未同步全部机器阻塞项")
    if field(copy, "Listing Readiness") != readiness:
        errors.append("Listing 文案 readiness 与机器合同不一致")
    copy_blockers = field(copy, "Blocking Fields")
    if readiness == "READY" and copy_blockers.upper() != "NONE":
        errors.append("Listing 文案 READY 状态仍有阻塞项")
    if readiness != "READY" and not all(str(item).lower() in copy_blockers.lower() for item in blockers):
        errors.append("Listing 文案未同步全部机器阻塞项")

    reservation_id = str(unit.get("sku_reservation_id", ""))
    reservation_path = product_root / ".product-development" / "sku-reservations.json"
    if not reservation_id or not reservation_path.is_file():
        errors.append("缺少 SKU 预留记录；PD-07 禁止现场重新分配 SKU")
    else:
        try:
            records = read_json(reservation_path).get("reservations", [])
            matched = [item for item in records if isinstance(item, dict) and item.get("reservation_id") == reservation_id]
            if len(matched) != 1 or matched[0].get("sku") != sku or matched[0].get("status") not in {"RESERVED", "COMMITTED"}:
                errors.append("SKU 预留记录与 Listing 单元不一致")
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"SKU 预留记录无效：{exc}")

    image_entries = unit.get("assets", {}).get("images", []) if isinstance(unit.get("assets"), dict) else []
    official = [item for item in image_entries if isinstance(item, dict) and item.get("role") == "official"]
    if not official:
        errors.append("机器合同没有正式 Listing 图片")
    if [item.get("order") for item in official] != list(range(1, len(official) + 1)):
        errors.append("正式图片 order 必须从 1 连续递增")
    counts = unit.get("asset_counts", {})
    if not isinstance(counts, dict) or counts.get("images_expected") != len(official) or counts.get("images_accepted") != len(official):
        errors.append("asset_counts 图片数量与正式图片不一致")
    for index, entry in enumerate(official, 1):
        declared_path(listing_unit, entry, f"正式图片 #{index}", errors)
        if not str(entry.get("image_role", "")).strip():
            errors.append(f"正式图片 #{index} 缺少 image_role")
    image_table = rows(section(manual, "图片上传顺序"))
    image_rows = [row for row in image_table if row and row[0].isdigit()]
    if len(image_rows) != len(official):
        errors.append("人工上架表图片行数与正式图片数量不一致")
    for index, entry in enumerate(official, 1):
        if index > len(image_rows):
            break
        row = image_rows[index - 1]
        if len(row) < 5 or row[0] != str(entry.get("order")) or row[1] != str(entry.get("path")) or row[2] != str(entry.get("image_role")) or row[3].lower() != str(entry.get("sha256", "")).lower() or row[4] != "已确认":
            errors.append(f"人工上架表第 {index} 张图片顺序、路径、SHA256 或状态不一致")

    manifest_image_rows = [row for row in rows(section(manifest, "正式图片顺序")) if row and row[0].isdigit()]
    if len(manifest_image_rows) != len(official):
        errors.append("Listing manifest 正式图片行数与机器合同不一致")
    for index, entry in enumerate(official, 1):
        if index > len(manifest_image_rows):
            break
        row = manifest_image_rows[index - 1]
        if len(row) < 4 or row[0] != str(entry.get("order")) or row[1] != str(entry.get("path")) or row[2] != str(entry.get("image_role")) or row[3].lower() != str(entry.get("sha256", "")).lower():
            errors.append(f"Listing manifest 第 {index} 张正式图片不一致")

    manifest_artifact_rows = {
        row[0]: row for row in rows(section(manifest, "Artifact 与 SHA256"))
        if row and row[0] != "Artifact"
    }
    for name in ("image-manifest", "listing-copy", "manual-handoff"):
        entry = artifacts.get(name) if isinstance(artifacts, dict) else None
        row = manifest_artifact_rows.get(name)
        if not isinstance(entry, dict) or not row or len(row) < 4:
            errors.append(f"Listing manifest 缺少 Artifact 追溯行：{name}")
            continue
        if row[1] != str(entry.get("path")) or row[2].lower() != str(entry.get("sha256", "")).lower() or row[3] != str(entry.get("status")):
            errors.append(f"Listing manifest Artifact 追溯不一致：{name}")
    video_entry = artifacts.get("video-prompt") if isinstance(artifacts, dict) else None
    video_row = manifest_artifact_rows.get("video-prompt")
    if not isinstance(video_entry, dict) or not video_row or len(video_row) < 4:
        errors.append("Listing manifest 缺少 video-prompt 状态行")
    elif video_row[3] != str(video_entry.get("status")):
        errors.append("Listing manifest video-prompt 状态不一致")

    title = bullet(section(copy, "Etsy Title"), "English Title")
    title_zh = bullet(section(copy, "Etsy Title"), "Chinese Translation")
    manual_title = section(manual, "Etsy Title")
    if not title or bullet(manual_title, "English Title") != title or bullet(manual_title, "Chinese Translation") != title_zh:
        errors.append("人工上架表 Title 中英值与文案不一致")
    description = section(copy, "Description / 商品描述")
    manual_description = section(manual, "Description")
    for part in ("Hook", "Identity", "Value", "Specs", "CTA"):
        english = section(description, f"{part} - English", 3)
        chinese = section(description, f"{part} - Chinese Translation", 3)
        if not english or section(manual_description, f"{part} - English", 3) != english or section(manual_description, f"{part} - Chinese Translation", 3) != chinese:
            errors.append(f"人工上架表 Description {part} 中英值与文案不一致")
    copy_tags = [row[1] for row in rows(section(copy, "13 Etsy Tags")) if row and re.fullmatch(r"(?:[1-9]|1[0-3])", row[0]) and len(row) > 1]
    handoff_tags = [row[1] for row in rows(section(manual, "13 Etsy Tags")) if row and re.fullmatch(r"(?:[1-9]|1[0-3])", row[0]) and len(row) > 1]
    copy_tag_rows = [row for row in rows(section(copy, "13 Etsy Tags")) if row and re.fullmatch(r"(?:[1-9]|1[0-3])", row[0])]
    handoff_tag_rows = [row for row in rows(section(manual, "13 Etsy Tags")) if row and re.fullmatch(r"(?:[1-9]|1[0-3])", row[0])]
    if copy_tags != handoff_tags or len(handoff_tags) != 13 or any(len(a) < 3 or len(b) < 3 or a[2] != b[2] for a, b in zip(copy_tag_rows, handoff_tag_rows)):
        errors.append("人工上架表 13 Tags 与文案不一致")
    for structured_section in (
        "Variations / 变体", "Custom Options / 定制选项",
        "Category Attributes / 类目属性", "Compliance and Customs / 合规与海关",
    ):
        source = section(copy, structured_section)
        target = section(manual, structured_section)
        if not source or target != source:
            errors.append(f"人工上架表结构化章节与 v5 文案不一致：{structured_section}")

    backend_block = section(manual, "Etsy 七页签人工字段")
    if len(re.findall(r"(?m)^###\s+[1-7]\.\s+", backend_block)) != 7:
        errors.append("人工上架表必须包含七个 Etsy 后台页签")
    backend_rows = rows(backend_block)
    mapping = {row[0]: row for row in backend_rows if row and row[0] != "Backend Field"}
    required = (
        "Listing photos", "Listing image alt text", "Listing video prompt", "Listing video file",
        "Category / taxonomy name", "Taxonomy ID", "Item type", "Title", "Description",
        "Materials", "Styles", "Digital files", "Variations",
        "Custom options / personalization_questions", "Attributes", "Tags", "Price + currency",
        "Quantity", "SKU", "Processing profile name / time",
        "Processing profile ID / readiness_state_id", "Shipping profile name", "Shipping profile ID",
        "Return policy name", "Return policy ID", "Weight + dimensions", "Customs information",
        "GPSR information", "Who made it?", "What is it? / Is supply", "When was it made?",
        "Production partners", "Production partner IDs", "Production method", "Tools used",
        "Renewal option", "Shop section", "Shop section ID", "Feature this listing",
        "Is taxable", "Is customizable",
    )
    mandatory = {
        "Listing photos", "Category / taxonomy name", "Taxonomy ID", "Item type", "Title", "Description",
        "Price + currency", "Quantity", "SKU", "Who made it?", "What is it? / Is supply",
        "When was it made?", "Shipping profile name", "Shipping profile ID",
        "Processing profile name / time", "Processing profile ID / readiness_state_id", "Renewal option",
    }
    for name in required:
        row = mapping.get(name)
        if not row or len(row) < 5 or not row[1] or not row[2] or not HAN.search(row[2]) or PLACEHOLDER.search(" ".join(row)):
            errors.append(f"人工上架字段为空、缺中文或含占位符：{name}")
            continue
        if row[3] not in FIELD_STATUSES:
            errors.append(f"人工上架字段状态无效：{name}")
            continue
        if name in mandatory and row[3] == "条件不适用":
            errors.append(f"人工上架硬性字段不能标记为不适用：{name}")
        if name == "SKU" and row[1] != sku:
            errors.append("人工上架字段 SKU 与机器合同不一致")
        if row[3] == "待人工确认" and readiness == "READY":
            errors.append(f"字段 {name} 待确认但 Listing Readiness 为 READY")
        if row[3] == "待人工确认" and name.lower() not in blocker_text.lower():
            errors.append(f"待确认字段未写入机器阻塞清单：{name}")

    copy_backend = rows(section(copy, "Etsy Backend Field Responsibility Map / Etsy 后台字段责任映射"))
    copy_mapping = {row[0]: row for row in copy_backend if row and row[0] != "Backend Field"}
    for name in required:
        source_row = copy_mapping.get(name)
        target_row = mapping.get(name)
        if source_row and target_row and len(source_row) >= 4 and len(target_row) >= 3:
            if source_row[2] != target_row[1] or source_row[3] != target_row[2]:
                errors.append(f"人工上架字段与 Listing 文案不一致：{name}")

    sources = unit.get("production_sources")
    if not isinstance(sources, list) or not sources:
        errors.append("listing_unit_contract.json 缺少 production_sources")
    else:
        for index, entry in enumerate(sources, 1):
            declared_path(listing_unit, entry, f"生产源文件 #{index}", errors)

    product_artifacts = product.get("artifacts", {})
    for artifact_name in ("project-status", "production-index"):
        entry = product_artifacts.get(artifact_name) if isinstance(product_artifacts, dict) else None
        path = declared_path(product_root, entry, artifact_name, errors, stage_contract="PD-WORKFLOW-v2", require_passed=True)
        if path and not re.search(rf"(?<![A-Za-z0-9_-])`?{re.escape(sku)}`?(?![A-Za-z0-9_-])", path.read_text(encoding="utf-8-sig"), re.IGNORECASE):
            errors.append(f"{artifact_name} 未同步 SKU")
    return list(dict.fromkeys(errors))


def main() -> int:
    parser = argparse.ArgumentParser(description="校验 Etsy PD-07-v2 人工上架交接。")
    parser.add_argument("--product-root", required=True, type=Path)
    parser.add_argument("--listing-unit", required=True, type=Path)
    args = parser.parse_args()
    errors = validate(args.product_root.resolve(), args.listing_unit.resolve())
    if errors:
        print("HANDOFF_INVALID")
        for error in errors:
            print(f"Error: {error}")
        return 1
    print("HANDOFF_VALID")
    return 0


if __name__ == "__main__":
    sys.exit(main())
