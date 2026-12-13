#!/usr/bin/env python3
"""Dependency-free content and secret hygiene checks for advertising repositories."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BRAND = sys.argv[1] if len(sys.argv) > 1 else "generic"
errors = []

markdown_files = sorted(ROOT.rglob("*.md"))
if not markdown_files:
    errors.append("No Markdown files found.")

for path in markdown_files:
    rel = path.relative_to(ROOT).as_posix()
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        errors.append(f"{rel}: not valid UTF-8")
        continue
    if not content.strip():
        errors.append(f"{rel}: empty Markdown file")
    if rel.startswith("campaigns/") and not re.search(r"(?im)^\*\*Status:\*\*|^Status:", content):
        errors.append(f"{rel}: campaign document must state its status")

    # High-confidence credential patterns only; do not flag ordinary marketing copy.
    secret_patterns = {
        "private key": r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----",
        "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}\b",
        "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
        "Google API key": r"\bAIza[0-9A-Za-z_-]{30,}\b",
    }
    for label, pattern in secret_patterns.items():
        if re.search(pattern, content):
            errors.append(f"{rel}: possible {label} detected")

if BRAND == "tarosyn":
    ad_file = ROOT / "campaigns" / "2026-12-personalized-tarot-search-ad.md"
    if ad_file.exists():
        content = ad_file.read_text(encoding="utf-8")
        section = re.search(r"(?ms)^### Headlines\s*(.*?)^### Long headline", content)
        if not section:
            errors.append("Tarosyn search ad: could not find the Headlines table")
        else:
            for line in section.group(1).splitlines():
                cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
                if len(cells) >= 2 and cells[0] not in ("Headline", "---", "") and re.fullmatch(r"\d+", cells[1]):
                    actual = len(cells[0])
                    if actual > 30:
                        errors.append(f"Tarosyn headline exceeds 30 characters ({actual}): {cells[0]}")
                    if actual != int(cells[1]):
                        errors.append(f"Tarosyn headline count mismatch: {cells[0]} says {cells[1]}, actual {actual}")

if errors:
    print("Advertising repository validation FAILED:")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)

print(f"Advertising repository validation passed: {len(markdown_files)} Markdown files checked.")
