# Orca 어댑터

Orca는 worktree와 에이전트 터미널을 관리하는 도구다. 방법론의 단계를 Orca 화면에 이렇게 맞춘다. Orca 안에서 도는 에이전트(Claude Code 등)의 규칙과 skill은 그 에이전트의 어댑터가 담당한다.

| 방법론 | Orca |
|---|---|
| 원본 clone (참조, 읽기 전용) | Orca에 git repo로 등록한 폴더. base ref를 `origin/<base>`로 |
| 작업 ID 하나 = 브랜치 하나 = worktree 하나 | worktree 하나. `orca worktree create --repo id:<repoId> --name <작업 ID> --branch <브랜치> --base-branch origin/<base>` (트래커 키가 있으면 `--reference <키>`) |
| 상위 세션 (Explore, Spec, L 작업 조율, 리뷰 조율) | 그룹 폴더를 folder workspace로 등록하고 거기서 띄운 에이전트. 여러 repo를 읽는다 |
| 작업 세션 (Test, Implement, Verify) | worktree 안에서 띄운 에이전트. 쓰기는 여기서만 |
| 작업 세션 자동 실행 (`session-launch`) | worktree를 만들 때 `--agent <id> --surface terminal --prompt "task-start: <작업 ID> 이어서 …"`. 이미 있는 worktree는 `orca agent launch --agent <id> --worktree path:<경로> --prompt …` |
| 그룹 (방법론의 그룹 표) | 사이드바 그룹 하나 = 그룹 하나. 그룹 폴더(folder workspace)를 그룹 맨 위에 두고 repo, 참고용 repo 순서 |
| 리뷰 세션 | 같은 worktree에 터미널을 하나 더 열어 새 에이전트 → `task-review` |
| 사람 리뷰 | worktree의 Source Control 패널, 줄 코멘트 → 작업 세션에 "코멘트 반영" |
| L 작업 (여러 repo) | repo마다 worktree, 같은 브랜치 이름. 상위 세션 아래(부모 worktree)에 묶는다 |
| 자식 작업 (METHOD 6장 "부모·자식 작업") | 부모 작업 worktree를 `--parent-worktree`로 주고 만든다. 사이드바에서 부모 아래에 들여쓰기로 보인다. SPEC `parent:`와 같이 적는다 |
| 주제 리드 (작업 묶음) | 주제 폴더를 folder workspace로 등록해 그 묶음의 부모로 쓰고, 거기서 리드 세션을 띄운다. 그룹 → 주제 → 작업(→ 자식) 순으로 들여쓰기된다(3단까지 확인, 버전마다 확인 필요) |
| 쓰기 1~2개, 읽기 여러 개 | 동시에 "작성 중"인 worktree를 1~2개로 유지 |
| 작업 상태 한 줄 (`status-board`) | `orca worktree set --worktree path:<경로> --comment "<한 줄>" --workspace-status todo\|in-progress\|in-review\|completed`. 카드와 보드 칸에 보인다. skills가 시작·인계·리뷰·마무리 때 갱신 |
| 아침 조율 브리핑 (예약) | `orca automations create --name "아침 조율 브리핑" --provider claude --trigger "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;BYHOUR=8;BYMINUTE=40" --workspace <환경 folder> --precheck "tasks.py --sync --fetch --changed-since <상태.json> …" --prompt "<읽기만: 줄마다 영향 판단 → 브리핑 파일 덮어쓰기 → 카드 comment + --unread>"`. precheck가 지난번과 같으면 에이전트를 띄우지 않는다(토큰 0). 가벼운 모델은 `--extra-agent-args="--model …"` |
| 주간 나중 일 선별 (예약) | `orca automations create --name "주간 나중 일 선별" --provider claude --trigger "FREQ=WEEKLY;BYDAY=<요일>;BYHOUR=<시>" --workspace <환경 folder> --precheck "backlog.py --summary <프로필 backlog 인자>" --prompt "<읽기만: backlog.py 표 → task-capture B 심사 → 승인 표를 파일로 남기고 카드 comment>"`. 처리는 사람이 승인한 뒤 |
| 밤샘 개선 (`night-loop`) | 밤샘 전용 worktree 하나를 두고 `orca terminal create --worktree path:<경로> --title "[밤샘] <프로젝트>" --command "claude --permission-mode <허락된 모드> '/loop night-loop 밤 진행: <실행 폴더>'" --json`. `agent launch`는 권한 모드를 고를 수 없어 승인 창에서 멈출 수 있다. 띄운 뒤 `orca terminal read --terminal <handle>`로 모드와 시작을 확인한다. 예약이 아니라 부를 때만 띄운다 |
| 밤샘 끊김 감시 (예약) | 밤 시간에 매시간, `--precheck "night.py stale <실행 폴더의 부모>…"`. 끊긴 실행이 있을 때만 에이전트가 떠서 위 명령으로 이어받을 세션을 띄운다. 없으면 비용 0 |
| 정리 (Close 뒤) | `orca worktree rm` (브랜치는 남는다). GUI 삭제의 "브랜치도 지울까?"는 push 안 한 커밋이 있으면 거절 |

## 쓸 만한 것과 안 맞는 것 (2026-12 조사)
| 기능 | 판단 | 이유 |
|---|---|---|
| automations + precheck | 쓴다 | 사람이 안 볼 때 base 이동·충돌·낡은 계획을 먼저 판단해 둔다. 변화 없으면 비용 0 |
| worktree comment·board status | 쓴다 | 병렬 작업 상태가 사이드바에서 바로 읽힌다. 외부 연동 없음 |
| `orca worktree ps --agent-wait` | 쓴다 | 모든 worktree 에이전트가 무엇을 기다리는지 한 번에 |
| session search (`orca search`) | 켜면 보조로 | "그때 왜?"를 대화에서 찾는다. 설정에서 사람이 켠다. tool 출력은 안 잡힌다. 결정의 원본은 git(커밋·ADR) |
| bots (Slack·GitHub·Linear·Google 트리거) | 맞는 곳에서만 | 트리거 소스가 그 서비스들이다. 다른 트래커·채팅을 쓰면 깨울 수단이 없다. 외부 서비스로 회사 정보가 나가는지 먼저 본다 |
| artifacts (Orca 클라우드) | 로그인 필요 | 로컬 Markdown이나 에이전트 쪽 페이지 도구로 충분한 경우가 많다 |

## 주의
- CLI는 전체 경로(`~/.orca/cli/bin/orca`)로 부른다. 다른 프로그램과 이름이 겹칠 수 있다.
- `worktree create --branch`는 기존 브랜치를 체크아웃하지 않고 `-2`를 붙여 새로 딸 수 있다(버전마다 확인 필요). 기존 브랜치로 열 때는 만든 뒤 worktree 안에서 `git switch <브랜치>`하고 빈 임시 브랜치를 지운다.
- `--parent-worktree`는 `id:<folderRepoId>::<그룹 경로>` 형식으로 준다. 틀리면 `--agent`와 같이 쓸 때 "launch outcome unknown" 오류로만 보일 수 있다. 이 오류가 나면 새로 다시 실행하지 말고 `orca agent list --json`과 worktree 목록을 먼저 본다(확인한 버전 기준, 버전마다 확인 필요).
- Setup script(의존성 설치)에는 repo manifest의 설치 명령을 그대로 넣는다. 정본은 manifest다.
- worktree 폴더를 사이드바에서 숨기거나 등록 해제하는 것은 파일 삭제가 아니다. 지우기 전에 미커밋 변경을 확인한다.
