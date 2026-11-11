#!/usr/bin/env python3
"""Regression tests for the portable Etsy product-development v2 contracts."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from functools import lru_cache
from pathlib import Path

from build_portable_bundle import scan_absolute_paths, scan_credentials


SKILLS_ROOT = Path(__file__).resolve().parents[2]
DEVELOPER = SKILLS_ROOT / "etsy-product-developer"
COPY_VALIDATOR = SKILLS_ROOT / "etsy-listing-copywriter" / "scripts" / "validate_listing_copy.py"
HANDOFF_VALIDATOR = SKILLS_ROOT / "etsy-listing-handoff" / "scripts" / "validate_handoff.py"
ACRYLIC_VALIDATOR = SKILLS_ROOT / "etsy-acrylic-keepsake-developer" / "scripts" / "validate_acrylic_extension.py"
USMJ_VALIDATOR = SKILLS_ROOT / "etsy-american-mahjong-developer" / "scripts" / "audit_mahjong_project.py"
STAGE_VALIDATOR = DEVELOPER / "scripts" / "validate_product_stage.py"
SKU_RESERVER = DEVELOPER / "scripts" / "reserve_sku.py"
MIGRATOR = DEVELOPER / "scripts" / "migrate_product_contract.py"
MARKER = "Product Development Contract: 2026-08-03-v2"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def chunk(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)


@lru_cache(maxsize=8)
def png_bytes(width: int, height: int) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    row = b"\x00" + b"\x00\x00\x00\x00" * width
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(row * height, 9)) + chunk(b"IEND", b"")


def write(path: Path, content: str | bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding="utf-8")
    return path


def run(script: Path, *args: object) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        [sys.executable, str(script), *(str(arg) for arg in args)],
        text=True,
        capture_output=True,
        encoding="utf-8",
        env=environment,
    )


def json_write(path: Path, data: dict) -> None:
    write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def artifact(path: Path, base: Path, status: str = "PASSED", stage_contract: str = "") -> dict:
    value = {"path": path.relative_to(base).as_posix(), "status": status, "sha256": digest(path) if path.is_file() else ""}
    if stage_contract:
        value["stage_contract"] = stage_contract
    return value


def build_image_fixture(root: Path, count: int, date_source: str = "NONE", confirmed: str = "") -> tuple[Path, dict]:
    unit = root / "00_成品直售" / "DirectSale"
    unit.mkdir(parents=True)
    plan_rows = "\n".join(
        f"| {number} | {'主图' if number == 1 else f'图片角色 {number}'} | 已确认产品事实 | 展示用途 {number} | AGENTS.md | {number:02d}_image.png | 是 |"
        for number in range(1, count + 1)
    )
    visual_rows = "\n".join(
        f"| {number} | {'主图' if number == 1 else f'图片角色 {number}'} | 已确认产品事实 | 展示用途 {number} | AGENTS.md | {number:02d}_image.png | 是 |"
        for number in range(1, count + 1)
    )
    analysis = write(root / "01_产品分析报告.md", f"""# Etsy 产品分析报告
{MARKER}
Artifact: product-analysis
Stage Contract: PD-01-v2
Stage Status: PASSED
Sales Mode: DIRECT
Product Family Extension: NONE
Evidence Status: CONFIRMED
Next Action: 进入 Listing 图片阶段

## 1. 产品事实
| 事实项 | 已确认值 | 证据来源精确路径 | 状态 |
|---|---|---|---|
| 产品类型 | 圆形挂饰 | AGENTS.md | 已确认 |
| 材质 | 玻璃和金属 | AGENTS.md | 已确认 |
| 尺寸与单位 | 3 in | AGENTS.md | 已确认 |
| 数量与包含内容 | 1 piece | AGENTS.md | 已确认 |
| 结构与用途 | 窗边挂饰 | AGENTS.md | 已确认 |
| 个性化能力 | 不支持 | AGENTS.md | 已确认 |
| 变体与选项 | 无 | AGENTS.md | 已确认 |

## 2. 产品类型判定
- 销售模式：成品直售型

## 3. 设计资产计划
| 序号 | 触发条件 | 用途 | 证据来源精确路径 | 计划文件名 | 是否正式资产 | 状态 |
|---|---|---|---|---|---|---|
| 1 | DIRECT | 不适用 | AGENTS.md | 不适用 | 否 | 已确认 |

## 4. Listing 图片角色计划
| 顺序 | 图片角色 | 触发条件 | 用途 | 证据来源精确路径 | 计划文件名 | 是否正式资产 |
|---|---|---|---|---|---|---|
{plan_rows}

## 5. Etsy 上架事实边界
- 平台硬性字段：按 v2 合同

## 6. 风险与阻塞
- 当前阻塞：无
""")
    visual = write(root / "01B_产品视觉锁定规范.md", f"""# 产品视觉锁定规范
{MARKER}
Artifact: visual-lock
Stage Contract: PD-01-v2
Stage Status: PASSED
Product Lock Status: PASSED
Listing Image Count: {count}
Listing Image Size: 2000x2000
Next Action: 生成 Listing 图片

## 1. 产品外观锁定
- 外形与轮廓：圆形

## 2. 设计锁定
- 设计交付模式：成品直售，不适用

## 3. Listing 图片角色计划
| 顺序 | 图片角色 | 触发条件 | 信息用途 | 证据来源精确路径 | 正式文件名 | 是否正式资产 |
|---|---|---|---|---|---|---|
{visual_rows}

