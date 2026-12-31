# CHANGELOG

형식: 날짜 — 버전 무엇을, 왜. 큰 변경은 decisions/ 번호를 단다. 버전은 이 파일의 제목이 기준이고 git tag는 달지 않는다.

## 2026-12-31 — 0.17.1 가져온 것의 라이선스 고지, 안내서 최신화
- `THIRD_PARTY_NOTICES.md`, `LICENSES/Apache-2.0.txt`: 다른 프로젝트의 글을 옮겨 고친 파일(`grill`, 조사 agent 3개)의 원본·라이선스·바꾼 점. 출처 링크만 있고 MIT·Apache-2.0이 요구하는 고지가 없었다. README 두 개의 라이선스 절에서 연결한다.
- GETTING-STARTED와 기능 표에 0.17.0의 `grill`과 터미널 어댑터, skill이 많을 때 보는 법.

## 2026-12-31 — 0.17.0 설계 캐묻기, "있는 것부터", worktree 도구 없이 (decisions/0019)
- `skills/grill`: 결정이 서로 물린 설계를 라운드로 캐묻고 SPEC 결정 표에 남긴다. `task-start`가 한 번에 묶어 묻기로 안 풀릴 때 제안한다. Matt Pocock `grilling`(MIT)에서 가져왔다.
- 새로 만들기 전에 보는 순서: core 한 줄, METHOD ⑤, 밤샘 작업자 지시. 구현할 때 있는 것을 찾으라는 말이 없었다. 리뷰 항목으로도 시험했지만 지금 리뷰어와 차이가 없어 넣지 않았다. ponytail(MIT)에서 순서만 가져왔다.
- `adapters/terminal`: worktree 도구가 없거나 죽었을 때 git과 Claude Code만으로 도는 법. 프로필 `worktree`·`session-launch`에 `예비:`를 적을 수 있다.
- `decisions/README.md`에 빠져 있던 0018 줄.

## 2026-12-30 — 0.16.1 README 다시 씀, 영어판, README 대조 검사
- README가 실제와 어긋나 있었다(skill 개수, 빠진 스크립트·agent, 리드 세션, 나중 일 선별). 왜 만들었나 → 흐름과 하는 말 → 체험 → 시작 → 구조 → 핵심 결정 순서로 다시 썼다. 개수는 적지 않고 목록만 둔다.
- `README.en.md`: 영어판. README 안의 영어 요약을 대신한다.
- `scripts/doc-check.py`: 두 README에 빠진 skill·agent·스크립트·양식·어댑터, 적힌 개수, 두 언어의 절 수·링크 차이를 잡는다. `check.sh`가 부른다.
- 프로필 양식의 `REPOS.md` 위치를 안내서와 같게 `<env-root>/REPOS.md`로 맞췄다(양식대로 두면 에이전트가 없는 파일을 찾았다).
- GETTING-STARTED에 업데이트·제거와 새 skill의 호출 말, METHOD 6장 세션 설명에 리드 층 연결.

## 2026-12-30 — 0.16.0 밤샘을 객관식으로 맡기기
- "밤샘"이라고만 해도 모드, 꼭 넣을 것, 끝나는 시각을 실제 후보에서 고르게 한다(`night-loop` `references/menu.md`). 전에는 사용자가 원하는 것을 문장으로 말해야 했고, 무엇이 되는지 외워야 했다.

## 2026-12-30 — 0.15.0 밤샘 모드와 스스로 만드는 프로필 (decisions/0018)
- 밤마다 초점을 고른다: 고루(기본), 성능만(동작 그대로), 화면만, 밀린 일만, 고민 풀기(웹 조사 → 비교 → 스스로 정하고 고침), 그리고 말로 섞기. 다섯 손잡이와 표는 `references/modes.md`.
- `night.py init --mode --only --same-behavior`: 모드를 `check`마다 다시 알리고, 고칠 곳 밖의 파일이나 빠진 기존 시험 줄이 있으면 끝나지 않는다.
- 프로필이 없는 프로젝트는 종류에 맞는 축·관문·금지를 스스로 만든다(`references/make-profile.md`). 전에는 초안을 만들고 사람 확인을 기다렸다.

