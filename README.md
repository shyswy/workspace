# workspace — AI 에이전트와 같이 개발하는 개인 방법론

[English](README.en.md)

AI 코딩 에이전트에게 "이 버그 고치자"라고만 말하면, 에이전트가 repo를 찾고, 작업 폴더와 브랜치를 만들고, 계획을 승인받고, 구현·검증·보고까지 늘 같은 방식으로 가게 하는 **규칙, 절차(skill), 양식, 스크립트 모음**이다. Claude Code에서 쓰고 있고, 규칙과 skill은 다른 도구로 옮길 수 있는 형식이다.

- **누가**: [shyswy](https://github.com/shyswy)가 혼자 만들고 쓴다. 팀 도구가 아니라 한 사람의 작업 방식이다.
- **상태**: 실제 업무에 쓰면서 계속 고친다. 버전과 바뀐 것은 [CHANGELOG.md](CHANGELOG.md).

## 왜 만들었나

에이전트에게 일을 여러 개 맡기면 코드를 쓰는 것보다 그 둘레가 문제가 된다. 세션마다 맥락을 다시 설명하고, 병렬 작업이 서로 어긋난 것을 merge 직전에 알고, 왜 그렇게 고쳤는지는 대화와 함께 사라진다. 회사나 도구를 바꾸면 방식도 처음부터 다시 만든다.

> 이 문서의 말: **worktree**는 한 repo의 브랜치를 따로 꺼내 둔 폴더(git 기능), **base**는 합쳐질 기준 브랜치(main 등), **SPEC**은 작업 하나의 계획서, **ADR**은 결정 기록, **MR**은 GitHub의 PR과 같다.

| 전에는 | 이걸 쓰면 |
|---|---|
| 세션마다 "어느 repo, 어느 브랜치"를 설명 | 할 일만 말하면 에이전트가 찾아서 구조를 **한 번** 제안하고, 승인되면 만든다 |
| 병렬 작업이 main·서로와 어긋난 걸 MR 때 발견 | 조율 표가 충돌·겹침·낡은 계획을 미리 보여주고, 에이전트가 rebase/merge/cherry-pick을 골라 맞춘다 |
| "왜 이렇게 했지?"가 대화에만 남음 | 결정의 이유가 커밋 본문·MR·ADR에 남아 `git blame`에서 찾아간다 |
| 에이전트가 바꾼 것을 diff로 처음부터 읽음 | 작업마다 사람이 읽는 보고서(`REPORT.md`) 하나. MR 설명도 여기서 나온다 |
| "나중에"라고 적은 일이 쌓이기만 함 | 주 1회 한 표로 모아 지금 / 나중 작업 / 묶음 / 유지 / 버림으로 정한다 |
| 회사·도구를 바꾸면 처음부터 | 이 repo는 그대로 두고, 회사마다 다른 값만 "프로필"로 새로 만든다 |

## 일하는 흐름

```mermaid
flowchart LR
    A([할 일 말하기]) --> B[구조 제안<br/>task-start]
    B --> C{사람 확인 1<br/>구조}
    C --> D[조사 · SPEC · 계획]
    D --> E{사람 확인 2<br/>계획}
    E --> F[실패하는 테스트<br/>→ 작은 커밋]
    F --> G[base와 맞추기<br/>task-sync]
    G --> H[새 세션에서 리뷰<br/>task-review]
    H --> I[보고<br/>task-report]
    I --> J{사람<br/>push · MR · merge}
    J --> K([마무리<br/>task-close])
```

**사람이 정하는 것**은 구조, 계획(범위), 설계 결정, push·merge·배포, 규칙 변경이다. 어느 repo인지, 어떤 방법으로 합칠지는 에이전트가 스스로 정하고 근거를 보고한다.

skill 이름을 외울 필요는 없다. 평소 말로 하면 맞는 skill이 불린다. 안 불리면 이름으로 부른다("task-start로 시작해").

| 언제 | 이렇게 말한다 | skill | 남는 것 |
|---|---|---|---|
| 시작·이어가기 | "이 버그 고치자", "작업 이어서", "진행 중인 작업 뭐 있지" | `task-start` | task 폴더의 `SPEC.md`, 브랜치, worktree |
| 조사 | "○○ 조사해줘", "영향 범위 알아봐" | `research` | 출처와 근거 등급이 붙은 문서 |
| 설계 고민 풀기 | "그릴해줘", "설계 허점 짚어줘" | `grill` | 결정 표(SPEC), 필요하면 ADR |
| 하던 중 다른 일 발견 | "이거 나중에" | `task-capture` | `inbox.md` 한 줄 |
| base·다른 작업과 맞추기 | "main 최신 반영", "다른 작업이랑 겹쳐?" | `task-sync` | 맞춘 브랜치, 영향 보고 |
| 이유 남기기·찾기 | "왜 이렇게 했지?", "결정 기록" | `decision-record` | 커밋 본문, MR, ADR |
| 리뷰 | (새 세션에서) "리뷰해줘" | `task-review` | 지적 목록. 고치지는 않는다 |
| 보고 | "뭐 바꿨는지 정리해줘", "MR 설명 써줘" | `task-report` | `REPORT.md`, MR 설명 초안 |
| 오늘은 여기까지 | "오늘 여기까지" | `task-handoff` | `handoff.md` (다음 세션이 읽는다) |
| 끝내기 | "작업 끝" | `task-close` | 완료 기준 확인, 남은 일 분리 |
| 매주 | "나중 일 선별" | `task-capture` | 항목마다 결정 |
| 매달 | "회고" | `method-retro` | 고친 규칙·hook·skill |
| 사람이 없는 밤 | "밤샘 돌려" | `night-loop` | 주제별 브랜치, 아침 보고 |
| 공유 페이지 | "페이지로 만들어줘" | `artifact-pages` | 같은 틀의 페이지와 목차 |

## 5분 체험 (설치 없이)

```bash
git clone https://github.com/shyswy/workspace.git && cd workspace
scripts/demo.sh
```

임시 폴더에 가짜 작업 공간을 만들어 작업 목록, 조율 표, 지식 노트 검사를 보여주고 지운다. 내 설정(`~/.claude` 등)은 건드리지 않는다. 조율 표의 일부:

```
| 종류 | 작업 | 내용 |
| 충돌 | shop/discount         | 기준 main에 합치면 충돌: src/price.py |
| 계획 | shop/retry            | 계획 뒤 기준 main에 touches 영역 커밋 2개: … → 계획 다시 확인 |
| 겹침 | shop/discount ↔ retry | 같은 영역: src/price.py → 머지 순서·의도 확인 |
```

## 시작하기

준비물: **git 2.38 이상**, **Python 3.8 이상**(표준 라이브러리만 쓴다. 공유 페이지 목차 `pages.py`만 PyYAML이 필요하다), bash, **Claude Code**(다른 도구는 [adapters/](adapters/)).

1. **설치**: skill과 agent를 `~/.claude/`에 링크한다. 이미 있는 이름은 건너뛴다.
   ```bash
   git clone https://github.com/shyswy/workspace.git ~/work/_method
   ~/work/_method/scripts/install.sh
   ```
2. **프로필**: [profile-template/](profile-template/README.md)의 `rules.md`, `profile.md`, `REPOS.md`를 `~/work/_env/`에 복사한다. `rules.md`의 `<workspace-root>`, `<method-root>`, `<env-root>`를 내 경로로 바꾸고, `profile.md`는 몇 줄만 채운다. 비워 둔 값은 필요할 때 skill이 묻는다.
3. **규칙 연결**: `~/.claude/CLAUDE.md`에 `@~/work/_env/rules.md` 한 줄을 넣는다.
4. **내 repo**: 고칠 repo를 `~/work/<그룹>/<repo>`에 clone하고 `REPOS.md`에 한 줄씩 적는다.
5. **첫 작업**: `~/work/<그룹>`에서 새 세션을 열고 "○○ 버그 고치자"라고 말한다.

채울 값의 예시, 원본 보호 hook, 막혔을 때, 업데이트와 제거는 **[GETTING-STARTED.md](GETTING-STARTED.md)**에 있다.

## 어떻게 생겼나

세 층으로 나뉜다. 회사를 옮기면 두 번째 층만, 도구를 바꾸면 어댑터만 새로 만든다.

| 층 | 어디 | 무엇 |
|---|---|---|
| 방법론 (공개) | 이 repo | 규칙, skill, 양식, 스크립트 |
| 프로필 (비공개) | `_env/` | 회사 규칙, 트래커, 경로, push 정책, repo 목록 |
| 작업 문서 (로컬) | `<그룹>/_local/` | 작업마다의 SPEC·인계·보고, 지식 노트, 나중 일 |

```
~/work/                              작업 공간 루트 (이름은 자유)
├── _method/   이 repo
├── _env/      프로필                  rules.md, profile.md, REPOS.md
└── <그룹>/                          같이 바뀌는 repo 묶음 (제품, 팀, 개인 실험)
    ├── <repo>/                      원본 clone: 기준 브랜치를 보는 참조용. 고치지 않는다
    └── _local/                      git 밖 개인 문서
        ├── task/<작업 ID>/          SPEC.md, handoff.md, REPORT.md
        ├── knowledge/               지식 노트
        └── inbox.md                 나중 일 한 줄씩
~/worktrees/<repo>/<작업>/            작업마다 git worktree 하나. 코드는 여기서만 고친다
```

**코드를 고치는 작업 하나 = 작업 ID 하나 = 브랜치 하나 = worktree 하나 = task 폴더 하나.** 조사나 설계만 하는 일은 task 폴더만 만든다. 작업 목록과 조율 표는 손으로 쓰지 않고 `SPEC.md` 머리말에서 만든다.

세션(에이전트 대화 창)은 하는 일로 나눈다.

| 세션 | 여는 곳 | 하는 일 |
|---|---|---|
| 상위 | 그룹 폴더 | 여러 repo 읽기, 새 작업 만들기, 머지 순서 |
| 작업 | worktree | 테스트, 구현, 커밋. **쓰기는 여기서만** |
| 리뷰 | 같은 worktree의 새 세션 | SPEC과 diff만 보고 지적 |
| 주제 리드 (작업이 많을 때) | 주제 폴더 | 한 묶음의 목표·결정, 작업 사이 정합 |

규칙은 필요한 만큼만 읽힌다.

```
항상 읽음      ~/.claude/CLAUDE.md → _env/rules.md → _method/AGENTS.md
필요할 때 읽음  맞는 skill → _env/profile.md (트래커, 경로, push 정책…)
기계가 확인    hook (원본 clone을 고치는 실수를 막는다. 따로 켠다)
```

## 핵심 결정

방법론 자체의 결정도 이유와 버린 대안을 ADR로 남긴다. 대표적인 것만 옮겼다. 0016과 0017은 아직 써 보며 확인하는 중(Proposed)이다. 전체는 [decisions/](decisions/README.md), 원칙과 출처는 [METHOD.md](METHOD.md)에 있다.

| 문제 | 고른 것 | 버린 것 |
|---|---|---|
| 회사마다 트래커 쓰는 방식이 다르다 | 작업의 이름은 로컬 작업 ID, 트래커 연결은 모드로 고른다 ([0008](decisions/0008-local-task-id-and-tracker-mode.md)) | 티켓 하나 = 작업 하나. 큰 티켓 아래 여러 작업을 하는 곳에서 깨졌다 |
| 병렬 작업이 MR 때에야 어긋난 걸 안다 | 찾기는 스크립트가 자동으로, 합치기는 상황에 맞는 방법으로 ([0011](decisions/0011-coordinate-parallel-work-and-follow-base.md)) | 항상 rebase. 여럿이 쓰는 브랜치에서는 틀린다 |
| 결정의 이유가 사라진다 | 크기에 따라 주석, 커밋 본문, MR, ADR에 나눠 남긴다 ([0012](decisions/0012-decision-rationale-lives-in-git.md)) | 전부 ADR. 너무 많아지면 읽지 않는다 |
| 하위 작업을 무조건 worktree로 나눴다 | 따로 머지하는지, 사람 검토가 긴지, 공통 파일을 고치는지로 정한다 ([0016](decisions/0016-split-work-by-merge-review-and-shared-files.md)) | 전부 나누기. 설계만 하는 작업은 빈 worktree가 됐고 공통 파일이 충돌했다 |
| 나중 일이 쌓이기만 한다 | 쌓아 두는 목록이 아니라 정기 심사 대상으로 본다 ([0017](decisions/0017-later-work-is-reviewed-not-kept.md)) | 늘 정렬해 두는 backlog. 관리 비용이 들고 기록만 하는 장치는 실제로 돌지 않았다 |

## 들어 있는 것

| 자리 | 내용 |
|---|---|
| [AGENTS.md](AGENTS.md) | 항상 읽히는 core 규칙. 40줄 이하로 유지한다 |
| [METHOD.md](METHOD.md) | 왜 이렇게 하는가: 원칙과 근거, 작업 크기, 단계, 문서를 어디에 둘지, 병렬 작업, 사람과 에이전트의 경계 |
| [skills/](skills/) | 위 "일하는 흐름" 표의 skill |
| [adapters/claude-code/agents/](adapters/claude-code/agents/README.md) | 코드를 고치지 않는 subagent. 조사: `web-researcher`, `codebase-locator`, `codebase-analyzer` / 주장 검증: `claim-verifier` / 독립 리뷰: `reviewer` |
| [templates/](templates/) | 작업: `SPEC.md`, `handoff.md`, `REPORT.md`, `MR.md` / 기록: `ADR.md`, `NOTE.md`(지식 노트), `inbox.md` / 밤샘: `night-profile.md`, `MORNING.md` |
| [scripts/](scripts/) | 작업: `tasks.py`(목록·조율 표), `backlog.py`(나중 일 모으기), `change-map.py`(바뀐 것 요약) / 지식·페이지: `kb.py`(낡은 노트 찾기), `pages.py`(페이지 목차) / 밤샘: `night.py`(한도·이어받기·끝 검사) / repo 관리: `install.sh`, `demo.sh`, `check.sh`(전체 검사), `doc-check.py`(README 대조), `skill-overlap.py`(호출 말 겹침) |
| [adapters/](adapters/) | 도구별 연결: [Claude Code](adapters/claude-code/README.md)([쓸 만한 기능 표](adapters/claude-code/FEATURES.md)), [Orca](adapters/orca/README.md), [VS Code](adapters/vscode/README.md), [터미널](adapters/terminal/README.md)(worktree 도구 없이), [Kiro](adapters/kiro/README.md) |
| [profile-template/](profile-template/README.md) | 프로필 뼈대와 만드는 순서 |
| [decisions/](decisions/README.md) | 방법론의 결정 기록(ADR) |

## 자주 묻는 것

- **팀 전체가 써야 하나?** 아니다. 남과는 팀이 이미 쓰는 것(브랜치, MR, 커밋, 트래커)으로만 만난다. 팀 repo에 규칙이 있으면 그게 우선이다([0005](decisions/0005-team-rules-take-precedence.md), [0015](decisions/0015-work-with-others-through-team-surfaces.md)).
- **Claude Code가 아니면?** `AGENTS.md`와 skill은 도구에 묶이지 않은 형식이다. subagent와 hook은 Claude Code용이라 다른 도구에서는 따로 맞춰야 한다. worktree 도구 없이 쓰는 법은 [터미널 어댑터](adapters/terminal/README.md)에 있다.
- **에이전트가 push하나?** 프로필의 `push` 값을 따른다. 기본은 붙여넣을 명령만 주고 사람이 실행한다.
- **회사 정보가 공개되지 않나?** 회사 값은 이 repo 밖 프로필에만 둔다. 이 repo를 고쳐 공개한다면 push 전에 `WS_DENYLIST=<비공개 금지어 파일> scripts/check.sh`를 돌린다. 목록을 주지 않으면 이 검사는 건너뛴다.

## 바꾸기

이슈와 제안은 환영하지만, 개인 방법론이라 PR은 받지 않을 수 있다. 고칠 때는 `CHANGELOG.md`에 적고, 큰 변경은 `decisions/`에 ADR을 쓰고, 커밋 전에 `scripts/check.sh`를 돌린다. README를 고치면 `README.en.md`도 같이 고친다.

## 라이선스

[MIT](LICENSE). 다른 오픈소스를 옮겨 고친 파일과 그 라이선스는 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)에 있다.
