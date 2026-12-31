"""AI Git Generator - CLI entry point.

This first version collects Git changes and can optionally ask an
OpenAI-compatible chat-completions API to draft a commit message or PR.
"""

from __future__ import annotations

import argparse
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

from ai_client import AIClient, AIClientError
from git_utils import GitError, collect_changes
from prompts import build_commit_prompt, build_pr_prompt
from safety import apply_safe_mode
from validator import validate_commit, validate_pr


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate commit messages and PR drafts from Git changes.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    for name in ("commit", "pr"):
        sub = subparsers.add_parser(name, help=f"Generate a {name} draft")
        sub.add_argument("--model", default=os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4"))
        sub.add_argument("--temperature", type=float, default=0.2)
        sub.add_argument("--max-tokens", type=int, default=800)
        sub.add_argument("--safe-mode", action="store_true", help="Mask common secrets and limit diff size")

    return parser


def main() -> int:
    args = build_parser().parse_args()

    try:
        changes = collect_changes()
    except GitError as exc:
        print(f"[ERROR] {exc}")
        return 1

    if not changes.has_changes:
        print("[INFO] 변경 사항이 없습니다.")
        print("[INFO] AI API를 호출하지 않고 종료합니다.")
        return 0

    print(f"[INFO] Git status 수집 완료: {len(changes.files)}개 파일 변경 감지")
    print(f"[INFO] Git diff 수집 완료: {len(changes.diff.splitlines())}줄")

    diff = apply_safe_mode(changes.diff) if args.safe_mode else changes.diff
    if args.safe_mode:
        print("[INFO] safe mode 적용: 민감정보 마스킹 및 diff 크기 제한")

    prompt = build_commit_prompt(changes.files, diff) if args.command == "commit" else build_pr_prompt(changes.files, diff)

    try:
        print("[INFO] AI API 요청 중...")
        result = AIClient(model=args.model, temperature=args.temperature, max_tokens=args.max_tokens).complete(prompt)
    except AIClientError as exc:
        print(f"[ERROR] {exc}")
        return 1

    validation = validate_commit(result) if args.command == "commit" else validate_pr(result)
    if not validation.ok:
        print("[ERROR] AI 응답이 요구 형식을 만족하지 않습니다.")
        for issue in validation.issues:
            print(f"- {issue}")
        return 1

    if args.command == "commit":
        print("[DONE] 커밋 메시지 생성 완료")
        print("\n--- Commit Message ---")
    else:
        print("[DONE] PR 초안 생성 완료")
        print("\n--- PR Draft ---")
    print(result.strip())
    print("----------------------")
    return 0


if __name__ == "__main__":
    sys.exit(main())