## 4. 返工传播
- 当前阻塞：无
""")
    status = write(root / "项目状态.md", f"{MARKER}\nArtifact: project-status\nWorkflow Contract: PD-WORKFLOW-v2\nWorkflow Status: ACTIVE\nNext Action: 生成文案\n")
    index = write(root / "上架生产索引.md", f"{MARKER}\nArtifact: production-index\nWorkflow Contract: PD-WORKFLOW-v2\nArtifact Status: ACTIVE\nSKU-001\n")
    image_manifest = write(
        unit / "03_Etsy图片" / "图片生产清单.md",
        f"{MARKER}\nArtifact: image-manifest\nStage Contract: PD-04-v2\nStage Status: PASSED\n"
        f"SKU: SKU-001\nExpected Asset Count: {count}\nAccepted Asset Count: {count}\nDate Source: {date_source}\n"
        f"Sample Date: {date.today().isoformat() if date_source == 'SAMPLE_CURRENT' else ''}\nConfirmed Date: {confirmed}\n",
    )
    images = []
    data = png_bytes(2000, 2000)
    for number in range(1, count + 1):
        path = write(unit / "03_Etsy图片" / f"{number:02d}_image.png", data)
        images.append({
            "order": number, "image_role": "主图" if number == 1 else f"图片角色 {number}",
            "path": path.relative_to(unit).as_posix(), "role": "official", "sha256": digest(path),
            "width": 2000, "height": 2000,
        })
    product = {
        "contract_version": "2026-08-03-v2", "artifact": "product-contract", "sales_mode": "DIRECT",
        "product_family_extension": "NONE", "current_listing_unit": "00_成品直售/DirectSale",
        "sku": {"prefix": "SKU-", "width": 3, "starting_number": 1},
        "artifacts": {
            "product-analysis": artifact(analysis, root, stage_contract="PD-01-v2"),
            "visual-lock": artifact(visual, root, stage_contract="PD-01-v2"),
            "project-status": artifact(status, root, stage_contract="PD-WORKFLOW-v2"),
            "production-index": artifact(index, root, stage_contract="PD-WORKFLOW-v2"),
        },
    }
    json_write(root / "product_contract.json", product)
    reservation_id = "reservation-001"
    json_write(root / ".product-development" / "sku-reservations.json", {
        "contract_version": "2026-08-03-v2",
        "reservations": [{"reservation_id": reservation_id, "sku": "SKU-001", "status": "RESERVED"}],
    })
    unit_contract = {
        "contract_version": "2026-08-03-v2", "artifact": "listing-unit-contract", "sales_mode": "DIRECT",
        "product_family_extension": "NONE", "sku": "SKU-001", "sku_reservation_id": reservation_id,
        "listing_readiness": "BLOCKED", "blocking_fields": ["Listing copy"], "legacy_directory": False,
        "video": {"status": "PENDING", "reason": ""},
        "artifacts": {
            "theme-analysis": {"path": "", "stage_contract": "PD-02-v2", "status": "SKIPPED", "sha256": ""},
            "design-manifest": {"path": "", "stage_contract": "PD-03-v2", "status": "SKIPPED", "sha256": ""},
            "image-manifest": artifact(image_manifest, unit, stage_contract="PD-04-v2"),
            "listing-copy": {"path": "", "stage_contract": "PD-05-v2", "status": "PENDING", "sha256": ""},
            "video-prompt": {"path": "", "stage_contract": "PD-06-v2", "status": "PENDING", "sha256": ""},
            "listing-manifest": {"path": "", "stage_contract": "PD-07-v2", "status": "PENDING", "sha256": ""},
            "manual-handoff": {"path": "", "stage_contract": "PD-07-v2", "status": "PENDING", "sha256": ""},
        },
        "asset_counts": {"design_expected": 0, "design_accepted": 0, "images_expected": count, "images_accepted": count},
        "assets": {"design": [], "images": images}, "production_sources": [], "extensions": {},
    }
    json_write(unit / "listing_unit_contract.json", unit_contract)
    return unit, unit_contract


def build_theme_image_fixture(root: Path, count: int, date_source: str = "NONE", confirmed: str = "") -> tuple[Path, dict]:
    direct_unit, contract = build_image_fixture(root, count, date_source, confirmed)
    unit = root / "SKU-001_Test"
    direct_unit.rename(unit)
    product_path = root / "product_contract.json"
    product = json.loads(product_path.read_text(encoding="utf-8"))
    product["sales_mode"] = "THEME"
    product["current_listing_unit"] = unit.relative_to(root).as_posix()
    analysis_path = root / product["artifacts"]["product-analysis"]["path"]
    analysis_text = analysis_path.read_text(encoding="utf-8").replace("Sales Mode: DIRECT", "Sales Mode: THEME").replace("销售模式：成品直售型", "销售模式：主题开发型")
    analysis_path.write_text(analysis_text, encoding="utf-8")
    product["artifacts"]["product-analysis"]["sha256"] = digest(analysis_path)
    json_write(product_path, product)

    theme = write(unit / "01_主题分析" / "主题分析.md", f"""# Etsy 主题分析
{MARKER}
Artifact: theme-analysis
Stage Contract: PD-02-v2
Stage Status: PASSED
SKU: SKU-001
EnglishName: Test
Design Mode: UV
Design Count: 1
Date Source: NONE
Sample Date:
Confirmed Date:
Next Action: 生成正式设计

## 主题身份与买家意图
- 已确认 SKU：SKU-001
- Reservation ID：reservation-001
- 核心搜索意图：主题礼物

## 设计决策
- Design Mode：UV

## 正式设计资产计划
| 序号 | 触发条件 | 用途 | 证据来源精确路径 | 计划文件名 | 是否正式资产 |
|---|---|---|---|---|---|
| 1 | 主题已确认 | 正式正面图案 | 01_主题分析/主题分析.md | 01_design.png | 是 |

## 下游约束
- 当前阻塞：无
""")
    design_file = write(unit / "02_UV图案" / "01_design.png", png_bytes(64, 64))
    design_manifest = write(unit / "02阶段设计清单.md", f"""# 02 阶段设计清单
{MARKER}
Artifact: design-manifest
Stage Contract: PD-03-v2
Stage Status: PASSED
SKU: SKU-001
Design Mode: UV
Expected Asset Count: 1
Accepted Asset Count: 1
Date Source: NONE
Sample Date:
Confirmed Date:
Next Action: 进入 Listing 图片阶段

## 正式设计资产
| 顺序 | role | 文件精确相对路径 | 用途 | SHA256 | 来源证据 | 验收状态 |
|---|---|---|---|---|---|---|
| 1 | official | 02_UV图案/01_design.png | 正式正面图案 | {digest(design_file)} | 主题分析 | 已验收 |

## 非正式资产
| 文件精确相对路径 | role | 用途 | 是否计入数量 |
|---|---|---|---|

