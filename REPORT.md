# AI Git Generator 구현 보고서

## 1. 과제 개요

이 프로젝트는 Git 변경 사항을 수집하고 Anthropic Messages API에 전달하여 커밋 메시지와 Pull Request 초안을 생성하는 Python CLI 도구다.

과제의 핵심 흐름은 다음과 같다.

```text
코드 수정
  ↓
git status / git diff 수집
  ↓
safe mode 적용
  ↓
Anthropic Messages API 호출
  ↓
커밋 메시지 또는 PR 초안 생성
  ↓
형식 검증 후 터미널 출력
```

## 2. 최종 결과물

다음 파일을 구현했다.

| 파일 | 역할 |
|---|---|
| `main.py` | `commit`, `pr` CLI 명령 처리 |
| `git_utils.py` | Git 저장소 확인 및 변경 사항 수집 |
| `ai_client.py` | Anthropic Messages API 호출 및 응답 파싱 |
| `prompts.py` | 커밋/PR 생성 프롬프트 구성 |
| `validator.py` | 생성 결과의 길이와 필수 형식 검증 |
| `safety.py` | 민감정보 마스킹 및 diff 줄 수 제한 |
| `README.md` | 설치·환경변수·실행 방법 문서 |
| `DEMO.md` | 처음 실행하는 사용자를 위한 실습 문서 |
| `WORK_LOG.md` | 실행 명령과 진행 상황 기록 |

## 3. 구현 기능

### 3.1 Git 변경 사항 수집

- `git status --porcelain`으로 변경 파일을 확인한다.
- `git diff HEAD`로 변경 내용을 수집한다.
- 초기 저장소처럼 `HEAD`가 없는 경우 `git diff`를 사용한다.
- 작은 텍스트 untracked 파일은 분석 대상에 포함한다.
- 변경 사항이 없으면 API를 호출하지 않고 종료한다.
- Git 저장소가 아니거나 Git 명령이 실패하면 오류 메시지를 출력한다.

### 3.2 Anthropic Messages API 연동

사용 API 형식은 OpenAI Chat Completions가 아니라 Anthropic Messages 규격이다.

```text
Base URL: https://copa.codyssey.kr
Request URL: https://copa.codyssey.kr/v1/messages
```

요청에는 다음 요소를 사용한다.

- `x-api-key` 헤더
- `anthropic-version: 2023-06-01` 헤더
- 최상위 `system` 필드
- 필수 `max_tokens` 필드
- `messages` 배열의 사용자 메시지

응답은 `choices`가 아니라 `content` 블록 배열에서 `type=text`인 블록을 추출한다.

API 설정은 다음 환경변수로 관리한다.

```powershell
$env:ANTHROPIC_AUTH_TOKEN="YOUR_VIRTUAL_KEY"
$env:ANTHROPIC_BASE_URL="https://copa.codyssey.kr"
$env:ANTHROPIC_MODEL="claude-sonnet-4"
```

API Key는 코드와 문서에 하드코딩하지 않았으며, 작업 로그에도 기록하지 않았다.

### 3.3 커밋 메시지 생성

실행 명령:

```powershell
python main.py commit
```

AI에는 변경 파일과 diff가 전달된다. 응답에는 다음 형식을 요구한다.

```text
TITLE: <커밋 제목>
BODY:
- <핵심 변경 사항>
```

검증 기준:

- `TITLE:` 제목이 있어야 한다.
- 제목은 72자 이내여야 한다.
- 본문에는 하나 이상의 불릿이 있어야 한다.

실제 실행 결과:

```text
[DONE] 커밋 메시지 생성 완료

TITLE: OpenAI 호환에서 Anthropic Messages 규격으로 API 마이그레이션

BODY:
- 환경변수를 ANTHROPIC_AUTH_TOKEN, ANTHROPIC_BASE_URL, ANTHROPIC_MODEL로 변경
- API 요청 형식을 Anthropic Messages 규격으로 변경
- 문서 및 로그 업데이트
```

### 3.4 PR 제목/본문 생성

실행 명령:

```powershell
python main.py pr
```

PR 본문은 다음 세 섹션을 반드시 포함한다.

```markdown
## Why
- 변경 배경

## What
- 핵심 변경 사항

## How to Test
- 테스트 방법
```

검증 기준:

- PR 제목은 80자 이내여야 한다.
- `## Why`가 있어야 한다.
- `## What`이 있어야 한다.
- `## How to Test`가 있어야 한다.
- 각 섹션에 하나 이상의 불릿이 있어야 한다.
- Markdown 인라인 코드 표식이 짝을 이루어야 한다.

실제 실행 결과에서 위 세 섹션과 불릿이 정상적으로 생성되는 것을 확인했다.

### 3.5 safe mode

실행 명령:

```powershell
python main.py pr --safe-mode
```

safe mode에서는 다음 처리를 수행한다.

