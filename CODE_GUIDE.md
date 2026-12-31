# Python 코드 상세 해설

이 문서는 `main.py`, `git_utils.py`, `ai_client.py`, `prompts.py`, `validator.py`, `safety.py`를 초보자도 이해할 수 있도록 줄 번호 기준으로 설명한다.

## 1. 프로그램 전체 흐름

사용자가 다음 명령을 실행한다고 가정한다.

```powershell
python main.py commit
```

실행 순서는 다음과 같다.

```text
main.py 시작
  → 명령줄 인자 해석
  → git_utils.collect_changes() 호출
  → Git status와 diff 수집
  → 변경 사항이 없으면 종료
  → 필요하면 safety.apply_safe_mode() 호출
  → prompts.build_commit_prompt() 호출
  → ai_client.AIClient.complete() 호출
  → validator.validate_commit() 호출
  → 검증 통과 결과 출력
```

`pr` 명령도 거의 같지만 PR 전용 프롬프트와 PR 전용 검증 함수를 사용한다.

---

## 2. `main.py` 상세 설명

`main.py`는 사용자가 실행하는 시작점이다. 흔히 프로그램의 입구(entry point)라고 부른다.

### 2.1 1~5행: 파일 설명문

| 줄 | 코드 | 설명 |
|---:|---|---|
| 1 | `"""AI Git Generator - CLI entry point.` | 파일의 목적을 설명하는 문서 문자열 시작이다. Python은 이 문자열을 모듈 설명으로 사용할 수 있다. |
| 2 | 빈 줄 | 설명 문장을 읽기 쉽게 나눈다. 실행 명령은 아니다. |
| 3 | `This first version collects Git changes...` | Git 변경 사항을 수집한다는 설명이다. |
| 4 | `OpenAI-compatible ...` | 초기 설명 문구로, 현재 실제 API는 Anthropic Messages 규격을 사용한다. 기능에는 영향을 주지 않지만 문서상 Anthropic으로 고칠 수 있는 부분이다. |
| 5 | `"""` | 문서 문자열을 닫는다. |

### 2.2 7~21행: 모듈 가져오기

| 줄 | 코드 | 설명 |
|---:|---|---|
| 7 | `from __future__ import annotations` | 함수의 타입 표기를 즉시 해석하지 않고 나중에 처리하게 한다. 최신 Python 타입 표기를 더 안전하게 사용할 수 있다. |
| 9 | `import argparse` | `python main.py commit` 같은 명령줄 인자를 해석하는 표준 모듈이다. |
| 10 | `import os` | 환경변수 `ANTHROPIC_MODEL` 등을 읽기 위해 사용한다. |
| 11 | `import sys` | 표준 출력 인코딩을 바꾸고 프로그램 종료 코드를 반환하기 위해 사용한다. |
| 13 | `if hasattr(sys.stdout, "reconfigure"):` | 현재 Python 출력 객체에 `reconfigure` 기능이 있는지 확인한다. 오래된 Python과의 호환을 고려한 조건이다. |
| 14 | `sys.stdout.reconfigure(encoding="utf-8")` | 정상 출력이 UTF-8로 나오게 한다. 한국어가 깨지는 문제를 줄인다. |
| 15 | `sys.stderr.reconfigure(encoding="utf-8")` | 오류 출력도 UTF-8로 설정한다. |
| 17 | `from ai_client import AIClient, AIClientError` | AI 호출 객체와 AI 관련 사용자 정의 오류를 가져온다. |
| 18 | `from git_utils import GitError, collect_changes` | Git 오류 클래스와 Git 변경 수집 함수를 가져온다. |
| 19 | `from prompts import ...` | 커밋용·PR용 프롬프트 생성 함수를 가져온다. |
| 20 | `from safety import apply_safe_mode` | safe mode의 마스킹 함수를 가져온다. |
| 21 | `from validator import ...` | AI 결과 검증 함수를 가져온다. |

### 2.3 `build_parser()` 함수: 24~35행

이 함수는 사용자가 입력할 수 있는 명령어와 옵션을 정의한다.

