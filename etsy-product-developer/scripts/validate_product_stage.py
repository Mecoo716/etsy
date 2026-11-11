#!/usr/bin/env python3
"""Validate the portable Etsy product-development v2 stage contracts."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

from contract_common import (
    CONTRACT_MARKER,
    CONTRACT_VERSION,
    ContractError,
    LISTING_READINESS,
    STAGE_STATUSES,
    field,
    level2_block,
    png_info,
    read_json,
    read_text,
    require_field,
    resolve_portable_path,
    sha256_file,
    table_rows,
    validate_declared_file,
)


ARTIFACT_CONTRACTS = {
    "product-analysis": "PD-01-v2",
    "visual-lock": "PD-01-v2",
    "theme-analysis": "PD-02-v2",
    "design-manifest": "PD-03-v2",
    "image-manifest": "PD-04-v2",
    "listing-copy": "PD-05-v2",
    "video-prompt": "PD-06-v2",
    "listing-manifest": "PD-07-v2",
    "manual-handoff": "PD-07-v2",
}

PRODUCT_ARTIFACT_CONTRACTS = {
    "product-analysis": "PD-01-v2",
    "visual-lock": "PD-01-v2",
    "project-status": "PD-WORKFLOW-v2",
    "production-index": "PD-WORKFLOW-v2",
}

LISTING_ARTIFACT_CONTRACTS = {
    name: value for name, value in ARTIFACT_CONTRACTS.items()
    if name not in {"product-analysis", "visual-lock"}
}

STAGE_ARTIFACTS = {
    "theme": ["theme-analysis"],
    "design": ["theme-analysis", "design-manifest"],
    "images": ["theme-analysis", "design-manifest", "image-manifest"],
    "copy": ["theme-analysis", "design-manifest", "image-manifest", "listing-copy"],
    "video": [
        "theme-analysis",
        "design-manifest",
        "image-manifest",
        "listing-copy",
        "video-prompt",
    ],
    "handoff": [
        "theme-analysis",
        "design-manifest",
        "image-manifest",
        "listing-copy",
        "video-prompt",
        "listing-manifest",
        "manual-handoff",
    ],
    "all": [
        "theme-analysis",
        "design-manifest",
        "image-manifest",
        "listing-copy",
        "video-prompt",
        "listing-manifest",
        "manual-handoff",
    ],
}


class Validator:
    def __init__(
        self,
        product_root: Path,
        listing_unit: Path | None,
        stage: str,
        mode: str,
        skip_video: bool,
    ) -> None:
        self.product_root = product_root.resolve()
        self.listing_unit = listing_unit.resolve() if listing_unit else None
        self.stage = stage
        self.mode = mode
        self.skip_video = skip_video
        self.errors: list[str] = []
        self.product: dict[str, Any] = {}
        self.unit: dict[str, Any] = {}
        self.product_paths: dict[str, Path] = {}
        self.unit_paths: dict[str, Path] = {}
        self.extension_registry: dict[str, Any] = {}

    def fail(self, message: str) -> None:
        if message not in self.errors:
            self.errors.append(message)

    def capture(self, action: Any) -> Any:
        try:
            return action()
        except ContractError as exc:
            self.fail(str(exc))
            return None

    def validate_machine_contracts(self) -> None:
        if not self.product_root.is_dir():
            self.fail(f"产品根目录不存在：{self.product_root}")
            return
        product_path = self.product_root / "product_contract.json"
        self.product = self.capture(lambda: read_json(product_path)) or {}
        if not self.product:
            return
        if self.product.get("contract_version") != CONTRACT_VERSION:
            self.fail("product_contract.json 合同版本不是 2026-08-03-v2")
        if self.product.get("artifact") != "product-contract":
            self.fail("product_contract.json 的 artifact 不正确")
        sales_mode = self.product.get("sales_mode")
        if sales_mode not in {"THEME", "DIRECT"}:
            self.fail("product_contract.json 缺少有效 sales_mode")
        expected_mode = "DIRECT" if self.mode == "direct" else "THEME"
        if self.stage != "product" and sales_mode != expected_mode:
            self.fail("命令 mode 与 product_contract.json 不一致")
        extension = str(self.product.get("product_family_extension", ""))
        registry_path = Path(__file__).resolve().parents[1] / "references" / "extensions.json"
        registry = self.capture(lambda: read_json(registry_path)) or {}
        self.extension_registry = registry.get("extensions", {}) if isinstance(registry.get("extensions"), dict) else {}
        if extension != "NONE" and extension not in self.extension_registry:
            self.fail("产品族扩展必须使用 extensions.json 中已登记的 v2 合同")
        sku_rule = self.product.get("sku")
        if not isinstance(sku_rule, dict):
            self.fail("product_contract.json 缺少 SKU 规则")
        else:
            prefix = sku_rule.get("prefix")
            width = sku_rule.get("width")
            starting_number = sku_rule.get("starting_number")
            if not isinstance(prefix, str) or not prefix or not isinstance(width, int) or width < 1 or not isinstance(starting_number, int) or starting_number < 0:
                self.fail("product_contract.json 的 SKU 规则无效")
        artifacts = self.product.get("artifacts")
        if not isinstance(artifacts, dict):
            self.fail("product_contract.json 缺少 artifacts")
        else:
            for name in ("product-analysis", "visual-lock", "project-status", "production-index"):
                entry = artifacts.get(name)
                if not isinstance(entry, dict):
                    self.fail(f"product_contract.json 缺少 Artifact：{name}")
                    continue
                if entry.get("stage_contract") != PRODUCT_ARTIFACT_CONTRACTS[name]:
                    self.fail(f"产品级 Artifact 合同不一致：{name}")
                if entry.get("status") not in STAGE_STATUSES:
                    self.fail(f"产品级 Artifact 状态无效：{name}")
                    continue
                if entry.get("status") != "PASSED":
                    self.fail(f"产品级 Artifact 未通过：{name}")
                    continue
                path = self.capture(
                    lambda e=entry, n=name: validate_declared_file(
                        self.product_root, e, f"产品级 Artifact {n}"
                    )
                )
                if path:
                    self.product_paths[name] = path

        if self.stage == "product" and sales_mode != "DIRECT":
            return
        if self.stage == "product" and sales_mode == "DIRECT" and self.listing_unit is None:
            declared_unit = str(self.product.get("current_listing_unit", "")).strip()
            if not declared_unit:
                self.fail("DIRECT 产品在 PD-01 必须声明 current_listing_unit")
                return
            self.listing_unit = self.capture(
                lambda: resolve_portable_path(self.product_root, declared_unit, "current_listing_unit")
            )
        if self.listing_unit is None or not self.listing_unit.is_dir():
            self.fail("ListingUnit 必须是存在的目录")
            return
        try:
            relative_unit = self.listing_unit.relative_to(self.product_root).as_posix()
        except ValueError:
            self.fail("ListingUnit 必须位于产品根目录内")
            return
        declared_unit = str(self.product.get("current_listing_unit", "")).strip()
        if not declared_unit:
            self.fail("product_contract.json 缺少 current_listing_unit")
        else:
            declared_path = self.capture(
                lambda: resolve_portable_path(self.product_root, declared_unit, "current_listing_unit")
            )
            if declared_path and declared_path != self.listing_unit:
                self.fail("current_listing_unit 与命令指定的 Listing 单元不一致")
        self.unit = self.capture(
            lambda: read_json(self.listing_unit / "listing_unit_contract.json")
        ) or {}
        if not self.unit:
            return
        if self.unit.get("contract_version") != CONTRACT_VERSION:
            self.fail("listing_unit_contract.json 合同版本不是 2026-08-03-v2")
        if self.unit.get("artifact") != "listing-unit-contract":
            self.fail("listing_unit_contract.json 的 artifact 不正确")
        if self.unit.get("sales_mode") != sales_mode:
            self.fail("Listing 单元销售模式与产品合同不一致")
        if self.unit.get("product_family_extension") != extension:
            self.fail("Listing 单元产品族扩展与产品合同不一致")
        unit_artifacts = self.unit.get("artifacts")
        if not isinstance(unit_artifacts, dict):
            self.fail("listing_unit_contract.json 缺少 artifacts")
        else:
            for name, expected_contract in LISTING_ARTIFACT_CONTRACTS.items():
                entry = unit_artifacts.get(name)
                if not isinstance(entry, dict):
                    self.fail(f"listing_unit_contract.json 缺少标准 Artifact：{name}")
                    continue
                if entry.get("stage_contract") != expected_contract:
                    self.fail(f"Listing Artifact 合同不一致：{name}")
                if entry.get("status") not in STAGE_STATUSES:
                    self.fail(f"Listing Artifact 状态无效：{name}")
        counts = self.unit.get("asset_counts")
        if not isinstance(counts, dict):
            self.fail("listing_unit_contract.json 缺少 asset_counts")
        else:
            for name in ("design_expected", "design_accepted", "images_expected", "images_accepted"):
                if not isinstance(counts.get(name), int) or counts[name] < 0:
                    self.fail(f"asset_counts.{name} 必须是非负整数")
        sku = str(self.unit.get("sku", "")).strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*\d+", sku):
            self.fail("listing_unit_contract.json 缺少有效 SKU")
        elif (
            sales_mode == "THEME"
            and not self.unit.get("legacy_directory", False)
            and not self.listing_unit.name.startswith(sku)
        ):
            self.fail("主题目录名称没有以当前 SKU 开头")
        readiness = self.unit.get("listing_readiness")
        if readiness not in LISTING_READINESS:
            self.fail("listing_unit_contract.json 缺少有效 listing_readiness")
        blockers = self.unit.get("blocking_fields")
        if not isinstance(blockers, list):
            self.fail("listing_unit_contract.json 的 blocking_fields 必须是数组")
        elif readiness == "READY" and blockers:
            self.fail("Listing Readiness 为 READY 时不能保留阻塞字段")
        elif readiness in {"NEEDS_CONFIRMATION", "BLOCKED"} and not blockers:
            self.fail("非 READY 状态必须列出 blocking_fields")
        reservation_id = str(self.unit.get("sku_reservation_id", "")).strip()
        reservation_path = self.product_root / ".product-development" / "sku-reservations.json"
        if not reservation_id:
            self.fail("listing_unit_contract.json 缺少 sku_reservation_id")
        elif not reservation_path.is_file():
            self.fail("缺少 SKU 预留记录")
        else:
            reservations = self.capture(lambda: read_json(reservation_path)) or {}
            records = reservations.get("reservations", [])
            matches = [
                item for item in records
                if isinstance(item, dict) and item.get("reservation_id") == reservation_id
            ] if isinstance(records, list) else []
            if len(matches) != 1:
                self.fail("sku_reservation_id 没有唯一预留记录")
            elif matches[0].get("sku") != sku or matches[0].get("status") not in {"RESERVED", "COMMITTED"}:
                self.fail("SKU 与预留记录不一致")

    def validate_markdown_artifact(self, name: str) -> None:
        if not self.listing_unit:
            return
        artifacts = self.unit.get("artifacts", {})
        entry = artifacts.get(name) if isinstance(artifacts, dict) else None
        if not isinstance(entry, dict):
            self.fail(f"listing_unit_contract.json 缺少 Artifact：{name}")
            return
        if entry.get("stage_contract") != ARTIFACT_CONTRACTS[name]:
            self.fail(f"Listing Artifact 合同不一致：{name}")
        if entry.get("status") != "PASSED":
            self.fail(f"Listing Artifact 未通过：{name}")
            return
        path = self.capture(
            lambda: validate_declared_file(self.listing_unit, entry, f"Listing Artifact {name}")
        )
        if not path:
            return
        self.unit_paths[name] = path
        text = self.capture(lambda: read_text(path))
        if text is None:
            return
        required = (
            CONTRACT_MARKER,
            f"Artifact: {name}",
            f"Stage Contract: {ARTIFACT_CONTRACTS[name]}",
            "Stage Status: PASSED",
        )
        for marker in required:
            if marker not in text:
                self.fail(f"{name} 缺少标识：{marker}")

    def validate_product_artifacts(self) -> None:
        analysis_planned_count: int | None = None
        for name in ("product-analysis", "visual-lock"):
            path = self.product_paths.get(name)
            if not path:
                continue
            text = self.capture(lambda p=path: read_text(p))
            if text is None:
                continue
            for marker in (
                CONTRACT_MARKER,
                f"Artifact: {name}",
                f"Stage Contract: {ARTIFACT_CONTRACTS[name]}",
                "Stage Status: PASSED",
            ):
                if marker not in text:
                    self.fail(f"{name} 缺少标识：{marker}")
            required_sections = {
                "product-analysis": (
                    "## 1. 产品事实", "## 2. 产品类型判定", "## 3. 设计资产计划",
                    "## 4. Listing 图片角色计划", "## 5. Etsy 上架事实边界", "## 6. 风险与阻塞",
                ),
                "visual-lock": (
                    "## 1. 产品外观锁定", "## 2. 设计锁定",
                    "## 3. Listing 图片角色计划", "## 4. 返工传播",
                ),
            }[name]
            for section_name in required_sections:
                if section_name not in text:
                    self.fail(f"{name} 缺少章节：{section_name}")
            if not re.search(r"(?m)^Next Action:\s*\S.+$", text):
                self.fail(f"{name} 缺少唯一 Next Action")
            if name == "product-analysis":
                if field(text, "Sales Mode") != self.product.get("sales_mode"):
                    self.fail("product-analysis Sales Mode 与机器合同不一致")
                if field(text, "Product Family Extension") != self.product.get("product_family_extension"):
                    self.fail("product-analysis 产品族扩展与机器合同不一致")
                if field(text, "Evidence Status") != "CONFIRMED":
                    self.fail("product-analysis Evidence Status 必须为 CONFIRMED")
                fact_rows = [
                    row for row in table_rows(level2_block(text, "1. 产品事实"))
                    if row and row[0] != "事实项"
                ]
                if len(fact_rows) < 7 or any(len(row) < 4 or not row[1] or not row[2] or row[3] != "已确认" for row in fact_rows):
                    self.fail("product-analysis 产品事实必须逐项填写值、证据路径和已确认状态")
                plan_rows = [
                    row for row in table_rows(level2_block(text, "4. Listing 图片角色计划"))
                    if row and row[0] != "顺序" and len(row) >= 7 and row[6] == "是"
                ]
                if not plan_rows or any(not row[1] or not row[2] or not row[3] or not row[4] or not row[5] for row in plan_rows):
                    self.fail("product-analysis 缺少完整正式 Listing 图片角色计划")
                analysis_planned_count = len(plan_rows)
            else:
                image_count = field(text, "Listing Image Count")
                if not image_count or not image_count.isdigit() or int(image_count) < 1:
                    self.fail("visual-lock Listing Image Count 必须是正整数")
                plan_rows = [
                    row for row in table_rows(level2_block(text, "3. Listing 图片角色计划"))
                    if row and row[0] != "顺序" and len(row) >= 7 and row[6] == "是"
                ]
                if image_count and image_count.isdigit() and len(plan_rows) != int(image_count):
                    self.fail("visual-lock 图片角色计划数量与 Listing Image Count 不一致")
                if image_count and image_count.isdigit() and analysis_planned_count is not None and int(image_count) != analysis_planned_count:
                    self.fail("product-analysis 与 visual-lock 的正式图片计划数量不一致")
                if any(not row[1] or not row[2] or not row[3] or not row[4] or not row[5] for row in plan_rows):
                    self.fail("visual-lock 正式图片角色计划存在空字段")
        status_path = self.product_paths.get("project-status")
        if status_path:
            text = self.capture(lambda: read_text(status_path)) or ""
            for marker in (CONTRACT_MARKER, "Artifact: project-status", "Workflow Contract: PD-WORKFLOW-v2"):
                if marker not in text:
                    self.fail(f"project-status 缺少标识：{marker}")
            if not re.search(r"(?m)^Workflow Status: (ACTIVE|BLOCKED|COMPLETED)\s*$", text):
                self.fail("project-status 缺少有效 Workflow Status")
            if not re.search(r"(?m)^Next Action:\s*\S.+$", text):
                self.fail("project-status 缺少唯一 Next Action")
        index_path = self.product_paths.get("production-index")
        if index_path:
            text = self.capture(lambda: read_text(index_path)) or ""
            for marker in (CONTRACT_MARKER, "Artifact: production-index", "Workflow Contract: PD-WORKFLOW-v2", "Artifact Status: ACTIVE"):
                if marker not in text:
                    self.fail(f"production-index 缺少标识：{marker}")

    def validate_mode_skips(self) -> None:
        if not self.unit:
            return
        artifacts = self.unit.get("artifacts", {})
        if self.mode == "direct":
            for name in ("theme-analysis", "design-manifest"):
                entry = artifacts.get(name)
                if not isinstance(entry, dict) or entry.get("status") != "SKIPPED":
                    self.fail(f"成品直售型必须把 {name} 标记为 SKIPPED")

    def validate_theme_analysis(self) -> None:
        path = self.unit_paths.get("theme-analysis")
        if not path:
            return
        text = self.capture(lambda: read_text(path)) or ""
        for section_name in ("## 主题身份与买家意图", "## 设计决策", "## 正式设计资产计划", "## 下游约束"):
            if section_name not in text:
                self.fail(f"theme-analysis 缺少章节：{section_name}")
        if field(text, "SKU").strip("`") != str(self.unit.get("sku", "")):
            self.fail("theme-analysis SKU 与机器合同不一致")
        design_mode = field(text, "Design Mode") or ""
        if not design_mode or "待确认" in design_mode:
            self.fail("theme-analysis 缺少已确认 Design Mode")
        count = field(text, "Design Count") or ""
        if not count.isdigit() or int(count) < 1:
            self.fail("theme-analysis Design Count 必须是正整数")
        plan_rows = [
            row for row in table_rows(level2_block(text, "正式设计资产计划"))
            if row and row[0] != "序号" and len(row) >= 6 and row[5] == "是"
        ]
        if count.isdigit() and len(plan_rows) != int(count):
            self.fail("theme-analysis 正式设计计划数量与 Design Count 不一致")
        if any(not row[1] or not row[2] or not row[3] or not row[4] for row in plan_rows):
            self.fail("theme-analysis 正式设计计划存在空字段")
        date_source = field(text, "Date Source")
        if date_source not in {"NONE", "SAMPLE_CURRENT", "BUYER_PROVIDED", "EVENT_CONFIRMED"}:
            self.fail("theme-analysis 缺少有效 Date Source")
        elif date_source == "SAMPLE_CURRENT" and field(text, "Sample Date") != date.today().isoformat():
            self.fail("theme-analysis 示例日期不是执行当天")
        elif date_source in {"BUYER_PROVIDED", "EVENT_CONFIRMED"}:
            confirmed = field(text, "Confirmed Date")
            try:
                date.fromisoformat(confirmed or "")
            except ValueError:
                self.fail("theme-analysis Confirmed Date 不是有效 ISO 日期")
        reservation_id = str(self.unit.get("sku_reservation_id", ""))
        if reservation_id not in text:
            self.fail("theme-analysis 未记录当前 Reservation ID")

    def validate_assets(self, asset_type: str, manifest_name: str) -> None:
        if not self.listing_unit:
            return
        assets = self.unit.get("assets", {})
        entries = assets.get(asset_type) if isinstance(assets, dict) else None
        if not isinstance(entries, list):
            self.fail(f"listing_unit_contract.json 缺少 assets.{asset_type}")
            return
        official = [entry for entry in entries if isinstance(entry, dict) and entry.get("role") == "official"]
        if not official:
            self.fail(f"assets.{asset_type} 没有正式资产")
            return
        orders = [entry.get("order") for entry in official]
        if orders != list(range(1, len(official) + 1)):
            self.fail(f"assets.{asset_type} 的正式资产 order 必须从 1 连续递增")
        required_detail = "image_role" if asset_type == "images" else "purpose"
        for index, entry in enumerate(official, 1):
            if not isinstance(entry.get(required_detail), str) or not str(entry.get(required_detail)).strip():
                self.fail(f"{asset_type} 正式资产 #{index} 缺少 {required_detail}")
        if asset_type == "images":
            policy_path = Path(__file__).resolve().parents[1] / "references" / "etsy_policy.json"
            policy = self.capture(lambda: read_json(policy_path)) or {}
            maximum = int(policy.get("physical_listing", {}).get("max_photos", 20))
            if len(official) > maximum:
                self.fail(f"正式 Listing 图片超过 Etsy 当前上限 {maximum}")
        declared_paths = [str(entry.get("path", "")).lower() for entry in official]
        if len(set(declared_paths)) != len(declared_paths):
            self.fail(f"assets.{asset_type} 存在重复正式路径")
        for index, entry in enumerate(official, 1):
            path = self.capture(
                lambda e=entry, i=index: validate_declared_file(
                    self.listing_unit, e, f"{asset_type} 正式资产 #{i}"
                )
            )
            if path and asset_type == "images":
                try:
                    width, height, _color_type = png_info(path)
                    if (width, height) != (2000, 2000):
                        self.fail(f"Listing 图片不是 2000x2000：{entry.get('path')}")
                    if entry.get("width") != width or entry.get("height") != height:
                        self.fail(f"Listing 图片声明像素与实际不一致：{entry.get('path')}")
                except ContractError as exc:
                    self.fail(str(exc))
        manifest_path = self.unit_paths.get(manifest_name)
        if not manifest_path:
            return
        text = self.capture(lambda: read_text(manifest_path)) or ""
        expected = field(text, "Expected Asset Count")
        accepted = field(text, "Accepted Asset Count")
        if expected != str(len(official)) or accepted != str(len(official)):
            self.fail(f"{manifest_name} 数量与正式资产清单不一致")
        counts = self.unit.get("asset_counts", {})
        prefix = "images" if asset_type == "images" else "design"
        if isinstance(counts, dict):
            if counts.get(f"{prefix}_expected") != len(official) or counts.get(f"{prefix}_accepted") != len(official):
                self.fail(f"asset_counts 的 {prefix} 数量与正式资产清单不一致")
        date_source = field(text, "Date Source")
        if date_source not in {"NONE", "SAMPLE_CURRENT", "BUYER_PROVIDED", "EVENT_CONFIRMED"}:
            self.fail(f"{manifest_name} 缺少有效 Date Source")
        elif date_source == "SAMPLE_CURRENT" and field(text, "Sample Date") != date.today().isoformat():
            self.fail(f"{manifest_name} 的示例日期不是执行当天")
        elif date_source in {"BUYER_PROVIDED", "EVENT_CONFIRMED"}:
            confirmed = field(text, "Confirmed Date")
            if not confirmed:
                self.fail(f"{manifest_name} 缺少 Confirmed Date")
            else:
                try:
                    date.fromisoformat(confirmed)
                except ValueError:
                    self.fail(f"{manifest_name} 的 Confirmed Date 不是 ISO 日期")
        comparison_path = self.product_paths.get("visual-lock") if asset_type == "images" else self.unit_paths.get("theme-analysis")
        comparison_field = "Listing Image Count" if asset_type == "images" else "Design Count"
        if comparison_path:
            source_text = self.capture(lambda: read_text(comparison_path)) or ""
            if field(source_text, comparison_field) != str(len(official)):
                self.fail(f"{comparison_field} 与正式资产数量不一致")

    def validate_copy(self) -> None:
        path = self.unit_paths.get("listing-copy")
        if not path:
            return
        text = self.capture(lambda: read_text(path)) or ""
        expected_sku = str(self.unit.get("sku", ""))
        if field(text, "SKU").strip("`") != expected_sku:
            self.fail("listing-copy SKU 与 Listing 单元机器合同不一致")
        readiness = str(self.unit.get("listing_readiness", ""))
        if field(text, "Listing Readiness") != readiness:
            self.fail("listing-copy Listing Readiness 与机器合同不一致")
        declared_blockers = field(text, "Blocking Fields") or ""
        blockers = self.unit.get("blocking_fields", [])
        if isinstance(blockers, list):
            if readiness == "READY" and declared_blockers.upper() != "NONE":
                self.fail("listing-copy READY 状态仍有阻塞项")
            if readiness != "READY" and not all(str(item).lower() in declared_blockers.lower() for item in blockers):
                self.fail("listing-copy 未同步机器合同全部阻塞项")
        skill_root = Path(__file__).resolve().parents[2]
        script = skill_root / "etsy-listing-copywriter" / "scripts" / "validate_listing_copy.py"
        result = subprocess.run(
            [sys.executable, str(script), str(path), "--expected-sku", expected_sku],
            text=True,
            capture_output=True,
            encoding="utf-8",
        )
        if result.stdout:
            print(result.stdout.rstrip())
        if result.stderr:
            print(result.stderr.rstrip())
        if result.returncode:
            self.fail("listing-copy 未通过 v5 校验")

    def validate_video(self) -> None:
        if self.skip_video:
            video = self.unit.get("video", {})
            if not isinstance(video, dict) or video.get("status") != "SKIPPED" or not video.get("reason"):
                self.fail("跳过视频时必须在机器合同记录 SKIPPED 和原因")
            artifacts = self.unit.get("artifacts", {})
            entry = artifacts.get("video-prompt") if isinstance(artifacts, dict) else None
            if not isinstance(entry, dict) or entry.get("status") != "SKIPPED" or entry.get("path") or entry.get("sha256"):
                self.fail("跳过视频时 video-prompt Artifact 必须为空路径、空 SHA256 且状态为 SKIPPED")
            return
        path = self.unit_paths.get("video-prompt")
        if not path:
            return
        text = self.capture(lambda: read_text(path)) or ""
        if field(text, "SKU").strip("`") != str(self.unit.get("sku", "")):
            self.fail("video-prompt SKU 与机器合同不一致")
        expected_sources = {
            "Source Image Manifest": self.unit.get("artifacts", {}).get("image-manifest", {}).get("path"),
            "Source Listing Copy": self.unit.get("artifacts", {}).get("listing-copy", {}).get("path"),
        }
        for name, expected in expected_sources.items():
            if field(text, name).strip("`") != str(expected or ""):
                self.fail(f"video-prompt {name} 与机器合同不一致")
        for section_name in ("15-Second Video Prompt (English)", "Shot Timing", "Product Lock", "Negative Prompt / Avoid", "中文操作者备注"):
            block = level2_block(text, section_name)
            if not block.strip():
                self.fail(f"video-prompt 缺少有效章节内容：{section_name}")
        timing = level2_block(text, "Shot Timing")
        for marker in ("0-5s:", "5-10s:", "10-15s:"):
            if not re.search(rf"(?m)^-\s*{re.escape(marker)}\s*\S.+$", timing):
                self.fail(f"video-prompt 缺少有效镜头段：{marker}")
        video = self.unit.get("video", {})
        if not isinstance(video, dict) or video.get("status") != "PASSED":
            self.fail("存在视频提示词时机器合同 video.status 必须为 PASSED")

    def validate_handoff(self) -> None:
        if not self.listing_unit:
            return
        skill_root = Path(__file__).resolve().parents[2]
        script = skill_root / "etsy-listing-handoff" / "scripts" / "validate_handoff.py"
        result = subprocess.run(
            [sys.executable, str(script), "--product-root", str(self.product_root), "--listing-unit", str(self.listing_unit)],
            text=True,
            capture_output=True,
            encoding="utf-8",
        )
        if result.stdout:
            print(result.stdout.rstrip())
        if result.stderr:
            print(result.stderr.rstrip())
        if result.returncode:
            self.fail("manual-handoff 未通过内容校验")

    def validate_extension(self) -> None:
        extension = self.product.get("product_family_extension")
        if extension == "NONE" or self.stage == "product" or not self.listing_unit:
            return
        config = self.extension_registry.get(extension) if isinstance(self.extension_registry, dict) else None
        if not isinstance(config, dict):
            self.fail(f"产品族扩展未登记：{extension}")
            return
        normalized_stage = "handoff" if self.stage == "all" else self.stage
        if normalized_stage not in config.get("stages", []):
            return
        skills_root = Path(__file__).resolve().parents[2]
        script = skills_root / str(config.get("skill", "")) / str(config.get("script", ""))
        if not script.is_file():
            self.fail(f"产品族扩展验证器不存在：{extension}")
            return
        result = subprocess.run(
            [
                sys.executable,
                str(script),
                "--product-root",
                str(self.product_root),
                "--listing-unit",
                str(self.listing_unit),
                "--stage",
                normalized_stage,
            ],
            text=True,
            capture_output=True,
            encoding="utf-8",
        )
        if result.stdout:
            print(result.stdout.rstrip())
        if result.stderr:
            print(result.stderr.rstrip())
        if result.returncode:
            self.fail(f"产品族扩展校验失败：{extension} / {normalized_stage}")

    def run(self) -> int:
        self.validate_machine_contracts()
        self.validate_product_artifacts()
        if self.stage == "product":
            if self.product.get("sales_mode") == "DIRECT":
                self.validate_mode_skips()
            return self.report()
        self.validate_mode_skips()
        required = list(STAGE_ARTIFACTS[self.stage])
        if self.mode == "direct":
            required = [name for name in required if name not in {"theme-analysis", "design-manifest"}]
        if self.skip_video:
            required = [name for name in required if name != "video-prompt"]
        for name in required:
            self.validate_markdown_artifact(name)
        if "theme-analysis" in required:
            self.validate_theme_analysis()
        if "design-manifest" in required:
            self.validate_assets("design", "design-manifest")
        if "image-manifest" in required:
            self.validate_assets("images", "image-manifest")
        if "listing-copy" in required:
            self.validate_copy()
        if self.stage in {"video", "handoff", "all"}:
            self.validate_video()
        if self.stage in {"handoff", "all"}:
            self.validate_handoff()
        if not self.errors:
            self.validate_extension()
        return self.report()

    def report(self) -> int:
        if self.errors:
            print("PRODUCT_STAGE_INVALID")
            for message in self.errors:
                print(f"Error: {message}")
            return 1
        print("PRODUCT_STAGE_VALID")
        return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="校验 Etsy 产品开发 v2 阶段合同。")
    parser.add_argument("--stage", required=True, choices=("product", "theme", "design", "images", "copy", "video", "handoff", "all"))
    parser.add_argument("--product-root", required=True, type=Path)
    parser.add_argument("--listing-unit", type=Path)
    parser.add_argument("--mode", choices=("theme", "direct"), default="theme")
    parser.add_argument("--skip-video", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    validator = Validator(args.product_root, args.listing_unit, args.stage, args.mode, args.skip_video)
    return validator.run()


if __name__ == "__main__":
    sys.exit(main())
