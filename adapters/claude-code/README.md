# Claude Code 어댑터

같은 설정이 CLI, VS Code 확장, Orca 같은 터미널 기반 도구 안의 Claude Code에 모두 적용된다(모두 `~/.claude/`를 읽는다).

## 1. 규칙 로드 (import 사슬)
```
~/.claude/CLAUDE.md              (사용자 진입 파일, 모든 세션)
  └─ @<프로필 폴더>/rules.md      회사 규칙 (짧게)
       └─ @<방법론 repo>/AGENTS.md  core 규칙
```
- 예시: [CLAUDE.md.example](CLAUDE.md.example). import는 중첩해도 된다.
- 팀 repo 안의 `CLAUDE.md`/`AGENTS.md`는 그 repo 세션에서 따로 로드된다. 건드리지 않는다.
- 확인: 새 세션에서 `/memory` 또는 `claude -p "지금 로드된 규칙 파일 경로를 나열해"`.

## 2. skills
```bash
<방법론 repo>/scripts/install.sh            # ~/.claude/skills/ 에 링크. 같은 이름이 있으면 건너뛴다
<방법론 repo>/scripts/install.sh --dry-run  # 무엇을 할지만 보기
```
- 링크라서 repo를 `git pull`하면 skill도 바로 바뀐다.
- skill은 회사 값을 `profile.md`에서 읽는다. 프로필 위치를 회사 규칙(`rules.md`)에 적어 둔다.

## 2-1. agents (조사·검증·리뷰 subagent 5개)
- [agents/](agents/): web-researcher, codebase-locator, codebase-analyzer, claim-verifier, reviewer. 파일마다 출처 주석, 출처·레시피 표는 [agents/README.md](agents/README.md).
- `scripts/install.sh`가 `~/.claude/agents/`에 링크한다. 새 agent는 세션을 다시 열어야 보일 수 있다(확인 필요: 버전마다).

## 3. 원본 clone 보호 (권장)
두 겹으로 막는다. 예시: [settings.example.json](settings.example.json) — 기존 `~/.claude/settings.json`에 **합친다**(덮어쓰지 않는다. 먼저 백업). 예시의 `USER`, `$HOME/work`(원본 루트), `_method`(이 repo 위치), `~/worktrees`(worktree 위치)는 내 경로로 바꾼다. 예시에는 SessionStart hook(아래 "세션 시작 때")도 들어 있다.
1. `permissions.deny`의 `Edit(//<루트>/[a-zA-Z0-9]*/[a-zA-Z0-9]*/**)`: 파일 수정 도구를 막는다. `_`·`.`로 시작하는 폴더(개인 문서)는 열어 둔다.
2. PreToolUse(Bash) hook [hooks/guard-readonly-clones.py](hooks/guard-readonly-clones.py): Bash로 하는 git 쓰기, 파일 쓰기, 패키지 설치를 막는다. `WS_ROOT`(원본 루트), `WS_WORKTREE_HINT`(안내 문구)로 설정한다.
- 테스트: `hooks/test-guard.sh` (임시 폴더에서 판정만 한다). hook을 고치면 다시 돌린다.
- hook은 해석에 실패하면 통과시킨다(fail-open). 최후의 방어선이 아니라 실수 방지용이다.

## 4. 리뷰 세션
- `task-review`는 작성 세션이 아닌 세션에서 돈다. 같은 작업 폴더에서 새 터미널로 `claude`를 띄우거나, 작성 세션에서 서브에이전트(깨끗한 컨텍스트)에 SPEC과 diff만 넘긴다.
- 기본 제공 `/code-review`, `/security-review`가 있으면 Verify·Review 단계에서 같이 쓴다.

## 5. 알아둘 것
- Claude Code는 `CLAUDE.md`가 있는 곳에서 `AGENTS.md`를 자동으로 읽지 않을 수 있다(버전마다 다름, 확인 필요). 그래서 import로 명시한다.
- 회사 관리 정책(managed settings)이 있으면 그쪽이 우선이다. MCP, 권한 모드가 막혀 있을 수 있다.

## 기능 제안
- 상황에 맞는 Claude Code 기능을 한 줄로 제안하는 표: [FEATURES.md](FEATURES.md). 회사 규칙 파일에서 이 표를 가리키게 한다.

## 세션 시작 때 작업 상태 (선택)
- `hooks/session-task-status.py`: SessionStart hook. 지금 worktree가 어떤 작업의 SPEC `worktree:`와 같으면 작업 ID·상태, 작업 폴더, base 대비 앞·뒤·미커밋, handoff의 다음 할 일을 몇 줄로 넣는다. 네트워크 없음, 0.1초 안팎. 맞는 작업이 없으면 아무것도 안 넣는다.
- 등록: `~/.claude/settings.json`의 `hooks.SessionStart`에 `python3 -I <repo>/adapters/claude-code/hooks/session-task-status.py <task-root> …`(timeout 10). 전역 설정이라 사람이 확인하고 넣는다.