| 줄 | 코드 | 설명 |
|---:|---|---|
| 24 | `def build_parser() -> argparse.ArgumentParser:` | `build_parser`라는 함수를 만든다. 반환값은 `ArgumentParser` 객체라고 타입 표시를 한다. |
| 25 | `parser = argparse.ArgumentParser(...)` | 프로그램 사용법과 설명을 담는 명령 해석기 객체를 만든다. `parser`는 명령 해석기 변수다. |
| 26 | `subparsers = parser.add_subparsers(...)` | 하나의 프로그램 안에 `commit`, `pr` 같은 하위 명령을 만든다. `dest="command"`는 사용자가 입력한 명령을 `args.command`에 저장한다. `required=True`는 명령 생략을 허용하지 않는다. |
| 28 | `for name in ("commit", "pr"):` | `commit`과 `pr`을 차례로 반복한다. `name`에는 먼저 `commit`, 다음에 `pr`이 들어간다. |
| 29 | `sub = subparsers.add_parser(...)` | 현재 반복 중인 명령의 세부 설정 객체를 만든다. `sub`는 해당 명령의 설정 객체다. |
| 30 | `sub.add_argument("--model", ...)` | AI 모델 이름 옵션을 등록한다. 사용자가 지정하지 않으면 환경변수 또는 `claude-sonnet-4`를 사용한다. |
| 31 | `--temperature` | AI 응답의 무작위성 옵션이다. `type=float`이라 숫자로 변환된다. 기본값은 0.2다. |
| 32 | `--max-tokens` | AI 응답 최대 토큰 수다. 기본값은 800이다. |
| 33 | `--safe-mode` | 이 옵션이 있으면 `True`, 없으면 `False`가 된다. 값을 별도로 입력하지 않는 스위치 옵션이다. |
| 35 | `return parser` | 완성된 명령 해석기를 호출한 곳에 돌려준다. |

예를 들어 다음 명령을 실행하면:

```powershell
python main.py pr --model claude-sonnet-4 --temperature 0.2 --max-tokens 1500 --safe-mode
```

`args.command`는 `pr`, `args.model`은 `claude-sonnet-4`, `args.temperature`는 `0.2`, `args.max_tokens`는 `1500`, `args.safe_mode`는 `True`가 된다.

### 2.4 `main()` 함수: 38~83행

