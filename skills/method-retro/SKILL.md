---
name: method-retro
description: 월 1회 개발 방법 회고. 그달의 실수와 마찰을 모아 항목마다 "규칙 한 줄 / hook·CI로 강제 / skill 수정 / 안 함"을 정하고, 회사 무관한 개선은 방법론 repo(AGENTS.md, skills, decisions, CHANGELOG)에, 회사 고유는 회사 규칙에 반영한다. "회고", "retro", "방법론 개선", "규칙 정리", "이번 달 돌아보기", "같은 실수 또 했어" 등에 사용한다.
---

# method-retro: 방법론 회고

> `<method-root>`: 방법론 repo 루트 = 이 SKILL.md의 실제 경로(`realpath`, 링크를 따라간 경로)에서 두 단계 위 폴더.

방법론: `<method-root>/METHOD.md` 10장. 값: 회사 프로필의 `retro-log`, `inbox`, `task-root`, `public-denylist`.

## 1. 모으기 (읽기만)
- 사용자에게 묻는다: 이번 달 답답했던 것, 에이전트가 반복한 실수 (최대 5개).
- 지난 retro 기록의 "다음에 볼 것".
- 근거를 찾는다: handoff·SPEC의 "버린 시도", 되돌린 커밋(`git log --grep=revert -i`), 오래된 inbox 항목, DoD ✗로 닫은 작업, 규칙이 있는데 어긴 사례.
- 도구 점검: `python3 -I <method-root>/scripts/skill-overlap.py`(설치된 skill 전체의 트리거 겹침, 동작이 다른 skill끼리 겹친 것만 고친다. 같은 분야 참고 skill끼리는 무해), `python3 -I <method-root>/scripts/kb.py --stale <프로필 knowledge의 상위 폴더>`(낡은 지식 노트).
- 선택: 지표(작업 리드타임, MR 크기, 리뷰 대기, 되돌린 변경 수). 셀 수 있는 것만, 추정이면 [추정].

## 2. 정하기
| # | 문제 | 근거 | 조치 | 어디에 |
|---|---|---|---|---|
| 1 | | | 규칙 한 줄 / hook·CI / skill 수정 / 템플릿 수정 / 안 함 | 방법론 repo / 회사 규칙 |

- 기계로 막을 수 있으면 문장 규칙보다 hook·CI를 고른다.
- 규칙을 더하면 쓰지 않는 규칙을 하나 지울 수 있는지 본다. core `AGENTS.md`는 40줄 이하.
- 회사 이름, 내부 주소, 사람 이름이 필요한 조치는 회사 규칙으로 보낸다.

## 3. 반영 (사용자 승인 후)
- 방법론 repo: 파일 수정 → `CHANGELOG.md` 한 줄 → 큰 변경이면 `decisions/`에 ADR → `scripts/check.sh` 통과 확인 → 커밋. push는 사용자가 정한다(금지어 검사 통과 후).
- 회사 규칙: 백업 후 수정.
- `retro-log`에 결과 표와 "다음에 볼 것"을 남긴다.
