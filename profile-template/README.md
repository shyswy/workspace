# 회사 프로필 만들기

방법론(이 repo)은 회사와 상관없이 같다. 회사마다 다른 값은 **회사 프로필**에 둔다. 회사를 옮기면 이 repo는 그대로 가져가고 프로필만 새로 만든다. 프로필은 private(로컬 또는 회사 안 저장소)이다.

## 파일 3개
| 파일 | 로드 | 내용 |
|---|---|---|
| [rules.md](rules.md) | 항상 (도구 진입 파일이 import) | core `AGENTS.md` import + 회사에만 있는 규칙. 짧게 |
| [profile.md](profile.md) | skill이 필요할 때 | 트래커, task 폴더, inbox, ADR 위치 같은 값 |
| [REPOS.md](REPOS.md) | 여러 repo를 볼 때 | repo manifest |

## 순서 (새 회사 첫날)
1. 이 repo를 clone한다 (예: `<workspace-root>/_method`). `_`로 시작하는 폴더에 두면 원본 보호 규칙에 안 걸린다.
2. 원본 clone 자리를 정한다: `<workspace-root>/<그룹>/<repo>`.
3. 위 파일 3개를 회사 환경 폴더(예: `<workspace-root>/_env/`)에 복사하고 값을 채운다. 모르는 값은 "확인 필요".
4. 도구에 연결한다: [adapters/](../adapters/) 중 쓰는 도구 README를 따른다 (진입 파일에서 `rules.md` import, skills 링크, 원본 보호 hook).
5. 그룹마다 `_local/inbox.md`를 [templates/inbox.md](../templates/inbox.md)로 만든다.
6. 공개 repo push 전 검사용 금지어 파일(`public-denylist.txt`, 한 줄에 정규식 하나)을 프로필 옆에 만든다. 회사 이름, 내부 도메인, 사내 프로젝트 키, 사람 이름을 넣는다.
7. 새 세션을 열어 규칙과 skill이 로드되는지 확인한다.