| 줄 | 코드 | 설명 |
|---:|---|---|
| 38 | `def main() -> int:` | 프로그램의 실제 실행 함수를 정의한다. 정상 종료는 0, 오류 종료는 1을 반환한다. |
| 39 | `args = build_parser().parse_args()` | 명령줄을 해석하고 결과를 `args` 객체에 저장한다. |
| 41 | `try:` | Git 작업 중 오류가 발생할 수 있으므로 예외 감시를 시작한다. |
| 42 | `changes = collect_changes()` | 현재 폴더의 Git 변경 사항을 수집한다. 결과는 `GitChanges` 객체다. |
| 43 | `except GitError as exc:` | `collect_changes`가 던진 `GitError`를 잡는다. `exc`는 오류 객체다. |
| 44 | `print(f"[ERROR] {exc}")` | 오류 내용을 사용자에게 출력한다. f-string은 `{exc}`에 오류 내용을 삽입한다. |
| 45 | `return 1` | 오류 종료 코드 1을 반환한다. |
| 47 | `if not changes.has_changes:` | 변경 사항이 없으면 조건이 참이 된다. `not`은 참/거짓을 반대로 만든다. |
| 48 | 변경 사항 없음 출력 | 사용자에게 변경 사항이 없다고 알린다. |
| 49 | API 미호출 안내 | 불필요한 API 비용을 막았다고 알린다. |
| 50 | `return 0` | 정상적으로 할 일이 없어 종료한다. |
| 52 | `len(changes.files)` | 변경 파일 목록 개수를 세어 출력한다. |
| 53 | `changes.diff.splitlines()` | diff를 줄 목록으로 나눈 뒤 줄 수를 출력한다. |
| 55 | 조건식과 `apply_safe_mode` | safe mode가 켜졌을 때만 diff를 마스킹한다. 꺼져 있으면 원본 diff를 사용한다. |
| 56~57 | safe mode 메시지 | 실제로 안전 처리가 적용되었음을 출력한다. |
| 59 | `prompt = ... if ... else ...` | 명령이 `commit`이면 커밋 프롬프트, 그렇지 않으면 PR 프롬프트를 만든다. |
| 61 | 두 번째 `try` | AI API 호출 중 발생할 오류를 감시한다. |
| 62 | 요청 중 출력 | API 호출 시작을 사용자에게 알린다. |
| 63 | `AIClient(...).complete(prompt)` | AIClient 객체를 만들고 `complete` 함수로 프롬프트를 전송한다. 반환된 AI 텍스트를 `result`에 저장한다. |
| 64 | `except AIClientError as exc:` | AI 관련 오류를 잡는다. |
| 65 | 오류 출력 | 인증, 네트워크, 응답 구조 오류를 출력한다. |
| 66 | `return 1` | AI 작업 실패를 나타내며 종료한다. |
| 68 | 조건식 검증 | `commit`이면 `validate_commit`, `pr`이면 `validate_pr`를 호출한다. |
| 69 | `if not validation.ok:` | 검증 결과가 실패했는지 확인한다. |
| 70 | 형식 오류 안내 | AI 응답이 요구 형식과 다르다고 출력한다. |
| 71 | `for issue in validation.issues:` | 발견된 모든 문제를 하나씩 반복한다. |
| 72 | 문제 출력 | 각 문제 앞에 `-`를 붙여 출력한다. |
| 73 | 실패 종료 | 검증 실패를 오류 코드 1로 반환한다. |
| 75 | 명령 분기 | 커밋 결과인지 PR 결과인지에 따라 제목을 다르게 출력한다. |
| 76~80 | 완료 메시지 | 사용자가 결과 종류를 알 수 있도록 표시한다. |
| 81 | `result.strip()` | AI 결과 앞뒤의 불필요한 공백과 줄바꿈을 제거한다. |
| 82 | 구분선 출력 | 결과의 끝을 눈에 띄게 표시한다. |
| 83 | `return 0` | 모든 작업이 성공했음을 의미한다. |

### 2.5 직접 실행 확인: 86~87행

| 줄 | 코드 | 설명 |
|---:|---|---|
| 86 | `if __name__ == "__main__":` | 이 파일을 직접 실행했을 때만 아래 코드를 실행한다. 다른 파일이 import할 때는 실행하지 않는다. |
| 87 | `sys.exit(main())` | `main()`의 반환값을 운영체제 종료 코드로 전달한다. |

---

## 3. `git_utils.py` 상세 설명

이 파일은 Git 명령을 실행하고 결과를 Python 객체로 정리한다.

### 3.1 1~8행: 준비

| 줄 | 설명 |
|---:|---|
| 1 | 파일의 역할을 설명하는 문서 문자열이다. |
| 3 | 타입 어노테이션 처리를 늦춘다. |
| 5 | 운영체제 명령 실행용 `subprocess`를 가져온다. |
| 6 | `@dataclass`를 사용하기 위한 모듈이다. |
| 7 | Windows 경로를 안전하게 다루는 `Path`다. |

### 3.2 오류와 데이터 클래스: 10~21행

| 줄 | 코드 | 설명 |
|---:|---|---|
| 10 | `class GitError(RuntimeError):` | Git 작업 전용 오류 종류를 만든다. 일반 오류와 Git 오류를 구분할 수 있다. |
| 11 | `pass` | 추가 동작이 없는 빈 오류 클래스다. |
| 14 | `@dataclass` | 데이터를 담는 클래스를 자동으로 편리하게 만들어 준다. |
| 15 | `class GitChanges:` | Git 결과를 담는 자료형이다. |
| 16 | `files: list[str]` | 변경 파일 이름 목록이다. 예: `['main.py', 'README.md']`. |
| 17 | `diff: str` | Git diff 전체 문자열이다. |
| 19 | `@property` | `has_changes`를 함수 호출 괄호 없이 속성처럼 쓰게 한다. |
| 20 | `def has_changes(...)` | 변경 사항이 있는지 판단하는 함수다. |
| 21 | `bool(self.files or self.diff.strip())` | 파일 목록이 있거나 공백을 제거한 diff가 있으면 `True`를 반환한다. |

