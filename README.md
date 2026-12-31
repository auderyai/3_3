# AI Git Generator

Git 변경 사항을 AI에 전달해 커밋 메시지와 Pull Request 초안을 생성하는 터미널 도구입니다.

## 현재 구현

- `git status --porcelain`으로 변경 파일 수집
- `git diff HEAD`로 변경 내용 수집
- `commit` 명령으로 커밋 메시지 초안 생성
- `pr` 명령으로 PR 제목/본문 초안 생성
- 제목 길이와 PR 필수 섹션 검증
- `--safe-mode`에서 이메일·일부 비밀값 마스킹 및 diff 200줄 제한

## 실행

```powershell
python main.py commit
python main.py pr
python main.py pr --safe-mode
```

## API Key 설정

PowerShell:

```powershell
$env:AI_API_KEY="YOUR_KEY"
```

선택 환경변수:

- `AI_API_URL`: OpenAI 호환 Chat Completions URL
- `AI_MODEL`: 사용할 모델 이름

## 주의사항

생성된 결과는 초안입니다. API Key, 개인정보, 내부 정보가 diff에 포함되지 않았는지 확인한 뒤 사용해야 합니다.
