#!/usr/bin/env python3
"""Advertising content, claims-evidence, and secret-hygiene checks."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BRAND = sys.argv[1] if len(sys.argv) > 1 else "generic"
errors = []
checked = 0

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
    checked += 1
    if not content.strip():
        errors.append(f"{rel}: empty Markdown file")
    if rel.startswith("campaigns/"):
        status_match = re.search(r"(?im)^\*\*Status:\*\*\s*(.+)$|^Status:\s*(.+)$", content)
        status = next((x for x in status_match.groups() if x), "").strip().lower() if status_match else ""
        if not status:
            errors.append(f"{rel}: campaign document must state its status")
        if not re.search(r"(?im)^## Claims review\s*$", content):
            errors.append(f"{rel}: campaign document must include a Claims review section")
        else:
            section = re.split(r"(?im)^## Claims review\s*$", content, maxsplit=1)[1]
            section = re.split(r"(?m)^## ", section, maxsplit=1)[0]
            rows = [line for line in section.splitlines() if line.strip().startswith("|") and not re.match(r"^\|\s*:?-{3,}", line)]
            data_rows = [line for line in rows if not re.search(r"(?i)claim used in copy|^\|\s*---", line)]
            if not data_rows:
                errors.append(f"{rel}: Claims review must contain at least one claim row")
            for row in data_rows:
                cells = [c.strip() for c in row.strip().strip("|").split("|")]
                if len(cells) < 4:
                    errors.append(f"{rel}: malformed Claims review row: {row}")
                    continue
                state = cells[1]
                evidence = cells[2]
                if state not in {"VERIFIED_SOURCE", "VERIFIED_INTERNAL", "NOT_VERIFIED", "RESTRICTED"}:
                    errors.append(f"{rel}: unsupported claim state {state!r}")
                if len(evidence) < 12:
                    errors.append(f"{rel}: claim lacks meaningful evidence reference: {cells[0]}")
                if any(term in status for term in ("approved", "live", "published", "active")) and state in {"NOT_VERIFIED", "RESTRICTED"}:
                    errors.append(f"{rel}: cannot be approved/live while claim is {state}: {cells[0]}")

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

print(f"Advertising repository validation passed: {checked} Markdown files checked.")