## 检查
- 当前阻塞：无
""")
    contract["sales_mode"] = "THEME"
    contract["artifacts"]["theme-analysis"] = artifact(theme, unit, stage_contract="PD-02-v2")
    contract["artifacts"]["design-manifest"] = artifact(design_manifest, unit, stage_contract="PD-03-v2")
    contract["assets"]["design"] = [{
        "order": 1, "purpose": "正式正面图案", "role": "official",
        "path": design_file.relative_to(unit).as_posix(), "sha256": digest(design_file),
    }]
    contract["asset_counts"]["design_expected"] = 1
    contract["asset_counts"]["design_accepted"] = 1
    json_write(unit / "listing_unit_contract.json", contract)
    return unit, contract


def valid_copy() -> str:
    tags = [
        ("faith gift", "信仰礼物"), ("glass ornament", "玻璃挂饰"), ("christian decor", "基督教装饰"),
        ("mountain quote", "山峰语录"), ("encouragement", "鼓励礼物"), ("window hanging", "窗边挂饰"),
        ("religious gift", "宗教礼物"), ("home keepsake", "家居纪念品"), ("friend gift", "朋友礼物"),
        ("hope decor", "希望主题装饰"), ("round glass", "圆形玻璃"), ("inspirational", "励志礼物"),
        ("spiritual decor", "心灵装饰"),
    ]
    tag_rows = "\n".join(f"| {i} | {en} | {zh} | {len(en)} | 搜索意图 |" for i, (en, zh) in enumerate(tags, 1))
    manual = [
        ("Category / taxonomy name", "Ornaments", "挂饰类目"), ("Taxonomy ID", "1234", "1234 类目编号"),
        ("Item type", "Physical item", "实体商品"), ("Materials", "Glass and metal", "玻璃和金属"),
        ("Styles", "Cottage", "乡村风格"), ("Attributes", "Round", "圆形"),
        ("Occasion", "Encouragement", "鼓励场合"), ("Recipient", "Friend", "朋友"),
        ("Price", "24.00", "24.00 美元"), ("Currency", "USD", "美元"),
        ("Quantity", "1", "1 件"), ("SKU", "SKU-001", "SKU-001 库存单位"),
        ("Processing profile name", "Made to order (3 days)", "按订单制作（3 天）"),
        ("Processing profile ID", "1001", "1001 处理模板编号"),
        ("Shipping profile name", "Shipping profile A", "配送模板 A"),
        ("Shipping profile ID", "2001", "2001 配送模板编号"),
        ("Return policy name", "Returns accepted", "接受退货"),
        ("Return policy ID", "3001", "3001 退货政策编号"),
        ("Who made it?", "I did", "由我制作"),
        ("What is it? / Is supply", "A finished product", "成品"),
        ("When was it made?", "Made to order", "按订单制作"),
        ("Production method", "Our shop designs and assembles it", "由本店设计并组装"),
        ("Tools used", "Hand tools", "手工工具"),
        ("Production partners", "None", "无"), ("Production partner IDs", "None", "无"),
        ("Renewal option", "Manual", "手动续订"), ("Shop section", "Home decor", "家居装饰分区"),
        ("Shop section ID", "4001", "4001 店铺分区编号"), ("Feature this listing", "No", "否"),
        ("Is taxable", "Yes", "是"), ("Is customizable", "No", "否"),
        ("Weight + dimensions", "0.5 lb; 6 x 6 x 0.6 in", "0.5 磅；6 x 6 x 0.6 英寸"),
        ("Customs information", "Not applicable", "不适用"), ("GPSR", "Not applicable", "不适用"),
    ]
    manual_rows = "\n".join(f"| {name} | {en} | {zh} | 已确认 |" for name, en, zh in manual)
    pages = [
        ("1. 图片与视频", [("Listing photos", "发布必需", "03_Etsy图片", "Listing 图片目录", "图片机器清单", "已确认", "image-maker"), ("Listing image alt text", "可选 / 建议", "Round glass ornament by a window", "窗边的圆形玻璃挂饰", "图片与文案", "已确认", "copywriter"), ("Listing video prompt", "可选", "Not provided", "未提供", "视频阶段", "条件不适用", "video"), ("Listing video file", "可选", "Not provided", "未提供", "外部流程", "条件不适用", "manual")]),
        ("2. 类目", [("Category / taxonomy name", "硬性必填", "Ornaments", "挂饰类目", "产品事实", "已确认", "copywriter"), ("Taxonomy ID", "硬性必填", "1234", "1234 类目编号", "类目确认", "已确认", "manual"), ("Item type", "发布必需", "Physical item", "实体商品", "销售模式", "已确认", "copywriter"), ("When was it made?", "硬性必填", "Made to order", "按订单制作", "制作事实", "已确认", "copywriter")]),
        ("3. 商品详情", [("Title", "硬性必填", "Faith Can Move Mountains Round Glass Ornament", "信念可以移山圆形玻璃挂饰", "本文", "已确认", "copywriter"), ("Description", "硬性必填", "See description", "见商品描述", "本文", "已确认", "copywriter"), ("Materials", "可选 / 建议", "Glass and metal", "玻璃和金属", "产品事实", "已确认", "copywriter"), ("Styles", "可选 / 建议", "Cottage", "乡村风格", "产品事实", "已确认", "copywriter"), ("Digital files", "不适用", "Not applicable", "不适用", "实体商品", "条件不适用", "copywriter")]),
        ("4. 商品选项", [("Variations", "条件必填", "Not available", "不提供变体", "产品事实", "条件不适用", "copywriter"), ("Custom options / personalization_questions", "条件必填", "Not available", "不支持定制选项", "产品事实", "条件不适用", "copywriter"), ("Attributes", "类目条件", "Round", "圆形", "产品事实", "已确认", "copywriter"), ("Tags", "内部要求13个", "13 tags", "13 个标签", "SEO", "已确认", "copywriter")]),
        ("5. 价格与配送", [("Price + currency", "硬性必填", "USD 24.00", "24.00 美元", "定价", "已确认", "manual"), ("Quantity", "硬性必填", "1", "1 件", "库存", "已确认", "manual"), ("SKU", "内部硬性", "SKU-001", "SKU-001 库存单位", "预留", "已确认", "handoff"), ("Processing profile name / time", "发布必需", "Made to order (3 days)", "按订单制作（3 天）", "履约", "已确认", "manual"), ("Processing profile ID / readiness_state_id", "发布必需", "1001", "1001 处理模板编号", "配置", "已确认", "manual"), ("Shipping profile name", "硬性必填", "Shipping profile A", "配送模板 A", "配置", "已确认", "manual"), ("Shipping profile ID", "硬性必填", "2001", "2001 配送模板编号", "配置", "已确认", "manual"), ("Return policy name", "条件必填", "Returns accepted", "接受退货", "配置", "已确认", "manual"), ("Return policy ID", "条件必填", "3001", "3001 退货政策编号", "配置", "已确认", "manual"), ("Weight + dimensions", "配送条件", "0.5 lb; 6 x 6 x 0.6 in", "0.5 磅；6 x 6 x 0.6 英寸", "产品事实", "已确认", "manual"), ("Customs information", "条件字段", "Not applicable", "不适用", "产品事实", "条件不适用", "manual"), ("GPSR information", "条件必填", "Not applicable", "不适用", "合规事实", "条件不适用", "manual")]),
        ("6. 制作方式", [("Who made it?", "硬性必填", "I did", "由我制作", "制作事实", "已确认", "copywriter"), ("What is it? / Is supply", "硬性必填", "A finished product", "成品", "产品事实", "已确认", "copywriter"), ("When was it made?", "硬性必填", "Made to order", "按订单制作", "制作事实", "已确认", "copywriter"), ("Production partners", "条件必填", "None", "无", "生产关系", "条件不适用", "manual"), ("Production partner IDs", "条件必填", "None", "无", "配置", "条件不适用", "manual"), ("Production method", "发布说明", "Our shop designs and assembles it", "由本店设计并组装", "产品事实", "已确认", "copywriter"), ("Tools used", "发布说明", "Hand tools", "手工工具", "产品事实", "已确认", "copywriter")]),
        ("7. 设置", [("Renewal option", "发布必需", "Manual", "手动续订", "设置", "已确认", "manual"), ("Shop section", "可选", "Home decor", "家居装饰分区", "设置", "已确认", "manual"), ("Shop section ID", "可选", "4001", "4001 店铺分区编号", "设置", "已确认", "manual"), ("Feature this listing", "可选", "No", "否", "设置", "已确认", "manual"), ("Is taxable", "店铺条件", "Yes", "是", "设置", "已确认", "manual"), ("Is customizable", "店铺条件", "No", "否", "设置", "已确认", "manual")]),
    ]
    page_text = []
    for heading, values in pages:
        rows_text = "\n".join("| " + " | ".join(row) + " |" for row in values)
        page_text.append(f"### {heading}\n\n| Backend Field | 必填性质 | English Value / Reference Path | Chinese Translation / Internal Note | 事实来源 | 状态 | 责任方 |\n|---|---|---|---|---|---|---|\n{rows_text}")
    title = "Faith Can Move Mountains Round Glass Ornament"
    return f"""# Etsy Listing 文案