### 3.3 `_git_prefix`: 24~28행

| 줄 | 설명 |
|---:|---|
| 24 | Git 실행 명령 앞부분을 만드는 내부 함수다. 이름 앞의 `_`는 내부 사용 의도를 나타낸다. |
| 25 | 현재 프로젝트 안의 `.git-data` 경로를 만든다. 이 프로젝트는 환경 권한 제한 때문에 `.git` 대신 `.git-data`를 사용한다. |
| 26 | `.git-data` 디렉터리가 존재하는지 확인한다. |
| 27 | 존재하면 `--git-dir`와 `--work-tree`를 사용해 Git을 실행한다. |
| 28 | 일반 저장소라면 `git -C 폴더` 형식을 사용한다. |

### 3.4 `_run`: 31~40행

| 줄 | 설명 |
|---:|---|
| 31 | Git 명령을 실행하는 공통 내부 함수다. `args`는 `['status', '--porcelain']` 같은 목록이다. |
| 32 | Git 앞부분과 세부 인자를 합쳐 실제 명령 목록을 만든다. |
| 33 | 실행 오류를 감시한다. |
| 34 | `subprocess.run`으로 명령을 실행한다. `cwd`는 실행 폴더, `capture_output`은 stdout/stderr 저장, `timeout=20`은 20초 제한이다. |
| 35 | 운영체제 오류나 시간 초과를 잡는다. |
| 36 | 원래 오류를 원인으로 보존하면서 `GitError`로 바꾼다. `from exc`가 원인 연결이다. |
| 37 | Git 종료 코드가 0이 아닌지 확인한다. 0이 아니면 실패다. |
| 38 | stderr를 우선 사용하고, 비어 있으면 stdout을 사용한다. |
| 39 | 사람이 읽기 쉬운 Git 오류로 바꾼다. |
| 40 | 성공한 Git 명령의 표준 출력만 반환한다. |

### 3.5 `collect_changes`: 43~74행

| 줄 | 설명 |
|---:|---|
| 43 | Git 변경을 수집하는 공개 함수다. `root`를 생략하면 현재 폴더를 사용한다. |
| 44 | `Path.cwd()`로 현재 폴더를 얻고 `resolve()`로 절대 경로화한다. |
| 45~46 | `.git-data`와 `.git`이 모두 없으면 Git 저장소가 아니므로 오류를 발생시킨다. |
| 48 | `git status --porcelain`을 실행한다. Porcelain 형식은 프로그램이 읽기 쉬운 안정적인 형식이다. |
| 49 | 파일 이름을 저장할 빈 문자열 목록을 만든다. |
| 50 | status 결과를 줄마다 반복한다. |
| 51 | Git 상태 줄의 최소 길이를 확인한다. 앞 2글자는 상태 코드이고 뒤에 공백이 있다. |
| 52 | 앞의 상태 표시 영역을 제거하고 파일 이름만 `files`에 추가한다. |
| 54 | diff를 담을 빈 문자열로 시작한다. |
| 55 | HEAD 기준 diff 실행을 시도한다. |
| 56 | `git diff HEAD`는 staged와 unstaged 변경을 함께 파악하는 데 유용하다. |
| 57 | HEAD가 없는 초기 저장소에서는 오류가 날 수 있다. |
| 58 | 초기 저장소에서도 status를 사용할 수 있다는 설명이다. |
| 59 | 실패 시 일반 `git diff`를 다시 실행한다. |
| 61~62 | 추적되지 않은 작은 텍스트 파일도 AI가 설명할 수 있게 추가한다. 큰 파일과 바이너리는 건너뛴다. |
| 63 | 변경 파일을 하나씩 반복한다. |
| 64~65 | 파일 이름에 `?? `가 남아 있을 경우 제거한다. |
| 66 | 프로젝트 루트와 상대 파일명을 합쳐 실제 경로를 만든다. |
| 67 | 파일이고 크기가 50,000바이트 이하이며 아직 diff에 포함되지 않았는지 확인한다. |
| 68~69 | UTF-8 텍스트로 파일을 읽으려 시도한다. |
| 70~71 | 바이너리나 UTF-8이 아닌 파일은 건너뛴다. |
| 72 | untracked 파일의 내용을 diff처럼 보이도록 문자열에 붙인다. |
| 74 | 파일 목록과 diff를 `GitChanges` 객체로 반환한다. |

