#!/usr/bin/env python3
"""Deterministically validate the Etsy listing-copy v5 Markdown contract."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path


REQUIRED_MARKERS = (
    "Product Development Contract: 2026-08-03-v2",
    "Artifact: listing-copy",
    "Stage Contract: PD-05-v2",
    "Stage Status: PASSED",
    "Listing Copy Contract: 2026-08-04-v5",
)
READINESS = {"READY", "NEEDS_CONFIRMATION", "BLOCKED"}
FIELD_STATUSES = {"已确认", "条件不适用", "待人工确认"}
YES_NO = {"Yes", "No"}
QUESTION_TYPES = {"text_input", "dropdown", "unlabeled_upload", "labeled_upload"}
PLACEHOLDER = re.compile(r"(?i)\b(?:tbd|todo|placeholder|lorem ipsum|xxx+)\b|待填写|示例占位|稍后补充")
HAN = re.compile(r"[\u3400-\u9fff]")


def policy_limits() -> tuple[int, int, int]:
    path = Path(__file__).resolve().parents[2] / "etsy-product-developer" / "references" / "etsy_policy.json"
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    physical = data["physical_listing"]
    return int(physical["max_title_characters"]), int(physical["max_tags"]), int(physical["max_tag_characters"])


def field(text: str, name: str) -> str:
    match = re.search(rf"(?m)^{re.escape(name)}:\s*(.*?)\s*$", text)
    return match.group(1).strip() if match else ""


def bullet(block: str, name: str) -> str:
    match = re.search(rf"(?m)^-\s*{re.escape(name)}[：:]\s*(.*?)\s*$", block)
    return match.group(1).strip().strip("`") if match else ""


def section(text: str, heading: str, level: int = 2) -> str:
    marks = "#" * level
    match = re.search(
        rf"(?ms)^{marks}\s+{re.escape(heading)}.*?\r?\n(.*?)(?=^{'#' * level}\s+|\Z)", text
    )
    return match.group(1).strip() if match else ""


def table_rows(block: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        if not cells or all(re.fullmatch(r":?-+:?", cell or "-") for cell in cells):
            continue
        rows.append(cells)
    return rows


def meaningful(value: str) -> bool:
    return bool(value and not PLACEHOLDER.search(value))


def number_tokens(value: str) -> Counter[str]:
    # Keep numbers attached to units or SKU prefixes (for example 15mm and SKU-001).
    return Counter(re.findall(r"(?<!\d)\d+(?:\.\d+)?(?!\d)", value.replace(",", "")))


UNIT_PATTERNS = {
    "inch": r"(?i)(?<=\d)\s*in\b|\b(?:inch|inches)\b|英寸",
    "cm": r"(?i)(?<![a-z])cm\b|厘米",
    "mm": r"(?i)(?<![a-z])mm\b|毫米",
    "oz": r"(?i)(?<![a-z])oz\b|盎司",
    "lb": r"(?i)(?<![a-z])(?:lb|lbs|pound|pounds)\b|磅",
    "kg": r"(?i)(?<![a-z])kg\b|千克|公斤",
    "g": r"(?i)(?<![a-z])g\b|克",
    "day": r"(?i)\b(?:day|days)\b|天",
    "hour": r"(?i)\b(?:hour|hours)\b|小时",
    "piece": r"(?i)\b(?:piece|pieces|pc|pcs)\b|件|个",
    "set": r"(?i)\b(?:set|sets)\b|套",
    "pack": r"(?i)\b(?:pack|packs)\b|包",
}


def units(value: str) -> set[str]:
    return {name for name, pattern in UNIT_PATTERNS.items() if re.search(pattern, value)}


def bilingual_pair(
    errors: list[str],
    label: str,
    english: str,
    chinese: str,
    *,
    allow_han_english: bool = False,
    check_numeric: bool = True,
) -> None:
    if not meaningful(english):
        errors.append(f"{label} 英文值为空或含占位符")
        return
    if not allow_han_english and HAN.search(english):
        errors.append(f"{label} 英文值含中文")
    if not meaningful(chinese) or not HAN.search(chinese):
        errors.append(f"{label} 缺少有效中文翻译")
        return
    if check_numeric and number_tokens(english) != number_tokens(chinese):
        errors.append(f"{label} 中英文数字不一致")
    english_units = units(english) if check_numeric else set()
    if english_units and not english_units.issubset(units(chinese)):
        errors.append(f"{label} 中英文单位不一致")


def normalized_tag(value: str) -> str:
    words = re.sub(r"[^a-z0-9 ]+", " ", value.lower()).split()
    normalized = [word[:-1] if len(word) > 3 and word.endswith("s") else word for word in words]
    return " ".join(normalized)


def separated_values(value: str) -> list[str]:
    return [item.strip() for item in value.split(";") if item.strip()]


def numeric(value: str) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def pending(value: str) -> bool:
    return "pending manual confirmation" in value.lower() or "待人工确认" in value


def validate_variations(text: str, sku: str, readiness: str, blockers: str, errors: list[str]) -> None:
    block = section(text, "Variations / 变体")
    status = bullet(block, "Variation Status")
    status_zh = bullet(block, "Variation Status Chinese")
    bilingual_pair(errors, "Variation Status", status, status_zh, check_numeric=False)
    if status not in {"Not available", "Enabled", "Pending manual confirmation"}:
        errors.append("Variation Status 无效")

    count_text = bullet(block, "Supported Axis Count")
    if not count_text.isdigit() or int(count_text) not in {0, 1, 2, 3}:
        errors.append("Supported Axis Count 必须为 0、1、2 或 3")
        axis_count = -1
    else:
        axis_count = int(count_text)
    third_capability = bullet(block, "Third Variation Capability")
    if third_capability not in {"Not applicable", "Confirmed", "Pending manual confirmation"}:
        errors.append("Third Variation Capability 无效")

    axis_rows = [
        row for row in table_rows(section(block, "Variation Axes / 变体轴", 3))
        if row and row[0] != "Axis"
    ]
    offering_rows = [
        row for row in table_rows(section(block, "Variant Offerings / 变体组合", 3))
        if row and row[0] != "Parent SKU"
    ]
    if status == "Not available":
        if axis_count != 0 or axis_rows or offering_rows:
            errors.append("不提供变体时轴数量必须为 0 且结构化表必须为空")
        return
    if status == "Pending manual confirmation":
        if readiness == "READY" or "variation" not in blockers.lower():
            errors.append("待确认变体必须进入 Blocking Fields 且不能标记 READY")
        return
    if axis_count < 1 or len(axis_rows) != axis_count:
        errors.append("已启用变体时变体轴行数必须等于 Supported Axis Count")
    if axis_count == 3 and third_capability != "Confirmed":
        errors.append("三轴变体必须明确 Third Variation Capability: Confirmed")
    if axis_count <= 2 and third_capability == "Confirmed":
        errors.append("两轴以内不应声明已启用三轴能力")

    axis_values: dict[int, set[str]] = {}
    axis_numbers: list[int] = []
    for row in axis_rows:
        if len(row) < 13:
            errors.append("变体轴行列数不足")
            continue
        if not row[0].isdigit():
            errors.append("变体轴序号必须为数字")
            continue
        axis_number = int(row[0])
        axis_numbers.append(axis_number)
        if not re.fullmatch(r"\d+", row[1]) and not pending(row[1]):
            errors.append(f"变体轴 {axis_number} Property ID 无效")
        bilingual_pair(errors, f"变体轴 {axis_number} 名称", row[2], row[3], check_numeric=False)
        if row[4] and row[4].lower() not in {"none", "not applicable"} and not re.fullmatch(r"\d+", row[4]) and not pending(row[4]):
            errors.append(f"变体轴 {axis_number} Scale ID 无效")
        english_values = separated_values(row[5])
        chinese_values = separated_values(row[6])
        if not english_values or len(english_values) != len(chinese_values):
            errors.append(f"变体轴 {axis_number} 中英文选项数量不一致")
        if len({value.lower() for value in english_values}) != len(english_values):
            errors.append(f"变体轴 {axis_number} 英文选项重复")
        for index, (english, chinese) in enumerate(zip(english_values, chinese_values), 1):
            bilingual_pair(errors, f"变体轴 {axis_number} 选项 {index}", english, chinese)
        for value, label in zip(row[7:12], ("Link Photos", "Varies Price", "Varies Quantity", "Varies SKU", "Varies Processing")):
            if value not in YES_NO:
                errors.append(f"变体轴 {axis_number} {label} 必须为 Yes 或 No")
        if not meaningful(row[12]):
            errors.append(f"变体轴 {axis_number} 缺少状态或事实来源")
        axis_values[axis_number] = set(english_values)
    if sorted(axis_numbers) != list(range(1, axis_count + 1)):
        errors.append("变体轴序号必须从 1 连续递增且不重复")
    if not offering_rows:
        errors.append("已启用变体时至少需要一个可销售组合")
    child_skus: list[str] = []
    for index, row in enumerate(offering_rows, 1):
        if len(row) < 12:
            errors.append(f"变体组合 {index} 行列数不足")
            continue
        if row[0] != sku:
            errors.append(f"变体组合 {index} Parent SKU 与合同 SKU 不一致")
        if not meaningful(row[1]) or row[1] == sku:
            errors.append(f"变体组合 {index} Child SKU 无效")
        child_skus.append(row[1].lower())
        for axis_number in range(1, axis_count + 1):
            if row[1 + axis_number] not in axis_values.get(axis_number, set()):
                errors.append(f"变体组合 {index} 的轴 {axis_number} 值不在轴选项中")
        if axis_count < 3 and row[4]:
            errors.append(f"变体组合 {index} 不应填写未启用的轴值")
        price = numeric(row[5])
        quantity = numeric(row[6])
        if readiness == "READY" and (price is None or price < 0):
            errors.append(f"变体组合 {index} READY 状态下价格必须为非负数值")
        if readiness == "READY" and (quantity is None or quantity < 0 or not quantity.is_integer()):
            errors.append(f"变体组合 {index} READY 状态下数量必须为非负整数")
        if not meaningful(row[7]) or not meaningful(row[8]):
            errors.append(f"变体组合 {index} 缺少处理模板或 Readiness State ID")
        if row[9] not in YES_NO:
            errors.append(f"变体组合 {index} Enabled 必须为 Yes 或 No")
        if row[10] and not row[10].isdigit():
            errors.append(f"变体组合 {index} Image Index 必须为空或正整数")
        if not meaningful(row[11]):
            errors.append(f"变体组合 {index} 缺少状态或事实来源")
    if len(set(child_skus)) != len(child_skus):
        errors.append("变体组合 Child SKU 重复")


def validate_custom_options(text: str, readiness: str, blockers: str, errors: list[str]) -> None:
    block = section(text, "Custom Options / 定制选项")
    status = bullet(block, "Custom Options Status")
    status_zh = bullet(block, "Custom Options Status Chinese")
    bilingual_pair(errors, "Custom Options Status", status, status_zh, check_numeric=False)
    if status not in {"Not available", "Enabled", "Pending manual confirmation"}:
        errors.append("Custom Options Status 无效")
    option_rows = [
        row for row in table_rows(block)
        if row and row[0] != "Sequence" and row[0].isdigit()
    ]
    if status == "Not available":
        if option_rows:
            errors.append("不支持定制选项时定制选项表必须为空")
        return
    if status == "Pending manual confirmation":
        if readiness == "READY" or not any(key in blockers.lower() for key in ("custom option", "personalization_questions")):
            errors.append("待确认 Custom options 必须进入 Blocking Fields 且不能标记 READY")
        return
    if not 1 <= len(option_rows) <= 5:
        errors.append("已启用 Custom options 时必须有 1 至 5 项")
    sequences = [int(row[0]) for row in option_rows]
    if sorted(sequences) != list(range(1, len(option_rows) + 1)):
        errors.append("Custom options 序号必须从 1 连续递增且不重复")
    upload_count = 0
    for row in option_rows:
        if len(row) < 14:
            errors.append("Custom option 行列数不足")
            continue
        sequence, question_id, question_type = row[0], row[1], row[2]
        if question_id and not re.fullmatch(r"\d+", question_id) and not pending(question_id):
            errors.append(f"Custom option {sequence} Question ID 无效")
        if question_type not in QUESTION_TYPES:
            errors.append(f"Custom option {sequence} Question Type 无效")
            continue
        bilingual_pair(errors, f"Custom option {sequence} 标题", row[3], row[4], check_numeric=False)
        if not 1 <= len(row[3]) <= 45:
            errors.append(f"Custom option {sequence} 标题必须为 1 至 45 字符")
        if row[5] not in YES_NO:
            errors.append(f"Custom option {sequence} Required 必须为 Yes 或 No")
        instructions_en, instructions_zh = row[6], row[7]
        if instructions_en or instructions_zh:
            bilingual_pair(errors, f"Custom option {sequence} Instructions", instructions_en, instructions_zh)
        if len(instructions_en) > 120:
            errors.append(f"Custom option {sequence} Instructions 超过 120 字符")
        max_characters = numeric(row[8]) if row[8] else None
        max_files = numeric(row[9]) if row[9] else None
        english_values = separated_values(row[10])
        chinese_values = separated_values(row[11])
        addon = numeric(row[12]) if row[12] else None
        if english_values or chinese_values:
            if len(english_values) != len(chinese_values):
                errors.append(f"Custom option {sequence} 中英文选项或标签数量不一致")
            if len({value.lower() for value in english_values}) != len(english_values):
                errors.append(f"Custom option {sequence} 英文选项或标签重复")
            for index, (english, chinese) in enumerate(zip(english_values, chinese_values), 1):
                bilingual_pair(errors, f"Custom option {sequence} 值 {index}", english, chinese)
        if question_type == "text_input":
            if max_characters is None or not max_characters.is_integer() or not 1 <= max_characters <= 1024:
                errors.append(f"Custom option {sequence} text_input 的 Max Characters 必须为 1 至 1024")
            if max_files is not None or english_values:
                errors.append(f"Custom option {sequence} text_input 不得填写文件数或选项")
        elif question_type == "dropdown":
            if instructions_en or instructions_zh:
                errors.append(f"Custom option {sequence} dropdown 的 Instructions 必须为空")
            if max_characters is not None or max_files is not None or addon is not None:
                errors.append(f"Custom option {sequence} dropdown 不得填写字符数、文件数或加价")
            if not 1 <= len(english_values) <= 30 or any(not 1 <= len(value) <= 20 for value in english_values):
                errors.append(f"Custom option {sequence} dropdown 必须有 1 至 30 个、每个 1 至 20 字符的英文选项")
        else:
            upload_count += 1
            if max_files is None or not max_files.is_integer() or not 1 <= max_files <= 10:
                errors.append(f"Custom option {sequence} 上传文件数必须为 1 至 10")
            if max_characters is not None or addon is not None:
                errors.append(f"Custom option {sequence} 上传类型不得填写字符数或加价")
            if question_type == "unlabeled_upload" and english_values:
                errors.append(f"Custom option {sequence} unlabeled_upload 不得填写上传标签")
            if question_type == "labeled_upload":
                if max_files is None or max_files < 2 or len(english_values) != int(max_files):
                    errors.append(f"Custom option {sequence} labeled_upload 标签数必须等于 Max Files 且至少为 2")
                if any(not 1 <= len(value) <= 45 for value in english_values):
                    errors.append(f"Custom option {sequence} labeled_upload 标签必须为 1 至 45 字符")
        if addon is not None and (question_type != "text_input" or row[5] != "No" or not 0.20 <= addon <= 500.00):
            errors.append(f"Custom option {sequence} Add-on Price 只允许非必填 text_input 且范围为 0.20 至 500.00")
        if not meaningful(row[13]):
            errors.append(f"Custom option {sequence} 缺少状态或事实来源")
    if upload_count > 1:
        errors.append("每个 Listing 最多允许一个上传问题")


def validate_category_attributes(text: str, errors: list[str]) -> int:
    attribute_rows = [
        row for row in table_rows(section(text, "Category Attributes / 类目属性"))
        if row and row[0] != "Property ID"
    ]
    for index, row in enumerate(attribute_rows, 1):
        if len(row) < 9:
            errors.append(f"类目属性 {index} 行列数不足")
            continue
        if not re.fullmatch(r"\d+", row[0]) and not pending(row[0]):
            errors.append(f"类目属性 {index} Property ID 无效")
        bilingual_pair(errors, f"类目属性 {index} 名称", row[1], row[2], check_numeric=False)
        if row[3] and row[3].lower() not in {"none", "not applicable"} and not re.fullmatch(r"\d+", row[3]) and not pending(row[3]):
            errors.append(f"类目属性 {index} Scale ID 无效")
        bilingual_pair(errors, f"类目属性 {index} 值", row[5], row[6])
        if row[7] not in YES_NO:
            errors.append(f"类目属性 {index} Used as Variation 必须为 Yes 或 No")
        if not meaningful(row[8]):
            errors.append(f"类目属性 {index} 缺少状态或事实来源")
    return len(attribute_rows)


def validate_compliance(text: str, readiness: str, blockers: str, errors: list[str]) -> None:
    expected = (
        "Country of origin", "HS / tariff code", "Customs description", "GPSR applicability",
        "GPSR manufacturer", "GPSR responsible person", "GPSR safety information",
    )
    data = [row for row in table_rows(section(text, "Compliance and Customs / 合规与海关")) if row and row[0] != "Field"]
    counts = Counter(row[0] for row in data)
    mapping = {row[0]: row for row in data}
    for name in expected:
        if counts[name] != 1:
            errors.append(f"合规与海关字段必须恰好出现一次：{name}")
        row = mapping.get(name)
        if not row or len(row) < 4:
            continue
        bilingual_pair(errors, f"合规与海关 {name}", row[1], row[2])
        if not meaningful(row[3]):
            errors.append(f"合规与海关 {name} 缺少状态或事实来源")
        if (pending(row[1]) or "待人工确认" in row[3]) and readiness == "READY":
            errors.append(f"合规与海关 {name} 待确认但 Listing Readiness 为 READY")
        if (pending(row[1]) or "待人工确认" in row[3]) and not any(key in blockers.lower() for key in (name.lower(), "customs", "gpsr", "compliance")):
            errors.append(f"Blocking Fields 未列出待确认合规字段：{name}")


def validate(path: Path, expected_sku: str = "") -> list[str]:
    errors: list[str] = []
    try:
        max_title, max_tags, max_tag_characters = policy_limits()
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        return [f"Etsy 策略文件无效：{exc}"]
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        return [f"无法读取 UTF-8 文案：{exc}"]
    for marker in REQUIRED_MARKERS:
        if marker not in text:
            errors.append(f"缺少合同标识：{marker}")
    sku = field(text, "SKU")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*\d+", sku):
        errors.append("SKU 无效")
    if expected_sku and sku != expected_sku:
        errors.append("文案 SKU 与 Listing 单元机器合同不一致")
    readiness = field(text, "Listing Readiness")
    if readiness not in READINESS:
        errors.append("Listing Readiness 无效")
    review = field(text, "Bilingual Review Status")
    if review != "PASSED":
        errors.append("Bilingual Review Status 必须为 PASSED")
    blockers = field(text, "Blocking Fields")
    has_blockers = bool(blockers and blockers.upper() != "NONE")
    if readiness == "READY" and has_blockers:
        errors.append("READY 状态不能保留 Blocking Fields")
    if readiness in {"NEEDS_CONFIRMATION", "BLOCKED"} and not has_blockers:
        errors.append("非 READY 状态必须列出 Blocking Fields")

    title = section(text, "Etsy Title")
    english_title = bullet(title, "English Title")
    chinese_title = bullet(title, "Chinese Translation")
    bilingual_pair(errors, "Title", english_title, chinese_title)
    if len(english_title) > max_title:
        errors.append(f"Title 超过 {max_title} 字符")
    reported = bullet(title, "英文字符数")
    if not reported.isdigit() or int(reported) != len(english_title):
        errors.append("Title 字符数不一致")

    tag_block = section(text, "13 Etsy Tags")
    rows = [
        row for row in table_rows(tag_block)
        if row and row[0].isdigit() and 1 <= int(row[0]) <= max_tags
    ]
    if len(rows) != max_tags:
        errors.append(f"Tags 必须正好 {max_tags} 行")
    if {row[0] for row in rows} != {str(index) for index in range(1, max_tags + 1)}:
        errors.append("Tags 序号必须完整且不重复")
    tag_keys: list[str] = []
    for row in rows:
        if len(row) < 5:
            errors.append("Tag 行列数不足")
            continue
        english, chinese, count = row[1], row[2], row[3]
        bilingual_pair(errors, f"Tag {row[0]}", english, chinese)
        if len(english) > max_tag_characters:
            errors.append(f"Tag {row[0]} 超过 {max_tag_characters} 字符")
        if not count.isdigit() or int(count) != len(english):
            errors.append(f"Tag {row[0]} 字符数不一致")
        tag_keys.append(normalized_tag(english))
    if len(set(tag_keys)) != len(tag_keys):
        errors.append("Tags 存在重复或低价值单复数重复")

    description = section(text, "Description / 商品描述")
    for part in ("Hook", "Identity", "Value", "Specs", "CTA"):
        bilingual_pair(
            errors,
            f"Description {part}",
            section(description, f"{part} - English", 3),
            section(description, f"{part} - Chinese Translation", 3),
        )
    if re.search(r"(?im)^\|\s*Personalization\s*\||personalization_is_required|personalization_char_count_max|personalization_instructions", text):
        errors.append("不得使用已废弃的旧 Personalization 字段")
    validate_variations(text, sku, readiness, blockers, errors)
    validate_custom_options(text, readiness, blockers, errors)
    attribute_count = validate_category_attributes(text, errors)
    manual = section(text, "Manual Listing Fields")
    manual_data = [row for row in table_rows(manual) if row and row[0] != "Field"]
    manual_counts = Counter(row[0] for row in manual_data)
    manual_rows = {row[0]: row for row in manual_data}
    manual_fields = (
        "Category / taxonomy name", "Taxonomy ID", "Item type", "Materials", "Styles",
        "Attributes", "Occasion", "Recipient", "Price", "Currency", "Quantity", "SKU",
        "Processing profile name", "Processing profile ID", "Shipping profile name",
        "Shipping profile ID", "Return policy name", "Return policy ID", "Who made it?",
        "What is it? / Is supply", "When was it made?", "Production method", "Tools used",
        "Production partners", "Production partner IDs", "Renewal option", "Shop section",
        "Shop section ID", "Feature this listing", "Is taxable", "Is customizable",
        "Weight + dimensions", "Customs information", "GPSR",
    )
    for name in manual_fields:
        if manual_counts[name] != 1:
            errors.append(f"人工字段必须恰好出现一次：{name}")
        row = manual_rows.get(name)
        if not row or len(row) < 4:
            errors.append(f"缺少人工字段：{name}")
            continue
        bilingual_pair(errors, f"人工字段 {name}", row[1], row[2])
        is_pending = "待人工确认" in row[3] or "pending confirmation" in row[1].lower()
        if is_pending and readiness == "READY":
            errors.append(f"人工字段 {name} 待确认但 Listing Readiness 为 READY")
        if is_pending and name.lower() not in blockers.lower():
            errors.append(f"Blocking Fields 未列出待确认人工字段：{name}")
    sku_row = manual_rows.get("SKU")
    if sku_row and len(sku_row) > 1 and sku_row[1] != sku:
        errors.append("人工字段 SKU 与合同 SKU 不一致")
    attributes_row = manual_rows.get("Attributes")
    if attributes_row and len(attributes_row) > 1 and attributes_row[1].lower() not in {"none", "not applicable"} and not pending(attributes_row[1]) and attribute_count == 0:
        errors.append("Manual Listing Fields 声明了 Attributes，但类目属性结构表为空")
    validate_compliance(text, readiness, blockers, errors)

    backend = section(text, "Etsy Backend Field Responsibility Map / Etsy 后台字段责任映射")
    if len(re.findall(r"(?m)^###\s+[1-7]\.\s+", backend)) != 7:
        errors.append("Etsy 后台责任映射必须包含七个页签")
    backend_rows = [row for row in table_rows(backend) if row and row[0] != "Backend Field"]
    required_backend = {
        "Listing photos", "Listing image alt text", "Category / taxonomy name", "Taxonomy ID",
        "Item type", "Title", "Description", "Materials", "Styles", "Variations",
        "Custom options / personalization_questions", "Attributes", "Tags", "Price + currency",
        "Quantity", "SKU", "Processing profile name / time",
        "Processing profile ID / readiness_state_id", "Shipping profile name",
        "Shipping profile ID", "Return policy name", "Return policy ID", "Weight + dimensions",
        "Customs information", "GPSR information", "Who made it?", "What is it? / Is supply",
        "When was it made?", "Production partners", "Production partner IDs",
        "Production method", "Tools used", "Renewal option", "Shop section", "Shop section ID",
        "Feature this listing", "Is taxable", "Is customizable",
    }
    backend_counts = Counter(row[0] for row in backend_rows)
    backend_mapping = {row[0]: row for row in backend_rows}
    found = set(backend_counts)
    for name in sorted(required_backend - found):
        errors.append(f"后台映射缺少字段：{name}")
    for name in sorted(required_backend):
        if backend_counts[name] > 1 and name != "When was it made?":
            errors.append(f"后台映射字段重复：{name}")
    pending_hard: list[str] = []
    for row in backend_rows:
        if len(row) < 7:
            errors.append(f"后台映射列数不足：{row[0]}")
            continue
        name, nature, english, chinese, _source, status, _owner = row[:7]
        bilingual_pair(
            errors,
            f"后台字段 {name}",
            english,
            chinese,
            allow_han_english=True,
            check_numeric=name not in {"Listing photos", "Listing video prompt", "Listing video file"},
        )
        if status not in FIELD_STATUSES:
            errors.append(f"后台字段 {name} 状态无效：{status}")
            continue
        mandatory = "硬性" in nature or "发布必需" in nature
        if mandatory and status == "条件不适用":
            errors.append(f"硬性或发布必需字段不能标记为不适用：{name}")
        if ("硬性" in nature or "发布必需" in nature or "条件必填" in nature) and status == "待人工确认":
            pending_hard.append(name)
    if pending_hard and readiness == "READY":
        errors.append("存在待确认的发布字段，Listing Readiness 不能为 READY")
    if pending_hard and not all(name.lower() in blockers.lower() for name in pending_hard):
        errors.append("Blocking Fields 未完整列出待确认的发布字段")
    for name, heading, bullet_name in (
        ("Variations", "Variations / 变体", "Variation Status"),
        ("Custom options / personalization_questions", "Custom Options / 定制选项", "Custom Options Status"),
    ):
        row = backend_mapping.get(name)
        structured_status = bullet(section(text, heading), bullet_name)
        if row and len(row) > 2 and row[2] != structured_status:
            errors.append(f"后台映射 {name} 与结构化状态不一致")
    return list(dict.fromkeys(errors))


def main() -> int:
    parser = argparse.ArgumentParser(description="校验 Etsy Listing 文案 v5 合同。")
    parser.add_argument("path", type=Path)
    parser.add_argument("--expected-sku", default="")
    args = parser.parse_args()
    errors = validate(args.path, args.expected_sku)
    if errors:
        print("LISTING_COPY_INVALID")
        for error in errors:
            print(f"Error: {error}")
        return 1
    print("LISTING_COPY_VALID")
    return 0


if __name__ == "__main__":
    sys.exit(main())