{MARKER}
Artifact: listing-copy
Stage Contract: PD-05-v2
Stage Status: PASSED
SKU: SKU-001
Listing Copy Contract: 2026-08-04-v5
Listing Readiness: READY
Blocking Fields: NONE
Bilingual Review Status: PASSED

## Etsy Title

- English Title: {title}
- Chinese Translation: 信念可以移山圆形玻璃挂饰
- 英文字符数: {len(title)}

## 13 Etsy Tags

| 序号 | English Tag | Chinese Translation | 英文字符数 | 搜索意图 |
|---|---|---|---|---|
{tag_rows}

## Description / 商品描述

### Hook - English
Carry a quiet reminder of faith into your home.
### Hook - Chinese Translation
把一份安静的信念提醒带入家中。
### Identity - English
This round glass ornament features an inspirational mountain message.
### Identity - Chinese Translation
这款圆形玻璃挂饰带有励志山峰信息。
### Value - English
Display it by a window or give it to a friend who needs encouragement.
### Value - Chinese Translation
可将它挂在窗边，也可送给需要鼓励的朋友。
### Specs - English
Made from glass and metal with a 15mm round profile.
### Specs - Chinese Translation
采用玻璃和金属制作，外形为 15毫米圆形。
### CTA - English
Add this meaningful ornament to your space today.
### CTA - Chinese Translation
今天就把这款有意义的挂饰加入你的空间。

## Variations / 变体

- Variation Status: Not available
- Variation Status Chinese: 不提供变体
- Supported Axis Count: 0
- Third Variation Capability: Not applicable

### Variation Axes / 变体轴

| Axis | Property ID | English Property Name | Chinese Translation | Scale ID | English Option Values | Chinese Option Values | Link Photos | Varies Price | Varies Quantity | Varies SKU | Varies Processing | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|

### Variant Offerings / 变体组合

| Parent SKU | Child SKU | Axis 1 Value | Axis 2 Value | Axis 3 Value | Price | Quantity | Processing Profile | Readiness State ID | Enabled | Image Index | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|

## Custom Options / 定制选项

- Custom Options Status: Not available
- Custom Options Status Chinese: 不支持定制选项

| Sequence | Question ID | Question Type | English Question Title | Chinese Translation | Required | English Instructions | Chinese Instructions | Max Characters | Max Files | English Options / Upload Labels | Chinese Options / Upload Labels | Add-on Price | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|

## Category Attributes / 类目属性

| Property ID | English Property Name | Chinese Translation | Scale ID | Value IDs | English Values | Chinese Values | Used as Variation | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|
| 501 | Shape | 形状 | None | 601 | Round | 圆形 | No | 已确认 / 产品事实 |

## Manual Listing Fields

| Field | English Value | Chinese Translation | 状态 / 事实来源 |
|---|---|---|---|
{manual_rows}

## Compliance and Customs / 合规与海关

| Field | English Value | Chinese Translation / Internal Note | 状态 / 事实来源 |
|---|---|---|---|
| Country of origin | Not applicable | 不适用 | 条件不适用 / 产品事实 |
| HS / tariff code | Not applicable | 不适用 | 条件不适用 / 产品事实 |
| Customs description | Not applicable | 不适用 | 条件不适用 / 产品事实 |
| GPSR applicability | Not applicable | 不适用 | 条件不适用 / 合规事实 |
| GPSR manufacturer | Not applicable | 不适用 | 条件不适用 / 合规事实 |
| GPSR responsible person | Not applicable | 不适用 | 条件不适用 / 合规事实 |
| GPSR safety information | Not applicable | 不适用 | 条件不适用 / 合规事实 |

## Etsy Backend Field Responsibility Map / Etsy 后台字段责任映射

{chr(10).join(page_text)}
"""


def valid_copy_with_options() -> str:
    text = valid_copy()
    variations = """## Variations / 变体

- Variation Status: Enabled
- Variation Status Chinese: 已启用
- Supported Axis Count: 1
- Third Variation Capability: Not applicable

### Variation Axes / 变体轴

| Axis | Property ID | English Property Name | Chinese Translation | Scale ID | English Option Values | Chinese Option Values | Link Photos | Varies Price | Varies Quantity | Varies SKU | Varies Processing | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 100 | Size | 尺寸 | None | 6 in; 8 in | 6 英寸; 8 英寸 | Yes | Yes | Yes | Yes | No | 已确认 / 产品事实 |

### Variant Offerings / 变体组合

| Parent SKU | Child SKU | Axis 1 Value | Axis 2 Value | Axis 3 Value | Price | Quantity | Processing Profile | Readiness State ID | Enabled | Image Index | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SKU-001 | SKU-001-6 | 6 in |  |  | 24.00 | 2 | Made to order (3 days) | 1001 | Yes | 1 | 已确认 / 产品事实 |
| SKU-001 | SKU-001-8 | 8 in |  |  | 29.00 | 2 | Made to order (3 days) | 1001 | Yes | 1 | 已确认 / 产品事实 |
"""
    custom_options = """## Custom Options / 定制选项

- Custom Options Status: Enabled
- Custom Options Status Chinese: 已启用