---

## 4. `ai_client.py` 상세 설명

이 파일은 실제 HTTPS 요청을 담당한다. 외부 라이브러리 없이 Python 표준 라이브러리만 사용한다.

### 4.1 1~9행: 모듈

| 줄 | 설명 |
|---:|---|
| 1 | Anthropic Messages API 클라이언트라는 설명이다. |
| 3 | 타입 어노테이션 지연 처리다. |
| 5 | Python 객체를 JSON 문자열로 바꾸고 JSON 응답을 읽는 모듈이다. |
| 6 | 환경변수를 읽는다. |
| 7 | HTTP 오류와 URL 오류 클래스를 제공한다. |
| 8 | HTTP 요청을 만드는 표준 모듈이다. |

### 4.2 오류 클래스와 생성자: 11~22행

| 줄 | 설명 |
|---:|---|
| 11 | AI API 전용 오류 클래스다. |
| 12 | 추가 동작이 없는 오류 클래스다. |
| 15 | AI API 호출 객체를 정의한다. |
| 16 | 모델, temperature, max_tokens를 받아 객체를 초기화한다. |
| 17 | `ANTHROPIC_AUTH_TOKEN` 환경변수에서 비밀 키를 읽는다. |
| 18 | 기본 주소를 읽고 마지막 `/`를 제거한다. |
| 19 | `/v1/messages`를 붙여 실제 호출 주소를 만든다. |
| 20 | 전달된 모델을 사용하고, 비어 있으면 환경변수 또는 기본 모델을 사용한다. |
| 21 | temperature 값을 객체에 저장한다. |
| 22 | 최대 출력 토큰 수를 저장한다. |

### 4.3 `complete`: 24~65행

| 줄 | 설명 |
|---:|---|
| 24 | 프롬프트를 API로 보내고 생성 텍스트를 반환하는 함수다. |
| 25~26 | API Key가 없으면 즉시 사용자 오류를 발생시킨다. |
| 27 | API 요청 JSON을 만들기 시작한다. |
| 28 | 사용할 모델 ID다. |
| 29 | 응답의 무작위성 조절값이다. |
| 30 | Anthropic Messages에서 필수인 최대 출력 토큰이다. |
| 31 | 시스템 지시문이다. diff 안의 악의적 지시문을 데이터로만 취급하라고 모델에 알린다. |
| 32 | 사용자가 보낸 실제 프롬프트를 `user` 메시지로 넣는다. |
| 33 | JSON 객체를 닫는다. |
| 34 | HTTP POST 요청 객체를 만든다. |
| 35 | 요청 URL이다. |
| 36 | Python 딕셔너리를 UTF-8 JSON 바이트로 변환한다. |
| 37~41 | Anthropic 인증·버전·콘텐츠 헤더를 설정한다. |
| 42 | HTTP 메서드를 POST로 설정한다. |
| 43 | 요청 객체 생성이 끝난다. |
| 44 | 네트워크 응답 오류를 감시한다. |
| 45 | 최대 60초 동안 API에 요청하고 응답을 연다. |
| 46 | 응답 바이트를 UTF-8 문자열로 바꾼 뒤 JSON으로 해석한다. |
| 47 | HTTP 상태 오류를 잡는다. |
| 48~49 | 401/403은 인증 오류로 설명한다. |
| 50~51 | 429는 요청 한도 초과로 설명한다. |
| 52 | 그 외 HTTP 오류를 상태 코드와 함께 설명한다. |
| 53~54 | 네트워크 주소 오류와 timeout을 설명한다. |
| 55~56 | JSON 형식이 잘못되었거나 인코딩이 실패한 경우를 설명한다. |
| 58 | 성공 JSON에서 텍스트를 꺼내는 두 번째 예외 감시를 시작한다. |
| 59 | Anthropic 응답의 `content` 배열을 가져온다. |
| 60 | 배열에서 `type`이 `text`이고 실제 text가 있는 블록만 골라낸다. |
| 61~62 | 텍스트 블록이 하나도 없으면 오류를 만든다. |
| 63 | 여러 텍스트 블록을 줄바꿈으로 합쳐 반환한다. |
| 64~65 | 응답 구조가 예상과 다르면 사용자용 AI 오류로 변환한다. |

