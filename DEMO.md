# 처음부터 따라 하는 실습

이 문서는 이 프로젝트가 무엇을 하는지 직접 확인하기 위한 안내서입니다.

## 1. 현재 변경 사항 확인

프로젝트 폴더에서 다음 명령을 실행합니다.

```powershell
python main.py commit
```

프로그램은 먼저 현재 Git 프로젝트의 변경 파일과 diff 줄 수를 확인합니다.

## 2. API Key가 없는 경우

아직 API Key를 설정하지 않았다면 다음과 같은 안내가 출력됩니다.

```text
[INFO] Git status 수집 완료: ...개 파일 변경 감지
[INFO] Git diff 수집 완료: ...줄
[INFO] AI API 요청 중...
[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.
```

이것은 프로그램이 정상적으로 Git 변경 사항까지 읽었다는 의미입니다.

## 3. API Key 설정 후 커밋 메시지 생성

PowerShell에서 Codyssey virtual-key를 설정합니다.

```powershell
$env:ANTHROPIC_AUTH_TOKEN="YOUR_VIRTUAL_KEY"
$env:ANTHROPIC_BASE_URL="https://copa.codyssey.kr"
$env:ANTHROPIC_MODEL="claude-sonnet-4"
python main.py commit
```

## 4. PR 초안 생성

```powershell
python main.py pr
```

## 5. 안전 모드

diff에 이메일이나 비밀값이 포함될 가능성이 있으면 다음처럼 실행합니다.

```powershell
python main.py pr --safe-mode
```

safe mode는 일부 민감정보를 마스킹하고 diff를 최대 200줄로 제한합니다.

## 이 프로그램이 하지 않는 일

- 코드를 자동으로 수정하지 않습니다.
- 실제 Git commit을 실행하지 않습니다.
- 실제 GitHub PR을 자동으로 만들지 않습니다.

생성된 텍스트를 사람이 검토하고 직접 적용하는 것이 현재 과제의 범위입니다.
