---
name: task-start
description: 개발 작업을 시작하거나 이어간다. 로컬 작업 ID로 작업 폴더와 SPEC을 만들고(트래커 키는 프로필 tracker-mode에 따라 선택), 크기(S/M/L)를 정하고, 읽기 전용 조사 후 계획 승인을 받는다. 이미 있으면 SPEC·handoff·git 상태를 읽고 어디까지 했는지 요약한다. "새 작업 시작", "PROJ-123 시작하자", "이 버그 고치자", "작업 이어서", "어디까지 했지", "진행 중인 작업 뭐 있지", "작업 목록", "start task", "resume" 등에 사용한다.
---

# task-start: 작업 시작 / 이어가기

> `<method-root>`: 방법론 repo 루트 = 이 SKILL.md의 실제 경로(`realpath`, 링크를 따라간 경로)에서 두 단계 위 폴더.

방법론: `<method-root>/METHOD.md` 2~3장. 양식: `<method-root>/templates/`.

## 0. 값 읽기
회사 프로필(`profile.md`, 위치는 항상 로드되는 회사 규칙에 있다)에서 `tracker`, `tracker-mode`, `tracker-access`, `task-id-format`, `branch-format`, `task-root`, `task-list`, `worktree`, `repos-manifest`, `team-rules`를 읽는다. 프로필이 없으면 사용자에게 값을 묻고, 묻는 동안 아무것도 만들지 않는다. 프로필에 `tracker-mode`가 없으면 `off`로 본다.

## 1. 어떤 작업인지 찾기
- 사용자가 작업 이름이나 트래커 키를 줬으면 `<task-root>/*/SPEC.md` 머리말의 `id`, `tracker`, `branch`, `worktree`에서 찾는다.
- 지금 폴더가 worktree면 그 경로·브랜치와 맞는 SPEC을 찾는다.
- 모르겠으면 `task-list`로 진행 중 작업을 보여주고 고르게 한다. 맞는 게 있으면 2(이어가기), 없으면 3(새 작업).

## 2. 이미 있는 작업이면 (이어가기)
`<task-root>/<작업 ID>/`가 있으면 만들지 않고 읽는다.
1. `handoff.md` → `SPEC.md` 순서로 읽는다.
2. 작업 폴더(worktree)에서 `git status -sb`, `git log --oneline -10`, base 대비 커밋 수를 본다.
3. `tracker:`가 있고 `tracker-access`가 있으면 그 티켓의 상태·최근 댓글을 읽는다.
4. 보고: 지금 상태 3줄, handoff의 다음 할 일, handoff 이후 달라진 것(새 커밋, 미커밋 변경), 열린 질문. 그리고 무엇부터 할지 묻는다.

## 3. 새 작업이면
1. **크기 판단**: S(버그·작은 변경, 하루 안, repo 1개) / M(repo 1개 기능) / L(여러 repo, 계약 변경, 되돌리기 어려운 설계). 근거 한 줄과 함께 제안한다. 애매하면 작은 쪽.
2. **작업 ID**: `task-id-format`(기본 `YYYY-MM-<짧은-이름>`, 영문 소문자·숫자·`-`)으로 제안한다. 같은 이름 폴더가 있으면 다른 이름.
3. **트래커** (모드는 SPEC에서 바꿀 수 있다):
   - `off`: `tracker:`를 비운다.
   - `umbrella`: 상위 키를 묻는다. 후보로 같은 그룹에서 최근 쓴 키(`task-list --all`의 tracker 칸)를 보여준다. 새 티켓은 만들지 않는다. 모르면 비우고 시작해도 된다.
   - `per-task`: 사용자가 준 키를 쓴다. 없으면 만들지 묻고, 만드는 건 확인 후 `tracker-access`로.
4. **폴더**: `<task-root>/<작업 ID>/SPEC.md`를 `<method-root>/templates/SPEC.md`로 만들고 머리말을 채운다(`status: active`). 크기에 안 맞는 절은 지운다.
5. **작업 폴더**: 프로필 `worktree` 방법으로 이미 있는지 찾는다. 없으면 브랜치 이름(`branch-format`. 트래커 키가 있으면 넣고 없으면 작업 ID)과 base를 보여주고 확인받은 뒤 만든다. 만든 경로를 SPEC `worktree:`에 적는다. L이면 repo마다 같은 브랜치 이름.
6. **Explore (읽기만)**: 관련 코드, 팀 규칙(`team-rules`), 기존 ADR, repo manifest 관계를 읽는다. 아무것도 고치지 않는다. 넓으면 조사를 서브에이전트에 나눠 요약만 받는다. 결과는 SPEC "배경"에 근거 등급(`[확인]` `[추정]` `[확인 필요]`)과 함께 몇 줄로.
7. **SPEC 초안**: 크기만큼만 채운다. 버그면 재현 테스트를 먼저 정한다. 수용 기준과 범위 밖은 꼭 쓴다(M·L).
8. **질문**: 모호한 점을 한 번에 묶어서 묻는다(최대 5개, 선택지와 추천 포함).
9. **승인 요청**: SPEC 요약과 계획을 보여주고 승인을 기다린다. **승인 전에는 구현하지 않는다.** per-task면 승인 뒤 티켓 상태를 진행 중으로 바꿀지 묻는다.

## 출력
- 작업 ID, 크기(근거), 트래커(모드와 키), 작업 폴더 경로, SPEC 경로
- 조사 요약 (근거 등급)
- 질문 또는 승인 요청
