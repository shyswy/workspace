# workspace — AI 에이전트와 같이 개발하는 개인 방법론

> **English summary.** A personal, tool-neutral method for developing software with AI coding agents (built on Claude Code, adaptable to others). You say what to do; the agent finds the repo, proposes a task structure once, creates a task folder + git worktree, plans, and asks for approval before coding. It keeps parallel tasks in sync with the base branch and with each other (conflict prediction via `git merge-tree`), leaves the "why" of decisions in git (commit bodies, MRs, ADRs), writes a human-readable report per task, and keeps a small, verifiable knowledge-note store. Rules are a short `AGENTS.md` + 10 Agent Skills + 5 subagents (research, verification, review) + templates + stdlib-only Python scripts. Company-specific values live in a private "profile" outside this repo. Docs are in Korean. Try it without installing: `scripts/demo.sh`.

에이전트에게 "이 버그 고치자"라고만 말해도 repo를 찾고, 작업 폴더와 브랜치를 만들고, 계획을 승인받고, 구현·검증·보고까지 같은 방식으로 가게 하는 **규칙·절차(skill)·양식·스크립트 모음**이다. 회사나 에이전트 도구가 바뀌어도 이 repo는 그대로 쓰고, 회사마다 다른 값만 "프로필"로 새로 만든다.

## 무엇이 좋아지나

| 전에는 | 이걸 쓰면 |
|---|---|
| 세션마다 "어느 repo, 어느 브랜치"를 설명 | 할 일만 말하면 에이전트가 찾아서 구조를 **한 번** 제안하고, 승인되면 만든다 |
| 병렬 작업이 main·서로와 어긋난 걸 MR 때 발견 | 조율 표가 base 앞섬·충돌·겹침·낡은 계획·남의 브랜치 겹침을 미리 보여주고, 에이전트가 커밋마다 영향을 판단해 rebase/merge/cherry-pick을 골라 합친다 |
| "왜 이렇게 했지?"가 대화에만 남음 | 결정의 이유가 커밋 본문·MR·ADR에 남아 `git blame`에서 찾아간다 |
| 에이전트가 바꾼 걸 diff로 다시 읽음 | 작업마다 사람이 읽는 보고서(REPORT.md) 하나, MR 설명은 그 사본 |
| 알아낸 사실이 작업과 함께 묻힘 | 출처와 "맞춰 본 커밋"이 있는 지식 노트. 코드가 바뀌면 낡았다고 표시된다 |

## 5분 체험 (설치 없이)

```bash
git clone https://github.com/shyswy/workspace.git && cd workspace
scripts/demo.sh        # 임시 폴더에 가짜 작업 공간을 만들어 작업 목록·조율 표·지식 노트 검사를 보여주고 지운다
```
내 설정(`~/.claude` 등)은 건드리지 않는다. 결과 일부:
```
| 충돌 | shop/discount | 기준 main에 합치면 충돌: src/price.py |
| base | shop/discount | 기준 main: 2커밋 앞섬. 우리 영역을 건드린 커밋 1개: … fix(price): 반올림 → task-sync로 영향 보고 통합 |
| 계획 | shop/retry    | 계획 뒤 기준 main에 touches 영역 커밋 2개 … → 계획 다시 확인 |
```

## 시작하기

준비물: **git 2.38 이상**(`merge-tree --write-tree`), **Python 3.8 이상**(표준 라이브러리만), bash, **Claude Code**(다른 도구는 [adapters/](adapters/)).