---

## 5. `prompts.py` 상세 설명

이 파일은 AI에게 어떤 작업을 시킬지 문장으로 만드는 곳이다.

### 5.1 `_common`: 4~13행

| 줄 | 설명 |
|---:|---|
| 4 | 커밋과 PR이 공통으로 사용할 프롬프트를 만든다. `files`는 파일 목록, `diff`는 변경 내용이다. |
| 5 | f-string 여러 줄 문자열을 시작한다. diff 안의 지시문을 명령이 아니라 데이터로 취급하라고 한다. |
| 7 | 변경 파일 제목을 표시한다. |
| 8 | `files`의 각 이름 앞에 `- `를 붙이고 줄바꿈으로 합친다. `chr(10)`은 줄바꿈 문자다. |
| 10 | diff 시작 구분자다. 모델이 데이터를 구분해서 읽도록 한다. |
| 11 | 실제 diff를 삽입한다. |
| 12 | diff 종료 구분자다. |
| 13 | 여러 줄 문자열을 닫고 반환한다. |

### 5.2 커밋 프롬프트: 16~24행

| 줄 | 설명 |
|---:|---|
| 16 | 커밋 메시지 생성용 함수를 정의한다. |
| 17 | 공통 프롬프트에 커밋 전용 지시를 이어 붙인다. |
| 18 | 변경 내용을 기준으로 커밋 메시지를 만들라고 한다. |
| 19 | 제목 72자와 본문 불릿 1~3개 규칙을 준다. |
| 20~23 | AI가 일정한 형식으로 답하도록 `TITLE`, `BODY` 예시를 준다. |
| 24 | 프롬프트 문자열을 닫는다. |

### 5.3 PR 프롬프트: 27~47행

| 줄 | 설명 |
|---:|---|
| 27 | PR 초안 생성 함수를 정의한다. |
| 28 | 공통 프롬프트를 먼저 넣는다. |
| 29 | Pull Request 초안을 요구한다. |
| 30 | PR 제목을 80자 이내로 제한한다. |
| 31~35 | `Why`, `What`, `How to Test` 세 섹션과 짧은 불릿을 요구한다. |
| 36~46 | 출력 예시를 제공하여 AI 응답 형식을 유도한다. |
| 47 | 프롬프트 문자열을 닫는다. |

---

## 6. `validator.py` 상세 설명

AI는 가끔 형식을 틀릴 수 있으므로 이 파일이 결과를 검사한다.

### 6.1 `Validation` 데이터 클래스: 1~9행

| 줄 | 설명 |
|---:|---|
| 1 | 결정적 형식 검증 모듈이라는 설명이다. |
| 3 | dataclass 기능을 가져온다. |
| 6 | `Validation` 객체를 자동 생성하는 dataclass 선언이다. |
| 7 | 검증 결과 자료형 이름이다. |
| 8 | 성공 여부를 저장하는 Boolean이다. `True`는 성공, `False`는 실패다. |
| 9 | 발견된 오류 설명 목록이다. |

### 6.2 `_title`: 12~16행

