---
name: task-close
description: 개발 작업(task 폴더·브랜치)을 끝낼 때 완료 기준(DoD) 6가지를 하나씩 확인하고 남은 일 분리, ADR 추출, task 폴더 정리, 상태 기록(SPEC status, 트래커 모드에 따라 worklog·상태 전환)까지 마무리한다. 작업을 그만둘 때(dropped)도 쓴다. "작업 끝", "이 작업 완료 처리", "마무리하자", "close task", "MR 머지됐어", "이 작업 정리해줘", "이 작업 접자", "drop" 등에 사용한다. 트래커 티켓 상태·워크로그만 다루는 말(스프린트, 워크로그, 할 일 목록 체크)은 그 전용 skill이 있으면 그쪽이고, 이 skill은 6번 단계에서 그 skill을 부를 수 있다.
---

# task-close: 완료 기준 확인과 마무리

> `<method-root>`: 방법론 repo 루트 = 이 SKILL.md의 실제 경로(`realpath`, 링크를 따라간 경로)에서 두 단계 위 폴더.

값: 회사 프로필의 `tracker`, `tracker-mode`(SPEC `tracker-mode:`가 있으면 그것), `tracker-access`, `worklog`, `task-root`, `task-list`, `inbox`, `adr`, `knowledge`, `status-board`, `worktree`. 방법론: `<method-root>/METHOD.md` 3장 ⑨.

## 1. 확인 (읽기만, 항목마다 근거를 붙인다)
| # | 기준 | 확인 방법 |
|---|---|---|
| 1 | MR 머지됨 (또는 의도적 보류·dropped와 이유 기록) | 원격 base에 커밋이 들어갔는지 `git branch -r --contains` / `git log origin/<base>`, 또는 MR 상태. 보류·dropped면 이유가 SPEC "결과"에 있는가 |
| 2 | 테스트·자동 검사 통과 | 마지막 검증 결과. 오래됐으면 repo manifest의 검증 명령을 다시 돌린다 |
| 3 | 남은 일 분리 | SPEC·handoff의 미체크 항목, "나중", TODO 주석을 찾는다. 각각 inbox, 새 작업, 트래커 중 한 곳으로 |
| 4 | 결정 기록 | SPEC "결정" 표의 줄마다 git 안 기록(커밋 본문, MR 결정 절, ADR)이 있는가. 없으면 `decision-record`로 층을 골라 남긴다(ADR은 Proposed) |
| 5 | task 폴더 정리, 남길 지식 | `task-report`로 REPORT.md 최종본(작업의 결과 요약으로 남는다). handoff 삭제. SPEC "결과"에 한 줄(머지 커밋, MR 링크, 남은 일을 보낸 곳). **작업이 끝나도 남는 사실**(시스템이 어떻게 도나, 제약과 그 이유, 측정값)이 있으면 프로필 `knowledge` 폴더에 지식 노트로(같은 주제 노트가 있으면 고친다, 양식 `<method-root>/templates/NOTE.md`, `from-task`·`sources`·`verified-at` 채움). 팀도 알아야 하면 repo 문서·ADR·공유 페이지를 제안하고 노트에는 링크만 |
| 6 | 상태 기록 | SPEC `status: done`(또는 `dropped`). `umbrella`: 상위 티켓에 결과 댓글 또는 worklog. `per-task`: 티켓 상태 전환과 MR 링크. `off`: SPEC만 |

## 2. 보고
위 표에 ✓ / ✗ / 해당 없음과 근거를 채워 보여주고, ✗ 항목마다 할 일을 제안한다.

## 3. 처리 (사용자 확인 후)
- 3번: `task-capture` A 형식(종류, 보류 이유, 다시 볼 조건)으로 inbox에 옮기거나 트래커에 등록. 남은 걸 못 찾겠으면 `backlog.py <task 루트>`의 "DoD 3" 줄로 확인한다.
- 4번: `decision-record` 절차대로. repo 위치는 manifest의 결정 기록 위치 표를 따르고, 없으면 한 번 묻고 표에 적는다.
- 5번: handoff를 지우거나 요약으로 바꾼다. SPEC은 남긴다. 지식 노트는 무엇을 남길지 제목 목록을 보여주고 만든다(사실만, 작업 이야기는 빼고).
- 6번: SPEC `status:`를 바꾼다. 프로필 `status-board`가 있으면 카드를 completed로. 트래커 쪽은 모드대로 `tracker-access`(worklog는 `worklog`)로 처리하고, 쓸 수 없으면 붙여넣을 문장을 준다.
- **다른 작업에 알리기**(머지됐을 때): `task-list --sync`로 이 작업과 겹치거나(`touches`·바뀐 파일) 이 작업에 기대는(`depends`) 살아 있는 작업을 찾아, 그 handoff(없으면 SPEC "통합 메모")에 한 줄 남긴다: "<날짜> <작업 ID> 머지(<커밋>): <바뀐 영역> → task-sync 필요". dropped면 기대는 작업에만 "선행이 dropped: 계획 다시 확인". 상태는 바꾸지 않는다.
- worktree 정리는 브랜치가 머지됐고 미커밋 변경이 없을 때만 제안한다. `task-sync`가 만든 `backup/*` 로컬 브랜치도 같이 보여준다. 삭제는 대상을 보여주고 확인받는다.
- 하나라도 ✗로 남기면 그 이유를 SPEC "결과"에 남긴다(트래커를 쓰면 댓글에도). "다 끝났다"고 보고하지 않는다.