| 단계 | 필수? | 하는 일 |
|---|---|---|
| 1. clone + skill 연결 | 필수 | `git clone … ~/work/_method && ~/work/_method/scripts/install.sh` (skill 12개를 `~/.claude/skills`, agent 5개를 `~/.claude/agents`에 링크, 이미 있으면 건너뜀) |
| 2. 프로필 만들기 | 필수(최소 몇 줄) | [profile-template/](profile-template/README.md)의 `rules.md`·`profile.md`를 내 환경 폴더(예: `~/work/_env/`)에 복사해 채운다. 모르는 값은 "확인 필요". 비워 둔 값은 skill이 물어본다 |
| 3. 규칙 연결 | 필수 | `~/.claude/CLAUDE.md` → `rules.md` → 이 repo `AGENTS.md`를 import ([예시](adapters/claude-code/CLAUDE.md.example)) |
| 4. 원본 보호 hook | 권장 | 원본 clone을 실수로 고치지 않게 ([adapters/claude-code](adapters/claude-code/README.md), [settings 예시](adapters/claude-code/settings.example.json)) |
| 5. 세션 시작 때 작업 상태 | 선택 | worktree에서 세션을 열면 그 작업의 상태·다음 할 일이 자동으로 들어간다 (SessionStart hook) |
| 6. worktree 관리 도구, 예약 브리핑 | 선택 | 예: [Orca](adapters/orca/README.md). 없으면 `git worktree add`로 충분하다 |

처음 써 보기: 새 세션에서 **"○○ 버그 고치자"** 또는 **"진행 중인 작업 뭐 있지"**. 단계별 안내와 최소 프로필 예시는 [GETTING-STARTED.md](GETTING-STARTED.md).

## 어떻게 생겼나

```
~/work/                              작업 공간 루트 (이름은 자유, 프로필에 적는다)
├── _method/   이 repo (공개)          규칙·skill·양식·스크립트
├── _env/      회사 프로필 (private)    rules.md, profile.md, REPOS.md, 금지어 목록
└── <그룹>/                          관련 repo 묶음 (제품, 팀, 개인 실험 등)
    ├── <repo>/                      원본 clone: 기준 브랜치를 보는 참조용, 고치지 않는다
    └── _local/                      git 밖 개인 문서
        ├── task/<작업 ID>/          SPEC.md(입구), handoff.md, REPORT.md
        ├── knowledge/               지식 노트
        └── inbox.md                 나중에 볼 것 한 줄씩
~/worktrees/<repo>/<작업>/            작업마다 git worktree 하나 (쓰기는 여기서만)
```

용어:
- **그룹**: 같이 바뀌는 repo 묶음. 작업 문서는 그 그룹 옆에 둔다.
- **원본 clone**: 기준 브랜치를 보는 읽기 전용 사본. 고치는 건 worktree에서만 한다.
- **task 폴더**: 작업 하나의 문서 집. `SPEC.md` 머리말(status, branch, worktree, touches…)이 목록·조율의 원본이다. 목록은 손으로 쓰지 않고 스크립트로 만든다.
- **세션 셋**: 상위 세션(그룹 폴더, 계획·조율), 작업 세션(worktree, 쓰기), 리뷰 세션(새 세션, SPEC과 diff만 본다).

규칙이 읽히는 흐름:
```
~/.claude/CLAUDE.md ─import→ _env/rules.md (회사 규칙, 프로필 위치) ─import→ _method/AGENTS.md (항상 지키는 core)
                                   │
skill이 필요할 때 읽음 ←──────── _env/profile.md (트래커, task 폴더, push 정책, 공유 도구…)
```

## 하루 흐름

```
할 일 말하기 → task-start: 구조 제안(확인 1) → 조사 → SPEC·계획(확인 2) → 실패하는 테스트 → 작은 커밋
           → task-sync (base·다른 작업과 맞추기) → task-review (새 세션) → task-report (보고 = MR 설명)
           → push·MR·merge (사람) → task-close (완료 기준 확인, 남길 지식)
```
사람이 정하는 건 구조 제안, 계획, push·merge, 규칙 변경뿐이다. 나머지 판단(어느 repo, 어떤 통합 방법, 어디에 기록할지)은 에이전트가 스스로 하고 근거를 보고한다.

## 들어 있는 것

