# 시작하기 — 처음부터 첫 작업까지 (Claude Code 기준, 30분)

> 독자: 이 방법론을 처음 써 보는 개발자. 준비물: git 2.38+, Python 3.8+, bash, Claude Code. 예시 경로는 `~/work`지만 아무 이름이나 된다(프로필에 적으면 된다).

## 0. 먼저 체험 (설치 없이, 5분)
```bash
git clone https://github.com/shyswy/workspace.git /tmp/method && /tmp/method/scripts/demo.sh
```
임시 폴더에 그룹 1개·repo 1개·작업 2개를 만들고 조율 표가 무엇을 잡는지 보여준 뒤 지운다.

## 1. 자리 잡기
```bash
mkdir -p ~/work ~/worktrees
git clone https://github.com/shyswy/workspace.git ~/work/_method     # `_`로 시작: 원본 보호에서 빠지는 개인 폴더
~/work/_method/scripts/install.sh                                     # skill → ~/.claude/skills, agent → ~/.claude/agents (링크, 덮어쓰지 않음)
```
내 repo들을 그룹으로 묶어 clone한다. 그룹은 같이 바뀌는 repo 묶음이다(제품, 팀, 개인 실험).
```bash
mkdir -p ~/work/shop && cd ~/work/shop
git clone <api 저장소 주소> api
git clone <web 저장소 주소> web
mkdir -p _local/task && cp ~/work/_method/templates/inbox.md _local/inbox.md
```

## 2. 최소 프로필 (5분)
```bash
mkdir -p ~/work/_env
cp ~/work/_method/profile-template/{rules,profile,REPOS}.md ~/work/_env/
```
`~/work/_env/profile.md`에서 처음엔 이 줄들만 채워도 된다. 나머지는 비워 두면 skill이 필요할 때 묻는다.

| 항목 | 값 (예) |
|---|---|
| tracker / tracker-mode | `없음` / `off` |
| workspace-root / env-root / method-root | `~/work` / `~/work/_env` / `~/work/_method` |
| task-root | `~/work/<그룹>/_local/task/<작업 ID>/`, 그룹 없는 일은 `~/work/_env/task/<작업 ID>/` |
| task-list | `python3 -I ~/work/_method/scripts/tasks.py ~/work/*/_local/task ~/work/_env/task` |
| inbox | `~/work/<그룹>/_local/inbox.md` |
| worktree | `git -C ~/work/<그룹>/<repo> worktree add ~/worktrees/<repo>/<작업> -b <브랜치> origin/<base>` |
| knowledge | `~/work/<그룹>/_local/knowledge/` |
| push | `사람만` |

`~/work/_env/rules.md`: 자리표시를 바꾼다 — `<workspace-root>` → `~/work`, `<method-root>` → `~/work/_method`, `<env-root>` → `~/work/_env`. `<이름>`(회사·팀 이름)과 `<worktree 도구 이름>`은 채우거나 그 줄을 지운다(도구가 없으면 "도구: git worktree"). `~/work/_env/REPOS.md`의 0장(그룹)과 1장(repo 목록)에 shop·api·web을 한 줄씩 적는다.

## 3. 규칙 연결 (2분)
`~/.claude/CLAUDE.md`(없으면 만든다)에 한 줄:
```
@~/work/_env/rules.md
```
`rules.md`가 `~/work/_method/AGENTS.md`를 import한다. 새 Claude Code 세션을 열고 "지금 로드된 규칙 요약해줘"로 확인한다.

## 4. 원본 보호와 세션 시작 상태 (권장, 5분)
[adapters/claude-code/settings.example.json](adapters/claude-code/settings.example.json)을 `~/.claude/settings.json`에 **합친다**(먼저 백업). `USER`와 경로를 내 것으로 바꾼다.
- 원본 clone(`~/work/<그룹>/<repo>`)을 고치는 명령을 막는다. 고치는 건 worktree에서만.
- worktree에서 세션을 열면 그 작업의 상태·다음 할 일이 자동으로 들어간다.
- 확인: `bash ~/work/_method/adapters/claude-code/hooks/test-guard.sh`