| Sequence | Question ID | Question Type | English Question Title | Chinese Translation | Required | English Instructions | Chinese Instructions | Max Characters | Max Files | English Options / Upload Labels | Chinese Options / Upload Labels | Add-on Price | 状态 / 事实来源 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 |  | text_input | Add a short name | 添加简短姓名 | No | Enter up to 20 characters | 请输入不超过 20 个字符 | 20 |  |  |  | 5.00 | 已确认 / 产品事实 |
| 2 |  | dropdown | Choose ribbon color | 选择丝带颜色 | Yes |  |  |  |  | Red; Blue | 红色; 蓝色 |  | 已确认 / 产品事实 |
"""
    text = re.sub(r"(?ms)^## Variations / 变体\n.*?(?=^## Custom Options / 定制选项)", variations + "\n", text)
    text = re.sub(r"(?ms)^## Custom Options / 定制选项\n.*?(?=^## Category Attributes / 类目属性)", custom_options + "\n", text)
    text = text.replace(
        "| Variations | 条件必填 | Not available | 不提供变体 | 产品事实 | 条件不适用 | copywriter |",
        "| Variations | 条件必填 | Enabled | 已启用 | 产品事实 | 已确认 | copywriter |",
    )
    return text.replace(
        "| Custom options / personalization_questions | 条件必填 | Not available | 不支持定制选项 | 产品事实 | 条件不适用 | copywriter |",
        "| Custom options / personalization_questions | 条件必填 | Enabled | 已启用 | 产品事实 | 已确认 | copywriter |",
    )


def complete_handoff_fixture(root: Path) -> tuple[Path, dict, Path]:
    unit, contract = build_image_fixture(root, 1)
    copy_text = valid_copy()
    copy_path = write(unit / "04_Listing文案" / "listing_copy.md", copy_text)
    source = write(unit / "production" / "source.png", png_bytes(64, 64))
    title = "Faith Can Move Mountains Round Glass Ornament"
    descriptions = (
        ("Hook", "Carry a quiet reminder of faith into your home.", "把一份安静的信念提醒带入家中。"),
        ("Identity", "This round glass ornament features an inspirational mountain message.", "这款圆形玻璃挂饰带有励志山峰信息。"),
        ("Value", "Display it by a window or give it to a friend who needs encouragement.", "可将它挂在窗边，也可送给需要鼓励的朋友。"),
        ("Specs", "Made from glass and metal with a 15mm round profile.", "采用玻璃和金属制作，外形为 15毫米圆形。"),
        ("CTA", "Add this meaningful ornament to your space today.", "今天就把这款有意义的挂饰加入你的空间。"),
    )
    tags = [
        ("faith gift", "信仰礼物"), ("glass ornament", "玻璃挂饰"), ("christian decor", "基督教装饰"),
        ("mountain quote", "山峰语录"), ("encouragement", "鼓励礼物"), ("window hanging", "窗边挂饰"),
        ("religious gift", "宗教礼物"), ("home keepsake", "家居纪念品"), ("friend gift", "朋友礼物"),
        ("hope decor", "希望主题装饰"), ("round glass", "圆形玻璃"), ("inspirational", "励志礼物"),
        ("spiritual decor", "心灵装饰"),
    ]
    tag_rows = "\n".join(f"| {i} | {en} | {zh} | {len(en)} | 已确认 |" for i, (en, zh) in enumerate(tags, 1))
    image = contract["assets"]["images"][0]
    def level2(name: str) -> str:
        match = re.search(rf"(?ms)^## {re.escape(name)}.*?\n(.*?)(?=^## |\Z)", copy_text)
        return match.group(1).strip() if match else ""

    structured_headings = (
        "Variations / 变体", "Custom Options / 定制选项",
        "Category Attributes / 类目属性", "Compliance and Customs / 合规与海关",
    )
    structured_text = "\n\n".join(f"## {heading}\n\n{level2(heading)}" for heading in structured_headings)
    copy_backend = level2("Etsy Backend Field Responsibility Map / Etsy 后台字段责任映射")
    backend_pages: list[str] = []
    for match in re.finditer(r"(?ms)^### ([1-7]\. .*?)\n(.*?)(?=^### [1-7]\. |\Z)", copy_backend):
        handoff_rows: list[str] = []
        for line in match.group(2).splitlines():
            if not line.startswith("|"):
                continue
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if cells[0] == "Backend Field" or all(re.fullmatch(r"-+", cell) for cell in cells):
                continue
            handoff_rows.append("| " + " | ".join((cells[0], cells[2], cells[3], cells[5], cells[4])) + " |")
        backend_pages.append(
            f"### {match.group(1)}\n| Backend Field | English Value | Chinese Translation / Internal Note | 状态 | 来源 |\n"
            "|---|---|---|---|---|\n" + "\n".join(handoff_rows)
        )
    backend_text = "\n\n".join(backend_pages)
    description_text = "\n".join(
        f"### {name} - English\n{english}\n### {name} - Chinese Translation\n{chinese}\n"
        for name, english, chinese in descriptions
    )
    manual_text = f"""# Etsy 人工上架表
{MARKER}
Artifact: manual-handoff
Stage Contract: PD-07-v2
Stage Status: PASSED
SKU: SKU-001
Listing Readiness: READY
Blocking Fields: NONE
Source Listing Copy Contract: 2026-08-04-v5

## Etsy Title
- English Title: {title}
- Chinese Translation: 信念可以移山圆形玻璃挂饰

## Description
{description_text}
## 13 Etsy Tags
| 序号 | English Tag | Chinese Translation | 字符数 | 状态 |
|---|---|---|---|---|
{tag_rows}

## 图片上传顺序
| 顺序 | 文件路径 | 图片角色 | SHA256 | 状态 |
|---|---|---|---|---|
| 1 | {image['path']} | 主图 | {image['sha256']} | 已确认 |

{structured_text}

## Etsy 七页签人工字段
{backend_text}
"""
    manual = write(unit / "06_上架追踪" / "人工上架表.md", manual_text)
    image_manifest_entry = contract["artifacts"]["image-manifest"]
    manifest = write(unit / "06_上架追踪" / "listing_manifest.md", f"""# Listing 上架追踪档案
{MARKER}
Artifact: listing-manifest
Stage Contract: PD-07-v2
Stage Status: PASSED
SKU: SKU-001
Listing Readiness: READY
Blocking Fields: NONE

## 追溯摘要
- Reservation ID：reservation-001
- 销售模式：DIRECT
- 产品族扩展：NONE
- 正式设计数量：0
- 正式图片数量：1
- 视频状态：SKIPPED
- 生产源文件数量：1

## Artifact 与 SHA256
| Artifact | 精确相对路径 | SHA256 | Stage Status |
|---|---|---|---|
| image-manifest | {image_manifest_entry['path']} | {image_manifest_entry['sha256']} | PASSED |
| listing-copy | {copy_path.relative_to(unit).as_posix()} | {digest(copy_path)} | PASSED |
| video-prompt | SKIPPED | N/A | SKIPPED |
| manual-handoff | {manual.relative_to(unit).as_posix()} | {digest(manual)} | PASSED |