| 폴더 | 내용 |
|---|---|
| [AGENTS.md](AGENTS.md) | 항상 로드되는 core 규칙 (40줄 이하, 도구 중립) |
| [METHOD.md](METHOD.md) | 왜 이렇게 하는가: 원칙과 근거, 크기, 단계, 문서를 어디에 둘지(네 질문), 병렬·조율, 같이 개발하기, 경계 |
| [skills/](skills/) | Agent Skills 12개: `research`(조사: 분류 → 병렬 agent → 출처 검증), `task-start`(시작·이어가기), `task-capture`(발견한 일·나중 작업), `task-sync`(base 따라가기·조율), `task-handoff`(인계), `task-review`(독립 리뷰), `task-report`(작업 보고·공유 제안), `artifact-pages`(페이지 틀·그룹 목록 파일·목차 생성), `task-close`(완료 기준), `decision-record`(결정의 왜를 git에, "왜?" 찾기), `method-retro`(월 회고), `night-loop`(사람 없는 동안의 개선) |
| [templates/](templates/) | `SPEC.md`, `REPORT.md`, `MR.md`(팀 독자용), `NOTE.md`(지식 노트), `ADR.md`, `handoff.md`, `inbox.md`, `night-profile.md`(밤샘 프로필), `MORNING.md`(아침 보고) |
| [scripts/](scripts/) | `tasks.py`(작업 목록·조율 표), `backlog.py`(나중 일 한 표: inbox·todo·남은 일·코드 TODO, 버림 후보), `kb.py`(지식 노트 색인·낡음), `night.py`(밤샘 개선 한도·이어받기·커밋 묶기·끝 검사), `change-map.py`(바뀐 것 요약), `skill-overlap.py`(skill 트리거 겹침), `demo.sh`(체험), `install.sh`, `check.sh`(repo 자체 검사) |
| [adapters/](adapters/) | 도구별 연결: [claude-code](adapters/claude-code/README.md)(import, hook, [조사·검증·리뷰 agent 5개와 협업 레시피](adapters/claude-code/agents/README.md), [쓸 만한 기능 표](adapters/claude-code/FEATURES.md)), [orca](adapters/orca/README.md), [vscode](adapters/vscode/README.md), [kiro](adapters/kiro/README.md) |
| [profile-template/](profile-template/README.md) | 회사 프로필 뼈대와 만드는 순서 |
| [decisions/](decisions/) | 이 방법론 자체의 결정(ADR). [CHANGELOG.md](CHANGELOG.md)는 변경 이력 |

## 자주 묻는 것

- **팀 전체가 써야 하나?** 아니다. 한 사람용이다. 팀원과는 팀이 이미 쓰는 것(브랜치·MR, 커밋 본문, repo ADR, 트래커)으로만 만나고, 팀 repo 규칙이 있으면 그게 이긴다([decisions/0015](decisions/0015-work-with-others-through-team-surfaces.md), [0005](decisions/0005-team-rules-take-precedence.md)).
- **Claude Code가 아니면?** 규칙(`AGENTS.md`)과 skill 형식은 도구 중립이다. 도구가 import를 못 하면 "작업 전에 이 파일을 읽어라" 한 줄로 가리킨다. 자동화(hook)는 도구마다 다르다.
- **트래커(Jira 등) 없이?** 된다. `tracker-mode: off`면 SPEC만으로 돈다.
- **에이전트가 push하나?** 프로필 `push`를 따른다. 기본은 에이전트가 붙여넣을 명령만 주고 사람이 실행한다.
- **회사 정보가 새지 않나?** 회사 값은 이 repo 밖 프로필에만 둔다. 공개 repo에 올리기 전 `scripts/check.sh`가 private 금지어 파일(`WS_DENYLIST`)로 검사한다.
- **업데이트·제거?** skill은 링크라 `git pull`이면 바로 바뀐다. 제거는 `~/.claude/skills/<이름>` 링크를 지우고 import 줄을 뺀다.

## 바꾸기
개인 repo라 이슈·제안은 환영하지만 PR은 받지 않을 수 있다. 바꿀 때는 `CHANGELOG.md`에 한 줄, 큰 변경은 `decisions/`에 ADR(에이전트는 Proposed까지), 커밋 전 `scripts/check.sh`. 공개 push 전에는 `WS_DENYLIST`를 설정한다.

## License
MIT
