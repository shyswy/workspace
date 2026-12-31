# 회사 프로필 (값만)

> skills가 이 파일에서 회사마다 다른 값을 읽는다. 항상 로드하지 않는다(필요할 때 skill이 읽는다).
> 위치는 회사 규칙 파일(`rules.md`)에 한 줄로 적는다. 이 파일을 공개 저장소에 올리지 않는다.
> `<그룹>`은 repo를 묶는 단위(제품, 팀 등)다. 그룹이 없으면 한 단계를 빼고 쓴다.

| 항목 | 값 | 설명 |
|---|---|---|
| tracker | (예) 이슈 트래커 이름, 프로젝트 키 `PROJ`, 키 형식 `PROJ-123`. 없으면 `없음` | |
| tracker-mode | `off` \| `umbrella` \| `per-task` | 기본 연결 방식. 작업마다 SPEC `tracker-mode:`로 바꿀 수 있다. METHOD ① Capture 표 |
| tracker-access | (예) 트래커 CLI·skill 이름, 조회·댓글·상태 전환 방법 | skill이 이걸로 읽고 쓴다. 없으면 사람에게 붙여넣을 문장을 준다 |
| worklog | (예) worklog를 남기는 skill·명령. 없으면 비움 | umbrella·per-task에서 진척을 남길 때 |
| task-id-format | `YYYY-MM-<짧은-이름>` (영문 소문자, 숫자, `-`) | 작업의 이름. task 폴더 이름이 된다 |
| branch-format | `<type>/<트래커 키 또는 작업 ID>-<짧은-이름>` (type: feature, bugfix, hotfix) | 팀 규칙이 있으면 팀 규칙 |
| workspace-root | `~/work` | 원본 clone을 `<workspace-root>/<그룹>/<repo>`에 둔다 |
| env-root | `<workspace-root>/_env` | 이 프로필과 회사 규칙·금지어 목록을 두는 폴더(private) |
| method-root | `<workspace-root>/_method` | 이 방법론 repo를 clone한 위치 |
| task-root | `<workspace-root>/<그룹>/_local/task/<작업 ID>/`. 그룹이 없는 일은 `<env-root>/task/<작업 ID>/` | 작업 문서 (git 밖). 집 = 주 repo의 그룹 (decisions/0010) |
| task-list | `python3 -I <method-root>/scripts/tasks.py <workspace-root>/*/_local/task <env-root>/task` | 진행 중 작업 목록 (SPEC 머리말에서 생성) |
| inbox | `<workspace-root>/<그룹>/_local/inbox.md`. 그룹 없는 일은 `<env-root>/inbox.md` | 그룹마다 하나 |
| backlog | (선택) `backlog.py` 인자: 모든 inbox와 task 루트(glob), `--stale` 일수, 선별 주기와 계기(예약 실행 이름) | 나중 일 모으기·주간 선별(`task-capture` B) |
| night | (선택) 밤샘 프로필 `<그룹 폴더>/night/<프로젝트>.md`, 실행 폴더 `<그룹 폴더>/night/<프로젝트>/<날짜>/`, 띄우는 명령과 허락된 권한 모드, 끊김 감시 예약 이름 | `night-loop`. 양식 templates/night-profile.md. 회사 정보가 있으면 공개 저장소 밖에 |
| adr | 팀 결정: repo manifest의 "결정 기록 위치" 표(없으면 커밋 본문 + MR, ADR 폴더는 MR로 제안) / 개인 결정·초안: `<workspace-root>/<그룹>/_local/decisions/` | `decision-record`가 읽고, 새로 정한 위치를 표에 적는다 |
| repos-manifest | `<env-root>/REPOS.md` | repo 목록·관계·변경 순서·설치·검증 명령 |
| worktree | (예) 도구 이름과 작업 폴더 위치, 만드는 명령(부모·base 포함), 기존 원격 브랜치 여는 법, 새 repo·그룹 만드는 법 | 작업 하나 = worktree 하나. `task-start`가 구조 제안 승인 뒤 이 방법으로 만든다. 도구가 죽었을 때 쓸 예비가 있으면 `예비:`로 이어 적는다(`<method-root>/adapters/terminal/README.md`) |
| session-launch | (예) worktree에 에이전트 세션을 띄우고 첫 지시를 보내는 명령. 없으면 비움 | 있으면 상위 세션이 작업 세션을 직접 띄운다. 없으면 열 경로를 안내한다. `예비:`를 같이 적을 수 있다 |
| wiki | (예) 팀 위키 공간과 쓰는 도구. 없으면 비움(repo 문서로) | METHOD 5장 "어디에 둘까"의 오래 갈 팀 지식 |
| pages | 그룹 목록 파일 위치 규칙(예: `<그룹 폴더>/_reference/pages/registry.yaml`), 안내·현황 페이지 원본 폴더, 맨 위 목차 링크·slug·원본, 그룹 없는 일의 그룹 이름, 도구가 원본 폴더를 못 읽을 때 우회 방법. 제목 규칙 `[목적·그룹] 주제` | `artifact-pages`가 페이지를 만들거나 목차를 다시 만들 때 |
| share | (예) 팀 공유 페이지 도구: 사내 위키, 채팅 도구의 페이지 기능. 없으면 비움(Markdown 파일로) | `task-report` B가 공유 자료를 만들 때 |
| status-board | (예) 작업 도구의 카드·보드 상태를 바꾸는 명령. 없으면 비움 | skills가 작업 상태가 바뀔 때 한 줄 상태를 남긴다 |
| report | `<task-root>/<작업 ID>/REPORT.md` | 작업 보고 (사람이 보는 요약, MR 설명의 원본) |
| knowledge | `<workspace-root>/<그룹>/_local/knowledge/` (지식 노트, 양식 templates/NOTE.md). 색인·낡음: `python3 -I <method-root>/scripts/kb.py [--stale] <workspace-root>/*/_local` | `task-start` Explore가 먼저 읽고, `task-close`가 남을 사실을 쓴다 |
| push | 사람만 / 에이전트 가능 (회사 정책으로 에이전트 push가 막혔으면 "사람만". 막힌 명령을 다른 형태로 우회하지 않는다) | `task-sync`·`tasks.py --sync`의 push 줄이 붙여넣을 명령을 준다 |
| protected | `<workspace-root>/<그룹>/<repo>` (원본 clone) | hook으로 쓰기를 막는다(Claude Code hook은 환경변수 `WS_ROOT=<workspace-root>`로 설정) |
| verify | repo manifest의 "검증 명령" 칸 | Verify 단계에서 돌린다 |
| relay | (예) 살아 있는 에이전트 세션에 한 줄 지시를 보내는 명령. 없으면 비움 | `task-handoff` 8이 이어갈 첫 지시를 그 세션에 보낸다(사용자 승인 뒤). 없으면 붙여넣을 한 줄만 보여준다 |
| integrate | (예) 팀이 허용하는 통합 방법: 내 브랜치 rebase 허용, 강제 push(`--force-with-lease`) 허용 여부, MR 머지 방식(merge commit / squash / fast-forward). 없으면 비움 | `task-sync`가 rebase·merge·cherry-pick을 고를 때 먼저 본다. 비면 skill 기본값 |
| review-session | (예) 새 터미널에서 새 에이전트 세션, 또는 리뷰 전용 도구 | 작성 세션과 다른 세션 |
| team-rules | (예) repo 안 `AGENTS.md`, 팀 AI 개발 절차 폴더 | 개인 방법론보다 우선 |
| retro-log | (예) `<env-root>/context/YYYY-MM-retro.md` | 월 1회 retro 결과 |
| public-denylist | (예) `<env-root>/public-denylist.txt` | 공개 repo push 전 검사할 금지어 (회사 이름, 내부 주소 등) |