## 正式图片顺序
| 顺序 | 精确相对路径 | 图片角色 | SHA256 |
|---|---|---|---|
| 1 | {image['path']} | {image['image_role']} | {image['sha256']} |

## 上架状态
- 人工上架状态：未开始
- 当前阻塞：无
- 下一步唯一动作：人工上架
""")
    status_path = root / "项目状态.md"
    status_path.write_text(status_path.read_text(encoding="utf-8") + "SKU: SKU-001\n", encoding="utf-8")
    product = json.loads((root / "product_contract.json").read_text(encoding="utf-8"))
    product["artifacts"]["project-status"]["sha256"] = digest(status_path)
    json_write(root / "product_contract.json", product)
    contract["listing_readiness"] = "READY"
    contract["blocking_fields"] = []
    contract["video"] = {"status": "SKIPPED", "reason": "User declined video"}
    contract["artifacts"].update({
        "listing-copy": artifact(copy_path, unit, stage_contract="PD-05-v2"),
        "video-prompt": {"path": "", "stage_contract": "PD-06-v2", "status": "SKIPPED", "sha256": ""},
        "listing-manifest": artifact(manifest, unit, stage_contract="PD-07-v2"),
        "manual-handoff": artifact(manual, unit, stage_contract="PD-07-v2"),
    })
    contract["production_sources"] = [{"path": source.relative_to(unit).as_posix(), "sha256": digest(source)}]
    json_write(unit / "listing_unit_contract.json", contract)
    return unit, contract, manual


class StageValidatorTests(unittest.TestCase):
    def test_direct_product_stage_requires_initialized_unit_and_skips(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _unit, _contract = build_image_fixture(root, 1)
            result = run(STAGE_VALIDATOR, "--stage", "product", "--product-root", root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_video_prompt_sources_and_timing_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, contract = build_image_fixture(root, 1)
            copy_path = write(unit / "04_Listing文案" / "listing_copy.md", valid_copy())
            image_manifest_path = contract["artifacts"]["image-manifest"]["path"]
            copy_relative = copy_path.relative_to(unit).as_posix()
            video = write(unit / "07_视频提示词" / "15s_video_prompt.md", f"""# 15 秒视频提示词
{MARKER}
Artifact: video-prompt
Stage Contract: PD-06-v2
Stage Status: PASSED
SKU: SKU-001
Source Image Manifest: {image_manifest_path}
Source Listing Copy: {copy_relative}
Next Action: 执行 handoff

## 15-Second Video Prompt (English)
Show the exact round glass ornament in a quiet window setting for fifteen seconds.

## Shot Timing
- 0-5s: Show the complete product.
- 5-10s: Move closer to the glass surface.
- 10-15s: Return to the full product view.

## Product Lock
Keep the exact shape, material, message, and quantity.

## Negative Prompt / Avoid
Avoid extra products, altered text, or changed proportions.

