"""Git collection helpers."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


class GitError(RuntimeError):
    pass


@dataclass
class GitChanges:
    files: list[str]
    diff: str

    @property
    def has_changes(self) -> bool:
        return bool(self.files or self.diff.strip())


def _git_prefix(root: Path) -> list[str]:
    git_dir = root / ".git-data"
    if git_dir.is_dir():
        return ["git", f"--git-dir={git_dir}", f"--work-tree={root}"]
    return ["git", "-C", str(root)]


def _run(root: Path, args: list[str]) -> str:
    command = _git_prefix(root) + args
    try:
        completed = subprocess.run(command, cwd=root, text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitError(f"Git 명령 실행에 실패했습니다: {exc}") from exc
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise GitError(f"Git 명령이 실패했습니다: {detail}")
    return completed.stdout


def collect_changes(root: Path | None = None) -> GitChanges:
    root = (root or Path.cwd()).resolve()
    if not (root / ".git-data").is_dir() and not (root / ".git").exists():
        raise GitError("현재 디렉터리는 Git 저장소가 아닙니다.")

    status = _run(root, ["status", "--porcelain"])
    files: list[str] = []
    for line in status.splitlines():
        if len(line) >= 4:
            files.append(line[3:].strip())

    diff = ""
    try:
        diff = _run(root, ["diff", "HEAD"])
    except GitError:
        # An empty repository has no HEAD. In that case, status is still useful.
        diff = _run(root, ["diff"])

    # Include small untracked text files so the first commit in a new repository
    # is still explainable. Large/binary files are intentionally skipped.
    for relative in files:
        if relative.startswith("?? "):
            relative = relative[3:]
        path = (root / relative).resolve()
        if path.is_file() and path.stat().st_size <= 50_000 and relative not in diff:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            diff += f"\n--- untracked: {relative}\n+++ {relative}\n{text}\n"

    return GitChanges(files=files, diff=diff)