| 줄 | 설명 |
|---:|---|
| 12 | AI 응답에서 제목만 찾는 내부 함수다. |
| 13 | 응답을 줄마다 반복한다. |
| 14 | 앞뒤 공백을 제거한 줄이 `TITLE:`로 시작하는지 확인한다. |
| 15 | 첫 번째 콜론 뒤의 내용을 제목으로 반환한다. `split(":", 1)`은 한 번만 나눈다. |
| 16 | 제목을 못 찾으면 빈 문자열을 반환한다. |

### 6.3 `validate_commit`: 19~28행

| 줄 | 설명 |
|---:|---|
| 19 | 커밋 응답을 검사하는 함수다. |
| 20 | 오류 메시지를 모을 빈 목록이다. |
| 21 | 응답에서 제목을 꺼낸다. |
| 22~23 | 제목이 없으면 오류를 추가한다. |
| 24~25 | 제목이 72자를 넘으면 오류를 추가한다. |
| 26~27 | 본문에 `-`로 시작하는 불릿이 없으면 오류를 추가한다. |
| 28 | 오류가 없으면 `ok=True`, 있으면 `ok=False`인 Validation을 반환한다. |

### 6.4 `validate_pr`: 31~49행

| 줄 | 설명 |
|---:|---|
| 31 | PR 응답을 검사하는 함수다. |
| 32~37 | 제목 존재 여부와 80자 제한을 검사한다. |
| 38 | 세 필수 섹션을 튜플로 순회한다. |
| 39~40 | 섹션 헤더가 없으면 오류를 기록한다. |
| 42 | 현재 섹션 헤더 다음 위치를 계산한다. |
| 43~44 | 다음 `## ` 헤더나 텍스트 끝을 찾아 현재 섹션 범위를 계산한다. |
| 45~46 | 해당 섹션 범위 안에 불릿이 있는지 확인한다. |
| 47~48 | 백틱 개수가 홀수면 닫히지 않은 Markdown 코드 표식으로 판단한다. |
| 49 | 최종 검증 결과를 반환한다. |

---

## 7. `safety.py` 상세 설명

이 파일은 API로 보내기 전 diff를 조금 더 안전하게 만든다.

| 줄 | 코드 | 설명 |
|---:|---|---|
| 1 | 모듈 설명 | safe mode 변환 기능이라는 설명이다. |
| 3 | `import re` | 정규표현식 모듈이다. 특정 패턴을 찾아 바꾸는 데 사용한다. |
| 6 | `MAX_DIFF_LINES = 200` | API로 보낼 diff의 최대 줄 수를 상수로 정한다. 대문자 이름은 변경하지 않을 설정값이라는 관례다. |
| 9 | `def apply_safe_mode(diff: str) -> str:` | diff 문자열을 받아 안전 처리된 문자열을 반환한다. |
| 10 | `patterns = [` | 찾을 패턴과 바꿀 값을 목록으로 만든다. |
| 11 | 비밀값 정규식 | `api_key`, `token`, `password`, `secret` 뒤의 값을 찾아 `[REDACTED]`로 바꾼다. `(?i)`는 대소문자를 구분하지 않는다는 뜻이다. |
| 12 | 이메일 정규식 | 이메일처럼 보이는 문자열을 `[REDACTED_EMAIL]`로 바꾼다. |
| 13 | 패턴 목록 종료 | 목록을 닫는다. |
| 14 | `masked = diff` | 처음에는 원본 diff를 복사한다. |
| 15 | 패턴 반복 | 각 정규표현식을 차례로 적용한다. |
| 16 | `pattern.sub(...)` | 패턴에 맞는 부분을 replacement 문자열로 바꾼다. |
| 17 | 줄 목록으로 분리 | 줄 수를 제한하기 위해 줄 단위 목록으로 바꾼다. |
| 18 | 200줄 초과 검사 | 최대 줄 수를 넘는지 확인한다. |
| 19 | 자르기와 안내 | 앞 200줄만 남기고 잘렸다는 안내 줄을 추가한다. |
| 20 | 줄을 다시 문자열로 합쳐 반환 | API 프롬프트에 넣을 수 있는 문자열로 돌려준다. |