## 中文操作者备注
- 仅生成视频提示词，不生成视频文件。
""")
            contract["listing_readiness"] = "READY"
            contract["blocking_fields"] = []
            contract["artifacts"]["listing-copy"] = artifact(copy_path, unit, stage_contract="PD-05-v2")
            contract["artifacts"]["video-prompt"] = artifact(video, unit, stage_contract="PD-06-v2")
            contract["video"] = {"status": "PASSED", "reason": ""}
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(STAGE_VALIDATOR, "--stage", "video", "--mode", "direct", "--product-root", root, "--listing-unit", unit)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            broken = video.read_text(encoding="utf-8").replace("10-15s:", "11-15s:")
            video.write_text(broken, encoding="utf-8")
            contract["artifacts"]["video-prompt"]["sha256"] = digest(video)
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(STAGE_VALIDATOR, "--stage", "video", "--mode", "direct", "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)

    def test_supported_official_image_counts(self) -> None:
        for count in (1, 7, 8, 13, 14, 20):
            with self.subTest(count=count), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                unit, _contract = build_theme_image_fixture(root, count)
                result = run(STAGE_VALIDATOR, "--stage", "images", "--mode", "theme", "--product-root", root, "--listing-unit", unit)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_more_than_twenty_images_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, _contract = build_theme_image_fixture(root, 21)
            result = run(STAGE_VALIDATOR, "--stage", "images", "--mode", "theme", "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)

    def test_preview_does_not_change_count_and_missing_official_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, contract = build_theme_image_fixture(root, 1)
            preview = write(unit / "03_Etsy图片" / "preview.png", png_bytes(300, 300))
            contract["assets"]["images"].append({"path": preview.relative_to(unit).as_posix(), "role": "preview", "sha256": digest(preview)})
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(STAGE_VALIDATOR, "--stage", "images", "--mode", "theme", "--product-root", root, "--listing-unit", unit)
            self.assertEqual(result.returncode, 0, result.stdout)
            (unit / contract["assets"]["images"][0]["path"]).unlink()
            result = run(STAGE_VALIDATOR, "--stage", "images", "--mode", "theme", "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)

    def test_date_sources(self) -> None:
        for source, confirmed in (("BUYER_PROVIDED", "2030-05-02"), ("EVENT_CONFIRMED", "2028-12-25")):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                unit, _ = build_theme_image_fixture(root, 1, source, confirmed)
                result = run(STAGE_VALIDATOR, "--stage", "images", "--mode", "theme", "--product-root", root, "--listing-unit", unit)
                self.assertEqual(result.returncode, 0, result.stdout)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, contract = build_theme_image_fixture(root, 1, "SAMPLE_CURRENT")
            manifest = unit / contract["artifacts"]["image-manifest"]["path"]
            manifest.write_text(manifest.read_text(encoding="utf-8").replace(date.today().isoformat(), "2000-01-01"), encoding="utf-8")
            contract["artifacts"]["image-manifest"]["sha256"] = digest(manifest)
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(STAGE_VALIDATOR, "--stage", "images", "--mode", "theme", "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)

    def test_direct_mode_requires_explicit_skips(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, contract = build_image_fixture(root, 1)
            contract["artifacts"]["theme-analysis"]["status"] = "PENDING"
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(STAGE_VALIDATOR, "--stage", "images", "--mode", "direct", "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)

    def test_asset_order_and_registered_extension_are_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, contract = build_image_fixture(root, 2)
            contract["assets"]["images"][1]["order"] = 1
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(STAGE_VALIDATOR, "--stage", "images", "--mode", "direct", "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, contract = build_image_fixture(root, 1)
            product_path = root / "product_contract.json"
            product = json.loads(product_path.read_text(encoding="utf-8"))
            product["product_family_extension"] = "UNKNOWN-v2"
            analysis_path = root / product["artifacts"]["product-analysis"]["path"]
            analysis_path.write_text(analysis_path.read_text(encoding="utf-8").replace("Product Family Extension: NONE", "Product Family Extension: UNKNOWN-v2"), encoding="utf-8")
            product["artifacts"]["product-analysis"]["sha256"] = digest(analysis_path)
            json_write(product_path, product)
            contract["product_family_extension"] = "UNKNOWN-v2"
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(STAGE_VALIDATOR, "--stage", "images", "--mode", "direct", "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)


class SkuReservationTests(unittest.TestCase):
    def test_plain_backtick_directory_and_concurrent_reservations(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "ABC-001_theme").mkdir()
            write(root / "上架生产索引.md", "| `ABC-002` | used |\n")
            write(root / "项目状态.md", "SKU: ABC-003\n")
            manifest = root / "old" / "listing_manifest.md"
            write(manifest, "SKU: `ABC-004`\n")
            write(root / "future.md", "下一未启动 SKU：ABC-999\n")
            with (root / "项目状态.md").open("a", encoding="utf-8") as handle:
                handle.write("Next Action: 下一未启动 SKU 为 ABC-005\n")
            first = run(SKU_RESERVER, "--product-root", root, "--start-sku", "ABC-001", "--listing-unit", "next")
            self.assertEqual(first.returncode, 0, first.stdout)
            self.assertIn('"sku": "ABC-005"', first.stdout)
            retry = run(SKU_RESERVER, "--product-root", root, "--start-sku", "ABC-001", "--listing-unit", "next")
            self.assertEqual(retry.returncode, 0, retry.stdout)
            self.assertIn('"sku": "ABC-005"', retry.stdout)
            def reserve_one(number: int) -> str:
                result = run(SKU_RESERVER, "--product-root", root, "--start-sku", "ABC-001", "--listing-unit", f"parallel-{number}")
                self.assertEqual(result.returncode, 0, result.stdout)
                return json.loads(result.stdout.splitlines()[1])["sku"]
            with ThreadPoolExecutor(max_workers=2) as executor:
                values = list(executor.map(reserve_one, (1, 2)))
            self.assertEqual(len(set(values)), 2)
            self.assertEqual(set(values), {"ABC-006", "ABC-007"})
            escaped = run(SKU_RESERVER, "--product-root", root, "--start-sku", "ABC-001", "--listing-unit", "../outside")
            self.assertNotEqual(escaped.returncode, 0)

    def test_cancelled_reservation_does_not_consume_sku(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / ".product-development" / "sku-reservations.json"
            json_write(state, {
                "contract_version": "2026-08-03-v2",
                "reservations": [{
                    "reservation_id": "cancelled-001",
                    "sku": "ABC-001",
                    "status": "CANCELLED",
                    "listing_unit": "abandoned",
                }],
            })
            result = run(SKU_RESERVER, "--product-root", root, "--start-sku", "ABC-001", "--listing-unit", "replacement")
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn('"sku": "ABC-001"', result.stdout)


class ListingCopyTests(unittest.TestCase):
    def validate_text(self, text: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as temporary:
            path = write(Path(temporary) / "listing_copy.md", text)
            return run(COPY_VALIDATOR, path)

    def test_valid_copy(self) -> None:
        result = self.validate_text(valid_copy())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_valid_structured_variations_and_custom_options(self) -> None:
        result = self.validate_text(valid_copy_with_options())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_variation_and_custom_option_limits_fail(self) -> None:
        cases = [
            valid_copy_with_options().replace(
                "Supported Axis Count: 1\n- Third Variation Capability: Not applicable",
                "Supported Axis Count: 3\n- Third Variation Capability: Not applicable",
                1,
            ),
            valid_copy_with_options().replace("| 5.00 | 已确认 / 产品事实 |", "| 0.10 | 已确认 / 产品事实 |", 1),
            valid_copy_with_options().replace("| 2 |  | dropdown |", "| 2 |  | labeled_upload |", 1),
        ]
        for text in cases:
            with self.subTest(case=cases.index(text)):
                self.assertNotEqual(self.validate_text(text).returncode, 0)

    def test_translation_number_duplicate_and_placeholder_fail(self) -> None:
        cases = [
            valid_copy().replace("24.00 美元", "25.00 美元", 1),
            valid_copy().replace("15毫米圆形", "10毫米圆形", 1),
            valid_copy().replace("信仰礼物", "Faith gift", 1),
            valid_copy().replace("spiritual decor", "faith gifts", 1),
            valid_copy().replace("Ornaments", "TBD", 1),
            valid_copy().replace("| Taxonomy ID | 硬性必填 | 1234 | 1234 类目编号 | 类目确认 | 已确认 |", "| Taxonomy ID | 硬性必填 | 1234 | 1234 类目编号 | 类目确认 | 条件不适用 |", 1),
        ]
        for text in cases:
            with self.subTest(case=cases.index(text)):
                self.assertNotEqual(self.validate_text(text).returncode, 0)

    def test_expected_sku_must_match(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = write(Path(temporary) / "listing_copy.md", valid_copy())
            result = run(COPY_VALIDATOR, path, "--expected-sku", "SKU-999")
            self.assertNotEqual(result.returncode, 0)


class HandoffTests(unittest.TestCase):
    def test_empty_manual_handoff_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit = root / "SKU-001_Test"
            unit.mkdir()
            manual = write(unit / "manual.md", "")
            manifest = write(unit / "manifest.md", "")
            copy = write(unit / "copy.md", "")
            json_write(root / "product_contract.json", {"artifacts": {}})
            json_write(unit / "listing_unit_contract.json", {
                "sku": "SKU-001", "listing_readiness": "BLOCKED", "blocking_fields": ["all"],
                "artifacts": {"manual-handoff": artifact(manual, unit), "listing-manifest": artifact(manifest, unit), "listing-copy": artifact(copy, unit)},
                "assets": {"images": []},
            })
            result = run(HANDOFF_VALIDATOR, "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("HANDOFF_INVALID", result.stdout)

    def test_complete_handoff_passes_and_missing_making_or_status_conflict_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, contract, manual = complete_handoff_fixture(root)
            result = run(STAGE_VALIDATOR, "--stage", "handoff", "--mode", "direct", "--skip-video", "--product-root", root, "--listing-unit", unit)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            original = manual.read_text(encoding="utf-8")
            manual.write_text(original.replace("| Who made it? |", "| Missing making field |"), encoding="utf-8")
            contract["artifacts"]["manual-handoff"]["sha256"] = digest(manual)
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(HANDOFF_VALIDATOR, "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)
            manual.write_text(original.replace("Listing Readiness: READY", "Listing Readiness: NEEDS_CONFIRMATION"), encoding="utf-8")
            contract["artifacts"]["manual-handoff"]["sha256"] = digest(manual)
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(HANDOFF_VALIDATOR, "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)

    def test_empty_listing_manifest_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, contract, _manual = complete_handoff_fixture(root)
            manifest = unit / contract["artifacts"]["listing-manifest"]["path"]
            manifest.write_text(
                f"{MARKER}\nArtifact: listing-manifest\nStage Contract: PD-07-v2\n"
                "Stage Status: PASSED\nSKU: SKU-001\nListing Readiness: READY\nBlocking Fields: NONE\n",
                encoding="utf-8",
            )
            contract["artifacts"]["listing-manifest"]["sha256"] = digest(manifest)
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(HANDOFF_VALIDATOR, "--product-root", root, "--listing-unit", unit)
            self.assertNotEqual(result.returncode, 0)


class AcrylicTests(unittest.TestCase):
    def build(self, root: Path) -> tuple[Path, dict, dict[str, Path]]:
        unit = root / "AK-001_Test"
        unit.mkdir()
        manifest = write(unit / "acrylic.md", f"{MARKER}\nArtifact: acrylic-production-manifest\nExtension Contract: ACRYLIC-15MM-v2\nStage Status: PASSED\n")
        paths: dict[str, Path] = {}
        for key in ("clean_master", "contour_base", "front_artwork_base", "example_preview", "contour_production", "front_artwork", "flat_front_master"):
            paths[key] = write(unit / f"{key}.png", png_bytes(64, 64))
        paths["text_layers"] = write(unit / "text_layers.json", json.dumps({"fields": [{"id": name, "required": False} for name in ("name", "date", "message")]}, ensure_ascii=False))
        relationships = {
            "contour_production": {"source_sha256": digest(paths["contour_base"])},
            "front_artwork": {"source_sha256": digest(paths["front_artwork_base"])},
            "flat_front_master": {"source_sha256": digest(paths["clean_master"])},
        }
        paths["template_info"] = write(unit / "template_info.json", json.dumps({"contract_version": "ACRYLIC-15MM-v2", "production_relationships": relationships}, ensure_ascii=False))
        assets = {}
        for key, path in paths.items():
            assets[key] = {"path": path.relative_to(unit).as_posix(), "sha256": digest(path)}
            if path.suffix == ".png":
                assets[key].update({"width": 64, "height": 64})
        json_write(root / "product_contract.json", {
            "contract_version": "2026-08-03-v2",
            "artifact": "product-contract",
            "product_family_extension": "ACRYLIC-15MM-v2",
        })
        contract = {
            "contract_version": "2026-08-03-v2",
            "artifact": "listing-unit-contract",
            "product_family_extension": "ACRYLIC-15MM-v2",
            "extensions": {"ACRYLIC-15MM-v2": {
                "contract_version": "ACRYLIC-15MM-v2",
                "manifest": artifact(manifest, unit),
                "assets": assets,
            }},
        }
        json_write(unit / "listing_unit_contract.json", contract)
        return unit, contract, paths

    def test_real_png_passes_and_empty_png_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit, contract, paths = self.build(root)
            result = run(ACRYLIC_VALIDATOR, "--product-root", root, "--listing-unit", unit, "--stage", "design")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            paths["clean_master"].write_bytes(b"")
            contract["extensions"]["ACRYLIC-15MM-v2"]["assets"]["clean_master"]["sha256"] = digest(paths["clean_master"])
            json_write(unit / "listing_unit_contract.json", contract)
            result = run(ACRYLIC_VALIDATOR, "--product-root", root, "--listing-unit", unit, "--stage", "design")
            self.assertNotEqual(result.returncode, 0)


class MigrationTests(unittest.TestCase):
    def test_scan_then_apply(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write(root / "01_产品分析报告.md", "Product Development Contract: 2026-08-03-v1\nArtifact: product-analysis\n")
            unit = root / "LCG-072_Old"
            write(unit / "04_Listing文案" / "listing_copy.md", "Listing Copy Contract: 2026-08-03-v3\nSKU: `LCG-072`\n")
            image = write(unit / "03_Etsy图片" / "01_main.png", png_bytes(2000, 2000))
            scan = run(MIGRATOR, "--product-root", root, "--listing-unit", unit, "--scan")
            self.assertEqual(scan.returncode, 0, scan.stdout)
            self.assertFalse((root / "product_contract.json").exists())
            applied = run(MIGRATOR, "--product-root", root, "--listing-unit", unit, "--apply")
            self.assertEqual(applied.returncode, 0, applied.stdout + applied.stderr)
            self.assertTrue((root / "product_contract.json").is_file())
            contract = json.loads((unit / "listing_unit_contract.json").read_text(encoding="utf-8"))
            self.assertEqual(contract["artifacts"]["listing-copy"]["status"], "REWORK")
            self.assertEqual(len(contract["assets"]["images"]), 1)
            self.assertEqual(digest(image), contract["assets"]["images"][0]["sha256"])
            self.assertEqual(contract["assets"]["images"][0]["order"], 1)
            self.assertEqual(contract["asset_counts"]["images_accepted"], 1)
            self.assertTrue(any((root / "migration_backups").rglob("listing_copy.md")))

    def test_current_markers_without_structure_are_rework(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit = root / "LCG-073_Empty"
            write(
                unit / "04_Listing文案" / "listing_copy.md",
                f"{MARKER}\nArtifact: listing-copy\nStage Contract: PD-05-v2\n"
                "Stage Status: PASSED\nListing Copy Contract: 2026-08-04-v5\nSKU: LCG-073\n",
            )
            applied = run(MIGRATOR, "--product-root", root, "--listing-unit", unit, "--apply")
            self.assertEqual(applied.returncode, 0, applied.stdout + applied.stderr)
            contract = json.loads((unit / "listing_unit_contract.json").read_text(encoding="utf-8"))
            self.assertEqual(contract["artifacts"]["listing-copy"]["status"], "REWORK")
            self.assertTrue(any((root / "migration_backups").rglob("listing_copy.md")))


class PortableBundleTests(unittest.TestCase):
    def test_absolute_paths_and_secret_values_are_detected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path_file = write(root / "path.md", "C:" + "/" + "Users/admin/project\n" + "/" + "Users/alice/project\n")
            secret_file = write(root / "secret.ps1", '$env:OPENAI_API_KEY = "sk-' + "a" * 32 + '"\n')
            template_file = write(root / "template.ps1", '$env:OPENAI_API_KEY = "<your API key>"\n')
            self.assertTrue(scan_absolute_paths(path_file))
            self.assertTrue(scan_credentials(secret_file))
            self.assertFalse(scan_credentials(template_file))

class MahjongTests(unittest.TestCase):
    def test_design_and_images_fail_at_their_own_gates(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            unit = root / "USMJ-999_Test"
            unit.mkdir()
            for stage in ("design", "images"):
                result = run(USMJ_VALIDATOR, "--product-root", root, "--listing-unit", unit, "--stage", stage)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("failed", result.stdout.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
