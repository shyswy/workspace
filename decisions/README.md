# decisions — 방법론 ADR

방법론 자체에 대한 결정이다. 양식은 [../templates/ADR.md](../templates/ADR.md). Accepted 뒤에는 본문을 고치지 않고 새 ADR로 대체한다.

| # | 결정 | 상태 |
|---|---|---|
| [0001](0001-two-layer-method-and-profile.md) | 방법론(공개, 회사·도구 무관)과 회사 프로필(private)을 나눈다 | Accepted |
| [0002](0002-tracker-is-single-source-of-state.md) | 작업 상태의 단일 원천은 이슈 트래커다 | Superseded by 0008 |
| [0003](0003-three-kinds-of-docs.md) | 문서를 현재 사실 / ADR / 작업 문서로 나누고 위치를 정한다 | Accepted |
| [0004](0004-discovered-work-goes-to-inbox.md) | 작업 중 발견한 일은 필요하면 지금, 아니면 inbox 한 줄 | Accepted |
| [0005](0005-team-rules-take-precedence.md) | 팀 repo 규칙이 개인 방법론보다 우선한다 | Accepted |
| [0006](0006-agents-md-core-thin-adapters.md) | 규칙 원본은 AGENTS.md, 도구별 어댑터는 얇게 | Accepted |
| [0007](0007-method-evolves-by-retro.md) | 방법론은 월 1회 retro와 ADR·CHANGELOG로 고친다 | Accepted |
| [0008](0008-local-task-id-and-tracker-mode.md) | 작업 단위는 로컬 작업 ID, 트래커 연결은 `tracker-mode`(off / umbrella / per-task)로 고른다 | Accepted |
| [0009](0009-todo-status-for-later-work.md) | 나중 작업은 상태 `todo`(worktree 없이 SPEC만). 상태값 다섯 개 | Accepted |
| [0010](0010-task-docs-live-with-their-context.md) | 작업 문서는 그 그룹 옆에, 전체 목록은 생성 | Accepted |
| [0011](0011-coordinate-parallel-work-and-follow-base.md) | 병렬 작업 조율과 base 따라가기: 찾는 건 자동, 통합은 의도를 살려 작업 세션이, 방법은 skill이 고른다 | Accepted |
| [0012](0012-decision-rationale-lives-in-git.md) | 결정의 "왜"는 git 안에: 주석 / 커밋 본문·trailer / MR / ADR(기준이 맞을 때만), repo 규칙 위치를 따른다 | Accepted |
| [0013](0013-human-readable-report-and-share.md) | 한 일은 작업 보고(REPORT.md, MR 설명의 원본), 팀 지식은 공유 페이지를 제안 | Accepted |
| [0014](0014-knowledge-notes-not-a-separate-kb.md) | 따로 지식베이스를 두지 않고, 있는 폴더에 출처·맞춰 본 커밋이 있는 지식 노트 + 낡음 검사 | Proposed |
| [0015](0015-work-with-others-through-team-surfaces.md) | 같이 개발할 때 내 구조는 나만, 남과는 팀이 쓰는 접점(MR·커밋·ADR·트래커)으로만. 남의 브랜치 겹침은 읽어서 찾는다 | Proposed |
| [0016](0016-split-work-by-merge-review-and-shared-files.md) | 작업은 머지 단위·사람 검토 길이·공통 파일 등 축으로 나누는 방식을 고른다. 공통 파일·형식은 부모가 먼저 머지, 계보는 `parent:` | Proposed |
| [0017](0017-later-work-is-reviewed-not-kept.md) | 나중 일은 쌓는 목록이 아니라 정기 심사 대상: 기록(종류·보류 이유·다시 볼 조건·재등장) → 모으기(`backlog.py`) → 선별(주 1회, 순서 있는 기준) → 적용(지금 / todo / 묶음 / 유지(조건 필수) / 버림) | Proposed |
| [0018](0018-night-loop.md) | 사람이 없는 동안의 개선은 판정표, 주제별 브랜치, 기계가 정하는 한도로 돌린다 | Proposed |
| [0019](0019-borrow-ideas-not-plugins.md) | 남의 skill은 통째로 설치하지 않고 필요한 부분만 출처를 밝혀 옮긴다: `grill`, "있는 것부터" 순서, 터미널 어댑터 | Proposed |