## 5. 첫 작업
그룹 폴더에서 Claude Code를 열고 말한다.
```
cd ~/work/shop && claude
> 결제 금액이 소수점 셋째 자리에서 잘려. 고치자
```
일어나는 일:
1. **구조 제안 (확인 1)**: 에이전트가 repo를 찾아(말 → REPOS.md → 코드 → 기존 작업) "이렇게 만들까?"를 한 번 보여준다. 작업 ID, 크기(S/M/L), repo, 브랜치, worktree 위치.
2. 승인하면 `shop/_local/task/2026-01-price-rounding/SPEC.md`와 worktree를 만든다. 작업 세션을 열 경로를 알려 준다(도구가 지원하면 직접 띄운다).
3. **계획 (확인 2)**: 작업 세션에서 조사하고 SPEC(재현 테스트, 수용 기준, 계획)을 채워 승인을 받는다.
4. 실패하는 테스트 → 작은 커밋(본문에 `왜:`·`대안:`) → 검증.
5. "리뷰해줘"는 **새 세션**에서. "보고서 써줘"는 REPORT.md와 MR 설명 초안을 만든다.
6. push·MR·merge는 내가 한다(에이전트는 붙여넣을 명령을 준다). 머지되면 "작업 끝".

자주 쓰는 말:

| 하고 싶은 것 | 말 | skill |
|---|---|---|
| 진행 중인 것 보기 | "진행 중인 작업 뭐 있지" | task-start |
| 나중에 할 일 적기 | "이거 나중에 하자" | task-capture |
| 쌓인 나중 일 정하기 (주 1회) | "나중 일 선별" | task-capture |
| main 최신 따라가기 / 작업끼리 겹치나 | "main 최신 반영해" / "작업 조율해줘" | task-sync |
| 오늘 여기까지 | "오늘 여기까지" | task-handoff |
| 무엇을 왜 바꿨나 | "뭐 바꿨는지 정리해줘" | task-report |
| 이 코드 왜 이래? | "이거 왜 이렇게 했지?" | decision-record |
| 끝내기 | "작업 끝" | task-close |
| 한 달 돌아보기 | "회고하자" | method-retro |
| 조사·레퍼런스·인수인계 분석 | "○○ 조사해줘" | research |
| 결정이 서로 물린 설계 고민 | "그릴해줘" | grill |
| MR 전 독립 리뷰 | "리뷰해줘" | task-review (reviewer agent) |
| 공유 페이지 만들기 | "페이지로 만들어줘" | artifact-pages |
| 퇴근한 동안 개선 맡기기 | "밤샘 돌려" | night-loop |

## 6. 더 붙이고 싶으면
- 트래커: 없어도 된다(`tracker-mode: off`면 SPEC만으로 돈다). 쓰려면 프로필 `tracker`, `tracker-mode: umbrella`(큰 티켓 하나 아래 작업 여럿) 또는 `per-task`, `tracker-access`(읽고 쓰는 방법).
- worktree·세션을 GUI로: [adapters/orca](adapters/orca/README.md). 예약 실행으로 매일 아침 조율 표를 보는 법도 있다.
- 공개 repo로 방법을 다듬는다면: private 금지어 파일을 만들고 `WS_DENYLIST=<파일> scripts/check.sh`를 push 전에 돌린다.
- worktree 도구 없이 여러 세션 돌리기(도구가 죽었을 때도): [adapters/terminal](adapters/terminal/README.md).
- 쓸 만한 Claude Code 기능 표: [adapters/claude-code/FEATURES.md](adapters/claude-code/FEATURES.md).
- 매주 나중 일 선별, 밤샘 개선: 프로필 `backlog`·`night`를 채운다. 밤샘은 사람이 없는 동안 도니 처음에는 작은 프로젝트로 시험한다.

## 업데이트와 제거
- **업데이트**: `git -C ~/work/_method pull`. skill과 agent는 링크라 바로 바뀐다. 새 skill이 생겼으면 `install.sh`를 다시 돌린다(이미 있는 것은 건너뛴다).
- **제거**: `~/.claude/skills`와 `~/.claude/agents`에서 이 repo를 가리키는 링크를 지우고, `~/.claude/CLAUDE.md`의 import 줄과 `settings.json`에 넣은 hook·권한을 뺀다. 내 작업 문서(`_local/`)와 프로필(`_env/`)은 그대로 남는다.

## 막히면
| 증상 | 할 일 |
|---|---|
| "원본 clone은 읽기 전용" 차단 | 의도대로다. "작업 폴더 만들어줘"로 worktree를 만든다 |
| skill이 안 불린다 | 이름을 직접 말한다("task-start로 시작해"). `ls -la ~/.claude/skills`로 링크 확인. skill이 아주 많으면 설명이 잘려 덜 불릴 수 있으니 `/skill-doctor`로 본다 |
| 조율 표가 "확인불가" | SPEC 머리말 `repo:`·`worktree:`·`base:`가 실제와 맞는지 본다 |
| 조율 표가 낡은 원격을 본다 | `--fetch`를 붙이거나 먼저 `git fetch` |