## 2026-12-30 — 0.14.0 밤샘 개선: 커밋 묶기, 권한 모드, 끊긴 밤 이어받기 (decisions/0018)
- 연습 실행과 첫 실사용에서 나온 것. 0.13.1은 연습 실행이 만든 `check.sh` 고침 브랜치의 번호다.
- `night.py squash`: 밤에 쌓인 작은 커밋을 뜻 단위로 묶은 `<브랜치>-squashed`를 만든다. 작업 폴더와 원래 브랜치는 그대로 두고, 내용이 다르면 만들지 않는다. `audit`은 남은 `fixup!`·`wip`, 본문 없는 커밋, 묶기 전후 차이를 막고 커밋 3개 초과를 표시한다. 방법과 메시지 규칙은 `references/commits.md`.
- 고침: 끊긴 밤에 새로 찾고 판정 못 한 일이 다음 밤으로 넘어간다(까닭·출처도 같이). squash 머지한 브랜치를 안 머지됨으로 세지 않는다. 깨진 `run.json` 하나가 다른 실행의 이어받기를 막지 않는다. `init`도 추적 안 하는 파일이 있으면 시작하지 않는다(`audit`과 같은 기준).
- 띄운 뒤 권한 모드·확인 창·시작을 화면으로 확인하는 단계(`night-loop` A5, Orca 어댑터, 프로필 양식 `night`).

## 2026-12-30 — 0.13.0 밤샘 개선: 사람이 없는 동안 맡기는 개선 루프 (decisions/0018)
- 한 프로젝트를 밤새 스스로 고치게 한 실사용에서 모자랐던 것(나중 일을 안 봄, 보완 왕복, 끝에 가서 나눈 브랜치, 아침에야 만든 정리)을 고쳐 공통 뼈대로 만들었다.
- `skills/night-loop`: 맡기기(저녁) → 할 일 판정 → 새로 찾기 → 주제별로 고치기 → 마무리 → 아침. 평가자·작업자 지시는 `references/`.
- `scripts/night.py`: 시간·반복 한도, 이어받기, 끝 검사(빈 판정, 브랜치 합치기 충돌, 기존 시험 줄 빠짐). `check.sh`에 자기 검사.
- `templates/night-profile.md`(프로젝트마다 다른 축·관문·금지), `templates/MORNING.md`. 프로필 양식 `night`, Orca 어댑터에 띄우는 법과 끊김 감시, METHOD 6장.

## 2026-12-30 — 0.12.1 설계 선택의 근거는 목적에 대한 사례·측정
- "구현이 쉽다, 지금 인프라와 호환된다, 관리가 편하다"는 설계 근거가 아니다. 결과가 같을 때만 편의로 고른다(`AGENTS.md`). `reviewer`는 이런 근거뿐인 `왜:`를 지적하고, `research`는 사례 없는 변형을 추천하지 않고 "검증 안 됨"으로 적는다.

## 2026-12-28 — 0.12.0 나중 일 축: 기록 → 모으기 → 선별 → 적용 (decisions/0017)
- 기록 장치는 있었지만 분류가 한 번도 안 돌았다(한 그룹 inbox 열린 항목 24개, 최고 18일). 보류 판단은 작업 문서 안에 묻혔고(보류·나중·범위 밖 수백 줄), inbox 줄에 보류 이유·다시 볼 조건·종류가 없었다.
- inbox 한 줄 형식 확장: `[종류]`(개선·부채·결정·확인·보안), `보류:`, `다시 볼 때:`, `+재등장`. 옛 형식 줄도 읽는다. 작업 문서에서 "나중"으로 판단한 순간에도 inbox에 한 줄.
- `scripts/backlog.py`(읽기만, 표준 라이브러리): inbox 열린 줄 + `todo` 작업 + 끝난 작업의 남은 미체크(DoD 3) + 선택으로 식별자 없는 코드 TODO를 한 표로. 버림 후보(기본 60일·조건 없음·재등장 0·보안 제외), 형식 깨진 줄 표시, `--summary`·`--parent`·`--group`·`--json`. `check.sh`에 자기 검사.
- `task-capture` B를 선별로: 이미 됨·낡음 → 목표 적합 → 위험·이자 → 조건 → 개선 묶음, 결과는 지금 / todo / 묶음 / 유지(조건 필수) / 버림. 점수는 동점일 때만. METHOD 4장 "나중 일" 절, 회고 지표에 재등장 수. `task-close` 3번, 프로필 양식 `backlog`, FEATURES·Orca 어댑터에 주간 예약 예시.

