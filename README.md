# workspace — AI와 같이 개발하는 개인 방법론

회사나 도구에 묶이지 않는 개발 방법론과 그것을 바로 쓰게 하는 규칙·skill·양식 모음이다. 회사를 옮기거나 에이전트 도구를 바꿔도 이 repo는 그대로 가져가고, 회사마다 다른 값만 "회사 프로필"로 새로 만든다.

- 방법론 본문: **[METHOD.md](METHOD.md)** (왜, 단계, 크기, DoD, 문서 3종, 병렬, 여러 repo)
- 항상 로드되는 core 규칙: [AGENTS.md](AGENTS.md) (40줄 이하, 도구 중립)
- 방법론 자체의 결정: [decisions/](decisions/), 변경 이력: [CHANGELOG.md](CHANGELOG.md)

## 2층 구조

```
① 방법론 (이 repo, 공개)                     ② 회사 프로필 (private, 회사마다 새로)
   METHOD.md, AGENTS.md                         rules.md     회사 규칙. core를 import
   skills/      절차                             profile.md   트래커 모드, task 폴더, inbox
   templates/   양식                             REPOS.md     repo 목록·관계·설치·검증
   adapters/    도구별 연결                       그룹 컨텍스트, 작업 문서, inbox
   decisions/   방법론 ADR
```

## 들어 있는 것

| 폴더 | 내용 |
|---|---|
| [skills/](skills/) | Agent Skills 형식. `task-start`(시작·이어가기), `task-capture`(발견한 일 기록·inbox 분류), `task-handoff`(인계), `task-review`(독립 리뷰), `task-close`(DoD 확인), `method-retro`(월 회고) |
| [templates/](templates/) | `SPEC.md`(S/M/L 겸용, 작업 폴더의 입구), `ADR.md`, `handoff.md`, `inbox.md` |
| [adapters/](adapters/) | [claude-code](adapters/claude-code/README.md)(import, skills 링크, 원본 보호 hook), [orca](adapters/orca/README.md)(worktree·세션 매핑), [vscode](adapters/vscode/README.md), [kiro](adapters/kiro/README.md) |
| [profile-template/](profile-template/README.md) | 회사 프로필 뼈대와 만드는 순서 |
| [scripts/](scripts/) | `install.sh`(skills 링크, 덮어쓰지 않음), `check.sh`(줄 수, frontmatter, SPEC 양식, 링크, 금지어, hook 테스트), `tasks.py`(SPEC 머리말로 작업 목록 생성) |

## 설치 (Claude Code 기준)

```bash
git clone https://github.com/shyswy/workspace.git ~/work/_method   # `_` 폴더: 원본 보호 규칙에 안 걸린다
~/work/_method/scripts/install.sh                                  # skills → ~/.claude/skills (이미 있으면 건너뜀)
```
1. 회사 프로필을 만든다: [profile-template/README.md](profile-template/README.md).
2. `~/.claude/CLAUDE.md`에서 회사 `rules.md`를 import하고, `rules.md`가 이 repo의 `AGENTS.md`를 import한다 ([예시](adapters/claude-code/CLAUDE.md.example)).
3. (권장) 원본 clone 보호 deny와 hook을 넣는다: [adapters/claude-code](adapters/claude-code/README.md).
4. 새 세션에서 규칙과 skill이 보이는지 확인한다.

다른 도구는 [adapters/](adapters/)를 본다. 도구가 import를 지원하지 않으면 내용을 복사하지 말고 "작업 전에 이 파일을 읽어라" 한 줄로 가리킨다.

## 하루 흐름 (요약)

1. 일을 받으면 `task-start` — 작업 ID, 크기, (선택) 트래커 키, SPEC, worktree. 계획 승인 후 구현. "진행 중인 작업 뭐 있지"도 여기서.
2. 작업 중 발견한 일은 `task-capture` — 필요하면 지금, 아니면 inbox 한 줄. 세션을 닫을 땐 `task-handoff`.
3. MR 전 `task-review`(새 세션), 머지 뒤 `task-close`. 주 1회 inbox 분류, 월 1회 `method-retro`.

## 기여와 변경
개인 repo다. 바꿀 때는 `CHANGELOG.md`에 한 줄, 큰 변경은 `decisions/`에 ADR, 커밋 전 `scripts/check.sh`. 공개 push 전에는 `WS_DENYLIST`(private 금지어 파일)를 설정하고 검사를 통과시킨다.

## License
MIT
