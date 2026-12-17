---
name: task-handoff
description: 세션을 끝내거나 다른 세션·에이전트에 넘길 때 작업 폴더의 handoff.md를 덮어써서 다음 세션이 바로 이어가게 한다. 상태, 다음 할 일, 이유, 버린 시도를 남긴다. "인계", "handoff 남겨", "인계 문서", "오늘 여기까지", "다음에 이어서", "새 창에서 이어가게", "새창용 프롬프트", "이어갈 프롬프트 줘", "정리해둬", "wrap up this session" 등에 사용한다. 다른 에이전트에게 일을 넘겨 실행시키는 것 자체는 그 도구(예: Orca)의 skill이 하고, 이 skill은 넘기기 전에 handoff.md를 남긴다.
---

# task-handoff: 인계 문서 덮어쓰기

> `<method-root>`: 방법론 repo 루트 = 이 SKILL.md의 실제 경로(`realpath`, 링크를 따라간 경로)에서 두 단계 위 폴더.

값: 회사 프로필의 `task-root`, `tracker-mode`, `worklog`, `status-board`, `session-launch`, `relay`. 양식: `<method-root>/templates/handoff.md`.

1. **사실 모으기** (읽기만): 작업 폴더에서 `git status -sb`, `git log --oneline` (base 이후), `git rev-list --count HEAD..origin/<base>`(base가 얼마나 앞섰나, fetch 뒤), 마지막으로 돌린 검증 명령과 결과(이 세션 기록에서), SPEC의 수용 기준 중 끝난 것.
2. **미커밋 변경 처리 제안**: 있으면 `wip:` 커밋을 제안한다(push는 하지 않는다). 사용자가 거절하면 handoff에 무엇이 미커밋인지 쓴다.
3. **덮어쓰기**: `<task-root>/<작업 ID>/handoff.md`를 양식대로 새로 쓴다. 이전 내용에 덧붙이지 않는다. 이전 handoff의 "버린 시도" 중 아직 의미 있는 것은 옮긴다.
   - "왜"는 SPEC·ADR·커밋 메시지에 없는 판단만. 있으면 링크.
   - "버린 시도"에는 이유를 꼭 쓴다. 이게 없으면 다음 세션이 같은 시도를 반복한다.
   - 한 화면 안. 길어지면 결정은 ADR로, 조사는 별도 메모로 빼고 링크한다.
4. **결정 확인**: 이 세션에서 사람이 내린 결정이 SPEC "결정" 표에 없으면 추가를 제안한다. 이미 커밋한 결정인데 커밋 본문에 `왜:`가 없으면 `decision-record`로 넘긴다(push 전이면 본문 보강을 제안).
5. **보고 갱신**: `task-report` A로 REPORT.md의 상태 표·"한눈에"·남은 일을 고친다(짧게). 프로필 `status-board`가 있으면 카드 한 줄 상태를 남긴다.
6. **보류**: 사용자가 이 작업을 당분간 쉰다고 하면 SPEC `status: paused`로 바꾼다.
7. **worklog (선택)**: `tracker-mode`가 `umbrella`·`per-task`이고 SPEC에 `tracker:`가 있으며 프로필에 `worklog`가 있으면, 이 세션에서 한 일을 1~2줄 worklog 문안으로 보여준다. 등록은 사용자가 원할 때만 `worklog` 방법으로.
8. **넘기기 (relay)**: 이어갈 곳이 정해져 있으면(새 창, 다른 worktree, 다른 세션) 붙여넣을 첫 지시 한 줄을 만든다: `task-start: <작업 ID> 이어서. handoff 읽고 다음 할 일부터.` 프로필 `session-launch`가 있으면 사용자에게 "보낼까?"를 한 번 묻고 승인되면 그 방법으로 새 세션을 띄워 보낸다. 살아 있는 세션에 보내는 방법이 프로필 `relay`에 있으면 그것을 쓴다. 없으면 그 한 줄만 보여준다. (사람이 인계 프롬프트를 손으로 쓰지 않게. 원형: Anthropic "Effective harnesses for long-running agents"(2025-11)의 진행 파일 + 다음 세션 시작 지시.)
9. 보고: handoff 경로, 다음 할 일 1~3개, 넘긴 곳(또는 붙여넣을 한 줄).