## 2026-12-23 — 0.11.0 작업 나누기 축과 부모·자식 작업 (decisions/0016)
- 한 부모 작업이 하위 작업 6개를 모두 worktree로 나눈 사례: 사람 검토가 긴 5개는 맞았고, 설계만 있던 1개는 커밋 0개(worktree 불필요), 공통 파일을 여러 자식이 고쳐 머지 순서대로 충돌, 목록이 평평하게 섞였다.
- METHOD 6장 "나누기 방식 고르기" 표(별도 커밋 / 나중·새 작업 / 자식 worktree / 서브에이전트 병렬 / 문서만 / 순서대로)와 "부모·자식 작업"(공통 파일은 부모가 먼저 머지, 주제 리드·하위 리드 층).
- SPEC 머리말 `parent:`. `tasks.py` 목록에 parent 칸, `--sync`가 없는 parent를 알린다. `task-start` 구조 제안에 "부모:"·"나누기:" 줄. Claude Code FEATURES 한 줄, Orca 어댑터에 자식 worktree·주제 리드. AGENTS.md는 줄을 늘리지 않고 세션 줄에 표 위치만.

## 2026-12-18 — 0.10.0 페이지 틀과 그룹별 목차 (`artifact-pages`, `pages.py`)
- 손으로 고치던 목차가 삭제·이름 변경 뒤 조용히 틀어졌다(실사용에서 12줄 중 6줄이 삭제된 페이지, 실제 페이지 3개 누락). 목차 데이터를 그룹(프로젝트)별 YAML 목록 파일로 빼고, `scripts/pages.py`가 목차를 만든다(`build` 프로젝트 목차, `top` 맨 위 목차, `check` 대조, `new` 새 페이지 틀).
- 페이지 도구 목록 결과(JSON)와 대조해 끊김·제목 다름·미등록을 표시. 묶는 기준이 제목이 아니라 목록 파일이라 프로젝트가 섞이지 않는다. 자기 검사를 `check.sh`에.
- `skills/artifact-pages`: 그룹 판단 → 틀 → 보안 확인 → publish → 목록 파일 한 줄 → 목차 다시 만들기. 페이지 틀(`assets/page.css`·`page.html`)은 `.ap` 한 클래스 아래, 라이트·다크, JS 없이 동작(사내 위키 html 매크로로 옮길 수 있게).
- 단일 페이지+탭은 버림: 페이지마다 공유 범위·버전·링크가 따로여야 하고 여러 세션이 같은 파일을 덮어쓴다.
- `task-report` B 4·7번, METHOD 5장 "페이지 정리", 프로필 양식 `pages`, FEATURES가 새 skill을 가리킨다. 페이지는 사람이 달라고 했거나 승인했을 때만 만든다는 규칙도 같이 커밋(METHOD 5장, `task-report` A).

