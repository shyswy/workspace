# Claude Code 기능: 언제 제안하나

> 에이전트가 상황을 보고 **한 줄로** 제안하는 표다. 억지로 쓰지 않는다: 지금 일에 실제로 도움이 될 때만. 사용자가 모를 만한 것을 알려 주는 게 목적이다.
> 기능은 버전마다 바뀐다. 쓰기 전에 `claude --help`나 공식 문서(code.claude.com/docs)로 확인한다. `확인 필요`는 이 표를 쓸 때 검증하지 못한 것.
> 회사 정책(관리 설정)이 막는 기능이 있을 수 있다. 막혀 있으면 제안하지 않는다.

| 상황 | 제안할 기능 | 한 줄 이유 | 주의 |
|---|---|---|---|
| 큰 변경 전, SPEC 쓰기 전 조사 | plan mode (`--permission-mode plan`, 대화 중 전환) | 읽기만 하다가 승인 뒤 실행. 방법론의 "조사 → 승인"과 같다 | 단축키는 버전마다 확인 필요 |
| 넓은 탐색으로 대화가 무거워짐 | 서브에이전트 (Explore, general-purpose, 직접 정의 `.claude/agents/*.md`) | 결과 요약만 받아 컨텍스트를 아낀다 | 쓰기를 나눠 맡기면 충돌. 쓰기는 METHOD 6장 나누기 표의 경우만(서로 다른 파일, 통합 커밋은 부모 세션) |
| 조사·비교·영향 범위·인수인계 분석 | `/research` skill (web-researcher, codebase-locator/analyzer, claim-verifier) | 분류 → 병렬 조사 → 출처 검증까지 한 번에 | 이름을 안 말했으면 한 줄로 제안하고 승인 뒤 실행. [agents/README.md](agents/README.md) |
| 설계 결정이 서로 물려 한 번에 못 정함 | `grill` skill | 앞 답에 따라 갈리는 질문을 라운드로 묻고 SPEC에 남긴다 | 작은 변경에는 쓰지 않는다 |
| 원인 모를 버그, 가설이 여럿 | R3 경쟁 가설 (Workflow 또는 agent teams) | 서로 반증해서 anchoring을 막는다 | 토큰이 크다. 사용자가 "워크플로로 해"라고 할 때만 |
| 하위 작업이 여럿 보임 | METHOD 6장 "나누기 방식 고르기" 표 (`task-start` "나누기:" 줄) | 따로 머지할 것만 worktree, 몇 시간짜리는 서브에이전트, 설계는 문서만 | 공통 파일은 부모가 먼저 머지. 자식 worktree는 도구의 부모 연결로(Orca `--parent-worktree`) |
| 서로 독립인 조사가 여러 개 | 서브에이전트 병렬, 백그라운드 실행 | 기다리는 시간이 겹친다 | 토큰이 한꺼번에 든다 |
| CI·긴 테스트·배포를 기다림 | 백그라운드 bash + Monitor, `/loop`(스스로 간격 조절) | 끝나면 알림, 계속 묻지 않는다 | 세션이 살아 있어야 한다 |
| 나중 일이 쌓임 (inbox·todo·끝난 작업의 남은 일) | 주간 예약으로 `backlog.py --summary` → 바뀐 게 있으면 선별 요청 (`task-capture` B) | 계기가 없으면 선별이 안 돈다(decisions/0017) | 선별 결과는 사람이 승인. 예약 방법은 아래 줄 |
| 매일·매주 같은 일 | 예약: 도구 쪽 예약(Orca automations) 또는 `/schedule`(클라우드) | 사람이 안 볼 때 미리 해 둔다 | 클라우드 예약은 로컬 파일·사내망에 못 닿는다. 로컬 일은 로컬 예약으로 |
| 같은 실수를 두 번 함, 규칙을 매번 말로 시킴 | hooks (PreToolUse 차단, Stop 검사, SessionStart 주입, PreCompact 백업) | 규칙을 기억이 아니라 시스템으로 | 전역 설정 변경은 사람 확인. 관리 설정이 개인 hook을 막을 수 있다 |
| 세션 시작마다 handoff·SPEC을 읽게 시킴 | SessionStart hook | worktree에 맞는 작업의 상태를 자동으로 띄운다 | 출력은 짧게 |
| 긴 세션, 압축 직전 | PreCompact hook 또는 압축 전 `task-handoff` | 결정과 버린 시도가 요약에서 사라지지 않게 | |
| 같은 Bash 승인을 계속 누름 | `/fewer-permission-prompts` | 자주 쓰는 읽기 명령을 허용 목록에 | 프로젝트 설정 파일이 바뀐다. diff 보고 커밋 |
| MR 올리기 전 | `/code-review` (수준, `--fix`, `--comment`), `/security-review` (외부 입력·인증 변경) | 작성 세션과 다른 눈으로 | `--fix`는 작업 트리를 바로 고친다 |
| 변경이 지저분함 | `/simplify` | 재사용·단순화 정리 | 버그는 안 찾는다 |
| 테스트는 통과했는데 실제 동작이 궁금함 | `run` skill (앱 띄워 확인) | 테스트 밖의 실제 화면·응답 | 프로젝트별 실행 방법이 있어야 정확 |
| 잘못 고쳤다, 몇 단계 전으로 | `/rewind` (체크포인트) | 대화와 파일을 같이 되돌린다 | git 커밋을 대신하지 않는다 |
| 어제 작업을 이어감 | `claude -c` / `--resume`, 또는 `task-start` | 대화 맥락 그대로 | 상태의 원본은 SPEC·handoff다 |
| 같은 맥락에서 대안 둘을 시험 | `--fork-session` (resume 때) | 원래 대화를 망치지 않고 갈라진다 | |
| 스크립트·배치에서 에이전트를 부름 | headless `claude -p` (`--output-format json`, `--max-budget-usd`) | 사람 없이 정해진 일 | `--bare`는 CLAUDE.md import를 안 읽는다 |
| 자리를 비우며 진행을 보고 싶음 | `--remote-control`, `--bg` | 다른 기기에서 확인 | 외부 연결이라 회사 정책 확인 필요 |
| 반복 절차가 생김 | skill 만들기 (`skill-creator`), `claude plugin eval`로 시험 | 다음부터 말 한 마디로 | description이 트리거를 정한다 |
| worktree 도구 없이 세션 여러 개 | `claude --bg`, `claude agents`, `claude attach` | 터미널만으로 띄우고 붙는다. [터미널 어댑터](../terminal/README.md) | `--worktree`는 원본 안에 만들어서 쓰지 않는다 |
| skill이 많은데 잘 안 불림 | `/skill-doctor`, 설정 `skillOverrides`의 `"name-only"` | 안 쓰는 skill 설명을 줄여 자리를 만든다 | 전역 설정 변경은 사람 확인 |
| 설정이 꼬임, hook이 안 돎 | `/doctor`, `--debug=hooks`, `--safe-mode` | 원인을 나눠 본다 | |
| 팀에 보여줄 보고·분석·설명 | 아티팩트 페이지 (claude-artifacts) | 읽기 좋은 페이지, 기본 나만 보기 | 공유 범위는 사람이 claude.ai에서. 비밀값 금지. 틀·목차는 `artifact-pages` |
| 여러 worktree 세션을 구분하기 어려움 | statusline | 하단에 브랜치·작업 ID·비용 | 표시 스크립트 하나 |
| 비용이 걱정되는 긴 일 | 모델·`--effort` 낮추기, fast mode, 사용량 확인 명령 | 단순한 일은 가볍게 | 명령 이름은 버전마다 확인 필요 |
| 많은 단계를 여러 에이전트로 나눠 돌리고 싶음 | Workflow (다중 에이전트 스크립트) | 단계·검증을 고정된 순서로 | 사용자가 명시적으로 원할 때만. 토큰이 많이 든다 |

## 이 방법론에서 효과가 큰 것
- **hooks**: "같은 실수가 두 번이면 hook으로"를 실제로 지킨다. SessionStart로 작업 상태 주입, Stop으로 "검증 안 돌리고 끝내기" 막기.
- **예약 + precheck**: 변화가 있을 때만 깨어나서 조율 브리핑. 비용 0인 날이 많다.
- **새 세션 리뷰 + `/code-review`**: 작성 세션과 분리된 리뷰 규칙과 그대로 맞는다.
- **skill 시험(`claude plugin eval`)**: 절차 skill을 고친 뒤 트리거가 깨지지 않았는지 본다.
- **주의**: 도구가 자체로 worktree를 만드는 기능(`/batch`, `--worktree`)은 worktree 관리 도구(Orca 등)와 겹친다. 한 곳에서만 만든다.