- `api_key`, `token`, `password`, `secret` 형태의 값 마스킹
- 이메일 주소 마스킹
- diff를 최대 200줄로 제한

이를 통해 민감정보가 포함된 Git diff 전체를 그대로 API로 전송할 가능성을 줄인다.

## 4. 실행 및 검증 결과

### 4.1 Python 문법 검사

```powershell
python -m py_compile main.py git_utils.py ai_client.py prompts.py validator.py safety.py
```

결과: 통과

### 4.2 API Key 미설정 처리

```text
[ERROR] ANTHROPIC_AUTH_TOKEN 환경변수가 설정되지 않았습니다.
```

API Key가 없을 때 API를 호출하지 않고 안내 메시지를 출력하는 것을 확인했다.

### 4.3 실제 Anthropic API 호출

`commit` 명령과 `pr` 명령에 사용자의 virtual-key를 연결하여 실제 API 호출을 수행했다.

결과:

- 커밋 메시지 생성 성공
- PR 제목/본문 생성 성공
- Anthropic `content` 응답 파싱 성공
- PR의 `Why`, `What`, `How to Test` 검증 성공
- API Key는 출력하거나 로그에 기록하지 않음

### 4.4 API 오류 처리

다음 오류를 구분해 처리한다.

- API Key 누락
- 인증 실패(401, 403)
- 요청 제한 초과(429)
- 네트워크 오류
- JSON 응답 파싱 오류
- 예상하지 못한 응답 구조

## 5. 사용 방법

### 환경변수 설정

```powershell
$env:ANTHROPIC_AUTH_TOKEN="실제 virtual-key"
$env:ANTHROPIC_BASE_URL="https://copa.codyssey.kr"
$env:ANTHROPIC_MODEL="claude-sonnet-4"
```

### 커밋 메시지 생성

```powershell
python main.py commit
```

### PR 초안 생성

```powershell
python main.py pr
```

### 모델 및 출력 토큰 변경

```powershell
python main.py pr --model claude-sonnet-4 --temperature 0.2 --max-tokens 1500
```

## 6. 보안 및 운영 고려사항

- API Key는 환경변수로만 관리한다.
- API Key를 소스 코드, README, Git diff, 작업 로그에 기록하지 않는다.
- safe mode로 이메일과 일부 비밀값을 마스킹한다.
- diff를 최대 200줄로 제한할 수 있다.
- API 요청은 `commit` 또는 `pr` 한 번 실행할 때 기본 1회다.
- 생성 결과는 초안이므로 사용자가 최종 검토해야 한다.
- 프로그램은 실제 `git commit`, `git push`, GitHub PR 생성을 자동 실행하지 않는다.

## 7. 과제 요구사항 대응표

| 요구사항 | 구현 상태 |
|---|---|
| Git status 수집 | 구현 및 실행 확인 |
| Git diff 수집 | 구현 및 실행 확인 |
| 변경 사항 없음 처리 | 구현 |
| API Key 환경변수 관리 | 구현 및 실행 확인 |
| AI API 호출 | Anthropic Messages 규격으로 구현 및 실행 확인 |
| API 오류 처리 | 구현 |
| 모델/temperature/max_tokens 옵션 | 구현 |
| 커밋 메시지 생성 | 구현 및 실행 확인 |
| PR 제목/본문 생성 | 구현 및 실행 확인 |
| Why/What/How to Test | 구현 및 검증 확인 |
| 제목·본문 형식 검증 | 구현 |
| safe mode | 구현 |
| README | 작성 |
| GitHub 리포지토리 | 원격 저장소 연결 확인 |

## 8. 제한사항 및 제출 전 남은 작업

현재 프로젝트는 로컬에서 구현·검증·커밋까지 완료했다.

다만 최신 Anthropic API 변경 커밋을 GitHub 원격 저장소에 push하는 작업은 아직 완료하지 않았다. 제출 전에 다음 명령으로 업로드해야 한다.

```powershell
git --git-dir=.git-data --work-tree=. push origin main
```

또한 실제 프로젝트 운영 시에는 다음 개선을 고려할 수 있다.

- API 응답이 잘릴 경우 1회 재생성
- 더 다양한 비밀정보 패턴 마스킹
- untracked 파일 처리 정책 세분화
- 자동화된 pytest 테스트 추가
- 팀별 커밋/PR 컨벤션 설정 파일 지원

## 9. 결론

이 프로젝트를 통해 Git 변경 사항을 Python 프로그램에서 수집하고, Anthropic Messages API에 안전하게 전달하여, 실무에서 사용할 수 있는 커밋 메시지와 PR 초안을 자동 생성하는 CLI 도구를 구현했다. 또한 API 오류 처리, 출력 형식 검증, 민감정보 마스킹, README 문서화까지 포함해 단순한 API 호출을 넘어선 개발 자동화 흐름을 완성했다.