## 2026-12-17 — 0.9.0 조사·검증·리뷰 agent 5개, research skill, 협업 레시피
- `adapters/claude-code/agents/`: web-researcher, codebase-locator, codebase-analyzer, claim-verifier, reviewer. 널리 알려진 원형(Anthropic multi-agent research system·CitationAgent, HumanLayer codebase agents, Chain-of-Verification, Claude Code code-reviewer 예시)을 그대로 또는 최소 수정. 파일마다 출처 주석, README에 출처·레시피 R1~R4·버린 것.
- `skills/research`: lead 역할. 분류(웹 / repo 하나 / 여러 repo / 인수인계) → 규모 → 7요소 위임 병렬 → claim-verifier → 문서. Anthropic routing 패턴.
- 부르는 법: description 자동 위임을 믿지 않는다(위임 억제 재현 보고 anthropics/claude-code#82456). AGENTS.md에 "이름을 안 말했으면 한 줄 제안, 승인 뒤 이름으로" 한 줄.
- `task-review`: reviewer agent 지목, R1 반영 루프 최대 2회, 큰 diff면 `/code-review high` 제안. `task-handoff`: 8번 넘기기(이어갈 첫 지시 한 줄 생성, 프로필 `session-launch`·`relay`로 보내기). 실사용에서 인계 프롬프트를 손으로 요청하는 일이 가장 많았다.
- `install.sh`가 agents도 `~/.claude/agents/`에 링크. FEATURES 표에 `/research`, R3.

## 2026-12-10 — 0.8.2 타인 충돌 오탐 고침
- `tasks.py --sync` `타인` 줄: 남의 브랜치가 이미 기준과 충돌하는 파일을 내 작업과의 충돌로 세던 것을 고침. 그런 파일은 "그 브랜치는 기준과 이미 충돌, 내 작업과 무관"으로 따로 적는다. 자기 검사에 그 경우를 넣음. 실사용에서 내가 안 고친 파일이 충돌로 나와 발견.

## 2026-12-10 — 0.8.1 2차 점검 반영
- GETTING-STARTED: `rules.md` 자리표시 전부(`<workspace-root>`, `<이름>`, `<worktree 도구 이름>`) 안내.
- `tasks.py`·`kb.py`: `-h/--help`는 사용법, 모르는 `--옵션`은 exit 2(전에는 폴더로 받아 빈 표).
- SessionStart hook·task-start가 옛 형식 인계 파일 `HANDOFF.md`도 읽는다. 프로필 양식 inbox에 그룹 없는 일의 자리.
- METHOD ③ ADR 수명 문구를 5장 표와 맞춤, task-report 목차 페이지 제목 `[목록]`, Orca 예약 예시에 필수 `--name`·`--provider`와 rrule.

## 2026-12-10 — 0.8.0 처음 보는 사람이 쓸 수 있게, 전수 점검 반영
- README 다시 씀(영어 요약, 무엇이 좋아지나, 준비물, 필수·선택, 폴더 그림, 용어, 규칙 흐름, FAQ), `GETTING-STARTED.md`(최소 프로필부터 첫 작업까지), `scripts/demo.sh`(설치 없이 임시 폴더에서 조율 표·지식 노트 검사 체험).
- 일관성: push는 프로필 `push`를 따름(AGENTS·METHOD·task-sync 한 뜻으로), ADR 기준은 METHOD 5장 한 곳, 팀이 다시 쓸 지식은 둘 자리 제안(위키·repo 문서·페이지), repo 찾는 순서(말 → manifest → 코드 → SPEC·ADR → 트래커), DoD 4번은 git 안 결정 기록.
- 양식: SPEC "테스트 목록", REPOS "결정 기록 위치" 표, 프로필 `env-root`·`method-root`, skill마다 읽는 프로필 값 목록 보강(task-review 포함).
- METHOD: 조율·페이지 정리의 절차 세부를 skill로 넘기고 원칙만, 표기에 [추정], ADR `Rejected`, decisions 링크.
- 스크립트: tasks.py(`--group`·`--tracker`로 걸러도 선행 작업을 전체에서 찾음, fetch 여부 문구, 홈 밖 경로 표시, 문구), change-map(이름 바뀐 파일), check.sh(빈 금지어 파일, noreply 검사는 `WS_REQUIRE_NOREPLY=1`일 때만), 원본 보호 hook 기본 `WS_ROOT=~/work`, settings 예시에 SessionStart.

## 2026-12-10 — 0.7.1 저장 위치 판단을 질문 순서로, 방법론 관리 표, 페이지 정리
- METHOD 5장 "어디에 둘까": 처음 맞는 줄 표 → 네 질문(비밀? 팀이 읽나? 코드와 같이 바뀌나? 다시 찾나 / 이번 작업만인가?)이 자리 ①~⑪ 하나로 이어지게. repo 문서·위키 안은 how-to / reference / explanation을 섞지 않는다(Diátaxis). ADR 기준을 한 곳으로 모으고 선례·팀 기준 예외·같은 논쟁 반복을 더함(Nygard, Bitwarden 기준). 나에 대한 선호는 도구의 자동 메모리.
- METHOD 9장 "이 방법론 안에서 무엇을 어디에": hook / AGENTS.md / skill / templates / METHOD.md(explanation만, 절차는 skill이 원본) / decisions / CHANGELOG / adapters / 회사 프로필 / 자동 메모리.
- 페이지 정리: 목적 넷(보고·공유·안내·현황), 제목 `[목적·그룹] 주제`, 목차 페이지를 에이전트가 다시 만든다. 프로필 `pages`, task-report B 7번.

## 2026-12-10 — 0.7.0 지식 노트, 같이 개발하기, push 안내 (decisions/0014, 0015)
- 지식 노트: 양식 `templates/NOTE.md`(출처, 확신, `verified-at`), `scripts/kb.py`(색인, `--find`, `--stale`: 맞춰 본 커밋 뒤 출처 경로가 바뀌었나·오래됨·확인 필요). `task-close` 5번이 남을 사실을 노트로, `task-start` Explore가 노트를 먼저 읽는다. 따로 지식베이스(위키·RAG)를 두지 않는다.
- 같이 개발하기: `tasks.py --sync`에 `타인`(최근 남의 원격 브랜치와 내 영역 겹침·충돌, 작성자, 내 다른 브랜치 구분, `--others-days`), MR 양식 `templates/MR.md`(팀 독자용, 로컬 경로·작업 ID 없음), `task-sync`의 공유 브랜치 확인과 타인 줄 처리(메시지 초안, 보내는 건 사람). METHOD 6장 "같이 개발하기".
- `tasks.py --sync`에 `push`: push 안 한 커밋과 붙여넣을 명령(다시 쓴 이력은 `--force-with-lease=<브랜치>:<원격 커밋>`), `wip:`가 있으면 정리 먼저. push는 사람이 한다.
- `scripts/skill-overlap.py`: 설치된 skill들의 트리거 문구 겹침. 동작이 다른 skill끼리 겹치던 `task-close`("완료 처리", "close", "done")·`task-handoff`("handoff") 문구를 좁혔다. check.sh가 이 repo skills끼리 겹침을 본다.
- `__pycache__`를 추적에서 빼고 `.gitignore`, SessionStart hook이 바이트코드를 쓰지 않게.

## 2026-12-10 — 0.6.1 세션 시작 작업 상태, 입구 문서 정리
- Claude Code 어댑터 `hooks/session-task-status.py`(SessionStart): worktree에 맞는 작업의 상태·git 앞뒤·다음 할 일을 세션 시작 때 넣는다. `tasks.py`를 재사용.
- README의 skills·흐름을 9개 기준으로, Kiro 어댑터에 공개 저장소 링크 주의.

## 2026-12-10 — 0.6.0 보고·결정 기록·기능 제안 (decisions/0012, 0013)
- skill `task-report`: 작업 보고 `REPORT.md`(결론 먼저, 의도 단위 변경, 결정과 기록 위치, 검증, 위험, 남은 일, MR 설명의 원본)와 팀 공유 페이지 제안(독자 명시, 기본 비공개, 비밀값 검사). 양식 `templates/REPORT.md`, 스크립트 `scripts/change-map.py`(폴더별 바뀐 양·종류·커밋).
- skill `decision-record`: 결정을 알아채서 층(`WHY:` 주석 / 커밋 본문 `왜:`·`대안:`·trailer `Refs:` / MR 결정 절 / ADR)을 고르고, repo마다 기존 문서 규칙을 따르며 없으면 한 번 묻고 manifest 표에 적는다. "왜 이렇게 했지?" 찾기(blame → 커밋 → trailer → MR·ADR).
- `tasks.py --sync --fetch --changed-since <상태>`: 예약 실행 precheck용(바뀐 게 없으면 exit 1 → 에이전트를 안 띄운다).
- 프로필 `share`, `status-board`, `report`, `adr`(manifest 표). task-start·handoff·review·close가 보고·결정·카드 상태를 이어서 부른다. AGENTS.md 두 줄, METHOD ⑤·5장.
- 어댑터: Claude Code `FEATURES.md`(상황별로 제안할 기능), Orca 카드 상태·예약 브리핑·쓸 만한 기능 판단표.

## 2026-12-10 — 0.5.0 병렬 작업 조율과 base 따라가기 (decisions/0011)
- skill `task-sync`: 기준 브랜치에 들어온 커밋마다 영향을 나누고(무관 / 같은 파일 / 기대는 것 / 규칙·구조 / 이미 반영 / 반대 방향), rebase·merge·cherry-pick을 상황표로 스스로 골라, 안전장치(`wip:` 커밋, 로컬 `backup/*`) 뒤 양쪽 의도를 살려 충돌을 풀고 전체 검증·`range-diff`로 확인한다. 작업끼리 겹침·충돌은 머지 순서로, 낡은 계획은 항목별 다시 확인(유효 / 고쳐야 함 / 이미 반영됨 / 버림)으로.
- `tasks.py --sync`(읽기만): base 앞섬과 우리 영역 커밋, `git merge-tree` 충돌(base와, 작업끼리), 겹치는 영역, 계획 뒤 바뀐 영역, 끝났거나 없는 선행. self-test가 임시 git repo로 검사한다.
- SPEC 머리말 `base`, `planned-at`, `touches`, `depends`, 절 "통합 메모". 프로필 `integrate`.
- task-start(이어갈 때 조율 줄 확인, todo·paused 다시 확인), task-review(양립), task-close(머지 뒤 겹치는 작업에 알림), task-handoff(base 앞섬), task-capture(todo에 planned-at). AGENTS.md 한 줄, METHOD 6장 "조율", ⑧ Ship.

## 2026-12-10 — 0.4.0 나중 작업과 task 위치 (decisions/0009, 0010)
- 상태 `todo`: 범위가 잡힌 나중 일(분석 끝, 적용·도입 검토는 나중)을 task 폴더 + SPEC으로 빼 둔다. worktree는 시작할 때. `task-capture`가 만들고 `task-start`가 시작한다.
- task 위치: 집은 주 repo의 그룹(컨텍스트 옆), 그룹 없는 일은 환경 폴더. 전체 목록은 생성. 근거: meta repo 패턴(계획은 다루는 repo 묶음 꼭대기)과 PARA(집은 하나, 관계는 링크·태그).
- `tasks.py`: `todo`, `--todo`, `--group`, 그룹 열, SPEC.md가 없으면 README.md 머리말.

## 2026-12-10 — 0.3.0 할 일만 말하면 시작
- `task-start`: 어느 세션에서 불러도 같은 절차. repo·그룹을 스스로 찾는 순서(말 → manifest → 원본 grep → 기존 SPEC·ADR → 트래커), "이렇게 만들까?" 구조 제안 한 번 → 승인 뒤 묻지 않고 task 폴더·SPEC·worktree 생성 → `session-launch`로 작업 세션을 띄워 조사·SPEC·계획 승인. 사람 확인은 구조 제안과 계획 승인 두 번. 새 repo·새 그룹이 필요하면 제안에 넣는다.
- AGENTS.md 한 줄: 스스로 찾고, 구조를 한 번 제안하고, 모르는 것만 묶어서 묻는다.
- profile-template: `session-launch`, REPOS.md 0장 "그룹"(그룹 종류, 폴더, 그룹 세션, 담는 것, 규칙).
- Orca 어댑터: 작업 세션 자동 실행, 그룹 정렬, `--parent-worktree` 형식 주의.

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
