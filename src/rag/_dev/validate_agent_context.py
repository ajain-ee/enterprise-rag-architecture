#!/usr/bin/env python3
"""Validate CLAUDE.md and AGENTS.md project context files."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import NamedTuple


def _find_repo_root() -> Path:
    """Walk up from this file until both AGENTS.md and CLAUDE.md are found."""
    start = Path(__file__).resolve().parent
    for parent in [start, *start.parents]:
        if (parent / "AGENTS.md").is_file() and (parent / "CLAUDE.md").is_file():
            return parent
    # Fallback: assume standard src layout when run from an editable install.
    return start.parent.parent.parent


REPO_ROOT = _find_repo_root()

CONTEXT_FILES: dict[str, Path] = {
    "AGENTS.md": REPO_ROOT / "AGENTS.md",
    "CLAUDE.md": REPO_ROOT / "CLAUDE.md",
}

REQUIRED_SECTIONS: dict[str, list[str]] = {
    "AGENTS.md": [
        "Project Identity",
        "Must-Read Documents",
        "Tech Stack",
        "Architecture",
        "Workflow",
        "Coding Conventions",
        "Testing",
        "Quality Gates",
        "What Agents Should NOT Do",
    ],
    "CLAUDE.md": [
        "One-Sentence Purpose",
        "Quick Orientation",
        "Tech Stack for Claude",
        "Architecture You Must Preserve",
        "Claude Workflow Rules",
        "Code Style for Claude",
        "What to Avoid",
    ],
}

PLACEHOLDER_PATTERNS = [
    re.compile(r"<[^>]+>"),  # <name>, <path>, etc.
    re.compile(r"\bTODO\b", re.IGNORECASE),
    re.compile(r"\bFIXME\b", re.IGNORECASE),
    re.compile(r"\bXXX\b"),
    re.compile(r"\[.*\]\(.*#TODO.*\)", re.IGNORECASE),
]

CROSS_REFERENCES = ["README.md", "PLAN.md", "docs/adr/"]

MIN_WORDS = 300


class Finding(NamedTuple):
    file: str
    rule: str
    message: str


def read_file(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def extract_h2_sections(content: str) -> set[str]:
    return {match.group(1).strip() for match in re.finditer(r"^##\s+(.+)$", content, re.MULTILINE)}


def _strip_markdown_code(content: str) -> str:
    """Remove fenced code blocks and inline code spans so examples don't trigger placeholder rules."""
    # Fenced code blocks (```...``` or ~~~...~~~).
    content = re.sub(r"^(```|~~~)[\s\S]*?^\1", "", content, flags=re.MULTILINE)
    # Inline code spans (`code`).
    content = re.sub(r"`[^`]+`", "", content)
    return content


def _plain_text_for_placeholders(content: str) -> str:
    return _strip_markdown_code(content)


def check_file_exists(name: str, path: Path, findings: list[Finding]) -> str | None:
    if not path.is_file():
        findings.append(Finding(name, "exists", f"{path.relative_to(REPO_ROOT)} not found"))
        return None
    return read_file(path)


def check_required_sections(name: str, content: str, findings: list[Finding]) -> None:
    sections = extract_h2_sections(content)
    for required in REQUIRED_SECTIONS.get(name, []):
        if required not in sections:
            findings.append(
                Finding(name, "required-sections", f"missing required H2 section: '{required}'")
            )


def check_placeholders(name: str, content: str, findings: list[Finding]) -> None:
    plain = _plain_text_for_placeholders(content)
    for pattern in PLACEHOLDER_PATTERNS:
        for match in pattern.finditer(plain):
            findings.append(
                Finding(
                    name,
                    "placeholders",
                    f"placeholder token found: '{match.group(0)}'",
                )
            )


def check_minimum_length(name: str, content: str, findings: list[Finding]) -> None:
    words = len(content.split())
    if words < MIN_WORDS:
        findings.append(
            Finding(
                name,
                "minimum-length",
                f"only {words} words (minimum {MIN_WORDS})",
            )
        )


def check_cross_references(name: str, content: str, findings: list[Finding]) -> None:
    for reference in CROSS_REFERENCES:
        if reference not in content:
            findings.append(
                Finding(
                    name,
                    "cross-references",
                    f"missing reference to '{reference}'",
                )
            )


def check_consistency(agents_content: str, claude_content: str, findings: list[Finding]) -> None:
    # Both files should agree on core facts where relevant.
    if "AGENTS.md" not in claude_content:
        findings.append(
            Finding("CLAUDE.md", "consistency", "CLAUDE.md must reference AGENTS.md")
        )
    if "CLAUDE.md" not in agents_content:
        findings.append(
            Finding("AGENTS.md", "consistency", "AGENTS.md must reference CLAUDE.md")
        )


def main() -> int:
    findings: list[Finding] = []
    contents: dict[str, str] = {}

    for name, path in CONTEXT_FILES.items():
        content = check_file_exists(name, path, findings)
        if content is None:
            continue
        contents[name] = content
        check_required_sections(name, content, findings)
        check_placeholders(name, content, findings)
        check_minimum_length(name, content, findings)
        check_cross_references(name, content, findings)

    if "AGENTS.md" in contents and "CLAUDE.md" in contents:
        check_consistency(contents["AGENTS.md"], contents["CLAUDE.md"], findings)

    if not findings:
        print("✓ Agent context files are valid.")
        return 0

    print("✗ Agent context validation failed:\n")
    for finding in findings:
        print(f"  [{finding.file}] {finding.rule}: {finding.message}")
    print(f"\nTotal issues: {len(findings)}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