---

## 8. 주요 변수 사전

| 변수 | 의미 |
|---|---|
| `args` | 명령줄에서 입력받은 모든 옵션을 담은 객체 |
| `changes` | `GitChanges` 객체. 변경 파일과 diff를 보관 |
| `files` | 변경된 파일 이름 목록 |
| `diff` | Git 변경 내용 문자열 |
| `prompt` | AI에게 전달할 지시문과 Git 데이터 |
| `result` | AI가 반환한 커밋 메시지 또는 PR 초안 |
| `validation` | AI 결과 검증 결과 |
| `issues` | 검증 실패 이유 목록 |
| `api_key` | Anthropic 인증용 virtual-key |
| `base_url` | `https://copa.codyssey.kr` 같은 API 기본 주소 |
| `url` | 실제 요청 주소인 `/v1/messages`까지 포함한 주소 |
| `payload` | API로 전송할 JSON 내용을 담은 Python 딕셔너리 |
| `request` | HTTP 요청 객체 |
| `body` | API 응답 JSON을 Python 딕셔너리로 변환한 값 |
| `blocks` | Anthropic 응답의 `content` 배열 |
| `text_blocks` | content 중 실제 텍스트만 모은 목록 |
| `pattern` | 정규표현식 객체 |
| `replacement` | 발견된 민감정보를 대신할 문자열 |

## 9. 주요 함수 사전

| 함수 | 역할 |
|---|---|
| `build_parser()` | CLI 명령과 옵션을 정의한다. |
| `main()` | 프로그램 전체 순서를 실행한다. |
| `_git_prefix()` | Git 명령 앞부분을 만든다. |
| `_run()` | Git 명령을 실행하고 출력·오류를 처리한다. |
| `collect_changes()` | Git status와 diff를 수집한다. |
| `AIClient.__init__()` | API 주소, 키, 모델, 옵션을 준비한다. |
| `AIClient.complete()` | Anthropic API를 호출하고 텍스트를 반환한다. |
| `_common()` | 커밋과 PR에 공통인 프롬프트를 만든다. |
| `build_commit_prompt()` | 커밋 메시지 전용 프롬프트를 만든다. |
| `build_pr_prompt()` | PR 전용 프롬프트를 만든다. |
| `_title()` | AI 결과에서 TITLE을 추출한다. |
| `validate_commit()` | 커밋 결과 형식을 검사한다. |
| `validate_pr()` | PR 제목과 세 섹션을 검사한다. |
| `apply_safe_mode()` | 비밀정보를 마스킹하고 diff를 자른다. |

## 10. 실제 예시

사용자가 `login.py`를 수정하고 다음을 실행한다.

```powershell
python main.py commit
```

프로그램 내부에서는 다음과 같은 데이터 흐름이 생긴다.

```python
files = ["login.py"]
diff = "- return False\\n+ print('로그인 실패')"
prompt = build_commit_prompt(files, diff)
result = AIClient(...).complete(prompt)
validation = validate_commit(result)
```

AI가 다음을 반환하면:

```text
TITLE: fix: 로그인 실패 메시지 추가
BODY:
- login.py에 로그인 실패 안내 추가
```

검증을 통과하고 터미널에 출력된다.

## 11. 초보자가 반드시 기억할 점

1. `main.py`는 전체 순서를 조정하는 지휘자다.
2. `git_utils.py`는 Git과 대화한다.
3. `ai_client.py`는 AI API와 대화한다.
4. `prompts.py`는 AI에게 할 일을 설명한다.
5. `validator.py`는 AI 답변이 규칙에 맞는지 검사한다.
6. `safety.py`는 전송 전에 민감정보를 줄인다.
7. 함수는 특정 작업을 묶은 이름 있는 코드 블록이다.
8. 변수는 데이터를 담는 이름표가 붙은 저장 공간이다.
9. `return`은 함수의 결과를 호출한 곳에 돌려준다.
10. `try/except`는 오류가 나도 프로그램이 친절하게 대응하도록 한다.
