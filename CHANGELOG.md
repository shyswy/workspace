# CHANGELOG

형식: 날짜 — 무엇을, 왜. 큰 변경은 decisions/ 번호를 단다.

## 2026-12-10 — 0.2.0 작업 단위와 트래커 분리 (decisions/0008, 0002 대체)
- 작업의 이름을 트래커 키에서 로컬 작업 ID(`YYYY-MM-<짧은-이름>`)로 바꿨다. 트래커 키는 SPEC의 선택 필드다. 큰 티켓 하나 아래 작업 여러 개, worklog 여러 번이 흔한 환경에서 "작업 = 티켓"은 너무 잘게 나뉘었다.
- `tracker-mode`(off / umbrella / per-task): 프로필 기본값, SPEC에서 작업마다 바꿀 수 있다. skills(start, capture, handoff, close)가 모드대로 동작한다. handoff는 worklog 문안을 제안한다(선택).
- SPEC 머리말을 표에서 frontmatter(id, title, size, status, tracker, tracker-mode, repo, branch, worktree)로 바꿨다. `status`는 active / paused / done / dropped이고 skill만 바꾼다. "결과" 절 추가.
- `scripts/tasks.py`: SPEC 머리말로 진행 중 작업 목록을 만든다(`--all`, `--tracker`). check.sh가 양식과 파서가 맞는지 검사한다.
- METHOD 6장에 세션 3종(상위, 작업, 리뷰) 표, VS Code 어댑터에 같은 매핑. 도구가 달라도 흐름이 같다.
- DoD: 그만두는 것(dropped)도 정상적인 끝으로 명시.

## 2026-12-10 — 0.1.0 첫 공개
- AGENTS.md에 절차 skill 목록 한 줄: 설치된 skill이 많으면 도구가 skill 설명을 잘라 이름만 보여줄 수 있어서, 어떤 상황에 어떤 skill인지 core에 적는다.
- METHOD.md: 원칙 9개와 근거, 크기 S/M/L, 9단계, DoD, 발견한 일 처리, 문서 3종, 병렬, 여러 repo, 사람·에이전트 경계, 이전 방식에서 가져온 것과 버린 것.
- AGENTS.md: 항상 로드되는 core 규칙 (40줄 이하).
- skills 6개: task-start, task-capture, task-handoff, task-review, task-close, method-retro.
- templates: SPEC(S/M/L 겸용, 작업 폴더 입구), ADR, handoff, inbox.
- adapters: Claude Code(import 사슬, 원본 clone 보호 hook + 테스트 62건), Orca, VS Code, Kiro.
- profile-template: rules.md, profile.md, REPOS.md.
- scripts: install.sh(덮어쓰지 않는 링크), check.sh(줄 수, frontmatter, 링크, 금지어, hook 테스트).
- decisions 0001~0007.
