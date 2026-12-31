"""Minimal safe-mode transformations."""

import re


MAX_DIFF_LINES = 200


def apply_safe_mode(diff: str) -> str:
    patterns = [
        (re.compile(r"(?i)(api[_-]?key|token|password|secret)(\s*[=:]\s*)[^\s,]+"), r"\1\2[REDACTED]"),
        (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
    ]
    masked = diff
    for pattern, replacement in patterns:
        masked = pattern.sub(replacement, masked)
    lines = masked.splitlines()
    if len(lines) > MAX_DIFF_LINES:
        lines = lines[:MAX_DIFF_LINES] + [f"[TRUNCATED: 최대 {MAX_DIFF_LINES}줄까지만 전송]"]
    return "\n".join(lines)
