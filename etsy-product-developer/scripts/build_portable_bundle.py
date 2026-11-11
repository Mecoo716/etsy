#!/usr/bin/env python3
"""Build a credential-free, path-independent Etsy skill bundle."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path


SKILLS = (
    "etsy-product-developer",
    "etsy-product-analysis",
    "etsy-theme-analysis",
    "etsy-pattern-designer",
    "etsy-listing-image-maker",
    "etsy-listing-copywriter",
    "etsy-product-video-prompt-writer",
    "etsy-listing-handoff",
    "etsy-acrylic-keepsake-developer",
    "etsy-american-mahjong-developer",
)
TEXT_SUFFIXES = {".md", ".py", ".ps1", ".cmd", ".json", ".yaml", ".yml", ".txt", ".csv"}
WINDOWS_ABSOLUTE = re.compile(r"(?i)(?<![A-Za-z0-9])[A-Z]:[\\/]")
POSIX_USER_ABSOLUTE = re.compile(r"(?<![A-Za-z0-9])/(?:Users|home)/[^\s`\"']+")
SECRET_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    re.compile(
        r"(?im)^\s*(?:\$env:)?(?:OPENAI_API_KEY|API_KEY|ACCESS_TOKEN|SECRET_KEY)\s*[:=]\s*[\"']?(?!<|your\b|replace\b)([^\s\"']{16,})"
    ),
)
EXCLUDED_NAMES = {
    "image_env.local.ps1", ".env", "credentials.json", "secrets.json", "token.json",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def include(path: Path, skill_root: Path) -> bool:
    relative = path.relative_to(skill_root)
    if any(part in {"config", "__pycache__", ".git"} for part in relative.parts):
        return False
    if path.suffix == ".pyc" or path.name.lower() in EXCLUDED_NAMES:
        return False
    lower = path.name.lower()
    if any(word in lower for word in ("credential", "secret", "private_key", "api_key")):
        return False
    return path.is_file()


def scan_absolute_paths(path: Path) -> list[str]:
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return []
    return [
        *(match.group(0) for match in WINDOWS_ABSOLUTE.finditer(text)),
        *(match.group(0) for match in POSIX_USER_ABSOLUTE.finditer(text)),
    ]


def scan_credentials(path: Path) -> list[str]:
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return []
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return []
    return [pattern.pattern for pattern in SECRET_PATTERNS if pattern.search(text)]


def main() -> int:
    parser = argparse.ArgumentParser(description="构建 Etsy 产品开发技能可移植包。")
    parser.add_argument("--skills-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    skills_root = args.skills_root.resolve()
    output = args.output.resolve()
    files: list[tuple[Path, Path]] = []
    old_refs: list[str] = []
    credential_findings: list[str] = []
    for name in SKILLS:
        root = skills_root / name
        if not (root / "SKILL.md").is_file():
            print(f"PORTABLE_BUNDLE_INVALID\nError: 缺少技能：{name}")
            return 1
        for path in root.rglob("*"):
            if not include(path, root):
                continue
            relative = Path("skills") / name / path.relative_to(root)
            files.append((path, relative))
            if scan_absolute_paths(path):
                old_refs.append(relative.as_posix())
            if scan_credentials(path):
                credential_findings.append(relative.as_posix())
    if old_refs:
        print("PORTABLE_BUNDLE_INVALID")
        print(f"OLD_PATH_REFS={len(old_refs)}")
        for value in sorted(set(old_refs)):
            print(f"Error: 包内存在 Windows 绝对路径：{value}")
        return 1
    if credential_findings:
        print("PORTABLE_BUNDLE_INVALID")
        print(f"CREDENTIAL_FINDINGS={len(credential_findings)}")
        for value in sorted(set(credential_findings)):
            print(f"Error: 包内疑似包含凭证值：{value}")
        return 1
    manifest = {
        "bundle_contract": "2026-08-03-v2",
        "listing_copy_contract": "2026-08-04-v5",
        "extensions": ["USMJ-v2", "ACRYLIC-15MM-v2"],
        "skills": list(SKILLS),
        "excluded": ["config/", "image_env.local.ps1", "credentials", "secrets", "__pycache__", "*.pyc"],
        "old_path_refs": 0,
        "credential_findings": 0,
        "files": {relative.as_posix(): sha256(source) for source, relative in sorted(files, key=lambda item: item[1].as_posix())},
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        manifest_path = Path(temporary) / "portable_manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
            archive.write(manifest_path, "portable_manifest.json")
            for source, relative in files:
                archive.write(source, relative.as_posix())
    print("PORTABLE_BUNDLE_VALID")
    print("OLD_PATH_REFS=0")
    print("CREDENTIAL_FINDINGS=0")
    print(f"FILES={len(files)}")
    print(f"SHA256={sha256(output)}")
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
