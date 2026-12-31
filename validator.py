"""Deterministic output checks."""

from dataclasses import dataclass


@dataclass
class Validation:
    ok: bool
    issues: list[str]


def _title(text: str) -> str:
    for line in text.splitlines():
        if line.strip().startswith("TITLE:"):
            return line.split(":", 1)[1].strip()
    return ""


def validate_commit(text: str) -> Validation:
    issues: list[str] = []
    title = _title(text)
    if not title:
        issues.append("TITLE: 형식의 커밋 제목이 없습니다.")
    elif "\n" in title or len(title) > 72:
        issues.append("커밋 제목은 72자 이내 한 줄이어야 합니다.")
    if not any(line.strip().startswith("-") for line in text.splitlines()):
        issues.append("커밋 본문에 불릿이 하나 이상 필요합니다.")
    return Validation(not issues, issues)


def validate_pr(text: str) -> Validation:
    issues: list[str] = []
    title = _title(text)
    if not title:
        issues.append("TITLE: 형식의 PR 제목이 없습니다.")
    elif len(title) > 80:
        issues.append("PR 제목은 80자 이내여야 합니다.")
    for section in ("## Why", "## What", "## How to Test"):
        if section not in text:
            issues.append(f"{section} 섹션이 없습니다.")
        else:
            start = text.index(section) + len(section)
            next_headers = [text.find("## ", start), len(text)]
            end = min(i for i in next_headers if i >= 0)
            if not any(line.strip().startswith("-") for line in text[start:end].splitlines()):
                issues.append(f"{section} 섹션에 불릿이 없습니다.")
    if text.count("`") % 2 != 0:
        issues.append("Markdown 인라인 코드 표식이 닫히지 않았습니다.")
    return Validation(not issues, issues)
